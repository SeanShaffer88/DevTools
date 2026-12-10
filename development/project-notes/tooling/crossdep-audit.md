# crossdep-audit

Dependency scan coverage and cache truthfulness.

[Project notes index](../README.md)

## Developer lessons

- **Coverage gap (source review):** a failed OSV lookup could be cached as an empty result. Offline, unreachable and fully scanned with no findings must be separate states. Preserve the last valid snapshot without marking the current lookup clean.
- **Release gate:** inject timeout and malformed response, then a success, for the same version. Verify errors and retryability in the JSON/exit status before using the scanner to block or certify publishing.
