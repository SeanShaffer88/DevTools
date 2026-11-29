"""Exercise the derived archive boundary with synthetic owned input fixtures."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ACQ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ACQ))
spec = importlib.util.spec_from_file_location('derive_portableapps_tested', ACQ / 'derive_portableapps.py')
derive = importlib.util.module_from_spec(spec)
spec.loader.exec_module(derive)


class DerivedBackendTests(unittest.TestCase):
    def make_input(self, base):
        original = base / 'original-private.paf.exe'
        original.write_bytes(b'owned synthetic original input')
        extracted = base / 'extracted'
        extracted.mkdir()
        members = {'Other/Source/PortableApps.comLauncher.nsi': b'owned source',
                   'Other/Source/Segments/Registry.nsh': b'GPL core program segment',
                   'Other/Source/NewTextReplace.nsh': b'unclear wrapper',
                   'Other/Source/Plugins/UAC.dll': b'old binary',
                   'App/NSIS/makensis.exe': b'core compiler',
                   'App/NSIS/Plugins/System.dll': b'core plugin',
                   'App/NSIS/Plugins/MoreInfo.dll': b'unknown plugin',
                   'App/NSIS/Contrib/UIs/modern.exe': b'core resource',
                   'App/NSIS/COPYING': b'owned synthetic license fixture',
                   '$PLUGINSDIR/System.dll': b'installer bootstrap',
                   'PortableApps.comLauncherGenerator.exe': b'old GUI executable'}
        for name, body in members.items():
            path = extracted.joinpath(*name.split('/'))
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
        record = {'sizeBytes': original.stat().st_size, 'sha256': hashlib.sha256(original.read_bytes()).hexdigest()}
        return original, extracted, record

    def test_archive_keeps_exact_selected_bytes_and_records_every_exclusion(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            original, extracted, record = self.make_input(base)
            output, report = base / 'selected.zip', base / 'selection.json'
            result = derive.derive('portableapps-launcher', extracted, original, record, output, report)
            with zipfile.ZipFile(output) as archive:
                self.assertEqual(set(archive.namelist()), {'Other/Source/PortableApps.comLauncher.nsi',
                    'Other/Source/Segments/Registry.nsh',
                    'App/NSIS/makensis.exe', 'App/NSIS/Plugins/System.dll',
                    'App/NSIS/Contrib/UIs/modern.exe', 'App/NSIS/COPYING'})
                for name in archive.namelist():
                    self.assertEqual(archive.read(name), extracted.joinpath(*name.split('/')).read_bytes())
            self.assertEqual((result['retainedCount'], result['excludedCount']), (6, 5))
            self.assertTrue(all(row['reason'] for row in result['members']))
            self.assertEqual(json.loads(report.read_text())['derived']['sha256'], derive.sha(output))

    def test_original_identity_must_match_before_outputs_exist(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            original, extracted, record = self.make_input(base)
            original.write_bytes(b'mutated input')
            output, report = base / 'selected.zip', base / 'selection.json'
            with self.assertRaisesRegex(ValueError, 'identity mismatch'):
                derive.derive('portableapps-launcher', extracted, original, record, output, report)
            self.assertFalse(output.exists())
            self.assertFalse(report.exists())

    def test_existing_destination_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            original, extracted, record = self.make_input(base)
            output, report = base / 'selected.zip', base / 'selection.json'
            output.write_bytes(b'preserve')
            with self.assertRaisesRegex(ValueError, 'must be new'):
                derive.derive('portableapps-launcher', extracted, original, record, output, report)
            self.assertEqual(output.read_bytes(), b'preserve')

    def test_unknown_identity_or_output_inside_input_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            original, extracted, record = self.make_input(base)
            with self.assertRaisesRegex(ValueError, 'Unsupported'):
                derive.derive('other', extracted, original, record, base / 'out.zip', base / 'out.json')
            with self.assertRaisesRegex(ValueError, 'outside input'):
                derive.derive('portableapps-launcher', extracted, original, record, extracted / 'out.zip', base / 'out.json')


if __name__ == '__main__':
    unittest.main()
