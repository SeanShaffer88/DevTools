"""Export hash-verified, pinned source packs into a deterministic offline ZIP.

Reads only selected SOURCES.json entries. Does not fetch, install or execute code.
Python 3.10+. Original MIT; see development/LICENSE. Exit 0 pass, 2 invalid input.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import zipfile

MAX_FILE = 1024 * 1024
MAX_TOTAL = 32 * MAX_FILE
MAX_FILES = 512
RESERVED_WINDOWS = {'CON', 'PRN', 'AUX', 'NUL', 'CONIN$', 'CONOUT$'} | {
    prefix + digit for prefix in ('COM', 'LPT') for digit in '123456789\u00b9\u00b2\u00b3'}


def regular(path, directory=False):
    text = str(path)
    if text.startswith(('\\\\', '//')) or (os.name == 'nt' and ':' in text[2:]):
        raise ValueError('Only local paths without alternate streams are supported')
    for parent in (path, *path.parents):
        info = parent.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('Linked paths are not supported')
    if directory and not path.is_dir() or not directory and not path.is_file():
        raise ValueError('Expected a regular file or directory')
    return path


def contained(root, name):
    if not isinstance(name, str) or not name or '\\' in name or ':' in name:
        raise ValueError('Expected a relative POSIX source path')
    parts = name.split('/')
    if any(not p or p in ('.', '..') or p.endswith((' ', '.')) or
           p.split('.')[0].upper() in RESERVED_WINDOWS for p in parts):
        raise ValueError('Unsafe source path')
    return regular(root.joinpath(*parts))


def bounded(path):
    with path.open('rb') as stream:
        data = stream.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        raise ValueError('Source file exceeds the 1 MiB read limit')
    return data


def export_bundle(root, source_ids, output):
    root = regular(Path(os.path.abspath(root)), directory=True)
    # Validate the caller's leaf before Win32 GetFullPathName strips aliases.
    output = Path(output)
    if (not output.name or any(c in output.name for c in ':\\/*?"<>|') or
            any(ord(c) < 32 for c in output.name) or output.name.endswith((' ', '.')) or
            output.name.split('.')[0].rstrip(' .').upper() in RESERVED_WINDOWS):
        raise ValueError('Unsafe output filename')
    output = Path(os.path.abspath(output))
    regular(output.parent, directory=True)
    if output.exists() or output.is_symlink():
        raise ValueError('Output must be a new file')
    if not source_ids or len(source_ids) > 32 or len(set(source_ids)) != len(source_ids):
        raise ValueError('Select one to 32 unique source IDs')
    if any(not isinstance(x, str) or not re.fullmatch('[a-z0-9][a-z0-9-]{0,95}', x) for x in source_ids):
        raise ValueError('Invalid source ID')
    document = json.loads(bounded(contained(root, 'development/vendor/SOURCES.json')))
    if not isinstance(document, dict) or not isinstance(document.get('sources'), list):
        raise ValueError('Invalid source inventory')
    selected = []
    payloads = {}
    total = 0
    for identity in sorted(source_ids):
        matches = [x for x in document['sources'] if isinstance(x, dict) and x.get('id') == identity]
        if len(matches) != 1:
            raise ValueError('Expected one source record for ' + identity)
        source = matches[0]
        if any(not isinstance(source.get(k), str) or not source[k].strip() for k in ('revision', 'license')):
            raise ValueError('Source revision and license metadata are required')
        files = source.get('files')
        if not isinstance(files, list) or not files:
            raise ValueError('Source must list its retained files and notices')
        if not any(isinstance(f, dict) and isinstance(f.get('path'), str) and
                   Path(f['path']).name.upper().startswith(('LICENSE', 'LICENCE', 'COPYING', 'COPYRIGHT')) for f in files):
            raise ValueError('Source pack needs a retained license or copyright notice')
        for item in files:
            if not isinstance(item, dict):
                raise ValueError('Invalid file record')
            name = item.get('path')
            path = contained(root, name)
            if not name.startswith('development/vendor/') or name == 'development/vendor/SOURCES.json':
                raise ValueError('Only vendored source files may be bundled')
            if name.casefold() in {n.casefold() for n in payloads}:
                raise ValueError('Duplicate or case-aliased bundle path')
            data = bounded(path)
            if (type(item.get('sizeBytes')) is not int or len(data) != item['sizeBytes'] or
                    not isinstance(item.get('sha256'), str) or hashlib.sha256(data).hexdigest() != item['sha256'].lower()):
                raise ValueError('Source identity mismatch: ' + name)
            payloads[name] = data
            total += len(data)
            if len(payloads) > MAX_FILES or total > MAX_TOTAL:
                raise ValueError('Bundle read budget exceeded')
        selected.append(source)
    manifest = {'schemaVersion': 1, 'purpose': 'Pinned source kit; no installation or compatibility claim',
                'sources': selected, 'fileCount': len(payloads), 'sourceBytes': total}
    payloads['bundle.json'] = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode('utf-8')
    if len(payloads['bundle.json']) > MAX_FILE or total + len(payloads['bundle.json']) > MAX_TOTAL:
        raise ValueError('Bundle metadata or total byte budget exceeded')
    created = False
    try:
        with output.open('xb') as stream:
            created = True
            with zipfile.ZipFile(stream, 'w', compression=zipfile.ZIP_STORED) as archive:
                for name, data in sorted(payloads.items()):
                    entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                    entry.create_system = 3
                    entry.external_attr = 0o100644 << 16
                    archive.writestr(entry, data)
    except BaseException:
        if created:
            output.unlink()
        raise
    return {'path': str(output), 'sizeBytes': output.stat().st_size,
            'sha256': hashlib.sha256(output.read_bytes()).hexdigest(), 'sourceIds': sorted(source_ids),
            'fileCount': len(payloads), 'sourceBytes': total}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument('--sources', nargs='+', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(export_bundle(args.root, args.sources, args.output), indent=2))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(json.dumps({'valid': False, 'error': str(error)}))
        return 2


if __name__ == '__main__': raise SystemExit(main())
