"""Prepare pinned saved tools and source data; execute no downloaded tool here."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import stat
import zipfile

IDS = ('doctest', 'cjson', 'uthash', 'qoi', 'nlohmann-json', 'luaunit', 'libserialize', 'libdeflate')


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def prepare(repo, root):
    repo, root = repo.resolve(strict=True), root.resolve(strict=True)
    base = module('offline_sample_preparation', repo / 'development/samples/tools/prepare.py')
    base.prepare(repo, root, None, 'android-34', '36.0.0', ['windows', 'wow-addon'])
    acquisition = repo / 'development/acquisitions'
    verifier = module('acquisition_parts', acquisition / 'verify.py')
    inventory = json.loads((acquisition / 'inventory.json').read_text())
    record = next(x for x in inventory['artifacts'] if x['id'] == 'python-embed-win-x64')
    whole = hashlib.sha256()
    paths, total = [], 0
    for piece in record['pieces']:
        path = verifier.local(acquisition, piece['path'])
        if base.identity(path) != {k: piece[k] for k in ('sha256', 'sizeBytes')}:
            raise ValueError('Saved Python part changed')
        with path.open('rb') as stream:
            while block := stream.read(1024 * 1024): whole.update(block); total += len(block)
        paths.append(path)
    if total != record['sizeBytes'] or whole.hexdigest() != record['sha256']:
        raise ValueError('Saved Python archive changed')
    for notice in record['licenseFiles']:
        if base.identity(verifier.local(acquisition, notice['path'])) != {k: notice[k] for k in ('sha256', 'sizeBytes')}:
            raise ValueError('Saved Python notice changed')
    target = root / 'tools/python'
    target.mkdir()
    with verifier.Parts(paths) as parts, zipfile.ZipFile(parts) as archive:
        if len(archive.infolist()) > 512: raise ValueError('Python member budget exceeded')
        total, seen = 0, set()
        for info in archive.infolist():
            if info.is_dir(): continue
            relative = verifier.relative(info.filename)
            if stat.S_ISLNK(info.external_attr >> 16) or info.filename.casefold() in seen:
                raise ValueError('Linked or duplicate Python archive path')
            seen.add(info.filename.casefold())
            total += info.file_size
            if info.file_size > 64 * 1024 * 1024 or total > 256 * 1024 * 1024:
                raise ValueError('Python expansion budget exceeded')
            path = target.joinpath(*relative.parts)
            path.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as source, path.open('xb') as output: shutil.copyfileobj(source, output)
    sources = json.loads((repo / 'development/vendor/SOURCES.json').read_text())
    selected = [s for s in sources['sources'] if s['id'] in IDS]
    if {s['id'] for s in selected} != set(IDS): raise ValueError('Reviewed dependency packs not present')
    data_root = root / 'sources/repository'
    bundle = module('resource_bundle_copy', repo / 'development/tools/resource_bundle.py')
    for source in selected:
        for item in source['files']:
            original = bundle.contained(repo, item['path'])
            destination = data_root / item['path']
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original, destination)
    (data_root / 'development/vendor/SOURCES.json').write_text(json.dumps({'sources': selected}), encoding='utf-8')
    helper = root / 'sources/resource_bundle.py'
    shutil.copyfile(repo / 'development/tools/resource_bundle.py', helper)
    tools = json.loads((root / 'tool-paths.json').read_text())
    tools['python'] = str(target / 'python.exe')
    tools['lua'] = str(Path(tools['luac']).with_name('lua.exe'))
    (root / 'tool-paths.json').write_text(json.dumps(tools, indent=2))
    (root / 'python-preparation.json').write_text(json.dumps({'id': record['id'], 'version': record['version'], 'sha256': record['sha256']}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, required=True)
    parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args()
    prepare(args.repository, args.root)
