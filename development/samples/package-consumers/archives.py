"""Bounded app-private wheel extraction using the acquisition path contract."""
import shutil
import stat
import zipfile


def extract_wheel(archive, destination, relative):
    """Merge reviewed pure-Python wheels without overwriting existing members."""
    with zipfile.ZipFile(archive) as source:
        entries = source.infolist()
        if len(entries) > 4096:
            raise ValueError('Wheel member budget exceeded')
        total, seen, plans = 0, set(), []
        for entry in entries:
            name = relative(entry.filename.rstrip('/'))
            if stat.S_ISLNK(entry.external_attr >> 16):
                raise ValueError('Linked wheel member refused')
            if entry.is_dir():
                continue
            key = name.as_posix().casefold()
            if key in seen or name.parts[0].endswith('.data'):
                raise ValueError('Duplicate member or wheel installation scheme unsupported')
            seen.add(key)
            total += entry.file_size
            if entry.file_size > 16 * 1024 * 1024 or total > 64 * 1024 * 1024:
                raise ValueError('Wheel expansion budget exceeded')
            target = destination.joinpath(*name.parts)
            if target.exists():
                raise ValueError('Wheel member would overwrite an existing file')
            plans.append((entry, target))
        for entry, target in plans:
            target.parent.mkdir(parents=True, exist_ok=True)
            with source.open(entry) as incoming, target.open('xb') as outgoing:
                shutil.copyfileobj(incoming, outgoing)


def require_graph(graph, records):
    """Reject duplicate packages and missing reviewed acquisition records."""
    if graph.get('schemaVersion') != 1:
        raise ValueError('Unsupported package graph')
    for ecosystem in ('npm', 'python'):
        entries = graph.get(ecosystem)
        if not isinstance(entries, list) or not 1 <= len(entries) <= 32:
            raise ValueError('Package count outside fixture budget')
        names, ids = set(), set()
        for item in entries:
            name = item['name'].lower().replace('_', '-').replace('.', '-')
            if name in names or item['id'] in ids:
                raise ValueError('Duplicate package in graph')
            if item['id'] not in records:
                raise ValueError('Missing package artifact: ' + item['id'])
            if records[item['id']]['version'].lstrip('v') != item['version']:
                raise ValueError('Graph and artifact version differ')
            names.add(name)
            ids.add(item['id'])
