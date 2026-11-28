import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('resource_bundle', ROOT / 'development/tools/resource_bundle.py')


class BundleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        folder = self.root / 'development/vendor/example'
        folder.mkdir(parents=True)
        self.files = []
        for name, data in [('LICENSE', b'Original test license\n'), ('example.h', b'int example(void);\n')]:
            path = folder / name
            path.write_bytes(data)
            self.files.append({'path': path.relative_to(self.root).as_posix(),
                               'sha256': hashlib.sha256(data).hexdigest(), 'sizeBytes': len(data)})
        self.source = {'id': 'example', 'revision': 'a' * 40, 'license': 'MIT',
                       'repository': 'https://example.invalid/library', 'files': self.files}
        self.write_inventory()
        self.module = importlib.util.module_from_spec(SPEC)
        SPEC.loader.exec_module(self.module)

    def write_inventory(self):
        (self.root / 'development/vendor/SOURCES.json').write_text(json.dumps({'sources': [self.source]}))

    def test_export_is_deterministic_and_retains_sources(self):
        a, b = self.root / 'a.zip', self.root / 'b.zip'
        first = self.module.export_bundle(self.root, ['example'], a)
        second = self.module.export_bundle(self.root, ['example'], b)
        self.assertEqual(a.read_bytes(), b.read_bytes())
        self.assertEqual(first['sha256'], second['sha256'])
        with zipfile.ZipFile(a) as archive:
            self.assertEqual(len(archive.namelist()), 3)
            manifest = json.loads(archive.read('bundle.json'))
            self.assertEqual(manifest['sources'][0]['revision'], 'a' * 40)
            self.assertEqual(archive.read(self.files[0]['path']), b'Original test license\n')

    def test_changed_input_and_existing_output_rejected(self):
        destination = self.root / 'bundle.zip'
        destination.write_bytes(b'Keep')
        with self.assertRaises(ValueError): self.module.export_bundle(self.root, ['example'], destination)
        self.assertEqual(destination.read_bytes(), b'Keep')
        (self.root / self.files[1]['path']).write_bytes(b'changed')
        with self.assertRaises(ValueError): self.module.export_bundle(self.root, ['example'], self.root / 'new.zip')
        self.assertFalse((self.root / 'new.zip').exists())

    def test_output_leaf_aliases_rejected_before_creation(self):
        host = self.root / 'new'
        host.write_bytes(b'Keep The Host File')
        for name in ('new:stream', 'new.zip.', 'new.zip ', 'CON.zip', 'AUX', 'LPT1.zip', 'COM\u00b9.zip', 'LPT\u00b2.txt', 'CONIN$.zip', 'CONOUT$.zip'):
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, 'Unsafe output'):
                    self.module.export_bundle(self.root, ['example'], self.root / name)
                self.assertEqual(host.read_bytes(), b'Keep The Host File')
                self.assertFalse((self.root / name).exists())

    def test_missing_duplicate_and_unsafe_sources_rejected(self):
        for ids in ([], ['missing'], ['example', 'example']):
            with self.assertRaises(ValueError): self.module.export_bundle(self.root, ids, self.root / 'new.zip')
        self.source['files'][0]['path'] = '../escape'
        self.write_inventory()
        with self.assertRaises(ValueError): self.module.export_bundle(self.root, ['example'], self.root / 'new.zip')

    def test_link_rejected(self):
        original = self.root / self.files[1]['path']
        original.unlink()
        try: original.symlink_to(self.root / self.files[0]['path'])
        except OSError: self.skipTest('Host does not permit symbolic links')
        with self.assertRaises(ValueError): self.module.export_bundle(self.root, ['example'], self.root / 'new.zip')

    def test_byte_budget_and_notice_requirement(self):
        file = self.root / self.files[1]['path']
        file.write_bytes(b'x' * (self.module.MAX_FILE + 1))
        self.files[1].update(sizeBytes=file.stat().st_size, sha256=hashlib.sha256(file.read_bytes()).hexdigest())
        self.write_inventory()
        with self.assertRaises(ValueError): self.module.export_bundle(self.root, ['example'], self.root / 'new.zip')
        self.source['files'] = [self.files[1]]
        self.write_inventory()
        with self.assertRaisesRegex(ValueError, 'notice'): self.module.export_bundle(self.root, ['example'], self.root / 'new.zip')

    def test_independent_extract_and_tampered_member_rejection(self):
        archive = self.root / 'bundle.zip'
        self.module.export_bundle(self.root, ['example'], archive)
        spec = importlib.util.spec_from_file_location('kit_unpack', ROOT / 'development/samples/native-dependencies/unpack.py')
        unpacker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(unpacker)
        destination = self.root / 'consumer'
        unpacker.unpack(archive, destination)
        self.assertEqual((destination / self.files[1]['path']).read_bytes(), b'int example(void);\n')
        with self.assertRaises(ValueError): unpacker.unpack(archive, destination)
        with zipfile.ZipFile(archive, 'a') as target: target.writestr('../escape', b'bad')
        rejected = self.root / 'rejected'
        with self.assertRaises(ValueError): unpacker.unpack(archive, rejected)
        self.assertFalse(rejected.exists())


if __name__ == '__main__': unittest.main()
