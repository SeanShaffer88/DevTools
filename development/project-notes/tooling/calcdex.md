# CalcDex

Repository reconciliation and filesystem fixtures.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/CalcDex)

## Developer lessons

- **Overlapping work:** resolve only overlapping local/remote files and verify their preserved behaviors, not just a successful merge. The previous reconciliation passed offline tests but one Windows junction fixture could not run due to access.
- **Test boundary:** test junction/symlink behavior on known permitted Windows setup; mark access errors explicitly. Exercise paths with spaces and avoid any recursive cleanup outside the controlled temp tree.

- **Bind outputs to their inputs:** [v0.10.3 export source](https://github.com/SeanShaffer88/CalcDex/blob/v0.10.3/src/main.rs#L6145-L6178) can combine cached output with current expression, angle mode, or constants. Source review only; the GUI case was not reproduced in this pass. Freeze inputs, units, mode, constants, and formula version when the result is calculated, or invalidate it on edit and require recalculation. Test Calculate, then change angle or expression, then Copy/Export/Save. The record must describe the result that actually appears, with raw precision separate from display formatting.
