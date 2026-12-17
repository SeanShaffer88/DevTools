# ReadyBoot

Secure Boot state inspection without unsupported assumptions.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/ReadyBoot)

## Developer lessons

- **Inspect before deciding:** UEFI mode, Secure Boot enablement and installed trust databases are separate observations. A Windows media digest or a certificate listed in docs does not prove that a given device trusts the image's boot manager.
- **No silent repair:** use read-only evidence first, with explicit unknown results for missing access. Verify a reversible test fixture before permitting system changes; hold any actual firmware/boot change for separate authorization. Confirm signed-off media on the intended device rather than guessing from a cloud VM.
