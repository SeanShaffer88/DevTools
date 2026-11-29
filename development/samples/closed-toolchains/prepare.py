"""Prepare only approved saved Gradle/JDK and direct Dart SDK. Executes no SDK."""
import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import zipfile

PINS = {
 'gradle-bin': '971fcd7150ca4ba04852c0b2ca0d2d0ab9468e14b03473eab19528809914c76b',
 'temurin21-win-x64': 'bbebea1469996b276683c9299c227b294f85c847039c82633218186a4ad4fbf2',
 'flutter-sdk-no-mingit-win-x64': '1245c10a95e2e71e9581682ca8800a857073ba3bab1eff75453706e480d1fcc0',
}

def prepare(acquisition, root):
    acquisition, root = acquisition.resolve(strict=True), root.absolute()
    for path in (root, *root.parents):
        if path.is_symlink() or getattr(path, 'is_junction', lambda: False)():
            raise ValueError('Linked build root refused')
    root = root.resolve(strict=True)
    marker = json.loads((root / '.devtools-offline-owned.json').read_text(encoding='utf-8-sig'))
    if marker.get('purpose') != 'DevTools disposable offline build root' or marker.get('schemaVersion') != 1 or Path(marker.get('root', '')).resolve(strict=True) != root:
        raise ValueError('Initialize a new owned root first')
    repository = Path(__file__).resolve().parents[3]
    for other in (acquisition, repository):
        if root == other or root.is_relative_to(other) or other.is_relative_to(root):
            raise ValueError('External separate build root required')
    if set(p.name for p in root.iterdir()) != {'.devtools-offline-owned.json'}:
        raise ValueError('Preparation requires a fresh marked root')
    spec = importlib.util.spec_from_file_location('acquisitions', acquisition / 'verify.py')
    verifier = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(verifier)
    records = {r['id']: r for r in verifier.load(acquisition)['artifacts']}
    receipts = []
    (root / 'archives').mkdir()
    (root / 'tools').mkdir()
    for key, pin in PINS.items():
        record = records[key]
        if record['sha256'] != pin:
            raise ValueError('Reviewed archive identity changed: ' + key)
        for notice in record['licenseFiles']:
            if verifier.digest(verifier.local(acquisition, notice['path']), notice['sizeBytes']) != (notice['sizeBytes'], notice['sha256']):
                raise ValueError('Notice identity mismatch')
        receipt = verifier.reconstruct(acquisition, key, root / 'archives' / key)
        target = root / 'tools' / key
        target.mkdir()
        with zipfile.ZipFile(receipt['output']) as archive:
            # reconstruct already validates all archive paths and finite budgets.
            for info in archive.infolist():
                if info.is_dir():
                    continue
                if key == 'flutter-sdk-no-mingit-win-x64' and not (info.filename.startswith('flutter/bin/cache/dart-sdk/') or info.filename == 'flutter/LICENSE'):
                    continue
                relative = verifier.relative(info.filename)
                destination = target.joinpath(*relative.parts)
                destination.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info) as source, destination.open('xb') as output:
                    shutil.copyfileobj(source, output)
        receipts.append(receipt | {'version': record['version'], 'licenseFiles': record['licenseFiles']})
    (root / 'preparation.json').write_text(json.dumps(receipts, indent=2), encoding='utf-8')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--acquisition', required=True, type=Path)
    parser.add_argument('--root', required=True, type=Path)
    args = parser.parse_args()
    prepare(args.acquisition, args.root)
