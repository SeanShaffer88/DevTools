"""Derive explicit, source-qualified backend ZIPs from inert local extractions.

No download, installation, DLL loading or tool execution. Original PAFs must be
kept privately. This selected backend is not an official PortableApps release.
"""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import stat
import zipfile
from verify import relative as safe_relative

CORE_PLUGINS = frozenset(('system.dll', 'nsexec.dll', 'nsdialogs.dll'))
CORE_CONTRIB = frozenset(('exdll', 'graphics', 'language files', 'modern ui',
                         'modern ui 2', 'uis', 'zip2exe'))
CORE_DOCS = frozenset(('advsplash', 'banner', 'bgimage', 'dialer', 'installoptions',
                      'makensisw', 'math', 'modern ui', 'modern ui 2', 'multiuser',
                      'nsdialogs', 'nsexec', 'nsisdl', 'splash', 'startmenu',
                      'strfunc', 'system', 'vpatch'))
UNCLEAR_HEADERS = frozenset(('newtextreplace.nsh', 'registry.nsh',
                            'textreplace.nsh', 'dialogs.nsh'))
IDS = frozenset(('portableapps-launcher', 'portableapps-installer', 'nsis-portable'))


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def regular(path):
    for item in (path, *path.parents):
        if item.is_symlink() or getattr(item, 'is_junction', lambda: False)():
            raise ValueError('Linked input or parent refused')
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError('Expected a regular input file')


def disposition(ident, relative):
    """Return (retain, explicit reason) for each selected original member."""
    pieces = relative.split('/')
    low = [part.lower() for part in pieces]
    name = low[-1]
    if low[0] == '$pluginsdir':
        return False, 'Extracted installer bootstrap plugins; not part of source-qualified backend'
    if len(low) == 1 and name.endswith(('.exe', '.dll')):
        return False, 'Compiled Generator/Wizard/portable wrapper with unqualified embedded plugins'
    if low[:3] == ['other', 'source', 'plugins']:
        return False, 'Bundled noncore plugin binaries; replaced by separately built reviewed sources'
    if len(low) == 3 and low[:2] == ['other', 'source'] and name in UNCLEAR_HEADERS:
        return False, 'Unclear third-party wrapper grant; original interface wrappers supplied separately'
    nsis = len(low) > 2 and low[:2] == ['app', 'nsis']
    if nsis:
        rest = low[2:]
        if rest[0] == 'plugins':
            return name in CORE_PLUGINS, ('Audited NSIS core plugin with retained matching NSIS source'
                                        if name in CORE_PLUGINS else 'Noncore or unneeded plugin binary excluded')
        if rest[0] == 'include' and name in UNCLEAR_HEADERS:
            return False, 'Unclear third-party include; original wrappers supplied separately'
        if rest[0] == 'docs' and len(rest) > 2 and rest[1] not in CORE_DOCS:
            return False, 'Documentation for omitted third-party plugin; not a backend input'
        if rest[0] == 'contrib' and len(rest) > 2 and rest[1] not in CORE_CONTRIB:
            return False, 'Unreviewed addon source/assets outside selected NSIS core backend'
        if rest[0] == 'examples':
            return False, 'Unneeded demonstration programs and external addon examples excluded'
        if name.endswith('.dll'):
            return rest == ['bin', 'zlib1.dll'], ('Known zlib compiler dependency with retained terms'
                                                if rest == ['bin', 'zlib1.dll'] else 'Unneeded auxiliary DLL excluded')
        if name.endswith('.exe'):
            compiler = (ident == 'portableapps-launcher' and rest == ['makensis.exe']) or rest == ['bin', 'makensis.exe']
            template = len(rest) == 3 and rest[:2] == ['contrib', 'uis']
            return compiler or template, ('Known NSIS command-line compiler' if compiler else
                                          'NSIS core UI resource template' if template else 'Unneeded auxiliary executable excluded')
        return True, 'Selected NSIS core source/include/stub/docs with retained NSIS license'
    if low[:2] in (['app', '7zip'], ['app', '7ziplight'], ['app', 'innoextract'], ['app', 'bin']):
        return False, 'Unneeded extraction/auxiliary tool; separate reviewed tool archive is used'
    if name.endswith(('.exe', '.dll', '.lib')):
        return False, 'Unqualified auxiliary compiled object excluded'
    if any(part in ('plugins', 'plugin') for part in low):
        return False, 'Unqualified third-party plugin material excluded'
    return True, 'PortableApps GPL source, assets, configuration or notices retained unchanged'


