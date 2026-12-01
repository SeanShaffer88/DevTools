# WowAddonPackager fixture

Tests create minimal synthetic TOC/Lua/XML/assets in temporary directories. The CLI defaults to a read-only package plan; tests explicitly use `--apply` only on a new temporary ZIP destination. It never launches WoW, executes Lua, downloads `.pkgmeta` externals, or uploads an archive.
