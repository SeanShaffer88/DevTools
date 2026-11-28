"""Build/check the original single-layer Linux/amd64 OCI hello fixture.

Python 3.10+ standard library. No network, extraction, installation or execution.
This is a bounded fixture checker, not a complete OCI validator/registry client.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import stat
import struct
import tarfile

MAX_BLOB = 1024 * 1024
INDEX = 'application/vnd.oci.image.index.v1+json'
MANIFEST = 'application/vnd.oci.image.manifest.v1+json'
CONFIG = 'application/vnd.oci.image.config.v1+json'
LAYER = 'application/vnd.oci.image.layer.v1.tar'
MESSAGE = b'DevTools offline OCI fixture\n'
LICENSE = Path(__file__).with_name('LICENSE')


class Invalid(ValueError):
    pass


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode('utf-8')


def digest(data):
    return 'sha256:' + hashlib.sha256(data).hexdigest()


def inspect_elf(data):
    if not 64 <= len(data) <= MAX_BLOB:
        raise Invalid('ELF size outside fixture budget')
    header = struct.unpack_from('<16sHHIQQQIHHHHHH', data)
    if header[0][:7] != b'\x7fELF\x02\x01\x01' or header[1:4] != (2, 62, 1) or header[8] != 64:
        raise Invalid('Expected little-endian static Linux/amd64 ELF64 executable')
    entry, phoff, size, count = header[4], header[5], header[9], header[10]
    if size != 56 or not 1 <= count <= 32 or phoff < 64 or phoff + size * count > len(data):
        raise Invalid('Invalid program-header bounds')
    executable = False
    loads = 0
    for i in range(count):
        kind, flags, offset, address, _, length, memory, alignment = struct.unpack_from('<IIQQQQQQ', data, phoff + i * size)
        if kind in (2, 3):
            raise Invalid('Dynamic table or ELF interpreter is outside this freestanding fixture')
        if offset + length > len(data) or memory < length:
            raise Invalid('ELF segment exceeds file/memory bounds')
        if kind == 1:
            loads += 1
            if flags & 3 == 3: raise Invalid('Writable executable load segment refused')
            executable |= bool(flags & 1 and address <= entry < address + length)
        if kind == 0x6474e551 and flags & 1:
            raise Invalid('Executable stack refused')
    if not executable or loads == 0 or MESSAGE not in data:
        raise Invalid('No file-backed executable entrypoint or original hello message')
    return {'class':64, 'endianness':'little', 'machine':62, 'loadSegments':loads,
            'entrypoint':entry, 'static':True, 'interpreter':False, 'dynamicTable':False, 'bytes':len(data)}


def make_layer(elf):
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode='w', format=tarfile.USTAR_FORMAT) as archive:
        for name, data, mode in (('hello', elf, 0o555), ('licenses', None, 0o555), ('licenses/DevTools-LICENSE.txt', LICENSE.read_bytes(), 0o444)):
            item = tarfile.TarInfo(name)
            item.uid = item.gid = 65532
            item.mode, item.mtime = mode, 0
            item.uname = item.gname = ''
            if data is None:
                item.type = tarfile.DIRTYPE
                archive.addfile(item)
            else:
                item.size = len(data)
                archive.addfile(item, io.BytesIO(data))
    return output.getvalue()


def layout_files(elf):
    layer = make_layer(elf)
    config = canonical({'created':'2026-11-28T00:00:00Z', 'author':'SeanShaffer88 / DevTools',
        'architecture':'amd64', 'os':'linux', 'config':{'User':'65532:65532', 'Entrypoint':['/hello'], 'WorkingDir':'/',
        'Labels':{'org.opencontainers.image.title':'DevTools original offline hello', 'org.opencontainers.image.licenses':'MIT'}},
        'rootfs':{'type':'layers','diff_ids':[digest(layer)]},
        'history':[{'created':'2026-11-28T00:00:00Z','created_by':'Original assembly cross-compiled with saved Zig 0.17.1'}]})
    def descriptor(data, media): return {'mediaType':media,'digest':digest(data),'size':len(data)}
    manifest = canonical({'schemaVersion':2,'mediaType':MANIFEST,'config':descriptor(config, CONFIG),'layers':[descriptor(layer, LAYER)]})
    manifest_descriptor = descriptor(manifest, MANIFEST)
    manifest_descriptor.update(platform={'architecture':'amd64','os':'linux'}, annotations={'org.opencontainers.image.ref.name':'devtools-offline-hello:1'})
    files = {'oci-layout':canonical({'imageLayoutVersion':'1.0.0'}),
        'index.json':canonical({'schemaVersion':2,'mediaType':INDEX,'manifests':[manifest_descriptor]})}
    for data in (layer, config, manifest): files['blobs/sha256/' + digest(data)[7:]] = data
    return files


def safe_path(root, name, *, must_exist=True):
    if not isinstance(name, str) or not name or '\\' in name or ':' in name or any(p in ('','.', '..') for p in name.split('/')):
        raise Invalid('Unsafe fixture path')
    path = root
    for part in name.split('/'):
        path = path / part
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0) & 0x400:
            raise Invalid('Linked fixture path refused')
    if must_exist and not path.is_file(): raise Invalid('Missing fixture file: ' + name)
    return path


def read(root, name):
    path = safe_path(root, name)
    with path.open('rb') as stream: data = stream.read(MAX_BLOB + 1)
    if len(data) > MAX_BLOB: raise Invalid('Fixture file exceeds 1 MiB budget')
    return data


def parse(data):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result: raise Invalid('Duplicate JSON property')
            result[key] = value
        return result
    value = json.loads(data.decode('utf-8'), object_pairs_hook=unique)
    if not isinstance(value, dict): raise Invalid('JSON object required')
    return value


def verify(root):
    try:
        root = Path(root)
        if str(root).startswith(('\\\\','//')) or '..' in root.parts or any(':' in p for p in root.parts[1:]):
            raise Invalid('Only local layout paths without traversal/streams are accepted')
        root = root.absolute()
        for parent in (root, *root.parents):
            info = parent.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0) & 0x400:
                raise Invalid('Linked layout root refused')
        if parse(read(root, 'oci-layout')).get('imageLayoutVersion') != '1.0.0': raise Invalid('Unsupported OCI layout version')
        def blob(item, media):
            if not isinstance(item, dict) or item.get('mediaType') != media or type(item.get('size')) is not int or not 0 < item['size'] <= MAX_BLOB:
                raise Invalid('Invalid fixture descriptor media/size')
            identity = item.get('digest')
            if not isinstance(identity, str) or not re.fullmatch('sha256:[0-9a-f]{64}', identity): raise Invalid('Unsafe or unsupported digest')
            data = read(root, 'blobs/sha256/' + identity[7:])
            if len(data) != item['size'] or digest(data) != identity: raise Invalid('Blob size or digest mismatch')
            return data
        index = parse(read(root,'index.json'))
        if index.get('schemaVersion') != 2 or index.get('mediaType') != INDEX or not isinstance(index.get('manifests'), list) or len(index['manifests']) != 1:
            raise Invalid('Expected one-image OCI index')
        descriptor = index['manifests'][0]
        if descriptor.get('platform') != {'architecture':'amd64','os':'linux'}: raise Invalid('Expected Linux/amd64 platform')
        manifest = parse(blob(descriptor, MANIFEST))
        if manifest.get('schemaVersion') != 2 or manifest.get('mediaType') != MANIFEST or not isinstance(manifest.get('layers'), list) or len(manifest['layers']) != 1:
            raise Invalid('Expected one-layer OCI manifest')
        config = parse(blob(manifest.get('config'), CONFIG))
        layer = blob(manifest['layers'][0], LAYER)
        if config.get('architecture') != 'amd64' or config.get('os') != 'linux' or config.get('rootfs') != {'type':'layers','diff_ids':[digest(layer)]}:
            raise Invalid('Image platform or uncompressed diff-ID mismatch')
        settings = config.get('config',{})
        if settings.get('User') != '65532:65532' or settings.get('Entrypoint') != ['/hello'] or settings.get('WorkingDir') != '/':
            raise Invalid('Unexpected fixture runtime defaults')
        elf, license_seen = None, False
        with tarfile.open(fileobj=io.BytesIO(layer), mode='r:') as archive:
            seen = set()
            for item in archive:
                if len(seen) >= 3 or item.name in seen or item.name not in ('hello','licenses','licenses/DevTools-LICENSE.txt'):
                    raise Invalid('Unexpected, escaping or duplicate rootfs path')
                seen.add(item.name)
                if item.uid != 65532 or item.gid != 65532 or item.mtime != 0: raise Invalid('Unexpected layer ownership/timestamp')
                if item.name == 'licenses':
                    if not item.isdir() or item.mode != 0o555: raise Invalid('Invalid licenses directory')
                    continue
                if not item.isfile() or item.size > MAX_BLOB: raise Invalid('Linked or oversized layer member')
                source = archive.extractfile(item)
                if source is None: raise Invalid('Missing layer payload')
                with source: data = source.read(MAX_BLOB + 1)
                if len(data) != item.size: raise Invalid('Truncated layer payload')
                if item.name == 'hello':
                    if item.mode != 0o555: raise Invalid('Incorrect executable mode')
                    elf = data
                else:
                    if item.mode != 0o444 or data != LICENSE.read_bytes(): raise Invalid('Original license missing or changed')
                    license_seen = True
        if elf is None or not license_seen or len(seen) != 3: raise Invalid('Incomplete root filesystem')
        elf_info = inspect_elf(elf)
        return ({'valid':True,'os':'linux','architecture':'amd64','blobCount':3,'elf':elf_info,
                 'elfSha256':hashlib.sha256(elf).hexdigest(),'layerDigest':digest(layer),
                 'scope':'Structural fixture validation only; no runtime execution or full OCI schema certification'}, elf, layer)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError, struct.error, tarfile.TarError) as error:
        raise Invalid(str(error)) from error


def new_output(path):
    path = Path(path)
    if not path.is_absolute() or str(path).startswith(('\\\\','//')) or '..' in path.parts or any(':' in p for p in path.parts[1:]):
        raise Invalid('New output must be absolute, local and without traversal/streams')
    reserved = {'CON','PRN','AUX','NUL','CONIN$','CONOUT$'} | {f'{p}{i}' for p in ('COM','LPT') for i in range(1,10)}
    reserved |= {p + digit for p in ('COM','LPT') for digit in '\u00b9\u00b2\u00b3'}
    if any(p.endswith((' ','.')) or p.split('.')[0].rstrip(' ').upper() in reserved or any(ord(c) < 32 or c in '<>"|?*' for c in p) for p in path.parts[1:]):
        raise Invalid('Device names and Windows path aliases are not ordinary output files')
    if path.exists() or path.is_symlink(): raise Invalid('Output must not already exist')
    for parent in (path.parent, *path.parent.parents):
        info = parent.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0) & 0x400: raise Invalid('Linked output ancestor')
    return path


def build(elf_path, destination):
    destination = new_output(destination)
    source = Path(elf_path)
    if str(source).startswith(('\\\\','//')) or '..' in source.parts or any(':' in p for p in source.parts[1:]):
        raise Invalid('Only local ELF inputs without traversal/streams are accepted')
    source = source.absolute()
    for path in (source, *source.parents):
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0) & 0x400: raise Invalid('Linked ELF input refused')
    if not stat.S_ISREG(source.lstat().st_mode): raise Invalid('ELF input must be an ordinary regular file')
    with source.open('rb') as stream: elf = stream.read(MAX_BLOB + 1)
    inspect_elf(elf)
    destination.mkdir()
    for name, data in layout_files(elf).items():
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream: stream.write(data)
    return verify(destination)[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    command = commands.add_parser('build')
    command.add_argument('--elf', required=True, type=Path)
    command.add_argument('--output', required=True, type=Path)
    for name in ('verify','extract-hello','export-rootfs'):
        command = commands.add_parser(name)
        command.add_argument('--layout', type=Path, default=Path(__file__).with_name('layout'))
        if name != 'verify': command.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'build': result = build(args.elf, args.output)
        else:
            result, elf, layer = verify(args.layout)
            if args.command != 'verify':
                output = new_output(args.output)
                with output.open('xb') as stream: stream.write(elf if args.command == 'extract-hello' else layer)
                result['output'] = str(output)
        print(json.dumps(result, indent=2))
        return 0
    except (Invalid, OSError, ValueError) as error:
        print(json.dumps({'valid':False,'error':str(error)}))
        return 2


if __name__ == '__main__': raise SystemExit(main())
