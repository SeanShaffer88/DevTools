"""Prepare DCC kits with existing checked saved-tool extraction; execute no SDK code."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil


def prepare(repo, root):
    repo, root = repo.resolve(strict=True), root.resolve(strict=True)
    spec = importlib.util.spec_from_file_location('existing_native_preparation', repo / 'development/samples/native-dependencies/prepare.py')
    existing = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(existing)
    existing.prepare(repo, root)
    source_spec = importlib.util.spec_from_file_location('checked_source_paths', repo / 'development/tools/resource_bundle.py')
    checked = importlib.util.module_from_spec(source_spec)
    source_spec.loader.exec_module(checked)
    # Existing preparation verifies saved Zig, Node, Python and their notices.
    # Copy only explicitly manifest-listed MIT Audio SDK files as inert data.
    manifest = json.loads(checked.bounded(checked.contained(repo, 'development/dcc-resources/SOURCES.json')))
    source = next(s for s in manifest['sources'] if s['id'] == 'unity-native-audio')
    if source['revision'] != 'bc7893edbba4c8a592777e590e34f21a11d762b4' or source['license'] != 'MIT':
        raise ValueError('Expected reviewed MIT Audio SDK pin')
    target = root / 'sources/repository'
    for item in source['files']:
        relative = Path(item['path'])
        if relative.is_absolute() or '..' in relative.parts or not relative.as_posix().startswith('development/dcc-resources/third-party/unity-native-audio/'):
            raise ValueError('Audio SDK path outside reviewed source')
        path = checked.contained(repo, item['path'])
        data = checked.bounded(path)
        if len(data) != item['sizeBytes'] or len(data) > 1024 * 1024 or hashlib.sha256(data).hexdigest() != item['sha256']:
            raise ValueError('Audio SDK file identity mismatch')
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    sdk = target / 'development/dcc-resources/third-party/unity-native-audio/NativeCode/AudioPluginInterface.h'
    if hashlib.sha256(sdk.read_bytes()).hexdigest() != 'd82f1cf073ecd17a727c01761c14fd923277d70497519cc1dea7c179bbeb6197':
        raise ValueError('Expected exact reviewed SDK header')
    originals = repo / 'development/dcc-resources/original'
    for path in originals.rglob('*'):
        if path.is_symlink() or getattr(path, 'is_junction', lambda: False)(): raise ValueError('Linked original source')
        if path.is_file() and '__pycache__' not in path.parts:
            checked.regular(path)
            if path.stat().st_size > 1024 * 1024: raise ValueError('Original file budget exceeded')
            dest = target / path.relative_to(repo)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
    tests = target / 'development/tests'
    tests.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(repo / 'development/tests/test_dcc_resources.py', tests / 'test_dcc_resources.py')
    (root / 'requests/audio-sdk-source.json').write_text(json.dumps(source, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, required=True)
    parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args()
    prepare(args.repository, args.root)
