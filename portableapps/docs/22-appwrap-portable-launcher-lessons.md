# 22 — AppWrap v1.3.0: Custom Launcher and Real PAF Lessons

Field notes from `SeanShaffer88/AppWrap`, December 2026. AppWrap ships a
normal Windows installer plus a real PortableApps.com `.paf.exe`. Its
portable launcher is a small Rust executable rather than a PAL-generated
NSIS launcher, because it needs a Windows job object, suspended child
creation, session recovery, and stdio forwarding for CLI/MCP clients.

The official PortableApps.com Installer still builds the `.paf.exe`. The
lessons below are the traps that cost the most time and the checks that
made the release repeatable.

## 1. A resource can exist and still be unreadable

AppWrap's first Windows launcher contained an icon and a `VERSIONINFO`
resource. PE inspection found the expected UTF-16 strings and the fixed
version `1.3.0.0`, but both PowerShell and .NET returned empty
`ProductName` and `FileVersion` values.

The investigation initially chased missing resources, duplicate resource
directories, and linker behavior. A minimal C program compiled with the
same RC file failed the same way, which ruled out the Rust linker. Removing
literal `\0` suffixes from RC strings did not help.

The reliable fix was to include explicit string values as well as the
fixed-info fields:

```rc
1 VERSIONINFO
FILEVERSION 1,3,0,0
PRODUCTVERSION 1,3,0,0
FILEFLAGSMASK 0x3fL
FILEFLAGS 0x0L
FILEOS 0x40004L
FILETYPE 0x1L
BEGIN
    BLOCK "StringFileInfo"
    BEGIN
        BLOCK "040904b0"
        BEGIN
            VALUE "FileDescription", "AppWrap Portable Launcher"
            VALUE "FileVersion", "1.3.0"
            VALUE "InternalName", "AppWrapPortable"
            VALUE "OriginalFilename", "AppWrapPortable.exe"
            VALUE "ProductName", "AppWrap Portable"
            VALUE "ProductVersion", "1.3.0"
        END
    END
    BLOCK "VarFileInfo"
    BEGIN
        VALUE "Translation", 0x409, 1200
    END
END
```

Lesson: validate with the Windows API that release tooling actually uses.
Searching the binary for strings is not proof that `FileVersionInfo` can
read the resource. When a native C build and a Rust build fail identically,
compare the RC output before blaming the application linker.

## 2. Canonical Windows paths often start with `\\?\`

The launcher canonicalizes its package root. On Windows that produces an
extended-length path such as:

```text
\\?\C:\Users\runner\AppData\Local\Temp\AppWrapPortable\Data\...
```

The path was correct, but PowerShell's `Test-Path` handling of `\\?\`
paths made the lifecycle test report that a real log file was missing.
The first assertion was changed to compare normalized paths; the second
assertion then exposed the same provider issue after cleanup.

Use a normalizer in tests that may receive canonical paths:

```powershell
function Get-NormalizedPath([string]$Path) {
    $full = [System.IO.Path]::GetFullPath($Path)
    if ($full.StartsWith('\\?\UNC\', [System.StringComparison]::OrdinalIgnoreCase)) {
        return '\\' + $full.Substring(8)
    }
    if ($full.StartsWith('\\?\', [System.StringComparison]::OrdinalIgnoreCase)) {
        return $full.Substring(4)
    }
    return $full
}
```

Compare normalized paths with `StringComparison.OrdinalIgnoreCase`, and
use `Test-Path -LiteralPath` on the normalized value. Do not "fix" a
correct product path merely to satisfy a test provider quirk.

## 3. Test the process tree, not just the direct child

A portable launcher that waits only for its direct child can leak
WebView2 workers, compiler subprocesses, or helper shells. AppWrap uses a
kill-on-close Windows job object and creates the child suspended so it can
be assigned to the job before any descendant starts.

The lifecycle test simulates a parent that exits while a descendant is
still alive. The first fixture copied `pwsh.exe` into the package as
`AppWrap.exe`; it failed before the behavior under test because the copied
PowerShell host could not initialize. Copying Windows PowerShell and its
config file also proved brittle.

