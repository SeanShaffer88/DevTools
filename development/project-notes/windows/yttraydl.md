# ytTrayDL

Optional local tools, worktree selection, and portable paths.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/ytTrayDL)

## Developer lessons

- v0.15.4 prevents an empty custom-tool path from being copied to the clipboard, and gives Copy and Clear distinct accessible names; v0.15.3 separates optional local tools from common queue work. Regress empty, custom and automatically resolved paths, including spaces/Unicode and keyboard focus.
- A previous branch synchronization needed the exact CLI checkout and correct upstream. Keep unrelated user changes and test a known permitted source or local fixture; don't include personal paths in screenshots or assert live provider support from README alone.
