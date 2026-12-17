# Crashes And Disposable Installer Tests

Original operational note, version 1. Export-CrashDiagnostics.ps1 targets one explicitly selected process owned by the current user. Bundles retain selected module/build information and optional explicit logs. Binary dumps may contain private application memory; text redaction cannot sanitize a dump. No global WER configuration is required.

New-InstallerTestLab.ps1 generates a Windows Sandbox configuration and lifecycle assertions. Generation is not a completed installation/upgrade test. Review the lab, prerequisites and result mapping before explicitly opening it. Keep installer input read-only and networking disabled. Validate process closure, version upgrades, preserved settings, shortcuts/startup preferences, uninstall and remnant assertions in the guest. Never run the guest installer commands on the host.

Official pointers: https://learn.microsoft.com/en-us/windows/win32/api/minidumpapiset/nf-minidumpapiset-minidumpwritedump ; https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file . VM execution remains unperformed unless separately recorded.

## Custom install folders

Test a custom folder separately from the standard folder. A user can keep a
project beside the program files. Do not let a test use that folder as proof
that every file in it belongs to the installer.

1. In a clean Windows guest, install each supported older release. Add one
   test file inside the custom folder and one in the usual data folder.
   Record both SHA-256 values, the old executable hash, and the Installed
   Apps entry. Use verified release files and record the Windows version.
2. Run the candidate's refusal path before migration. Check that both files,
   the old program, and its entry stay unchanged. Check that Setup does not
   leave a second copy at the standard location.
3. Test the documented migration without a force option. If it moves the
   old program aside, verify that it moves only the files and entry it can
   identify. Check that preview makes no changes and that a mismatch stops
   the operation.
4. Install the exact candidate. Verify both data hashes. If rollback
   requires removal of the new version, check that Restore refuses to run
   while the new version is active. Remove the new version with data
   retained, then verify that Restore puts back the old program and entry.
5. Record each scope and folder that you tested. A standard-folder pass does
   not prove a custom-folder upgrade. A copied fixture does not prove
   Windows Settings, registry, or supported Windows versions.

[AppWrap's reversible migration draft](https://github.com/SeanShaffer88/AppWrap/pull/117)
is a worked example. Its Windows 11 current-user proof does not qualify
another app, release, or installation scope.

## Uninstaller files after removal

1. Use a normal user in the disposable Windows guest. Select **Uninstall**
   in Windows Settings. Check quiet removal in a separate test.
2. After the uninstaller exits, check that the app entry and process are
   gone. Check the program folder for each file the installer owns. If
   **Uninstall.exe** stays, record its hash and whether a restart is pending.
   Do not delete the file to make the test pass.
3. Compare the settings and test-file hashes with the values you recorded
   before removal. Keep files the installer did not create.
4. If the app changes a Windows setting, test removal after an interruption.
   Verify the setting returns to its prior value, including an absent value.
   Record a restart check separately. It does not prove removal without a
   restart.

A working Windows Settings entry is not proof that removal is complete.
Microsoft limits the delayed deletion option of
[MoveFileExW](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-movefileexw)
to administrator or LocalSystem contexts. Do not request elevation only to
hide this failure. This check came from a Windows 11 x64 per-user Installer
qualification. It does not qualify another package.
