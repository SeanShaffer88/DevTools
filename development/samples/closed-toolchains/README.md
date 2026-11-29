# Closed saved toolchain fixtures

Original MIT fixture sources use only the builtin Gradle Java plugin/JDK APIs and
the direct Dart SDK standard library. No repositories, external plugins, pubspec,
package resolution, Flutter launcher, Git, wrapper download, accounts or installs.

```powershell
pwsh -NoProfile -File development/samples/closed-toolchains/Verify.ps1 -WorkRoot C:/Task/new-closed-fixtures -AcquisitionRoot C:/Saved/DevTools/development/acquisitions -AllowHostFallback
```

Use a new external local root whose parent exists. Preparation reuses the saved
acquisition verifier, reconstructs in inventory piece order, checks pinned whole
hashes and notice hashes, validates archive paths/budgets, and extracts all Gradle,
JDK and direct Dart SDK files. The modified Flutter archive is derived source
material; the Flutter framework is not executed. SDK binaries/archives remain
private under the disposable root, alongside upstream licenses/legal notices.
Original fixtures are covered by [MIT](../LICENSE); upstream SDKs retain their
own licenses (Gradle Apache 2.0, JDK GPL with Classpath Exception, Dart BSD terms).
Hashes establish identity, not independent trust or redistribution permission.

The native zero-capability AppContainer runner executes actual version/help,
analytics opt-out, builds and artifact controls first. It records token/capability,
actual exit codes, raw output, job cleanup, ACL/profile/shadow cleanup. Deliberate
failure controls require marker plus actual exit 1; a crash is never a passing
negative control. Runtime flags are checked before project configuration is copied.

`-AllowHostFallback` explicitly permits separate bounded host processes when the
recorded AppContainer operation fails. Host results set `networkDenied=false`:
this is no OS network-denial guarantee. They use the existing kill-on-close job
runner, a clean environment, owned home/config/cache/temp, time/output bounds,
Gradle `--offline --no-daemon`, no repositories or automatic JDK provisioning,
and direct Dart commands without pub. No container capability/host ACL/network
exception is added. Single-use Gradle daemon descendants are job-bounded.

Retain `preparation.json`, `verification.json`, requests, raw results/logs and
artifact hashes as evidence. A failed prerequisite stops the run and leaves its
receipt. Disposable files remain for review; remove only the explicitly selected
owned root after review. Existing roots/results are refused. No installation/global environment/device changes are requested; owned home/cache/temp
are configured. Host/vendor writes outside these paths were not independently audited.

Scope is dependency-free Java JAR consumption and Dart VM/self-contained Windows
AOT consumption only. It does not qualify AGP, Android, Maven graphs, Flutter,
pub packages, arbitrary plugins or general SDK readiness.

API sources: actual pinned gradle.bat/default launcher JAR and runtime help;
[Gradle daemon](https://docs.gradle.org/current/userguide/gradle_daemon.html),
[Gradle Java toolchains](https://docs.gradle.org/current/userguide/toolchains.html),
[Dart compile](https://dart.dev/tools/dart-compile).
Current Gradle docs retrieved as 9.9.3; actual saved 9.9.2 help is authority here.