The durable fixture is a tiny native program compiled in CI with `rustc`:

1. The parent fixture starts one copy of itself in `--child` mode.
2. It writes the child PID to a file outside the package.
3. The parent exits while the child sleeps for 60 seconds.
4. The test asserts that the launcher exits, the child PID is gone, and
   package-local temporary state was removed.

Lesson: use a dependency-free native fixture for process-lifecycle tests.
A renamed copy of a large host executable tests the host's deployment
requirements, not the launcher's job-object behavior.

## 4. Redirect every store the application can use

AppWrap's portable environment redirects all of these into the package's
`Data` directory:

- `APPDATA`
- `LOCALAPPDATA`
- `PROGRAMDATA`
- `TEMP` and `TMP`
- `USERPROFILE` and `HOME`
- `WEBVIEW2_USER_DATA_FOLDER`

The launcher also records `APPWRAP_PORTABLE`,
`APPWRAP_PORTABLE_ROOT`, and `PORTABLE_EXECUTABLE_DIR` so the application
can distinguish portable mode without guessing from paths.

Cleanup removes only ephemeral state:

- `Data/Temp`
- `Data/WebView2`
- `Data/AppData/Local/Temp`
- `Data/AppData/Roaming/Temp`

Logs and settings under `Data/AppData/Local/AppWrap` are persistent. A
test should prove both sides: temporary directories disappear and the
run log survives.

## 5. Session recovery needs identity, not just a PID

PID reuse makes a marker containing only `pid=...` unsafe. AppWrap records
the PID, process creation time, and marker creation time. A marker is
considered live only when the process identity still matches and the
process is still running.

A named mutex serializes cleanup. Stale markers are removed on the next
launch, and ephemeral state is cleaned when no active sessions remain.
The cleanup guard repeats the important work on early errors and normal
exit; the job's kill-on-close setting is the final safety net if the
launcher dies abruptly.

## 6. MCP stdio must be tested through the portable launcher

Passing a direct CLI/MCP smoke test does not prove the portable launcher
forwards standard handles correctly. AppWrap's release launcher uses the
Windows GUI subsystem, so the lifecycle test starts it with redirected
stdin/stdout/stderr and runs the same MCP conversation used by the normal
application test.

The launcher passes inherited handles to the suspended child with
`STARTF_USESTDHANDLES` when they are valid. The MCP test covers initialize,
tool discovery, scan, structured errors, key generation, compile, signer
verification, receipt verification, and EOF shutdown.

Lesson: stdio tests belong at the same boundary users invoke. For a
portable app, that boundary is the portable launcher, not only the
embedded application executable.

## 7. Brand the installer in the builder tree and prove the compiled bitmap

The custom AppWrap left-pane image is 328×628. It replaces the official
installer's:

```text
App/installer/PortableApps.comInstaller.bmp
```

inside a temporary copy of the pinned installer tool. The official
installer source is not modified.

After compilation, the check extracts the `.paf.exe` inertly with 7-Zip
and compares the SHA-256 of:

```text
$PLUGINSDIR/modern-wizard.bmp
```

against the custom source bitmap. Byte equality proves the image was
compiled into the installer. Looking for the source bitmap inside the
finished package is the wrong check; the wizard strips branding sources.

## 8. Keep the official tool pinned and inspect it without executing it

AppWrap pins PortableApps.com Installer 3.9.26 and its package SHA-256:

```text
819cf1edd6203255804125849ef2444e431624c42d9d44daff2cb135ba3f26aa
```

The build records the download URL, extracted file count, installer hash,
NSIS version, and original banner hash. Extraction is performed with
7-Zip; the installer bootstrap is not executed merely to inspect it.

The generated `.paf.exe` is also extracted inertly. The packager verifies
required files, `appinfo.ini`, `installer.ini`, icon dimensions, installer
source version, and banner hash before calling the package valid.

## 9. Portable metadata should be minimal and explicit

The PafDev format review removed several AppWrap metadata entries that
added no value:

- `ExtractIcon` and `ExtractName` were removed because the package ships
  the full `appicon.ico` and PNG set.
