"""Extract only hash-verified saved Godot tools; execute no archive content."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import stat
import zipfile


def selected_template(name):
    return name.rsplit('/', 1)[-1] in {
        'windows_release_x86_64.exe', 'windows_debug_x86_64.exe', 'version.txt'}


def prepare(repo, root):
    repo, root = repo.resolve(strict=True), root.resolve(strict=True)
    if root.is_relative_to(repo) or repo.is_relative_to(root):
        raise ValueError('Use a separate owned root')
    if not (root / '.devtools-offline-owned.json').is_file():
        raise ValueError('Missing offline ownership marker')
    acquisition = repo / 'development/acquisitions'
    spec = importlib.util.spec_from_file_location('acquisition_verifier', acquisition / 'verify.py')
    verifier = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(verifier)
    inventory = json.loads((acquisition / 'inventory.json').read_text(encoding='utf-8'))
    records = []
    for ident in ('godot-win-x64', 'godot-export-templates'):
        artifact = next(a for a in inventory['artifacts'] if a['id'] == ident)
        if artifact['version'] != '4.7.2-stable':
            raise ValueError('Expected reviewed Godot 4.7.2-stable')
        paths, whole, total = [], hashlib.sha256(), 0
        for piece in artifact['pieces']:
            path = verifier.local(acquisition, piece['path'])
            digest = hashlib.sha256()
            size = 0
            with path.open('rb') as stream:
                while block := stream.read(1024 * 1024):
                    digest.update(block)
                    whole.update(block)
                    size += len(block)
            if size != piece['sizeBytes'] or digest.hexdigest() != piece['sha256']:
                raise ValueError('Saved part mismatch: ' + ident)
            total += size
            paths.append(path)
        if total != artifact['sizeBytes'] or whole.hexdigest() != artifact['sha256']:
            raise ValueError('Saved archive mismatch: ' + ident)
        for license_file in artifact['licenseFiles']:
            data = verifier.local(acquisition, license_file['path']).read_bytes()
            if len(data) != license_file['sizeBytes'] or hashlib.sha256(data).hexdigest() != license_file['sha256']:
                raise ValueError('Saved license mismatch: ' + ident)
        target = root / 'tools' / ident
        target.mkdir(parents=True)
        seen, expanded, count = set(), 0, 0
        with zipfile.ZipFile(verifier.Parts(paths)) as archive:
            for item in archive.infolist():
                if item.is_dir() or ident == 'godot-export-templates' and not selected_template(item.filename):
                    continue
                relative = verifier.relative(item.filename)
                key = str(relative).casefold()
                if key in seen or stat.S_ISLNK(item.external_attr >> 16):
                    raise ValueError('Duplicate or linked archive member')
                seen.add(key)
                expanded += item.file_size
                count += 1
                if count > 1000 or expanded > 1024**3 or item.file_size > 512 * 1024**2:
                    raise ValueError('Extraction limit exceeded')
                destination = target.joinpath(*relative.parts)
                destination.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(item) as source, destination.open('xb') as output:
                    shutil.copyfileobj(source, output, 1024 * 1024)
        records.append({'id': ident, 'version': artifact['version'], 'sha256': whole.hexdigest(), 'files': count})
    for directory in ('project', 'outputs', 'results', 'requests', 'home/AppData/Local', 'home/AppData/Roaming', 'temp'):
        (root / directory).mkdir(parents=True)
    source = repo / 'development/samples/godot-physics'
    for name in ('main.gd', 'main.tscn', 'project.godot'):
        shutil.copy2(source / name, root / 'project' / name)
    shutil.copy2(repo / 'development/samples/LICENSE', root / 'outputs/LICENSE.txt')
    for name in ('LICENSE.txt', 'COPYRIGHT.txt'):
        shutil.copy2(acquisition / 'notices' / ('godot-win-x64-' + name), root / 'outputs' / ('Godot_' + name))
    def one(pattern):
        matches = list((root / 'tools').rglob(pattern))
        if len(matches) != 1:
            raise ValueError('Expected exactly one ' + pattern)
        return matches[0].as_posix()
    tools = {'editor': one('*win64.exe'), 'release': one('windows_release_x86_64.exe'),
             'debug': one('windows_debug_x86_64.exe')}
    (root / 'tool-paths.json').write_text(json.dumps(tools, indent=2), encoding='utf-8')
    (root / 'prepared-tools.json').write_text(json.dumps(records, indent=2), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', required=True, type=Path)
    parser.add_argument('--root', required=True, type=Path)
    args = parser.parse_args()
    prepare(args.repository, args.root)
