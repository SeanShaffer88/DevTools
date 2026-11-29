"""Prepare reviewed PortableApps plugin sources as inert, identity-checked data."""
import hashlib
import json
from pathlib import Path
import shutil

PLUGIN_IDS = frozenset(('moreinfo', 'newtextreplace', 'registry', 'execdos', 'newadvsplash', 'uac', 'w7tbp'))
ORIGINALS = {'moreinfo': 'moreinfo.c', 'newtextreplace': 'textreplace.c', 'registry': 'registry.c', 'newadvsplash': 'splash.cpp'}


def validate_manifest(manifest, records, repo=None):
    repo = Path(repo) if repo is not None else Path(__file__).resolve().parents[2]
    if manifest.get('schemaVersion') != 1 or not isinstance(manifest.get('plugins'), list):
        raise ValueError('Invalid PortableApps plugin source manifest')
    plugins = manifest['plugins']
    if len(plugins) != len(PLUGIN_IDS) or {p.get('id') for p in plugins} != PLUGIN_IDS:
        raise ValueError('Incomplete or duplicate plugin source closure')
    evidence = manifest.get('originalLicense', {})
    if evidence.get('path') != 'development/portableapps-plugins/LICENSE':
        raise ValueError('Original plugin license identity is missing')
    def checked_evidence(relative, expected):
        if not isinstance(relative, str) or '\\' in relative or ':' in relative or any(part in ('', '.', '..') for part in relative.split('/')):
            raise ValueError('Invalid plugin license path')
        file = repo
        for part in relative.split('/'):
            file = file / part
            if file.is_symlink() or getattr(file, 'is_junction', lambda: False)():
                raise ValueError('Linked plugin license is refused')
        if not file.is_file() or not 0 < file.stat().st_size <= 256 * 1024:
            raise ValueError('Missing or empty plugin license file')
        data = file.read_bytes()
        if len(data) != expected['sizeBytes'] or hashlib.sha256(data).hexdigest() != expected['sha256']:
            raise ValueError('Plugin license identity changed')
        return data
    original = checked_evidence(evidence['path'], evidence)
    if b'MIT License' not in original or b'Permission is hereby granted' not in original:
        raise ValueError('Original plugin license grant is missing')
    for plugin in plugins:
        if plugin.get('redistributionApproved') is not True or not plugin.get('licenseEvidence'):
            raise ValueError('Missing reviewed redistribution grant: ' + plugin['id'])
        ident = plugin.get('sourceArtifactId')
        if plugin.get('originalSource'):
            if ident is not None or plugin['originalSource'] != ORIGINALS.get(plugin['id']):
                raise ValueError('Invalid original plugin source selection')
            if plugin['licenseEvidence'] != ['development/portableapps-plugins/LICENSE']:
                raise ValueError('Original plugin license must be retained')
            continue
        if ident != 'plugin-' + plugin['id'] + '-source' or ident not in records:
            raise ValueError('Missing saved plugin source: ' + plugin['id'])
        if not records[ident].get('licenseFiles'):
            raise ValueError('Missing retained source license: ' + plugin['id'])
        retained = {'development/acquisitions/' + entry['path'] for entry in records[ident]['licenseFiles']}
        if not set(plugin['licenseEvidence']).issubset(retained):
            raise ValueError('Plugin grant evidence is not identity-pinned')
        expected = 'Contrib/ExecDos' if plugin['id'] == 'execdos' else ''
        if plugin.get('sourceSubdir', '') != expected:
            raise ValueError('Plugin source directory differs from reviewed recipe')
        by_path = {'development/acquisitions/' + entry['path']: entry for entry in records[ident]['licenseFiles']}
        for path in plugin['licenseEvidence']:
            checked_evidence(path, by_path[path])
    return plugins


def prepare(repo, root, inventory, checked, extract_zip):
    acquisition = repo / 'development/acquisitions'
    manifest_path = acquisition / 'portableapps-plugins.json'
    if manifest_path.stat().st_size > 256 * 1024:
        raise ValueError('Plugin source manifest budget exceeded')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    plugins = validate_manifest(manifest, {a['id']: a for a in inventory['artifacts']}, repo)
    support = root / 'sources/portableapps-plugin-inputs'
    support.mkdir()
    selected = set()
    for plugin in plugins:
        ident = plugin['sourceArtifactId']
        if plugin.get('originalSource'):
            original = repo / 'development/portableapps-plugins' / plugin['originalSource']
            if not original.is_file():
                raise ValueError('Original plugin source is missing: ' + plugin['id'])
            continue
        if ident not in selected:
            artifact, paths = checked(ident)
            if artifact['format'] != 'zip' or len(paths) != 1:
                raise ValueError('Expected a bounded single ZIP source archive')
            extract_zip(ident)
            target = support / ident
            target.mkdir()
            shutil.copyfile(paths[0], target / artifact['filename'])
            for number, notice in enumerate(artifact['licenseFiles']):
                original = acquisition / notice['path']
                if original.stat().st_size != notice['sizeBytes'] or hashlib.sha256(original.read_bytes()).hexdigest() != notice['sha256']:
                    raise ValueError('Plugin source license identity changed')
                shutil.copyfile(original, target / ('notice-' + str(number) + '-' + original.name))
            selected.add(ident)
        plugin['sourceRoot'] = str(root / 'tools' / ident)
    checked('nsis-unicode-source')
    extract_zip('nsis-unicode-source')
    manifest['sdkSourceRoot'] = str(root / 'tools/nsis-unicode-source')
    (support / 'portableapps-plugins.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    return support / 'portableapps-plugins.json'
