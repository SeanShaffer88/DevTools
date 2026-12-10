# SceneFit

Auditioning GLB assets without corrupting shortlists.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/SceneFit)

## Developer lessons

- **Persistence fix:** v0.2 refuses malformed shortlist data, backs up last valid bytes before saving, and distinguishes identical relative IDs from different roots. Test two roots, damaged data and a failed backup. Changing selection rapidly should apply only the latest model result.
- **Portable tests:** published Windows x64 includes private Python and Godot with notices, not the private asset library; use original fixtures. Rendered UI, scripted input and extracted packaging passed in that release, not physical input or OS-wide DPI.
- **Release failure:** first tag's draft discovery failed and v0.1.1 checked authenticated, paginated listing. Treat retries as status reads; do not create duplicate drafts or move old tags.
