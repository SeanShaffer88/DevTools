"""Bounded local JSON translation checks; Python 3.11+, standard library only.

Supports nested string messages and simple {name} placeholders, not ICU/CLDR.
Exit 0: exact parity; 2: missing/invalid resources, including fallback reports.
No network, resource code execution or writes.
"""
import argparse
import itertools
import json
import os
from pathlib import Path
import re
import stat

MAX_FILE = 128 * 1024
MAX_TOTAL = 1024 * 1024
MAX_FILES = 32
MAX_ENTRIES = 64
MAX_DEPTH = 12
MAX_KEYS = 2048
LOCALE = re.compile(r'[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*')
KEY = re.compile(r'[A-Za-z][A-Za-z0-9_-]*')
PLACEHOLDER = re.compile(r'\{([A-Za-z][A-Za-z0-9_]*)\}')


class Invalid(ValueError):
    pass


def placeholders(text):
    remaining = PLACEHOLDER.sub('', text)
    if '{' in remaining or '}' in remaining:
        raise Invalid('Unsupported placeholder syntax; only simple {name} is supported')
    return sorted(set(PLACEHOLDER.findall(text)))


def pairs(items):
    result = {}
    for name, value in items:
        if name in result:
            raise Invalid('Duplicate JSON key: ' + name)
        result[name] = value
    return result


def flatten(value, prefix='', depth=0):
    if depth > MAX_DEPTH or not isinstance(value, dict) or not value:
        raise Invalid('Expected nonempty nested message objects within depth limit')
    result = {}
    for name, item in value.items():
        if not KEY.fullmatch(name) or name in ('__proto__', 'constructor', 'prototype'):
            raise Invalid('Unsafe or ambiguous message key')
        path = prefix + name
        if isinstance(item, dict):
            result.update(flatten(item, path + '.', depth + 1))
        elif isinstance(item, str) and item.strip():
            placeholders(item)
            result[path] = item
        else:
            raise Invalid('Message values must be nonblank strings or nested objects')
        if len(result) > MAX_KEYS:
            raise Invalid('Message key budget exceeded')
    return result


def regular(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
        raise Invalid('Linked/reparse resource refused')
    if not stat.S_ISREG(info.st_mode):
        raise Invalid('Expected regular locale file')
    return info


def validate(root, base='en', fallback=False):
    try:
        if not isinstance(base, str) or not LOCALE.fullmatch(base):
            raise Invalid('Invalid base locale; paths are not locale identifiers')
        if str(root).startswith(('\\\\', '//')):
            raise Invalid('Network/device locale roots are unsupported')
        root = Path(os.path.abspath(root))
        for ancestor in (root, *root.parents):
            info = ancestor.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
                raise Invalid('Linked/reparse locale root refused')
        if not root.is_dir():
            raise Invalid('Expected locale directory')
        loaded = {}
        total = 0
        entries = list(itertools.islice(root.iterdir(), MAX_ENTRIES + 1))
        if len(entries) > MAX_ENTRIES:
            raise Invalid('Directory entry budget exceeded')
        locale_names = set()
        for path in sorted(entries):
            info = regular(path)
            if path.suffix != '.json':
                continue
            if not LOCALE.fullmatch(path.stem) or path.stem.casefold() in locale_names:
                raise Invalid('Invalid or duplicate locale filename')
            locale_names.add(path.stem.casefold())
            if len(loaded) >= MAX_FILES or info.st_size > MAX_FILE:
                raise Invalid('Locale file count/byte budget exceeded')
            with path.open('rb') as stream:
                data = stream.read(MAX_FILE + 1)
            total += len(data)
            if len(data) > MAX_FILE or total > MAX_TOTAL:
                raise Invalid('Locale cumulative byte budget exceeded')
            loaded[path.stem] = flatten(json.loads(data.decode('utf-8'), object_pairs_hook=pairs))
        if base not in loaded:
            raise Invalid('Base locale file is missing')
        original = loaded[base]
        results = {}
        effective = {}
        for locale, messages in loaded.items():
            missing = sorted(original.keys() - messages.keys())
            extra = sorted(messages.keys() - original.keys())
            mismatch = [name for name in sorted(original.keys() & messages.keys())
                        if placeholders(original[name]) != placeholders(messages[name])]
            results[locale] = {'missing': missing, 'extra': extra, 'placeholderMismatch': mismatch}
            if fallback:
                # Invalid translations fall back too; never present this as exact parity.
                effective[locale] = {name: messages.get(name, text) if name not in mismatch else text
                                     for name, text in original.items()}
        valid = not any(any(item.values()) for item in results.values())
        report = {'valid': valid, 'parityValid': valid, 'base': base, 'localeCount': len(loaded),
                  'keys': len(original), 'bytesRead': total, 'locales': results,
                  'scope': 'Nested strings/simple {name}; no ICU, plural rules, rendering or translation quality certification'}
        if fallback:
            report.update(effective=effective, fallbackReported=True)
        return report
    except (OSError, UnicodeError, ValueError, TypeError, RecursionError) as error:
        raise Invalid(str(error)) from error


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--base', default='en')
    parser.add_argument('--fallback', action='store_true')
    args = parser.parse_args(argv)
    try:
        result = validate(args.root, args.base, args.fallback)
        print(json.dumps(result, indent=2, ensure_ascii=True))
        return 0 if result['valid'] else 2
    except Invalid as error:
        print(json.dumps({'valid': False, 'error': str(error)}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
