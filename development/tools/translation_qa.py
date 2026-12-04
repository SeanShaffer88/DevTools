"""Offline segments.csv structural QA; Python 3.11+, standard library only.

Exit 0: reviewed rows pass structural checks; 2: findings or invalid input.
No translation, linguistic certification, network, writes or import side effects.
"""
import argparse
import csv
import importlib.util
import io
import json
import os
from pathlib import Path
import stat

# Load the canonical grammar beside this file for both CLI and file-based imports.
_spec = importlib.util.spec_from_file_location('_translation_localization', Path(__file__).with_name('localization.py'))
_localization = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_localization)

MAX_BYTES = 128 * 1024
MAX_ROWS = 2048
MAX_FIELD = 8192
HEADERS = ['id', 'source', 'target', 'context', 'status']
SCOPE = ('Prescribed CSV/simple {name} structural QA only; reviewed is supplied metadata, '
         'not proof of human review, meaning, terminology, rendering or readiness for release')


class Invalid(ValueError):
    """Invalid input, exposed as a fixed reason code without file contents."""


def validate(path):
    """Return counts and coded findings; reject invalid input with Invalid(code)."""
    try:
        value = os.fspath(path)
        if not isinstance(value, str) or value.startswith(('\\\\', '//')):
            raise Invalid('unsupported_path')
        path = Path(os.path.abspath(value))
        for ancestor in (path, *path.parents):
            info = ancestor.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
                raise Invalid('linked_path')
        info = path.stat()
        if not stat.S_ISREG(info.st_mode):
            raise Invalid('nonregular_file')
        if info.st_size > MAX_BYTES:
            raise Invalid('byte_limit')
        with path.open('rb') as stream:
            data = stream.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise Invalid('byte_limit')
        text = data.decode('utf-8-sig')  # Deliberately accept a single UTF-8 BOM.
        if '\0' in text:
            raise Invalid('nul')
        reader = csv.reader(io.StringIO(text, newline=''), strict=True)
        if next(reader, None) != HEADERS:
            raise Invalid('headers')
        seen = set()
        findings = []
        rows = reviewed = 0
        for number, cells in enumerate(reader, 2):
            rows += 1
            if rows > MAX_ROWS:
                raise Invalid('row_limit')
            if len(cells) != len(HEADERS):
                raise Invalid('cells')
            if any(len(cell) > MAX_FIELD for cell in cells):
                raise Invalid('field_limit')
            identity, source, target, context, status = cells
            if not identity.strip() or identity in seen:
                raise Invalid('blank_or_duplicate_id')
            seen.add(identity)
            if not source.strip() or not target.strip():
                raise Invalid('blank_text')
            if status not in ('draft', 'reviewed'):
                raise Invalid('status')
            try:
                mismatch = _localization.placeholders(source) != _localization.placeholders(target)
            except _localization.Invalid:
                raise Invalid('placeholder_syntax') from None
            # IDs are caller metadata; omit them to prevent accidental text leakage.
            if mismatch:
                findings.append({'row': number, 'code': 'placeholder_mismatch'})
            if status == 'draft':
                findings.append({'row': number, 'code': 'review_needed'})
            else:
                reviewed += 1
        if not rows:
            raise Invalid('empty')
        return {'valid': not findings, 'rows': rows, 'reviewed': reviewed,
                'bytesRead': len(data), 'findings': findings, 'scope': SCOPE}
    except Invalid:
        raise
    except UnicodeError:
        raise Invalid('encoding') from None
    except csv.Error:
        raise Invalid('csv') from None
    except (OSError, TypeError, ValueError):
        raise Invalid('unreadable_path') from None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path')
    args = parser.parse_args(argv)
    try:
        report = validate(args.path)
    except Invalid as error:
        report = {'valid': False, 'error': str(error), 'scope': SCOPE}
    print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0 if report['valid'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
