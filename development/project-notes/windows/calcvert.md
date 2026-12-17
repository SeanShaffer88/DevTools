# Calcvert

Windows build target, panel geometry, and paper tape durability.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/Calcvert)

## Developer lessons

- **Existing record:** [Calcvert real-project lessons](../../../knowledge/project-lessons/calcvert.md) retains the detailed build and packaging history. A green workspace build once omitted `calcvert.exe`; build the actual app target (`cargo build --release -p calc_app --bin calcvert`) and fail on a missing upload.
- **Three-panel regression (v0.3.2 changelog):** a sliding, full-size center panel could leave keys or form fields beyond a visible edge. Keep animation geometry separate from the layout area visible in each frame; layout the controls against that area. Verify all modes in closed, left, right and mid-slide states; test rapid reversal, reduced motion and focus return when a panel hides.
- **Tape cases:** record explicit regressions for deletion of a referenced row, locked intermediate rows, two archive rolls, and failed archive writes. The Clear/Undo row-number reuse risk was source-only in the earlier review; reproduce with a disposable tape before treating it as a current defect or fix. Never trim when archive persistence fails.
