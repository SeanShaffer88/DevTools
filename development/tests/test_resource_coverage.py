import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('resource_coverage', ROOT / 'development/tools/resource_coverage.py')
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)

class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(ROOT / 'development/resources', self.root / 'development/resources')
        self.document = json.loads((self.root / module.CATALOG).read_text())
        for domain in self.document['domains']:
            target = self.root / domain['path']
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists(): target.write_text('domain fixture', encoding='utf-8')
        # Canonical references become inert copies; tests never execute external files.
        for record in self.document['categories']:
            for name in record['paths']:
                target = self.root / name
                if not target.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text('canonical reference fixture', encoding='utf-8')

    def write(self):
        (self.root / module.CATALOG).write_text(json.dumps(self.document), encoding='utf-8')

    def test_repository_pack_passes_and_exercises_sql(self):
        result = module.validate(ROOT)
        self.assertEqual(result['categoryCount'], 27)
        self.assertGreater(result['jsonFilesChecked'], 5)
        self.assertTrue(result['sqliteRollbackVerified'])
        self.assertTrue(result['localeParityVerified'])

    def test_missing_and_duplicate_category(self):
        self.document['categories'].pop()
        self.write()
        with self.assertRaises(module.Invalid): module.validate(self.root)
        self.document['categories'].append(self.document['categories'][0])
        self.write()
        with self.assertRaises(module.Invalid): module.validate(self.root)

    def test_missing_reference(self):
        self.document['categories'][0]['paths'] = ['not-present.md']
        self.write()
        with self.assertRaises(module.Invalid): module.validate(self.root)

    def test_path_escape_and_windows_aliases(self):
        for name in ('../outside.md', 'C:/outside', 'resources\\file', 'CON', 'foo:stream', 'foo./bar'):
            with self.subTest(name=name), self.assertRaises(module.Invalid): module.local(self.root, name)

    def test_link_refused(self):
        target = self.root / 'development/resources/link.md'
        try: target.symlink_to(self.root / 'development/resources/README.md')
        except OSError: self.skipTest('Host does not permit symlink creation')
        with self.assertRaises(module.Invalid): module.local(self.root, 'development/resources/link.md')

    def test_bad_status_and_metadata(self):
        self.document['categories'][0]['status'] = 'complete'
        self.write()
        with self.assertRaises(module.Invalid): module.validate(self.root)
        self.document['categories'][0]['status'] = 'available'
        self.document['categories'][0]['maintainer'] = ''
        self.write()
        with self.assertRaises(module.Invalid): module.validate(self.root)

    def test_locale_mismatch(self):
        path = self.root / 'development/resources/templates/localization/de.json'
        path.write_text('{"different": "key"}', encoding='utf-8')
        with self.assertRaises(module.Invalid): module.validate(self.root)

    def test_sql_failure(self):
        path = self.root / 'development/resources/templates/data/001-up.sql'
        path.write_text('THIS IS NOT SQL;', encoding='utf-8')
        with self.assertRaises(module.Invalid): module.validate(self.root)

    def test_sql_external_write_and_runaway_refused(self):
        path = self.root / 'development/resources/templates/data/001-up.sql'
        outside = self.root / 'outside.sqlite'
        path.write_text(f"ATTACH DATABASE '{outside.as_posix()}' AS outside; CREATE TABLE outside.secret (id);", encoding='utf-8')
        with self.assertRaises(module.Invalid): module.validate(self.root)
        self.assertFalse(outside.exists())
        path.write_text('WITH RECURSIVE forever(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM forever) SELECT sum(x) FROM forever;', encoding='utf-8')
        with self.assertRaises(module.Invalid): module.validate(self.root)

    def test_invalid_domain_and_missing_root(self):
        self.document['domains'][0]['id'] = 'unknown-domain'
        self.write()
        with self.assertRaises(module.Invalid): module.validate(self.root)
        with self.assertRaises(module.Invalid): module.validate(self.root / 'absent-root')

    def test_wrong_catalog_type(self):
        (self.root / module.CATALOG).write_text('[]', encoding='utf-8')
        with self.assertRaises(module.Invalid): module.validate(self.root)

    def test_invalid_json_and_oversized_input(self):
        path = self.root / 'development/resources/templates/data/record.json'
        path.write_text('{broken', encoding='utf-8')
        with self.assertRaises(module.Invalid): module.validate(self.root)
        path.write_text(' ' * (module.MAX_FILE + 1))
        with self.assertRaises(module.Invalid): module.validate(self.root)

if __name__ == '__main__': unittest.main()
