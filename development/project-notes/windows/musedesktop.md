# MuseDesktop

Local-AI entry points, safe approvals, and settings migration.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/MuseDesktop)

## Developer lessons

- **Existing record:** [MuseDesktop real-project lessons](../../../knowledge/project-lessons/musedesktop.md) is the detailed workflow, testing and packaging reference.
- **Check what the probe proves:** the v2.6.10 Diagnostics probe does not click or prove that signed-in Muse accepted a dispatch. Use benign recorded fixtures for parsing; keep live signed-in validation separate and never bypass the user's confirmation.
- **Settings:** backup must succeed before import mutates current data. Refuse newer-schema sources without rewriting old settings; verify old profiles bypass first-run setup after migration. The standalone CLI should stay headless; desktop integration is optional and explicit.
- **Release:** test the real silent upgrade and re-launch flow, downgrade refusal without consent, and file hash from the verified release. The older missed-workflow incident is documented in [Calcvert's CI notes](../../../knowledge/project-lessons/calcvert.md#b-ci-traps); inspect the trigger, never equate “no run” with success.