- `EULAVersion` was removed because no EULA file is shipped.
- Empty `UsesDotNetVersion` and `RequiresPortableApp` keys were removed.
- `BaseAppID=NOT-NEEDED` was added because AppWrap does not expose a
  stable external AppUserModelID.

Omit optional keys when the feature is absent. Empty values and
fallback extraction settings make a package look more configured than it
is and can hide missing assets.

AppWrap v1.3.0 exposed a genuine exception to the PAL-only package
assumption: `appinfo.ini` uses the third-party AppID
`AppWrapPortable-SeanShaffer88`, while the package directory, Start-menu
entry, and custom launcher executable use `AppWrapPortable`. The official
Installer 3.9.26 accepts that Start file and builds the PAF; that proves
package construction only, not Platform discovery or update compatibility.
The shared validator now has `--launcher-mode custom` for metadata/layout
checks. That mode deliberately skips PAL INI validation and does not
certify a custom launcher. Keep PAL as the default route; do not rename a
working custom launcher merely to satisfy PAL-specific checks.

## 10. Prove the real packager before the release tag

Static packaging tests caught metadata and layout mistakes quickly, but
they could not prove that the official installer would accept the tree or
embed the banner. AppWrap therefore ran a temporary Windows workflow that
used the same build, lifecycle, installer preparation, and
`package_release.py` steps as the tag-driven release workflow, but did not
publish.

That run produced and verified both real candidates:

- `AppWrap-v1.3.0-x64-Setup.exe`
- `AppWrap-v1.3.0-x64-Portable.paf.exe`

The local portable ZIP remains useful for inspection, but it is not a
release asset. The published set is exactly the installer and the PAF.

## 11. Release workflow details that are easy to miss

The tag-driven workflow expects a GitHub release to exist before it
uploads assets. Create a draft release for the tag first, then push the
tag. The workflow uploads the two allowed assets, removes any other
asset, appends their SHA-256 hashes to the notes, and publishes the
release.

Temporary diagnostic auto-commits are useful while debugging Windows CI,
but remove them before merging. They obscure the real change history and
can race formatter or inspection workflows. Prefer failure annotations and
uploaded diagnostics for permanent CI.

## 12. Verification status for AppWrap v1.3.0

Verified in Windows CI:

- Rust formatting, library tests, and Clippy
- CLI and MCP stdio workflow
- Portable launcher icon and version metadata
- Portable argument forwarding and environment redirection
- Stale-session recovery and ephemeral cleanup
- Persistent log survival
- Descendant-process termination through the job object
- Official installer download hash and version
- End-to-end Setup and PAF generation
- Setup overlay signature and payload hash
- PAF PE identity and custom compiled banner hash

Still unverified by that pipeline:

- Interactive GUI installation and upgrade of the `.paf.exe` on a clean
  Windows machine
- WebView2 GUI behavior, services, firewall integration, plugins,
  rollback, and update flows under the packaged launcher
- PortableApps Platform discovery/update behavior for the publisher-suffixed
  AppID, short custom Start filename, and AppWrap-specific release asset name
- Authenticode signing; Setup uses an embedded Ed25519 overlay signature
  and the PAF is unsigned

State those limits explicitly. A hash-verified installer is strong proof
of package construction, but it is not the same as an interactive install
and upgrade test.

## Reusable preflight

Before releasing a custom portable launcher plus `.paf.exe`:

1. Build the real PAF on Windows in CI, not only in the release tag job.
2. Read version metadata with `FileVersionInfo`, not string search.
3. Run CLI/MCP through the portable launcher with redirected stdio.
4. Normalize `\\?\` paths in PowerShell assertions.
5. Use a native fixture to prove descendant cleanup.
6. Verify persistent data survives and ephemeral state does not.
7. Pin and hash the official installer; inspect the PAF inertly.
8. Hash the compiled `$PLUGINSDIR/modern-wizard.bmp`.
9. Test Platform discovery and update behavior for the custom AppID/name pair.
10. Preserve `Data` on upgrade and publish no portable ZIP.
11. List interactive and native Windows behaviors that remain unverified.
