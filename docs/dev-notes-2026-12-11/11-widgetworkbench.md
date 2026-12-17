# WidgetWorkbench — developer notes

Date: 2026-12-11.
Repo: SeanShaffer88/WidgetWorkbench, private.
State: complete project pushed to main at `c8cbd59`, read back verified.

## What was built

- A widget set format in JSON.
- A CLI with validate, describe, cost, and export commands.
- A single-file offline HTML editor.
- A `serve` command in the standard library.

## Traps

- Cost figures are model estimates.
- The output labels them as estimates.
- An unlabelled estimate reads as a price.
- There is no native desktop host yet.
- Do not describe the HTML editor as a desktop app.

## Next time

- Label every estimate at the point of output.
- Keep the editor to one file so it works offline.
