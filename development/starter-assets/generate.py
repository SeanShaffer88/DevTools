"""Generate the original MIT DevTools starter media into a new directory.

Python 3.10+ standard library only. No downloads, imports of project code,
installed tools or global configuration. Existing/linked outputs are refused.
"""
import argparse
import base64
import hashlib
import html
import io
import json
import math
from pathlib import Path
import stat
import struct
import wave
import zlib

PALETTE = {'ink': '#172b3a', 'paper': '#f4f7fa', 'slate': '#61788b',
           'blue': '#245edb', 'cyan': '#20b6c9', 'green': '#28754c',
           'amber': '#a65f00', 'red': '#b72e3b'}
ICONS = {
    'add': '<path d="M12 4v16M4 12h16"/>',
    'remove': '<path d="M4 12h16"/>',
    'check': '<path d="m4 12 5 5L20 6"/>',
    'close': '<path d="m5 5 14 14M19 5 5 19"/>',
    'search': '<circle cx="10" cy="10" r="6"/><path d="m15 15 6 6"/>',
    'folder': '<path d="M3 7h7l2-3h9v16H3Z"/>',
    'file': '<path d="M5 3h9l5 5v13H5ZM14 3v6h5M8 13h8M8 17h6"/>',
    'save': '<path d="M4 3h13l4 4v14H3V3ZM7 3v6h9V3M7 21v-7h10v7"/>',
    'download': '<path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/>',
    'upload': '<path d="M12 16V4m-5 5 5-5 5 5M4 16v5h16v-5"/>',
    'play': '<path d="m6 3 14 9L6 21Z"/>',
    'pause': '<path d="M6 4v16M18 4v16"/>',
    'stop': '<rect x="4" y="4" width="16" height="16" rx="1"/>',
    'volume': '<path d="M3 9h4l6-5v16l-6-5H3ZM17 8q5 4 0 8M19 5q7 7 0 14"/>',
    'mute': '<path d="M3 9h4l6-5v16l-6-5H3ZM17 9l5 6m0-6-5 6"/>',
    'undo': '<path d="M8 4 3 9l5 5M3 9h10a7 7 0 0 1 0 14"/>',
    'redo': '<path d="m16 4 5 5-5 5m5-5h-10a7 7 0 0 0 0 14"/>',
    'info': '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7v1"/>',
    'warning': '<path d="M12 3 2 21h20ZM12 9v5M12 17v1"/>',
    'lock': '<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V6a4 4 0 0 1 8 0v4M12 14v3"/>',
}
TEXTURES = ('checker', 'grid', 'brick', 'diagonal', 'noise', 'terrain', 'normal-flat', 'roughness')
LICENSE = '''MIT License

Copyright (c) 2026 SeanShaffer88

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

Scope: the original generator and all generated starter assets in this pack.
'''


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=True) + '\n').encode('utf-8')


def chunk(kind, data):
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))


