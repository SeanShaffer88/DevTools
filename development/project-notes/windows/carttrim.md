# CartTrim

Offline Windows comparison boards and honest pricing.

[Project notes index](../README.md)

## Developer lessons

- **Ranking rule:** a price is complete only once required shipping is known. Compare like variants and condition; $99 complete beats $89 + $15, while unknown shipping stays unranked. Do not equate manual offers with live retailer integration.
- **Regression setup:** qualify save/reopen, draft/import, safe delete/restore and rotating a portrait layout. The v0.6.0 handoff recorded 32 CLI checks, not final physical-touch, screen-reader, mixed-DPI or live retailer access.
- **Packaging and UX:** protect current user boards with disposable fixture files. Avoid foreground app/browser testing on an active user desktop; use explicitly selected offscreen/hosted Windows checks.
