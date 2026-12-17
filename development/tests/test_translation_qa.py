import csv
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / 'development/tools/translation_qa.py'
SPEC = importlib.util.spec_from_file_location('translation_qa', TOOL)
qa = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(qa)


class TranslationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / 'segments.csv'

    def write(self, rows=None, headers=None):
        stream = io.StringIO(newline='')
        writer = csv.writer(stream)
        writer.writerow(qa.HEADERS if headers is None else headers)
        writer.writerows([['one', 'Hello {name}', 'Grüße {name}', 'A, B\nC', 'reviewed']]
                         if rows is None else rows)
        self.path.write_text(stream.getvalue(), encoding='utf-8', newline='')

    def invalid(self, code):
        with self.assertRaisesRegex(qa.Invalid, '^' + code + '$'):
            qa.validate(self.path)

    def test_unicode_multiline_bom_and_no_writes(self):
        self.write()
        self.path.write_bytes(b'\xef\xbb\xbf' + self.path.read_bytes())
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        report = qa.validate(self.path)
        self.assertTrue(report['valid'])
        self.assertEqual((report['rows'], report['reviewed']), (1, 1))
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.iterdir()})
        self.assertNotIn('Grüße', json.dumps(report, ensure_ascii=False))

    def test_headers(self):
        for headers in (qa.HEADERS[:-1], qa.HEADERS + ['extra'], ['id'] * 5,
                        ['source', 'id', 'target', 'context', 'status']):
            with self.subTest(headers=headers):
                self.write(headers=headers)
                self.invalid('headers')

    def test_cells(self):
        for row in (['one', 'hello'], ['one', 'hello', 'hallo', '', 'draft', 'extra']):
            with self.subTest(row=row):
                self.write([row])
                self.invalid('cells')

    def test_blank_and_duplicate_ids(self):
        for identity in ('', ' '):
            self.write([[identity, 'a', 'b', '', 'reviewed']])
            self.invalid('blank_or_duplicate_id')
        self.write([['one', 'a', 'b', '', 'reviewed']] * 2)
        self.invalid('blank_or_duplicate_id')

    def test_empty_fields_status_and_input(self):
        for row, code in ((['one', ' ', 'b', '', 'draft'], 'blank_text'),
                          (['one', 'a', '', '', 'draft'], 'blank_text'),
                          (['one', 'a', 'b', '', 'approved'], 'status')):
            self.write([row])
            self.invalid(code)
        self.write([])
        self.invalid('empty')
        self.path.write_bytes(b'')
        self.invalid('headers')

    def test_draft_mismatch_private_diagnostics_and_logical_rows(self):
        self.write([['PRIVATE-ID', 'Private source\n{name}', 'PRIVATE-TARGET {other}', '', 'draft']])
        report = qa.validate(self.path)
        self.assertFalse(report['valid'])
        self.assertEqual(report['findings'], [{'row': 2, 'code': 'placeholder_mismatch'},
                                               {'row': 2, 'code': 'review_needed'}])
        for secret in ('PRIVATE-ID', 'Private source', 'PRIVATE-TARGET', 'other'):
            self.assertNotIn(secret, json.dumps(report))

    def test_unsupported_braces(self):
        for value in ('{count, plural, one{One} other{Many}}', '{{name}}', '{name', '}'):
            self.write([['one', 'a', value, '', 'reviewed']])
            self.invalid('placeholder_syntax')

    def test_budgets(self):
        self.path.write_bytes(b'x' * (qa.MAX_BYTES + 1))
        self.invalid('byte_limit')
        self.write([[str(i), 'a', 'b', '', 'reviewed'] for i in range(qa.MAX_ROWS + 1)])
        self.invalid('row_limit')
        self.write([['one', 'a', 'b', 'x' * (qa.MAX_FIELD + 1), 'reviewed']])
        self.invalid('field_limit')
        self.write([['one', 'a', 'b', 'x' * qa.MAX_FIELD, 'reviewed']])
        self.assertTrue(qa.validate(self.path)['valid'])

    def test_encoding_nul_and_malformed_csv(self):
        self.path.write_bytes(b'\xff')
        self.invalid('encoding')
        self.path.write_bytes(b'\0')
        self.invalid('nul')
        self.path.write_text('id,source,target,context,status\n1,"unterminated', encoding='utf-8')
        self.invalid('csv')
        self.path.write_text('id,source,target,context,status\n1,"bad"tail,b,,reviewed', encoding='utf-8')
        self.invalid('csv')

    def test_missing_nonregular_unc_and_reparse(self):
        self.invalid('unreadable_path')
        self.path.mkdir()
        self.invalid('nonregular_file')
        for path in ('//server/share/file.csv', '\\\\server\\share\\file.csv', '\\\\?\\C:\\file.csv'):
            with self.assertRaisesRegex(qa.Invalid, 'unsupported_path'):
                qa.validate(path)
        self.path.rmdir()
        self.write()
        actual = Path.lstat
        def reparse(path, *args, **kwargs):
            info = actual(path, *args, **kwargs)
            if path == self.root:
                return type('Reparse', (), {'st_mode': info.st_mode, 'st_file_attributes': 0x400})()
            return info
        with patch.object(Path, 'lstat', reparse):
            self.invalid('linked_path')

    def test_symlink_file_and_ancestor_where_supported(self):
        self.write()
        linked = self.root / 'linked.csv'
        directory = self.root / 'linked-directory'
        try:
            linked.symlink_to(self.path)
            directory.symlink_to(self.root, target_is_directory=True)
        except OSError as error:
            self.skipTest('Host does not permit symlinks: ' + type(error).__name__)
        for path in (linked, directory / self.path.name):
            with self.assertRaisesRegex(qa.Invalid, 'linked_path'):
                qa.validate(path)

    def test_cli(self):
        self.write()
        for valid in (True, False):
            if not valid:
                self.path.write_text('PRIVATE-TARGET', encoding='utf-8')
            run = subprocess.run([sys.executable, str(TOOL), str(self.path)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0 if valid else 2, run.stderr)
            self.assertEqual(json.loads(run.stdout)['valid'], valid)
            self.assertNotIn('PRIVATE-TARGET', run.stdout + run.stderr)

    def test_templates(self):
        templates = ROOT / 'development/translation/templates'
        with (templates / 'segments.csv').open(encoding='utf-8', newline='') as stream:
            reader = csv.DictReader(stream)
            self.assertEqual(reader.fieldnames, qa.HEADERS)
            rows = list(reader)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(row['status'] == 'draft' for row in rows))
        with (templates / 'glossary.csv').open(encoding='utf-8', newline='') as stream:
            reader = csv.DictReader(stream)
            self.assertEqual(reader.fieldnames, ['source', 'target', 'source_locale', 'target_locale', 'context', 'status'])
            self.assertEqual(next(reader)['target'], 'Laterne')
        tmx = ET.parse(templates / 'memory.tmx').getroot()
        self.assertEqual(tmx.attrib['version'], '1.4')  # TMX 1.4b uses version="1.4".
        self.assertEqual(tmx.find('header').attrib['srclang'], 'en')
        units = tmx.findall('body/tu')
        self.assertEqual(len(units), len(rows))
        for unit, row in zip(units, rows):
            self.assertEqual(unit.attrib['tuid'], row['id'])
            variants = unit.findall('tuv')
            self.assertEqual([v.attrib['{http://www.w3.org/XML/1998/namespace}lang'] for v in variants], ['en', 'de'])
            self.assertEqual([v.findtext('seg') for v in variants], [row['source'].replace('\r\n', '\n'), row['target'].replace('\r\n', '\n')])
        xliff = ET.parse(templates / 'interchange.xlf').getroot()
        self.assertEqual(xliff.attrib, {'version': '2.1', 'srcLang': 'en', 'trgLang': 'de'})
        ns = {'x': 'urn:oasis:names:tc:xliff:document:2.0'}
        units = xliff.findall('x:file/x:unit', ns)
        self.assertEqual(len(units), len(rows))
        for unit, row in zip(units, rows):
            self.assertEqual(unit.attrib['id'], row['id'])
            self.assertEqual(unit.findtext('x:segment/x:source', namespaces=ns), row['source'].replace('\r\n', '\n'))
            self.assertEqual(unit.findtext('x:segment/x:target', namespaces=ns), row['target'].replace('\r\n', '\n'))
        self.assertIn('charset=UTF-8', (templates / 'messages.po').read_text(encoding='utf-8'))
        self.assertIn('00:00:01,000 --> 00:00:03,000', (templates / 'captions.srt').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
