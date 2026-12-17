# DevTextTools

Offline text tool chains, resource boundaries, and CLI/GUI parity.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/DevTextTools)

## Developer lessons

- v0.8.1 uses ordered headless tool chains, previews matching files and writes replacements to fresh copies. Keep the same implementation for GUI, CLI and local AI. Use malformed input, no matches, rollback/cancel and collision fixtures.
- Do not give plugin or CLI integrations blanket filesystem access. A targeted preview and an explicitly passed file are different permissions; avoid logging or sharing pasted user data.
