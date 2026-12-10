# FieldVerify

Recording manual and machine-specific verification.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/FieldVerify)

## Developer lessons

- **Avoid treating evidence as an assertion:** a checklist can combine commands, files and manually answered prompts; a skipped prompt or unavailable capability is unknown, not pass. Include exact artifact identity and environment with the result.
- **Check scope and share carefully:** run reviewed commands only, use known fixture data, retain original shell exit/timeout state, and inspect report/log content before packaging it. Verify extracted evidence locally instead of trusting an unrelated test run.
