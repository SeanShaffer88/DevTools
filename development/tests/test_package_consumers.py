"""Meaningful fixture graph and app-private extraction boundary tests."""
import importlib.util
import io
from pathlib import Path
import stat
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


archives = load('package_archives', ROOT / 'development/samples/package-consumers/archives.py')
verifier = load('package_acquisitions', ROOT / 'development/acquisitions/verify.py')


class PackageConsumers(unittest.TestCase):
    def wheel(self, entries):
        data = io.BytesIO()
        with zipfile.ZipFile(data, 'w') as archive:
            for name, body in entries:
                archive.writestr(name, body)
        data.seek(0)
        return data

    def test_graph_requires_saved_matching_versions(self):
        graph = {'schemaVersion': 1, 'npm': [{'id': 'n', 'name': 'node-example', 'version': '1'}],
                 'python': [{'id': 'p', 'name': 'python_example', 'version': '2'}]}
        records = {'n': {'version': '1'}, 'p': {'version': '2'}}
        archives.require_graph(graph, records)
        del records['n']
        with self.assertRaisesRegex(ValueError, 'Missing package'):
            archives.require_graph(graph, records)
        records['n'] = {'version': '3'}
        with self.assertRaisesRegex(ValueError, 'version differ'):
            archives.require_graph(graph, records)

    def test_duplicate_and_empty_graphs_rejected(self):
        package = {'id': 'n', 'name': 'example', 'version': '1'}
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            archives.require_graph({'schemaVersion': 1, 'npm': [package, package], 'python': [package]}, {'n': {'version': '1'}})
        with self.assertRaises(ValueError):
            archives.require_graph({'schemaVersion': 1, 'npm': [], 'python': []}, {})

    def test_wheels_merge_without_overwrite(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archives.extract_wheel(self.wheel([('first/__init__.py', b'first')]), root, verifier.relative)
            archives.extract_wheel(self.wheel([('second.py', b'second')]), root, verifier.relative)
            with self.assertRaisesRegex(ValueError, 'overwrite'):
                archives.extract_wheel(self.wheel([('first/__init__.py', b'changed')]), root, verifier.relative)
            self.assertEqual((root / 'first/__init__.py').read_bytes(), b'first')

    def test_traversal_devices_duplicates_and_schemes_rejected(self):
        cases = [[('../escape.py', b'no')], [('CON.py', b'no')],
                 [('a.py', b'a'), ('A.py', b'b')], [('app.data/scripts/unsafe', b'no')]]
        for entries in cases:
            with self.subTest(entries=entries), tempfile.TemporaryDirectory() as temporary:
                with self.assertRaises(ValueError):
                    archives.extract_wheel(self.wheel(entries), Path(temporary), verifier.relative)
                self.assertFalse(list(Path(temporary).iterdir()))

    def test_links_rejected(self):
        member = zipfile.ZipInfo('linked.py')
        member.create_system = 3
        member.external_attr = (stat.S_IFLNK | 0o777) << 16
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(ValueError, 'Linked'):
                archives.extract_wheel(self.wheel([(member, b'elsewhere')]), Path(temporary), verifier.relative)

    def test_corrupt_saved_archive_is_detected(self):
        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / 'changed.whl'
            archive.write_bytes(b'not-a-wheel')
            original = verifier.digest(archive, archive.stat().st_size)
            archive.write_bytes(b'changed-whl')
            self.assertNotEqual(verifier.digest(archive, archive.stat().st_size), original)
            with self.assertRaises(zipfile.BadZipFile):
                archives.extract_wheel(archive, Path(temporary) / 'output', verifier.relative)


if __name__ == '__main__':
    unittest.main()
