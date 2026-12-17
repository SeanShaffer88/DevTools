# Sapwood

Read-only disk usage, honest storage measurements, and Windows permissions.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/Sapwood)

## Developer lessons

- **Measurement boundary:** PowerShell reports logical bytes, not per-file allocated bytes. The project documents allocated size as unavailable in the managed PowerShell edition. Do not infer storage reclaimed from logical size.
- **Evidence boundary:** earlier PR #3 Windows checks covered PowerShell and Python suites but skipped symlink fixtures and a certificate-policy dialog; Rust workflow checks passed independently. Neither proves the exact installed package. Test UNC and reparse points in a permitted disposable workspace, and keep cleanup outside this read-only scanner.
