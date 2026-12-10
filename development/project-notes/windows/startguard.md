# StartGuard

Startup changes, recovery journal, and honest failure reporting.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/StartGuard)

## Developer lessons

- **Source review risk:** disable could mutate Windows before persistence, and a later “Undo available” label could hide a write failure. Journal replacement/read behavior was not exercised on live settings. Verify at the current ref before changing the code.
- **Safe test:** inject a refused journal write and a damaged journal in a disposable environment. No mutation when recovery cannot be recorded; no pretending unreadable history is empty. Verify restart followed by Undo and compare the actual task/service or startup entry, not just the GUI toast.
