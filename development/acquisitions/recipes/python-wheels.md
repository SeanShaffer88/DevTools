# Python and selected wheelhouse

Status: **partial**. This is selected payload coverage, not a complete arbitrary-project toolchain.

Acquired payload IDs: `python-embed-win-x64`, `packaging-wheel`, `packaging-source`, `pytest-wheel`, `pytest-source`, `colorama-wheel`, `colorama-source`, `iniconfig-wheel`, `iniconfig-source`, `pluggy-wheel`, `pluggy-source`, `pygments-wheel`, `pygments-source`.

Saved Python embeddable runtime plus complete selected Windows Python3.15 pytest9.2.0 pure-wheel graph with matching source distributions are retained. Consumer uses app-private vendored imports, not pip-managed embeddable Python. Other project requirements, native ABI wheels and extra/older-Python graphs remain project-specific; see PACKAGE-GRAPHS.md.

Read [the exact graph and rights notes](../PACKAGE-GRAPHS.md) and [consumer instructions](../../samples/package-consumers/README.md). Archive inspection and actual network-denied consumption are distinct checks.

Verify local identity and inert archive contents: `python development/acquisitions/verify.py verify`.
