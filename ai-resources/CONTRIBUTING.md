# Contributing

This catalog is generated. **Do not edit `categories/*.md`, `resources.json`, `resources.csv`, `installables.json`, `profiles.json`, `llms.txt`, `ai-bundle.md`, or `manifest.json` by hand.**

1. Add or change reference entries in `tools/catalog.py`, `tools/catalog2.py`, or `tools/catalog_installables.py` — tuple format: `(name, url, kind, note)`.
2. Add or change actionable installables and stack profiles in `tools/generate_installables.py`. All local commands must support **Windows 11 x64** (no ARM64); game development targets **Godot** and **Kotlin/C++** only; record environment variables by name only (never secret values).
3. Note style: one or two plain sentences — what it is, and when to reach for it. No marketing copy, no competitor comparisons, no claims you have not checked at the source.
4. Prefer primary sources: official docs, the project's own repo, the official registry. Directories and awesome lists belong mainly in the discovery category.
5. Run:

```sh
python3 tools/generate_installables.py
python3 tools/generate.py
python3 scripts/validate.py
```

All must pass (validator enforces https URLs, required fields, category files, valid profile references, env var naming, and no accidental duplicate URLs).
6. If a resource has moved or died, update the entry and mention the check date in your PR description.
