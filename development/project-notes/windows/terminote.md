# TermiNote

Notes storage, theme preview, and reconciling the correct checkout.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/TermiNote)

## Developer lessons

- v0.9.0 surfaces failed native invocations instead of leaving the UI stuck; v0.9.1 stops a closed-Settings effect from canceling the active first-launch theme preview. Verify a temporary preview can change and cancel, then confirm the saved theme persists across restart. Exercise save rejection and a close with pending changes.
- There was more than one local checkout during reconciliation. Compare remote, branch and worktree before choosing a build or writing; don't replace an older dirty checkout with a newer clean one merely because their folders sound alike.
