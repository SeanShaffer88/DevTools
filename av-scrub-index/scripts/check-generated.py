#!/usr/bin/env python3
"""Check AV-Scrub-Index generated files against vendor data without dependencies or writes."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent


def _load_script(name: str, filename: str):
    script_path = ROOT / "scripts" / filename
    spec = importlib.util.spec_from_file_location(name, script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load generator module: {script_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _check_equal(path: Path, expected: str) -> None:
    if not path.is_file():
        raise ValueError(f"Generated file is missing: {path.relative_to(ROOT)}")
    actual = path.read_text(encoding="utf-8")
    if actual != expected:
        raise ValueError(f"Generated file is stale: {path.relative_to(ROOT)}")


def validate() -> int:
    compiler = _load_script("av_compile_dist", "compile-dist.py")
    readme_generator = _load_script("av_generate_readme", "generate-readme.py")
    entries = compiler.load_vendor_entries()
    if not entries:
        raise ValueError("No vendor records found")

    # Parse the schema and distributed data even though this dependency-free check
    # does not replace the optional Draft 7 schema validator.
    json.loads((ROOT / "data/schema/uninstaller.schema.json").read_text(encoding="utf-8"))
    expected_index = json.dumps(entries, indent=2, ensure_ascii=False) + "\n"
    expected_min = json.dumps(entries, separators=(",", ":"), ensure_ascii=False)
    _check_equal(ROOT / "dist/index.json", expected_index)
    _check_equal(ROOT / "dist/index.min.json", expected_min)

    with tempfile.TemporaryDirectory(prefix="av-scrub-generated-check-") as temporary:
        expected_readme = readme_generator.render_readme(readme_path=Path(temporary) / "README.md")
    _check_equal(ROOT / "README.md", expected_readme)
    print(f"Validated {len(entries)} vendor records; generated indexes and README are current.")
    return 0


def main() -> int:
    try:
        return validate()
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError, RuntimeError) as exc:
        print(f"AV-Scrub-Index generated-file check failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
