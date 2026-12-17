# LinkSteady

Network stability without hidden machine changes.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/LinkSteady)

## Developer lessons

- **Behavior boundary:** v0.10.0 removed automatic DNS switching. The old path warranted checking whether settings were left on the correct adapter. Do not assume Pause or updating restores a prior adapter change, and do not change the user's live network as a test.
- **Before release:** verify persistence of explicit startup choice under normal and silent install. On isolated Windows, exercise multiple adapters and check before/after state with the exact build when relevant. List source checks separately from actual changes.
