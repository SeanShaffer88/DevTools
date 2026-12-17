# Dev Resource Explorer issues 9-13 - lessons

Date: 2026-12-16. Pull request 17.

## Traps

- A detail dialog that pushes a history entry breaks focus return. The popstate render rebuilds the grid and destroys the opener button. Fix: skip the render when only the resource parameter changed.
- A new action row in the detail dialog overflowed at 320 px. Flex rows in dialogs need wrap and a max width on children.
- An old test banned all links to the source repository. New features can mandate such links. Scope the old assertion to the provenance text instead of the whole page.
- WebKit under Playwright needs system libraries on this VM. The install-deps step fixes the launch failure. The failure looks like a test failure at first.
- A pipeline exit code can hide behind a shell pipe. Read the log tail and the exit code from the same run.

## Patterns that worked

- One pure module holds exchange, links, reports, diffs, and sync status. The UI stays thin. Node tests cover the rules without a browser.
- Snapshot diffs group entries by canonical URL and sort entries by a content fingerprint. Order-only changes produce an empty diff.
- A static page holds no workflow evidence. The honest health value is unknown, with a link to the workflow.
