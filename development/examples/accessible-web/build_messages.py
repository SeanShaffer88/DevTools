"""Explicitly generate/check the local classic-script bundle; never fetch URLs."""
import argparse
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    path = ROOT.parents[1] / 'tools/localization.py'
    spec = importlib.util.spec_from_file_location('localization', path)
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    result = validator.validate(ROOT / 'locales')
    if not result['valid']:
        raise ValueError('Locale parity must pass before bundling')
    data = {p.stem: json.loads(p.read_text(encoding='utf-8')) for p in sorted((ROOT / 'locales').glob('*.json'))}
    text = '(function(host){"use strict";const data=' + json.dumps(data, ensure_ascii=True, separators=(',', ':')) + ';if(typeof module==="object"&&module.exports)module.exports=data;else host.OfflineMessages=data;})(globalThis);\n'
    target = ROOT / 'messages.js'
    if args.write:
        target.write_text(text, encoding='utf-8', newline='\n')
    elif not target.is_file() or target.read_text(encoding='utf-8') != text:
        raise ValueError('messages.js differs; review locales then run --write')
    print('Locale Bundle Matches Reviewed JSON')


if __name__ == '__main__':
    main()