def png(name, size=128):
    # Stored DEFLATE blocks avoid compressor-version-dependent output bytes.
    raw = bytearray()
    for py in range(size):
        raw.append(0)
        for px in range(size):
            x, y = px % (size - 1), py % (size - 1)
            light = (220, 230, 237, 255)
            dark = (65, 88, 104, 255)
            if name == 'checker': color = light if (x // 16 + y // 16) % 2 else dark
            elif name == 'grid': color = dark if x % 16 == 0 or y % 16 == 0 else light
            elif name == 'brick': color = light if y % 16 < 2 or (x + 8 * (y // 16 % 2)) % 32 < 2 else (155, 79, 57, 255)
            elif name == 'diagonal': color = light if (x + y) % 16 < 8 else dark
            elif name == 'noise':
                n = ((x * 374761393 + y * 668265263) ^ (x * y * 1274126177)) & 255
                color = (n, n, n, 255)
            elif name == 'terrain':
                n = ((x * 13 + y * 19) ^ (x * y)) % 45
                color = (55 + n, 88 + n, 39 + n // 2, 255)
            elif name == 'normal-flat': color = (128, 128, 255, 255)
            elif name == 'roughness':
                n = 65 if (x // 16 + y // 16) % 2 else 210
                color = (n, n, n, 255)
            else: raise ValueError('Unknown texture')
            raw.extend(color)
    compressed = bytearray(b'\x78\x01')
    for start in range(0, len(raw), 65535):
        block = raw[start:start + 65535]
        compressed.extend(bytes([int(start + len(block) == len(raw))]))
        compressed.extend(struct.pack('<HH', len(block), 65535 - len(block)))
        compressed.extend(block)
    compressed.extend(struct.pack('>I', zlib.adler32(raw)))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 6, 0, 0, 0)) + chunk(b'IDAT', compressed) + chunk(b'IEND', b'')


def sound(name):
    rate, frames = 22050, {'click': 1544, 'confirm': 4410, 'notify': 5512, 'warning': 6616}[name]
    pcm, phase = bytearray(), 0
    for i in range(frames):
        frequency = {'click': 900, 'confirm': 660, 'notify': 440 if i < frames // 2 else 880, 'warning': 880 - 440 * i // frames}[name]
        phase = (phase + frequency * 65536 // rate) & 65535
        triangle = (phase if phase < 32768 else 65535 - phase) * 2 - 32768
        fade = min(256, i * 256 // 80, (frames - 1 - i) * 256 // 600)
        pcm.extend(struct.pack('<h', triangle * fade // (5 * 256)))
    output = io.BytesIO()
    with wave.open(output, 'wb') as stream:
        stream.setparams((1, 2, rate, frames, 'NONE', 'not compressed'))
        stream.writeframes(pcm)
    return output.getvalue()


def model(name):
    if name == 'ground-plane':
        a, b, c, d = (-2, 0, -2), (-2, 0, 2), (2, 0, 2), (2, 0, -2)
        triangles = [(a, b, c), (a, c, d)]
    elif name == 'unit-ramp':
        a, b, c, d, e, f = (-.5, 0, -.5), (.5, 0, -.5), (.5, 0, .5), (-.5, 0, .5), (-.5, 1, .5), (.5, 1, .5)
        triangles = [(a, c, b), (a, d, c), (d, c, f), (d, f, e), (a, d, e), (b, f, c), (a, f, b), (a, e, f)]
    else:
        faces = [((-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)), ((1,-1,-1),(-1,-1,-1),(-1,1,-1),(1,1,-1)),
                 ((1,-1,1),(1,-1,-1),(1,1,-1),(1,1,1)), ((-1,-1,-1),(-1,-1,1),(-1,1,1),(-1,1,-1)),
                 ((-1,1,1),(1,1,1),(1,1,-1),(-1,1,-1)), ((-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1))]
        triangles = []
        for face in faces:
            a, b, c, d = [tuple(v / 2 for v in p) for p in face]
            triangles.extend(((a, b, c), (a, c, d)))
    vertices, normals, uv = [], [], []
    for a, b, c in triangles:
        u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
        n = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
        length = math.sqrt(sum(x*x for x in n))
        normal = tuple(x / length for x in n)
        for p, tex in zip((a,b,c), ((0,0),(1,0),(1,1))):
            vertices.extend(p); normals.extend(normal); uv.extend(tex)
    count = len(vertices) // 3
    payloads = (struct.pack('<'+'f'*len(vertices), *vertices), struct.pack('<'+'f'*len(normals), *normals),
                struct.pack('<'+'f'*len(uv), *uv), struct.pack('<'+'H'*count, *range(count)))
    binary = b''.join(payloads)
    views, offset = [], 0
    for i, data in enumerate(payloads):
        views.append({'buffer': 0, 'byteOffset': offset, 'byteLength': len(data), 'target': 34963 if i == 3 else 34962})
        offset += len(data)
    return json_bytes({'asset': {'version':'2.0', 'generator':'DevTools original starter assets v1'},
        'scene':0, 'scenes':[{'nodes':[0]}], 'nodes':[{'name':name, 'mesh':0}],
        'buffers':[{'byteLength':len(binary), 'uri':'data:application/octet-stream;base64,'+base64.b64encode(binary).decode('ascii')}],
        'bufferViews':views, 'accessors':[
            {'bufferView':0,'componentType':5126,'count':count,'type':'VEC3','min':[min(vertices[i::3]) for i in range(3)],'max':[max(vertices[i::3]) for i in range(3)]},
            {'bufferView':1,'componentType':5126,'count':count,'type':'VEC3'}, {'bufferView':2,'componentType':5126,'count':count,'type':'VEC2'},
            {'bufferView':3,'componentType':5123,'count':count,'type':'SCALAR'}],
        'materials':[{'name':'Slate','pbrMetallicRoughness':{'baseColorFactor':[0.25,0.5,0.65,1], 'metallicFactor':0, 'roughnessFactor':0.75}}],
        'meshes':[{'primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'TEXCOORD_0':2},'indices':3,'material':0,'mode':4}]}]})


def contents():
    files = {'LICENSE': LICENSE.encode('utf-8'), 'palette.json': json_bytes(PALETTE),
             'palette.css': (':root {\n'+''.join(f'  --devtools-{k}: {v};\n' for k,v in PALETTE.items())+'}\n').encode()}
    for name, geometry in ICONS.items():
        files['icons/'+name+'.svg'] = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><title>{name.title()} icon</title>{geometry}</svg>\n').encode()
    for name in TEXTURES: files['textures/'+name+'.png'] = png(name)
    for name in ('unit-cube','ground-plane','unit-ramp'): files['models/'+name+'.gltf'] = model(name)
    for name in ('click','confirm','notify','warning'): files['audio/'+name+'.wav'] = sound(name)
    sections = ['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>DevTools Starter Assets</title>',
        '<link rel="stylesheet" href="palette.css"><style>body{font:1rem system-ui;background:var(--devtools-paper);color:var(--devtools-ink);max-width:65rem;margin:auto;padding:1.5rem}section{display:flex;flex-wrap:wrap;gap:1rem}figure{margin:0;background:white;padding:.8rem;border:1px solid var(--devtools-slate);border-radius:.4rem}figcaption{margin-top:.5rem}a:focus-visible,audio:focus-visible{outline:3px solid var(--devtools-blue);outline-offset:4px}</style>',
        '<h1>DevTools Starter Assets</h1><p>Original MIT assets. Everything loads locally; audio plays only when requested. This preview is not an accessibility or listening-quality certification.</p><h2>Icons</h2><section>']
    for name in ICONS: sections.append(f'<figure><img src="icons/{name}.svg" width="48" height="48" alt="{html.escape(name.title())} icon"><figcaption>{name.title()}</figcaption></figure>')
    sections.append('</section><h2>Seamless Textures</h2><section>')
    for name in TEXTURES: sections.append(f'<figure><img src="textures/{name}.png" width="128" height="128" alt="{name} texture"><figcaption>{name}</figcaption></figure>')
    sections.append('</section><h2>Blockout Models</h2><ul>')
    for name in ('unit-cube','ground-plane','unit-ramp'): sections.append(f'<li><a href="models/{name}.gltf">{name} glTF 2.0</a> — self-contained buffer, positions, normals and UVs</li>')
    sections.append('</ul><h2>Short Audio Effects</h2><section>')
    for name in ('click','confirm','notify','warning'): sections.append(f'<figure><figcaption id="{name}">{name.title()}</figcaption><audio controls preload="none" aria-labelledby="{name}" src="audio/{name}.wav"></audio></figure>')
    sections.append('</section><p>Keep <a href="LICENSE">LICENSE</a> with copies. <a href="manifest.json">Hashes and provenance</a>.</p></html>\n')
    files['index.html'] = '\n'.join(sections).encode('utf-8')
    records = [{'path':name,'sizeBytes':len(data),'sha256':hashlib.sha256(data).hexdigest(), 'license':'MIT',
                'attribution':'SeanShaffer88 / DevTools original procedural assets'} for name,data in sorted(files.items())]
    files['manifest.json'] = json_bytes({'schemaVersion':1,'version':'1','created':'2026-11-28',
        'origin':'Original procedural DevTools media; no third-party artwork or recordings', 'licenseFile':'LICENSE',
        'limits':'Not visual/audio quality, accessibility, collision-shape or real-device certification.', 'files':records})
    return files


def generate(destination):
    destination = Path(destination)
    if not destination.is_absolute(): raise ValueError('Destination must be absolute')
    if str(destination).startswith(('\\\\', '//')) or '..' in destination.parts or any(':' in p for p in destination.parts[1:]):
        raise ValueError('Only local paths without traversal or alternate streams are accepted')
    if destination.exists() or destination.is_symlink(): raise FileExistsError('Destination must be new')
    for parent in (destination.parent, *destination.parent.parents):
        info = parent.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('Linked destination ancestor refused')
    files = contents()
    destination.mkdir()
    for name, data in files.items():
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream: stream.write(data)
    return {'files':len(files), 'bytes':sum(map(len, files.values())), 'output':str(destination)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(generate(args.output), indent=2))
    except (ValueError, OSError) as error:
        parser.exit(2, str(error)+'\n')
