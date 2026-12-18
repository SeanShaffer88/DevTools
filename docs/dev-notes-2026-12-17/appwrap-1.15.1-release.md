# AppWrap 1.15.1 close-out

- [PR #123](https://github.com/SeanShaffer88/AppWrap/pull/123) merged to main. The [release](https://github.com/SeanShaffer88/AppWrap/releases/tag/v1.15.1) tag points to tested source d84416476fcc5ee656acf33a65cdeb85d806a8e1.
- [Staging run 50207674778](https://github.com/SeanShaffer88/AppWrap/actions/runs/50207674778) supplied the exact published MSI, PortableApps installer and Sample. The public downloads matched their tested SHA-256 values.
- Windows 11 x64: MSI upgrade and removal retained both user fixtures. PortableApps upgrade, folder move, and clean exit passed. Sample refused a wrong key and accepted the reviewed key in simulation. Ribbon passed install, cancel and uninstall but remains a preview.
- The portable fix retries transient Windows file locks only in the existing disposable cache folders. A lasting lock stays visible as pending cleanup. The existing regression tests are in the [AppWrap portable launcher](https://github.com/SeanShaffer88/AppWrap/blob/d84416476fcc5ee656acf33a65cdeb85d806a8e1/crates/portable-launcher/src/main.rs).
- The per-user ChatJimmy Tray pilot migrated and preserved its settings and history. Uninstall left legacy sign-in and Start Menu entries. [AppWrap #125](https://github.com/SeanShaffer88/AppWrap/pull/125) warns without deleting inherited entries. The [isolated registry probe](https://github.com/SeanShaffer88/aitools/pull/84) shows why a transaction alone does not guard against a concurrent edit. No production compiler change.

## AppWrap 1.15.2 follow-up

[AppWrap 1.15.2](https://github.com/SeanShaffer88/AppWrap/releases/tag/v1.15.2) publishes the tested staging bytes. The Windows guest passed MSI upgrade/removal, PortableApps upgrade/relocation, and the signed Sample dry run. The [registry probe](https://github.com/SeanShaffer88/aitools/pull/84) explains why AppWrap warns about inherited sign-in entries instead of guessing ownership. ChatJimmy Tray remains on CrimsonInstall.
