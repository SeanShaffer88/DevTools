# Accessibility And Input Acceptance

- Test meaningful accessible names, visible focus, keyboard traversal/activation, Escape/cancel and focus restoration.
- Do not convey state only with color or sound. Respect scaling, contrast, reduced motion and font choices.
- Verify keyboard, pointer, touch and gamepad only on targets claiming them; record unsupported combinations.
- Expose status/errors through the target accessibility API; keep localized text separate from logic.
- Test text expansion, applicable right-to-left layout, plural forms and locale formats. Do not concatenate translated sentence fragments.
- Record screen reader, OS, DPI, theme and locale with observed results. Static checks or this checklist do not certify accessibility.
