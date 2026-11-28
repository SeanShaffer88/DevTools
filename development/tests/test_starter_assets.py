import base64
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import wave
import xml.etree.ElementTree as ET
import zlib

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'development/starter-assets/generate.py'
SPEC = importlib.util.spec_from_file_location('starter_assets', SOURCE)
assets = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(assets)


class StarterAssetsTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.output = Path(self.temporary.name) / 'pack'
        assets.generate(self.output)

    def test_existing_and_relative_destinations_are_refused(self):
        sentinel = self.output / 'keep.txt'
        sentinel.write_bytes(b'preserve')
        with self.assertRaises((ValueError, FileExistsError)):
            assets.generate(self.output)
        self.assertEqual(b'preserve', sentinel.read_bytes())
        with self.assertRaises(ValueError):
            assets.generate(Path('relative-output'))

    def test_network_and_traversal_destinations_refused_before_filesystem_access(self):
        for name in ('//example.invalid/share/new', str(self.output.parent / '..' / 'escape')):
            with patch.object(Path, 'exists', return_value=False), patch.object(Path, 'is_symlink', return_value=False), patch.object(Path, 'lstat', side_effect=AssertionError('Unexpected filesystem access')):
                with self.assertRaises(ValueError):
                    assets.generate(Path(name))

    def test_hashes_and_checked_in_output_are_reproducible(self):
        manifest = json.loads((self.output / 'manifest.json').read_text())
        self.assertEqual(39, len(manifest['files']))
        for item in manifest['files']:
            data = (self.output / item['path']).read_bytes()
            self.assertEqual(len(data), item['sizeBytes'])
            self.assertEqual(hashlib.sha256(data).hexdigest(), item['sha256'])
        checked = ROOT / 'development/starter-assets/assets'
        self.assertEqual({p.relative_to(self.output).as_posix() for p in self.output.rglob('*') if p.is_file()},
                         {p.relative_to(checked).as_posix() for p in checked.rglob('*') if p.is_file()})
        for path in self.output.rglob('*'):
            if path.is_file():
                self.assertEqual(path.read_bytes(), (checked / path.relative_to(self.output)).read_bytes())

    def test_png_pixels_crc_dimensions_and_seam_edges(self):
        images = list((self.output / 'textures').glob('*.png'))
        self.assertEqual(8, len(images))
        for path in images:
            data = path.read_bytes()
            self.assertEqual(b'\x89PNG\r\n\x1a\n', data[:8])
            position, compressed, dimensions = 8, b'', None
            while position < len(data):
                length = struct.unpack_from('>I', data, position)[0]
                kind = data[position + 4:position + 8]
                payload = data[position + 8:position + 8 + length]
                crc = struct.unpack_from('>I', data, position + 8 + length)[0]
                self.assertEqual(crc, zlib.crc32(kind + payload))
                if kind == b'IHDR':
                    dimensions = struct.unpack('>IIBBBBB', payload)
                if kind == b'IDAT':
                    compressed += payload
                position += 12 + length
            self.assertEqual((128, 128, 8, 6, 0, 0, 0), dimensions)
            raw = zlib.decompress(compressed)
            self.assertEqual(128 * (1 + 128 * 4), len(raw))
            rows = [raw[y * 513:(y + 1) * 513] for y in range(128)]
            self.assertTrue(all(row[0] == 0 for row in rows))
            self.assertEqual(rows[0], rows[-1])
            self.assertTrue(all(row[1:5] == row[-4:] for row in rows))

    def test_wav_pcm_frames_are_finite_bounded_and_faded(self):
        sounds = list((self.output / 'audio').glob('*.wav'))
        self.assertEqual(4, len(sounds))
        for path in sounds:
            with wave.open(str(path), 'rb') as stream:
                self.assertEqual((1, 2, 22050), (stream.getnchannels(), stream.getsampwidth(), stream.getframerate()))
                self.assertGreater(stream.getnframes(), 1000)
                pcm = stream.readframes(stream.getnframes())
                samples = struct.unpack('<' + 'h' * (len(pcm) // 2), pcm)
                self.assertEqual(0, samples[0])
                self.assertEqual(0, samples[-1])
                self.assertLess(max(map(abs, samples)), 32767)
                self.assertGreater(max(map(abs, samples)), 1000)

    def test_gltf_buffers_indices_and_normals_are_self_contained(self):
        models = list((self.output / 'models').glob('*.gltf'))
        self.assertEqual(3, len(models))
        for path in models:
            document = json.loads(path.read_text())
            self.assertEqual('2.0', document['asset']['version'])
            buffer = document['buffers'][0]
            self.assertTrue(buffer['uri'].startswith('data:application/octet-stream;base64,'))
            binary = base64.b64decode(buffer['uri'].split(',', 1)[1], validate=True)
            self.assertEqual(buffer['byteLength'], len(binary))
            primitive = document['meshes'][0]['primitives'][0]
            self.assertEqual(4, primitive['mode'])
            positions = document['accessors'][primitive['attributes']['POSITION']]
            indices = document['accessors'][primitive['indices']]
            view = document['bufferViews'][indices['bufferView']]
            values = struct.unpack_from('<' + 'H' * indices['count'], binary, view['byteOffset'])
            self.assertLess(max(values), positions['count'])
            self.assertEqual(0, len(values) % 3)
            for accessor in document['accessors']:
                view = document['bufferViews'][accessor['bufferView']]
                self.assertLessEqual(view['byteOffset'] + view['byteLength'], len(binary))
            normal = document['accessors'][primitive['attributes']['NORMAL']]
            view = document['bufferViews'][normal['bufferView']]
            values = struct.unpack_from('<' + 'f' * normal['count'] * 3, binary, view['byteOffset'])
            for i in range(0, len(values), 3):
                self.assertTrue(all(math.isfinite(v) for v in values[i:i + 3]))
                self.assertAlmostEqual(1, sum(v * v for v in values[i:i + 3]), places=5)

    def test_svg_icons_are_self_contained_and_labeled(self):
        icons = list((self.output / 'icons').glob('*.svg'))
        self.assertEqual(20, len(icons))
        for path in icons:
            root = ET.fromstring(path.read_bytes())
            self.assertEqual('0 0 24 24', root.attrib['viewBox'])
            self.assertIsNotNone(root.find('{http://www.w3.org/2000/svg}title'))
            self.assertNotIn(b'<script', path.read_bytes())
            self.assertNotIn(b'href=', path.read_bytes())


if __name__ == '__main__':
    unittest.main()
