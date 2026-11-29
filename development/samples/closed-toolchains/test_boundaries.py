"""Boundary tests execute no SDK and require no saved acquisition payload."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('closed_prepare', Path(__file__).with_name('prepare.py'))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class Boundaries(unittest.TestCase):
    def test_unmarked_root_refused(self):
        with tempfile.TemporaryDirectory() as base:
            root = Path(base) / 'work'
            root.mkdir()
            with self.assertRaises(FileNotFoundError):
                module.prepare(Path(base), root)
            self.assertEqual(list(root.iterdir()), [])

    def test_existing_content_refused_before_verifier_import(self):
        with tempfile.TemporaryDirectory() as base:
            root = Path(base) / 'work'
            root.mkdir()
            marker = {'schemaVersion': 1, 'purpose': 'DevTools disposable offline build root', 'root': str(root)}
            (root / '.devtools-offline-owned.json').write_text(json.dumps(marker))
            preserved = root / 'keep.txt'
            preserved.write_text('preserve')
            # sibling acquisition is distinct but intentionally has no verifier.
            acquisition = Path(base) / 'acquisitions'
            acquisition.mkdir()
            with self.assertRaisesRegex(ValueError, 'fresh marked root'):
                module.prepare(acquisition, root)
            self.assertEqual(preserved.read_text(), 'preserve')

    def test_overlapping_acquisitions_refused(self):
        with tempfile.TemporaryDirectory() as base:
            root = Path(base)
            marker = {'schemaVersion': 1, 'purpose': 'DevTools disposable offline build root', 'root': str(root)}
            (root / '.devtools-offline-owned.json').write_text(json.dumps(marker))
            with self.assertRaisesRegex(ValueError, 'separate build root'):
                module.prepare(root, root)

if __name__ == '__main__':
    unittest.main()
