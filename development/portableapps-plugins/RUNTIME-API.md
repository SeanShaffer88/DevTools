# Original Registry and Splash APIs

These independently authored MIT implementations target the calls consumed by
PAL 2.2.9 and Installer 3.9.24 on Windows 10/11. They do not claim complete legacy
plugin compatibility or Windows XP support. Nothing starts on import/DLL load.

## Registry

`registry.c` exports `_KeyExists`, `_Read`, `_Write`, `_DeleteValue`, `_DeleteKey`,
`_DeleteKeyEmpty`, `_MoveValue`, `_MoveKey`, `_SaveKey`, `_RestoreKey`, `_Unload`.
`Registry.nsh` provides the corresponding PAL macros. All use the Unicode x86
NSIS stack contract. Status is `0` for success or `-1` for failure. `_Read` puts
value then type on the caller's stack; an absent value gives two empty strings.
An inaccessible/unrepresentable value gives type `ERROR`, an explanatory string,
and cannot be silently rewritten by PAL's old default-value permission probe.

HKCU/HKLM long and short names are supported in the 32-bit registry view. Hive-root
deletion/mutation is refused. PAL maps HKCR before calling the plugin. String,
expansion-string, newline-delimited multistring, decimal DWORD/big-endian DWORD,
and hexadecimal raw value representations are supported. QWORD is eight raw
bytes represented by sixteen hex digits. Hex can also use spaces/commas between
bytes. `_Read` returns contiguous hex. String data that cannot fit the caller's
stack is rejected rather than truncated; subtree moves copy raw bytes directly.

Moves reject existing destinations and ancestor/descendant/self moves. They
snapshot at most 64 MiB/10,000 keys/64 levels (16 MiB per value), preflight source
access, then copy exact type/data. Source deletion follows a complete copy.
An OS deletion failure triggers source reconstruction before destination cleanup.
If reconstruction itself fails, the destination copy remains as recovery data
and the operation reports failure. No cross-process registry transaction or
concurrent hostile mutation guarantee is made. ACLs are not copied as settings.

`_SaveKey` accepts empty options only. Windows' **native 32-bit `reg.exe`** performs
full standard `.reg` export/import. No Windows executable is saved in DevTools.
It is selected by absolute system directory, never PATH or a shell. Child startup
is suspended until an owned kill-on-close job is assigned; waiting is bounded to
30 seconds. Export writes a new temporary sibling and replaces the destination
only after successful export. Import follows native Windows semantics, which are
not a transaction and may partially apply malformed/untrusted input; use trusted
application-owned settings. No elevation is requested.

Tests create a new `HKCU\Software\DevToolsPluginTest-<pid>-<tick>` subtree, refuse
an existing destination, and remove/check only that owned subtree. If an
AppContainer denies creation, runtime registry verification is reported unavailable
and needs a separately selected owned-subtree test; it is not replaced by a mock.

The separate `host_harness.exe` loads only the two fresh original Registry/Splash
DLLs. Its PowerShell entry point `Invoke-OriginalRuntimeTests.ps1` requires the
three reviewed build SHA-256 values, `-TrustBuiltOriginalPlugins`, and
`-AllowOwnedRegistry`; `-AllowOwnedWindow` separately selects a real window.
The parent atomically claims a new nonce-named HKCU root, captures its actual
owner SID, writes two ownership markers and a local `request.json`, and only then
launches the child. The child checks mode/nonce/owner before loading either DLL,
creates/tests only a new `Fixture` child, and leaves the parent's markers intact.
All live negative registry inputs are also inside that fixture; no actual hive
root is used as a deletion test. Host mode omits the ACL-denial fixture.

The parent finally verifies nonce and captured owner, deletes only that exact
owned root, and checks absence. `-RecoverRequest <request.json>
-AllowOwnedRegistry` retries the same guarded cleanup without DLL execution.
An ownership setup failure or changed marker is reported instead of deleting an
unverified root. Host execution is **not network-denied proof**. Its bounded
runner's `DescendantsTerminated` field means forced cleanup was needed, not a
process-tree census; the receipt labels that distinction explicitly.

## Splash

`splash.cpp` exports `show` and `stop`. The accepted show call is exactly PAL's
`show <duration-ms> 0 0 -1 /L <JPEG-file>`, with a 0–600,000 ms duration.
It decodes an actual JPEG with native WIC (maximum file 16 MiB, dimensions 4096
by 4096), draws a real centered borderless window without stealing focus, and
returns after initialization while a worker services window messages.
`stop /WAIT` joins the configured lifetime; `stop` cancels it. Exports are
serialized; the worker pins its module and releases it with
`FreeLibraryAndExitThread` after window/COM/resource cleanup. DllMain does no work.

Generic legacy fade, transparency, GIF, sound and pointer APIs are not advertised.
Unsupported arguments set NSIS' execution-error flag without leaving stray stack
results. The native harness always checks missing/malformed image and bad-option
paths. Actual window/render/timing checks require
`DEVTOOLS_ALLOW_SPLASH_WINDOW=1`; otherwise GUI behavior remains explicitly unrun.
Its small red JPEG fixture is originally generated through Windows' native WIC
encoder, and its pixel checks are limited to the owned window.

## Primary Interface References

- [NSIS Registry interface](https://nsis.sourceforge.io/Registry_plug-in)
- [RegCopyTree and registry access](https://learn.microsoft.com/en-us/windows/win32/api/winreg/nf-winreg-regcopytreew)
- [Native reg export](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/reg-export)
- [Native reg import and registry view](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/reg-import)
- [WIC native imaging](https://learn.microsoft.com/en-us/windows/win32/wic/-wic-about-windows-imaging-codec)
- [Module pinning](https://learn.microsoft.com/en-us/windows/win32/api/libloaderapi/nf-libloaderapi-getmodulehandleexw)
- [Thread exit and module release](https://learn.microsoft.com/en-us/windows/win32/api/libloaderapi/nf-libloaderapi-freelibraryandexitthread)

Builds, ABI checks, live registry actions, window rendering and installer lifecycle
are separate evidence gates. Successful compilation establishes none of the other
gates by itself.