def derive(ident, extracted, original, original_record, output, report):
    if ident not in IDS:
        raise ValueError('Unsupported derivative identity')
    for path in (original,):
        regular(path)
    for path in (extracted, *extracted.parents, output, output.parent, *output.parent.parents,
                 report, report.parent, *report.parent.parents):
        if path.is_symlink() or getattr(path, 'is_junction', lambda: False)():
            raise ValueError('Linked path refused')
    if not extracted.is_dir() or output.exists() or report.exists():
        raise ValueError('Input extraction must exist and outputs must be new')
    for path in (output, report):
        if not path.is_absolute() or not path.parent.is_dir():
            raise ValueError('Outputs require absolute paths and existing parents')
        safe_relative(path.name)
    if output == report:
        raise ValueError('Output and report must differ')
    if output.resolve().is_relative_to(extracted.resolve()) or report.resolve().is_relative_to(extracted.resolve()):
        raise ValueError('Outputs must be outside input extraction')
    if original.stat().st_size != original_record['sizeBytes'] or sha(original) != original_record['sha256']:
        raise ValueError('Original publisher archive identity mismatch')
    rows = []
    total = 0
    members = list(itertools.islice(extracted.rglob('*'), 20001))
    if len(members) > 20000:
        raise ValueError('Extraction member-count budget exceeded')
    for path in sorted(members, key=lambda p: p.as_posix()):
        if path.is_symlink() or getattr(path, 'is_junction', lambda: False)():
            raise ValueError('Linked extraction member refused')
        if path.is_dir():
            continue
        regular(path)
        size = path.stat().st_size
        total += size
        if size > 96 * 1024 * 1024 or total > 1024 * 1024 * 1024 or len(rows) >= 20000:
            raise ValueError('Bounded extraction budget exceeded')
        relative = path.relative_to(extracted).as_posix()
        safe_relative(relative)
        keep, reason = disposition(ident, relative)
        rows.append({'path': relative, 'sizeBytes': size, 'sha256': sha(path),
                     'retained': keep, 'reason': reason})
    metadata = {'schemaVersion': 1, 'id': ident, 'phase': 'Selection recorded before ZIP creation',
                'originalRecord': original_record, 'members': rows,
                'sourceQualification': 'GPL PortableApps backend source/assets plus licensed NSIS core inputs; original replacement plugins and their terms are separate inputs.',
                'limits': ['Independently modified backend; no official package/signature/endorsement claim.',
                           'Generator, Wizard and portable wrapper executables are omitted.',
                           'No installer lifecycle or general plugin compatibility certification.']}
    with report.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(json.dumps(metadata, indent=2) + '\n')
    with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for row in rows:
            if not row['retained']:
                continue
            path = extracted.joinpath(*row['path'].split('/'))
            if path.stat().st_size != row['sizeBytes'] or sha(path) != row['sha256']:
                raise ValueError('Input changed after selection')
            info = zipfile.ZipInfo(row['path'], date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(info, path.read_bytes())
    metadata['phase'] = 'Derived ZIP complete'
    metadata['derived'] = {'filename': output.name, 'sizeBytes': output.stat().st_size, 'sha256': sha(output)}
    metadata['retainedCount'] = sum(row['retained'] for row in rows)
    metadata['excludedCount'] = sum(not row['retained'] for row in rows)
    report.write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8', newline='\n')
    return metadata


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--id', choices=sorted(IDS), required=True)
    parser.add_argument('--extracted', type=Path, required=True)
    parser.add_argument('--original', type=Path, required=True)
    parser.add_argument('--original-record', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    if args.original_record.stat().st_size > 256 * 1024:
        raise ValueError('Original artifact record budget exceeded')
    result = derive(args.id, args.extracted, args.original,
                    json.loads(args.original_record.read_text(encoding='utf-8')), args.output, args.report)
    print(json.dumps({key: result[key] for key in ('id', 'derived', 'retainedCount', 'excludedCount')}))
