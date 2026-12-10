# CalcDex

Repository reconciliation and filesystem fixtures.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/CalcDex)

## Developer lessons

- **Overlapping work:** resolve only overlapping local/remote files and verify their preserved behaviors, not just a successful merge. The previous reconciliation passed offline tests but one Windows junction fixture could not run due to access.
- **Test boundary:** test junction/symlink behavior on known permitted Windows setup; mark access errors explicitly. Exercise paths with spaces and avoid any recursive cleanup outside the controlled temp tree.
