"""Bounded offline resource-pack validation; no third-party code execution.

Exit 0: recorded checks passed. Exit 2: invalid input or failed check.
This is not exhaustive repository coverage, legal review or runtime certification.
"""
import argparse
from contextlib import closing
import datetime
import json
import os
from pathlib import Path
import sqlite3
import stat
import sys

CATALOG = 'development/resources/coverage.json'
PACK = 'development/resources'
MAX_FILE = 1024 * 1024
MAX_TOTAL = 8 * MAX_FILE
MAX_FILES = 256
CATEGORIES = frozenset(('documentation', 'sdks-apis', 'compilers-toolchains',
    'runtimes', 'packages', 'scaffolding', 'automation', 'environment',
    'containers', 'testing', 'quality-security', 'ci-release', 'assets', 'games',
    'wow', 'portableapps', 'data', 'configuration', 'design', 'compatibility',
    'localization-accessibility', 'examples', 'distribution', 'community',
    'licensing', 'discovery', 'maintenance'))
STATUSES = {'available', 'partial', 'reference-only', 'restricted'}
DOMAINS = {'windows', 'android-apps', 'android-games', 'websites', 'pc-games',
           'userscripts', 'userstyles', 'dependencies', 'portableapps', 'wow-addons'}
TEXT_FIELDS = ('id', 'maintainer', 'upstream', 'version', 'license', 'provenance',
               'verification', 'replacementNotes')


class Invalid(ValueError):
    pass


def local(root, name):
    if not isinstance(name, str) or not name or '\\' in name or ':' in name:
        raise Invalid('Expected a contained relative POSIX path')
    parts = name.split('/')
    reserved = {'CON', 'PRN', 'AUX', 'NUL'} | {f'{p}{i}' for p in ('COM', 'LPT') for i in range(1, 10)}
    if any(not p or p in ('.', '..') or p.endswith((' ', '.')) or
           p.split('.')[0].upper() in reserved for p in parts):
        raise Invalid('Unsafe relative path')
    candidate = root
    for part in parts:
        candidate /= part
        info = candidate.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise Invalid('Linked resource path refused')
    if not candidate.is_file():
        raise Invalid('Resource path must identify a regular file')
    return candidate


def read(root, name):
    path = local(root, name)
    with path.open('rb') as stream:
        data = stream.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        raise Invalid(f'File exceeds read limit: {name}')
    return data.decode('utf-8')


def metadata(record):
    if not isinstance(record, dict):
        raise Invalid('Metadata record must be an object')
    if any(not isinstance(record.get(k), str) or not record[k].strip() for k in TEXT_FIELDS):
        raise Invalid('Missing nonempty metadata field')
    if record.get('status') not in STATUSES:
        raise Invalid('Invalid availability status')
    date = record.get('checkedDate')
    if not isinstance(date, str) or len(date) != 10:
        raise Invalid('Invalid checkedDate')
    datetime.date.fromisoformat(date)
    cadence = record.get('reviewCadenceDays')
    if type(cadence) is not int or not 1 <= cadence <= 3660:
        raise Invalid('Invalid review cadence')
    platforms = record.get('supportedPlatforms')
    if not isinstance(platforms, list) or not platforms or any(not isinstance(x, str) or not x.strip() for x in platforms):
        raise Invalid('Missing supported-platform scope')


