"""Fail-closed source/grant selection for the actual offline plugin build entry."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest
import tempfile

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('plugin_prepare', ROOT / 'development/portableapps-plugins/prepare.py')
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)


class PluginSourceGates(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((ROOT / 'development/acquisitions/portableapps-plugins.json').read_text())
        self.records = {item['id']: item for item in json.loads((ROOT / 'development/acquisitions/inventory.json').read_text())['artifacts']}

    def test_reviewed_seven_plugin_source_closure(self):
        self.assertEqual(7, len(prepare.validate_manifest(self.manifest, self.records)))

    def test_missing_or_duplicate_plugin_is_rejected(self):
        for rows in (self.manifest['plugins'][:-1], [self.manifest['plugins'][0]] * 7):
            with self.assertRaisesRegex(ValueError, 'Incomplete'):
                prepare.validate_manifest({**self.manifest, 'plugins': rows}, self.records)

    def test_unreviewed_or_missing_grant_is_rejected(self):
        for field, value in (('redistributionApproved', False), ('licenseEvidence', []), ('licenseEvidence', ['private/unknown-license'])):
            with self.subTest(field=field, value=value):
                manifest = copy.deepcopy(self.manifest)
                manifest['plugins'][0][field] = value
                with self.assertRaises(ValueError):
                    prepare.validate_manifest(manifest, self.records)

    def test_missing_source_or_license_is_rejected(self):
        ident = self.manifest['plugins'][0]['sourceArtifactId']
        records = copy.deepcopy(self.records)
        del records[ident]
        with self.assertRaisesRegex(ValueError, 'Missing saved'):
            prepare.validate_manifest(self.manifest, records)
        records[ident] = {**self.records[ident], 'licenseFiles': []}
        with self.assertRaisesRegex(ValueError, 'Missing retained'):
            prepare.validate_manifest(self.manifest, records)

    def test_original_source_and_license_cannot_be_substituted(self):
        for field, value in (('originalSource', '../outside.c'), ('originalSource', 'registry.c'), ('licenseEvidence', ['unreviewed'])):
            manifest = copy.deepcopy(self.manifest)
            row = next(item for item in manifest['plugins'] if item['id'] == 'moreinfo')
            row[field] = value
            with self.assertRaises(ValueError):
                prepare.validate_manifest(manifest, self.records)

    def test_source_directory_escape_is_rejected(self):
        manifest = copy.deepcopy(self.manifest)
        manifest['plugins'][0]['sourceSubdir'] = '../../outside'
        with self.assertRaisesRegex(ValueError, 'directory differs'):
            prepare.validate_manifest(manifest, self.records)

    def test_fixture_uses_supported_default_non_elevating_configuration(self):
        data = (ROOT / 'development/samples/portableapps/OfflineSamplePortable/App/AppInfo/Launcher/OfflineSamplePortable.ini').read_text()
        self.assertNotIn('RunAsAdmin=none', data)
        self.assertIn('ProgramExecutable=OfflineSample\\OfflineSample.exe', data)

    def test_missing_empty_or_changed_actual_original_license_fails_before_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            file = root / 'development/portableapps-plugins/LICENSE'
            file.parent.mkdir(parents=True)
            for data in (None, b'', b'MIT License\nPermission is hereby granted but altered'):
                if data is not None:
                    file.write_bytes(data)
                with self.subTest(data=data), self.assertRaises(ValueError):
                    prepare.validate_manifest(self.manifest, self.records, root)


if __name__ == '__main__':
    unittest.main()
