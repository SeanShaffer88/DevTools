# CrimsonInstall

Upgrade rollback, uninstall identity, and configuration.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/CrimsonInstall)

## Developer lessons

- **Rollback fault:** the v0.11.0 upgrade rollback removed paths it had just replaced without restoring the previous bytes. The v0.12.1 regression covers a later file-open failure and cancellation after an overwrite. Verify previous content as well as the absence of new payload; restoration I/O failures are a separate test and must not be called successful rollback.
- **Uninstall config (v0.15.0 changelog):** the slim installed executable omitted project config and fell back to the template. Bundling config without the payload restores uninstall hooks and project data-folder handling. Test the installed uninstaller, not Setup's own uninstall mode; cover per-user/all-users identity, hooks, retained user data, and refusal to remove unrelated entries.
- **Upgrade gates:** explicitly test downgrade consent in UI and refusal in silent mode without a force flag. Compare the exact packaged install footprint and recovery behavior when replacing this compiler.
