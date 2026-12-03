"""Offline integrity and provenance checks for the curated Godot game asset pack.

Standard library only. No network access, no asset execution, no engine import.
Re-hashes every vendored file against godot/assets/manifest.json, confirms license
presence, rejects unlisted/oversized files, validates format signatures and proves
the animated characters actually carry animation clips.
"""
import hashlib
import json
from pathlib import Path
import struct
import unittest

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'godot' / 'assets'
VENDOR = ASSETS / 'vendor'
MANIFEST = ASSETS / 'manifest.json'
MAX_FILE_BYTES = 2 * 1024 * 1024  # keep the pack lean; largest payload is ~1.2 MiB
CATEGORIES = {'3d-model', 'animation', 'tileset', 'sprite', 'texture', 'vfx',
              'audio', 'license', 'doc'}
SIGNATURES = {'.png': b'\x89PNG\r\n\x1a\n', '.ogg': b'OggS', '.glb': b'glTF'}
KENNEY_PACKS = {'kenney-racing', 'kenney-match3', 'kenney-platformer',
                'kenney-city', 'kenney-arena', 'kenney-fps'}


def _glb_json(data):
    magic, _version, length = struct.unpack('<III', data[:12])
    if magic != 0x46546C67:
        raise ValueError('not a GLB')
    offset = 12
    while offset < length:
        clen, ctype = struct.unpack('<II', data[offset:offset + 8])
        if ctype == 0x4E4F534A:
            return json.loads(data[offset + 8:offset + 8 + clen].decode('utf-8'))
        offset += 8 + clen
    raise ValueError('no JSON chunk')


class GameAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
        cls.files = cls.manifest['files']
        cls.by_path = {f['path']: f for f in cls.files}

    def test_manifest_shape_and_provenance(self):
        self.assertEqual(1, self.manifest['schemaVersion'])
        self.assertEqual('godot-game-assets', self.manifest['pack'])
        self.assertEqual(226, len(self.files))
        self.assertEqual(len(self.by_path), len(self.files), 'duplicate paths')
        self.assertEqual(10, len(self.manifest['sources']))
        for source in self.manifest['sources']:
            for field in ('pack', 'repo', 'commit', 'url', 'licenseFile', 'assetLicense'):
                self.assertTrue(source.get(field), f'source missing {field}')
            self.assertRegex(source['commit'], r'^[0-9a-f]{40}$')
            self.assertTrue(source['url'].startswith('https://github.com/'))
            self.assertIn(source['assetLicense'], ('CC0-1.0', 'MIT'))
        for record in self.files:
            self.assertIn(record['category'], CATEGORIES)
            self.assertRegex(record['sha256'], r'^[0-9a-f]{64}$')
            self.assertTrue(record['path'].startswith(f"godot/assets/vendor/{record['pack']}/"))
            self.assertTrue(record['sourcePath'], 'missing upstream source path')

    def test_every_file_hash_and_size_match(self):
        for record in self.files:
            path = ROOT / record['path']
            self.assertTrue(path.is_file(), f'missing {record["path"]}')
            data = path.read_bytes()
            self.assertEqual(len(data), record['sizeBytes'], record['path'])
            self.assertEqual(hashlib.sha256(data).hexdigest(), record['sha256'],
                             record['path'])

    def test_no_unlisted_files_and_no_oversized_files(self):
        listed = {record['path'] for record in self.files}
        actual = {p.relative_to(ROOT).as_posix()
                  for p in VENDOR.rglob('*') if p.is_file()}
        self.assertEqual(actual, listed, 'unlisted or missing vendored files')
        for record in self.files:
            self.assertLessEqual(record['sizeBytes'], MAX_FILE_BYTES,
                                 f'oversized: {record["path"]}')

    def test_each_pack_has_license_and_source_readme(self):
        for source in self.manifest['sources']:
            pack = source['pack']
            license_text = (VENDOR / pack / 'LICENSE').read_text(encoding='utf-8')
            self.assertIn('Permission is hereby granted, free of charge',
                          license_text, f'{pack}: MIT notice missing')
            readme = (VENDOR / pack / 'SOURCE-README.md').read_text(encoding='utf-8')
            self.assertTrue(readme.strip(), f'{pack}: empty source README')
            if pack in KENNEY_PACKS:
                self.assertIn('CC0 licensed', readme,
                              f'{pack}: CC0 asset grant not documented')

    def test_format_signatures(self):
        for record in self.files:
            path = ROOT / record['path']
            ext = path.suffix.lower()
            data = path.read_bytes()
            if ext in SIGNATURES:
                self.assertTrue(data.startswith(SIGNATURES[ext]),
                                f'bad {ext} signature: {record["path"]}')
            elif ext == '.webp':
                self.assertEqual(b'RIFF', data[:4], record['path'])
                self.assertEqual(b'WEBP', data[8:12], record['path'])
            elif ext == '.wav':
                self.assertEqual(b'RIFF', data[:4], record['path'])
                self.assertEqual(b'WAVE', data[8:12], record['path'])

    def test_animated_characters_carry_clips(self):
        expected = {'kenney-arena/models/character-soldier.glb': 32,
                    'kenney-platformer/models/character.glb': 4}
        for rel, count in expected.items():
            record = self.by_path[f'godot/assets/vendor/{rel}']
            self.assertEqual('animation', record['category'])
            doc = _glb_json((ROOT / record['path']).read_bytes())
            self.assertEqual(count, len(doc.get('animations', [])),
                             f'{rel}: animation clip count changed')

    def test_category_coverage(self):
        present = {record['category'] for record in self.files}
        for needed in ('3d-model', 'animation', 'tileset', 'sprite', 'texture',
                       'vfx', 'audio'):
            self.assertIn(needed, present, f'missing asset category: {needed}')


if __name__ == '__main__':
    unittest.main()
