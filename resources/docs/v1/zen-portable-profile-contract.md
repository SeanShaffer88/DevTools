# Zen portable profile contract

Original operational note, observed 2026-11-29. Scope: official Zen Browser
**1.24.3b**, Windows x64, Gecko **160.0.1**. This is interface and diagnostic
knowledge, not a reusable code dependency, browser source fork, or portable
certification. Recheck another release before relying on these findings.

## Verified executable interface

The extracted `core/zen.exe --help` completed with exit code **0** and listed:

```text
--profile <path>   Start with profile at <path>.
--new-instance     Open new instance, not a new window in running instance.
```

Derive an absolute profile path from the launcher's current executable directory
on every launch, for example `Data/Profiles/Default`. Do not persist its drive
letter or use the host profile registry as the portable profile selector.
Pass arguments through the process API with correct Windows quoting.

The matching [Firefox 160.0.1 startup source](https://raw.githubusercontent.com/mozilla-firefox/firefox/FIREFOX_160_0_1_RELEASE/toolkit/xre/nsAppRunner.cpp)
explicitly discards `--no-remote` as unsupported; it handles `--new-instance`.
Do not inherit older portable launch recipes uncritically. `--wait-for-browser`
was absent from this Zen binary's help and was not used by the verified probe.

## Acquisition and identity

The [official release](https://github.com/zen-browser/desktop/releases/tag/1.24.3b)
provided an installer, not a standalone stable Windows ZIP. A MAR update is not
a complete application distribution. Download/extract without executing the
installer; preserve the complete extracted browser tree and upstream notices.

| Artifact | Source and observed SHA256 |
| --- | --- |
| Zen installer | [zen.installer.exe](https://github.com/zen-browser/desktop/releases/download/1.24.3b/zen.installer.exe), `2717edcfcd1a923639ecbcceb9c517f331e8bbe4c80a1cc80620a8c4e3d52f2b` |
| Extractor, reported version 26.04 | [official 7zr.exe](https://www.7-zip.org/a/7zr.exe), `256feca8e274e5da655e2a284fabafd9f554365eb164862089dacd4e8276d282` |
| Extracted x64 zen.exe | `8ead539d07520112345d82233d050f98cae0fbbf1b846d84a778422277f6d6db`; Windows Authenticode inspection reported Valid |

The installer hash matched the release API's recorded asset digest. A hash
establishes identity, not permission, trust, safety or redistribution rights.
The extractor URL is mutable: this hash describes the observed download only.
The signed installer contained an embedded 7z payload; extraction produced a
"Data after archive end" warning and exit code **0**. The installer was not run.

With the project work directory as the current directory, the producing command
was:

```powershell
& '.\work\7zr.exe' x 'work\zen.installer.exe' '-owork\zen-extracted' -y
```

## Actual profile-path probe and limits

The browser was started through `Diagnostics.ProcessStartInfo`, with
`UseShellExecute=false`, against a newly created probe destination:

```text
--headless --new-instance --profile "<probeRoot>\Profile space-é" --screenshot "<probeRoot>\blank.png" about:blank
```

Only that child's APPDATA, LOCALAPPDATA, TEMP and TMP were redirected into the
probe root; `MOZ_CRASHREPORTER_DISABLE=1` was also set. `WaitForExit(45000)`
completed, exit code was **0**, and the screenshot plus `compatibility.ini` and
profile files appeared at the supplied paths. The help probe also redirected
APPDATA/LOCALAPPDATA into the probe root. No host environment settings changed.

Output included `RenderCompositorSWGL failed mapping default framebuffer, no dt`,
an rkv backend warning, and Glean shutdown/value-length warnings. Preserve these
alongside the exit code; do not describe the run as warning-free. This proves a
specific fresh Unicode/space path was accepted on one Windows host. It does not
prove profile persistence, interactive graphics, extension migration, policy
acceptance, USB safety, changed-drive-letter use, accessibility, or zero host
writes. Environment redirection alone cannot establish footprint containment.

## Profile locking and compatibility

The matching [Windows profile-lock implementation](https://raw.githubusercontent.com/mozilla-firefox/firefox/FIREFOX_160_0_1_RELEASE/toolkit/profile/nsProfileLock.cpp)
opens `parent.lock` for read/write with sharing disabled and leaves the file
after unlocking. File existence is not running-browser evidence. A backup must
acquire and hold an exclusive lock handle throughout the copy/archive, exclude
the lockfile, serialize launcher operations, and fail closed on access errors.
Never delete a lockfile to bypass another browser session.

The probe recorded:

```ini
[Compatibility]
LastVersion=1.24.3b_20261118023529/20261118023529
LastOSABI=WINNT_x86_64-msvc
```

The application metadata reported `[App] Version=1.24.3b` and
`BuildID=20261118023529`; `[Gecko] MinVersion/MaxVersion=160.0.1` is a different
version namespace. Compare profile history against the **Zen application
version/build**, never Gecko's version. Preserve `compatibility.ini` and its
other fields. Full-version conservative checks are a launcher policy, not a
claim that Gecko implements them: the matching startup source compares major
versions for its downgrade check. Unknown formats remain Unknown. Never infer
safety by deleting compatibility metadata or adding `--allow-downgrade`.

## Selective transfer boundaries

Read-only inspection of the extracted `browser/omni.ja` found:

- `localization/en-US/browser/aboutLogins.ftl`: Import from a File, Export
  Passwords, and the `passwords.csv` default filename.
- `localization/en-US/browser/migrationWizard.ftl`: Passwords from CSV file and
  Bookmarks from HTML file.

These are packaged UI/source findings, not successful interactive transfers.
Mozilla documents [HTML bookmark import](https://support.mozilla.org/en-US/kb/import-bookmarks-html-file),
[CSV password import](https://support.mozilla.org/en-US/kb/import-login-data-file),
and [password export](https://support.mozilla.org/en-US/kb/export-login-data-firefox).
Prefer the browser's native workflows over merging SQLite or password databases.
Password CSV is plaintext; explain this before use and avoid retaining/logging
its contents. A launcher settings-only transfer should populate a new profile
through an explicit typed preference whitelist and preview, never execute
`user.js` or silently overwrite a destination. These are safety recommendations,
not tested transfer implementations.

## Provenance and license

This original note was authored for the Zen Portable prototype and checked
against controller-produced `upstream-verification.json`,
`cli-behavior-result.json`, captured `zen-help.txt`, actual probe profile metadata,
and the extracted archive entries. Diagnostic evidence remains with that project;
no raw user data or third-party executable is included here. The shell inspections
and archive reads used for this note completed with exit code **0**; browser and
extractor exit codes above come from their recorded runs. USB/device testing and
interactive accessibility qualification were not performed for this note.

This note's original text is licensed under MIT: permission is granted, free of
charge, to any person obtaining a copy to use, copy, modify, merge, publish,
distribute, sublicense, and/or sell copies, provided this notice is retained.
Copyright (c) 2026 Sean Shaffer. THE TEXT IS PROVIDED "AS IS", WITHOUT WARRANTY
OF ANY KIND, EXPRESS OR IMPLIED; AUTHORS ARE NOT LIABLE FOR CLAIMS OR DAMAGES
ARISING FROM ITS USE. Upstream binaries/source/documents retain their own terms;
this grant does not license them or authorize Zen branding/redistribution.
