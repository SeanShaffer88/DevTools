"""Extract only manifest-listed verified source kit members into a new directory."""
import hashlib
import json
from pathlib import Path
import stat
import sys
import zipfile


def unpack(archive_path, destination):
    destination = Path(destination)
    if destination.exists(): raise ValueError('Extraction destination must be new')
    for parent in (destination.parent, *destination.parent.parents):
        info = parent.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('Linked extraction parent refused')
    with zipfile.ZipFile(archive_path) as archive:
        if len(archive.infolist()) > 513: raise ValueError('Entry count exceeded')
        metadata = archive.getinfo('bundle.json')
        if metadata.file_size > 1024 * 1024: raise ValueError('Manifest too large')
        manifest = json.loads(archive.read(metadata))
        expected = {f['path']: f for source in manifest['sources'] for f in source['files']}
        expected['bundle.json'] = None
        seen, total, data_files = set(), 0, []
        for info in archive.infolist():
            name = info.filename
            parts = name.split('/')
            reserved = {'CON', 'PRN', 'AUX', 'NUL'} | {f'{p}{i}' for p in ('COM', 'LPT') for i in range(1, 10)}
            if (name not in expected or name.casefold() in seen or '\\' in name or ':' in name or
                    any(not p or p in ('.', '..') or p.endswith((' ', '.')) or p.split('.')[0].upper() in reserved for p in parts) or
                    stat.S_ISLNK(info.external_attr >> 16)):
                raise ValueError('Unexpected or unsafe member')
            seen.add(name.casefold())
            total += info.file_size
            if info.file_size > 1024 * 1024 or total > 32 * 1024 * 1024: raise ValueError('Expansion budget exceeded')
            data = archive.read(info)
            record = expected[name]
            if record and (len(data) != record['sizeBytes'] or hashlib.sha256(data).hexdigest() != record['sha256']):
                raise ValueError('Kit identity mismatch')
            data_files.append((parts, data))
        if len(seen) != len(expected): raise ValueError('Kit member missing')
    destination.mkdir()
    for parts, data in data_files:
        path = destination.joinpath(*parts)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream: stream.write(data)


if __name__ == '__main__': unpack(sys.argv[1], sys.argv[2])
