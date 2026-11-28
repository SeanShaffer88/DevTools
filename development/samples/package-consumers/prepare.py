"""Copy verified saved package inputs into a new owned offline build root."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
from archives import extract_wheel, require_graph


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def prepare(repo, root):
    repo, root = repo.resolve(strict=True), root.resolve(strict=True)
    # Reuse the existing pinned-runtime preparer and its verified extraction rules.
    # It also prepares native/Lua tools; these are not executed by this sample.
    base = module('kit_prepare', repo / 'development/samples/native-dependencies/prepare.py')
    base.prepare(repo, root)
    acquisition = repo / 'development/acquisitions'
    verifier = module('saved_packages', acquisition / 'verify.py')
    inventory = json.loads((acquisition / 'inventory.json').read_text(encoding='utf-8'))
    records = {item['id']: item for item in inventory['artifacts']}
    graph_path = acquisition / 'package-graphs.json'
    if graph_path.stat().st_size > 256 * 1024:
        raise ValueError('Graph size exceeds budget')
    graph = json.loads(graph_path.read_text(encoding='utf-8'))
    require_graph(graph, records)
    packages = root / 'sources/packages'
    packages.mkdir()
    wheels = root / 'sources/python-vendor'
    wheels.mkdir()
    copied = []
    for ecosystem in ('npm', 'python'):
        for package in graph[ecosystem]:
            record = records[package['id']]
            if len(record['pieces']) != 1:
                raise ValueError('Small package fixture requires a single archive part')
            item = record['pieces'][0]
            source = verifier.local(acquisition, item['path'])
            size, actual = verifier.digest(source, item['sizeBytes'])
            if actual != item['sha256'] or actual != record['sha256'] or size != record['sizeBytes']:
                raise ValueError('Saved package identity mismatch: ' + record['id'])
            for notice in record['licenseFiles']:
                if verifier.digest(verifier.local(acquisition, notice['path']), notice['sizeBytes']) != (notice['sizeBytes'], notice['sha256']):
                    raise ValueError('Saved package notice changed')
            target = packages / record['filename']
            if target.exists():
                raise ValueError('Duplicate package archive filename')
            shutil.copyfile(source, target)
            package['filename'] = target.name
            package['sha256'] = actual
            if ecosystem == 'python':
                extract_wheel(target, wheels, verifier.relative)
            copied.append({'id': record['id'], 'sizeBytes': record['sizeBytes'], 'sha256': actual})
    (root / 'sources/package-graphs.json').write_text(json.dumps(graph, indent=2), encoding='utf-8')
    (root / 'package-preparation.json').write_text(json.dumps({'packages': copied}, indent=2), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, required=True)
    parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args()
    prepare(args.repository, args.root)