def validate(root):
    if sys.version_info < (3, 11) or not hasattr(sqlite3.Connection, 'setlimit'):
        raise Invalid('Resource validator requires Python 3.11+ with SQLite setlimit support')
    root = Path(root).absolute()
    # Reject linked ancestor roots as well as linked referenced descendants.
    try:
        for ancestor in (root, *root.parents):
            info = ancestor.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
                raise Invalid('Linked repository root refused')
        data = json.loads(read(root, CATALOG))
        if not isinstance(data, dict) or data.get('schemaVersion') != 1 or not isinstance(data.get('categories'), list):
            raise Invalid('Invalid coverage catalog')
        records = data['categories']
        domains = data.get('domains')
        if not isinstance(domains, list) or len(domains) != len(DOMAINS) or any(not isinstance(x, dict) for x in domains) or {x.get('id') for x in domains} != DOMAINS:
            raise Invalid('Expected each of the ten domains exactly once')
        for domain in domains:
            local(root, domain.get('path'))
        ids = [record.get('id') for record in records if isinstance(record, dict)]
        if len(ids) != len(CATEGORIES) or set(ids) != CATEGORIES:
            raise Invalid('Expected each of the 27 categories exactly once')
        references = set()
        for record in records:
            metadata(record)
            if not isinstance(record.get('title'), str) or not record['title'].strip():
                raise Invalid('Missing category title')
            paths = record.get('paths')
            gaps = record.get('gaps')
            if not isinstance(paths, list) or not paths or len(paths) > 16 or len(set(paths)) != len(paths):
                raise Invalid('Invalid category paths')
            if not isinstance(gaps, list) or not gaps or any(not isinstance(x, str) or not x.strip() for x in gaps):
                raise Invalid('Explicit limitations are required')
            for name in paths:
                local(root, name)
                references.add(name)
        json_count = 0
        total = 0
        files = []
        # No following links: validate every directory before descending.
        for current, directories, names in os.walk(root / PACK, followlinks=False):
            for directory in directories:
                info = (Path(current) / directory).lstat()
                if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
                    raise Invalid('Linked pack directory refused')
            for name in names:
                files.append((Path(current) / name).relative_to(root).as_posix())
                if len(files) > MAX_FILES:
                    raise Invalid('Pack file limit exceeded')
        for name in files:
            text = read(root, name)
            total += len(text.encode('utf-8'))
            if total > MAX_TOTAL:
                raise Invalid('Pack cumulative read limit exceeded')
            if name.endswith('.json'):
                json.loads(text)
                json_count += 1
        base = PACK + '/templates/'
        en = json.loads(read(root, base + 'localization/en.json'))
        de = json.loads(read(root, base + 'localization/de.json'))
        if not isinstance(en, dict) or not en or not isinstance(de, dict) or en.keys() != de.keys() or any(not isinstance(v, str) or not v.strip() for lang in (en, de) for v in lang.values()):
            raise Invalid('Locale keys or values differ')
        record = json.loads(read(root, base + 'data/record.json'))
        if set(record) != {'id', 'name', 'enabled'} or type(record['id']) is not int or record['id'] < 1 or not isinstance(record['name'], str) or not record['name'] or type(record['enabled']) is not bool:
            raise Invalid('Invalid record fixture')
        metadata(json.loads(read(root, base + 'maintenance/record.json')))
        with closing(sqlite3.connect(':memory:')) as database:
            # Executes only the original, bounded fixture SQL; never external references.
            # Extension loading is disabled by default; some Python builds omit this API.
            if callable(getattr(database, 'enable_load_extension', None)):
                database.enable_load_extension(False)
            database.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_FILE)
            database.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, MAX_FILE)
            database.set_authorizer(lambda action, arg1, arg2, db, source:
                sqlite3.SQLITE_DENY if action in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH) or
                (action == sqlite3.SQLITE_FUNCTION and str(arg2).lower() == 'load_extension') else sqlite3.SQLITE_OK)
            budget = [1000]
            def progress():
                budget[0] -= 1
                return int(budget[0] <= 0)
            database.set_progress_handler(progress, 1000)
            database.executescript(read(root, base + 'data/001-up.sql'))
            if database.execute('SELECT id,name,enabled FROM resource_item').fetchall() != [(1, 'Example', 1)]:
                raise Invalid('SQLite seed assertion failed')
            database.execute("UPDATE resource_item SET name='Changed' WHERE id=1")
            database.rollback()
            if database.execute('SELECT name FROM resource_item').fetchone() != ('Example',):
                raise Invalid('SQLite transaction rollback failed')
            database.executescript(read(root, base + 'data/001-down.sql'))
            if database.execute("SELECT name FROM sqlite_master WHERE name='resource_item'").fetchall():
                raise Invalid('SQLite down migration failed')
        return {'valid': True, 'categoryCount': len(records), 'domainCount': len(domains), 'localReferenceCount': len(references),
                'packFilesChecked': len(files), 'jsonFilesChecked': json_count,
                'sqliteRollbackVerified': True, 'localeParityVerified': True,
                'limits': 'No exhaustive completeness, third-party runtime, container, accessibility or legal certification'}
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as error:
        raise Invalid(str(error)) from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    try:
        print(json.dumps(validate(args.root), indent=2))
        return 0
    except Invalid as error:
        print(json.dumps({'valid': False, 'error': str(error)}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
