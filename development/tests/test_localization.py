import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location('localization', Path(__file__).parents[1] / 'tools/localization.py')
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class LocalizationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.put('en', {'app': {'title': 'Hello {name}'}})
        self.put('de', {'app': {'title': 'Hallo {name}'}})

    def put(self, name, value):
        (self.root / (name + '.json')).write_text(json.dumps(value), encoding='utf-8')

    def test_nested_matching_catalog(self):
        result = module.validate(self.root)
        self.assertTrue(result['valid'])
        self.assertEqual(result['keys'], 1)
        self.assertEqual(result['localeCount'], 2)

    def test_missing_and_extra_are_not_successful_parity(self):
        self.put('de', {'extra': 'Extra'})
        result = module.validate(self.root, fallback=True)
        self.assertFalse(result['valid'])
        self.assertEqual(result['locales']['de']['missing'], ['app.title'])
        self.assertEqual(result['locales']['de']['extra'], ['extra'])
        self.assertEqual(result['effective']['de']['app.title'], 'Hello {name}')

    def test_placeholder_mismatch_and_unsupported_icu(self):
        self.put('de', {'app': {'title': 'Hallo {other}'}})
        self.assertFalse(module.validate(self.root)['valid'])
        self.put('de', {'app': {'title': '{count, plural, one{One} other{Many}}'}})
        with self.assertRaises(module.Invalid):
            module.validate(self.root)

    def test_duplicate_and_nonstring_rejected(self):
        (self.root / 'de.json').write_text('{"app":"A","app":"B"}')
        with self.assertRaises(module.Invalid):
            module.validate(self.root)
        self.put('de', {'app': 1})
        with self.assertRaises(module.Invalid):
            module.validate(self.root)

    def test_depth_and_byte_budget(self):
        nested = 'Value'
        for _ in range(module.MAX_DEPTH + 2):
            nested = {'key': nested}
        self.put('de', nested)
        with self.assertRaises(module.Invalid):
            module.validate(self.root)
        (self.root / 'de.json').write_bytes(b' ' * (module.MAX_FILE + 1))
        with self.assertRaises(module.Invalid):
            module.validate(self.root)

    def test_root_and_base_path_escape_refused(self):
        with self.assertRaises(module.Invalid):
            module.validate(self.root, base='../en')
        with self.assertRaises(module.Invalid):
            module.validate(self.root / 'missing')
        with self.assertRaises(module.Invalid):
            module.validate('//server/share')

    def test_directory_entry_budget(self):
        for index in range(module.MAX_ENTRIES + 1):
            (self.root / ('ignored-' + str(index) + '.txt')).write_text('Inert')
        with self.assertRaises(module.Invalid):
            module.validate(self.root)

    def test_link_refused(self):
        target = self.root / 'target.json'
        target.write_text('{"title":"A"}')
        link = self.root / 'fr.json'
        try:
            link.symlink_to(target)
        except OSError:
            self.skipTest('Host does not allow symlink creation')
        with self.assertRaises(module.Invalid):
            module.validate(self.root)

    def test_unsafe_and_ambiguous_keys(self):
        self.put('de', {'app.title': 'A'})
        with self.assertRaises(module.Invalid):
            module.validate(self.root)
        self.put('de', {'__proto__': 'A'})
        with self.assertRaises(module.Invalid):
            module.validate(self.root)


if __name__ == '__main__':
    unittest.main()
