# Project developer notes

Start here for lessons from previous work: symptoms, causes, fixes, traps, and checks to repeat. These are engineering handoffs, not release notes or claims about the current version of every project.

The collection covers identifiable build, implementation, packaging, validation, and design-review work. Limited-evidence entries say so. Routine clone/sync operations do not make every checkout a development project; the [repository reconciliation note](tooling/repo-reconciliation-and-github-desktop.md) covers that workflow once. Retired notes are not requests to restart those projects.

## Use and maintain this index

- Read the relevant project note and its canonical source before changing anything. Verify the current branch, exact package or client, and whether a finding was source-only, tested in CI, or tested on the actual device.
- Existing DevTools notes stay in place: this catalog points to them and records later or cross-project follow-up. Canonical release-specific developer notes stay in their own repos. Add the relevant note to the merged release branch before tagging; keep a separate user-facing changelog in plain English.
- Add only evidence others can safely use. Do not commit personal data, raw logs, local absolute paths, screenshots, save files, device IDs, secrets, unpublished binaries, or media that cannot be shared.
- Review evidence from any assistant before copying it. Keep project-specific handoffs in the private ProjectHandbook; link to public verification only when the link itself is safe to share.
- Record the symptom, cause if known, fix, a focused verification step, and what remains unverified. Use the [entry template](template.md) for new work.

## Windows software

| Project or workflow | Start here for |
| --- | --- |
| [ApexSys](windows/apexsys.md) | Native keyboard timing and separation of hardware telemetry from simulation. |
| [AppWrap](windows/appwrap.md) | Installer compiler, installer lifecycle, and PortableApps design. |
| [ArenaDesktop](windows/arenadesktop.md) | Windows shell, WebView2 bridge boundaries, and release tests. |
| [Calcvert](windows/calcvert.md) | Windows build target, panel geometry, and paper tape durability. |
| [CartTrim](windows/carttrim.md) | Offline Windows comparison boards and honest pricing. |
| [CrimsonInstall](windows/crimsoninstall.md) | Upgrade rollback, uninstall identity, and configuration. |
| [CtxDrop](windows/ctxdrop.md) | Context-sensitive file actions, previews, and resumable jobs. |
| [DesktopMayhem](windows/desktopmayhem.md) | Historical Windows performance work; baseline should be recovered before tuning. |
| [DevTextTools](windows/devtexttools.md) | Offline text tool chains, resource boundaries, and CLI/GUI parity. |
| [HashPad](windows/hashpad.md) | Portable workspaces, versioned frontend assets, and privacy. |
| [Hyperspace](windows/hyperspace.md) | Windows screensaver artifact handoff and package identity. |
| [IsoFoundry](windows/isofoundry.md) | Image parser bounds, USB safety, and release labels. |
| [LinkSteady](windows/linksteady.md) | Network stability without hidden machine changes. |
| [ListPad](windows/listpad.md) | WPF empty-state guards, command guards, and the PAF-only release shape. |
| [Meridian](windows/meridian.md) | Product and delivery handoff for an existing desktop project. |
| [Missing Piece](windows/missing-piece.md) | Evidence integrity, revisions, and portable Windows packaging. |
| [MuseDesktop](windows/musedesktop.md) | Local-AI entry points, safe approvals, and settings migration. |
| [PasteAtCursor](windows/pasteatcursor.md) | Same- and cross-volume copy/cut behavior. |
| [PortableUpdateWatcher](windows/portableupdatewatcher.md) | Portable app detection, updater recovery and WPF first run. |
| [Purgeon](windows/purgeon.md) | Cleanup and recovery boundaries for installed applications. |
| [RustUn](windows/rustun.md) | Safe Tauri uninstaller foundation, truthful scan state, and build-evidence limits. |
| [ReadyBoot](windows/readyboot.md) | Secure Boot state inspection without unsupported assumptions. |
| [Sapwood](windows/sapwood.md) | Read-only disk usage, honest storage measurements, and Windows permissions. |
| [SaveFork](windows/savefork.md) | Non-destructive snapshots of local single-player saves. |
| [Sift-File-Manager](windows/sift-file-manager.md) | File-manager integration and installer ownership. |
| [Snipit](windows/snipit.md) | Screenshot capture, native UI, hotkey restoration, and OCR. |
| [StartGuard](windows/startguard.md) | Startup changes, recovery journal, and honest failure reporting. |
| [TermiNote](windows/terminote.md) | Notes storage, theme preview, and reconciling the correct checkout. |
| [Tiny11Builder](windows/tiny11builder.md) | Release workflow build, Inno Setup traps, and tag moves. |
| [TrayClick](windows/trayclick.md) | A migration fixture, not proof of arbitrary installer parity. |
| [VeloEdit](windows/veloedit.md) | Large files, streaming edits, and Windows installer identity. |
| [VideoToFrames](windows/videotoframes.md) | Frame extraction, numbering, and crash-safe output folders. |
| [ytTrayDL](windows/yttraydl.md) | Optional local tools, worktree selection, and portable paths. |

## Games, Android, and Godot

| Project or workflow | Start here for |
| --- | --- |
| [Borebit](games/borebit.md) | Retained game project; no verified bug or package evidence in this pass. |
| [Dustwing](games/dustwing.md) | Small Android exploration prototype and evidence boundaries. |
| [EvoZero](games/evozero.md) | Earlier Android/PC game concept handoff, implementation unverified. |
| [Feelprint](games/feelprint.md) | Video comparison calibration and source-pixel evidence. |
| [FrostVein](games/frostvein.md) | Portrait Android water-collection game; design and starter review only. |
| [Godot-AssetCheck](games/godot-assetcheck.md) | Godot import evidence, bounded preflight and CI. |
| [GodotAssets reference library](games/godotassets-reference-library.md) | Local asset organization and tutorial discovery. |
| [Godot export first-launch checks](games/godot-export-first-launch.md) | Clean-profile menu entry, exported resource values, and package versus device evidence. |
| [Inverse-growth downhill boulder](games/inverse-growth-downhill-boulder.md) | Android prototype planning for a boulder that must fit the finish gate. |
| [LunarFront](games/lunarfront.md) | Android runtime verification patterns captured through DevTools. |
| [Oathbridge](games/oathbridge.md) | Party-defense Android RPG and Godot touch/save checks. |
| [Photo-to-ASCII](games/photo-to-ascii.md) | Local Android photo conversion with a terminal-style animated reveal. |
| [Purr Grid](games/purr-grid.md) | Idle cat-themed game planning; implementation status unverified. |
| [SceneDependencyMap](games/scenedependencymap.md) | Godot dependency visualization and ownership of unused-file claims. |
| [SceneFit](games/scenefit.md) | Auditioning GLB assets without corrupting shortlists. |
| [ShapeTheCurrents](games/shapethecurrents.md) | Git delivery evidence, runtime status not established. |
| [SimAntics](games/simantics.md) | Evidence-based ant-colony simulation on Android. |
| [Splatterline](games/splatterline.md) | Comparable Godot runtime baselines for the auto-battler. |
| [TieredAssetOptimizer](games/tieredassetoptimizer.md) | Godot tier checks, headless gate, and an honest detail-loss metric. |
| [VelveTires](games/velvetires.md) | Quiet browser/portable cruise and sustained runtime checks. |

## World of Warcraft addons

| Project or workflow | Start here for |
| --- | --- |
| [Baggage](wow/baggage.md) | WoW client compatibility and triage. |
| [BuffRadar](wow/buffradar.md) | Secure WoW buff actions, profiles, shared data, and release verification. |
| [DruidActionBarPager](wow/druidactionbarpager.md) | Combat-safe form paging and addon interop. |
| [ForeverPulse](wow/foreverpulse.md) | Solo combat pacing and provenance for local measurements. |
| [ForeverTrack](wow/forevertrack.md) | Gathering reminder behavior across game lifecycle. |
| [LifeTimeStats](wow/lifetimestats.md) | Saved journal records, private data, and offline tests. |
| [Rummage](wow/rummage.md) | Bag snapshots, favorites/markers, and compact settings. |
| [Triage](wow/triage.md) | Offline addon logic checks and real-client limits. |

## Developer tooling and shared workflows

| Project or workflow | Start here for |
| --- | --- |
| [AgentTrail](tooling/agenttrail.md) | Local assistant activity capture and checkpoint rollback. |
| [Android native build evidence](tooling/android-native-build-evidence.md) | Android build-runner diagnostics, Gradle memory limits, and permissive license checks. |
| [aitools](tooling/aitools.md) | Reusable development tools and safe app/asset test defaults. |
| [CalcDex](tooling/calcdex.md) | Repository reconciliation and filesystem fixtures. |
| [crossdep-audit](tooling/crossdep-audit.md) | Dependency scan coverage and cache truthfulness. |
| [Cross-platform telemetry](tooling/cross-platform-telemetry.md) | OS-specific CPU counters, interrupted sessions, and evidence limits. |
| [DevTools](tooling/devtools.md) | Toolkit packaging checks, setup preservation, and evidence boundaries. |
| [FieldVerify](tooling/fieldverify.md) | Recording manual and machine-specific verification. |
| [Game Boy Advance patch validation](tooling/game-boy-advance-patch-validation.md) | User-owned ROM checks, mechanics verification, and patch handoffs. |
| [GateRunner](tooling/gaterunner.md) | Trusted, explicit local quality gates. |
| [HeapTrail validation](tooling/heaptrail-validation.md) | Shared desktop and CLI fixtures, Windows cancellation, and evidence for heap limits. |
| [LensText](tooling/lenstext.md) | Native OCR ABI, model packaging, and executable coverage. |
| [Paradox](tooling/paradox.md) | Record/replay boundaries and private trace contents. |
| [PortableApps cross-project release notes](tooling/portableapps-cross-project-release-notes.md) | Shared compiler and installer verification for downstream projects. |
| [potato-mode](tooling/potato-mode.md) | Resource caps and reliable cross-platform reports. |
| [PublishPilot](tooling/publishpilot.md) | Text publishing preflight and read-back verification. |
| [Repo reconciliation and GitHub Desktop](tooling/repo-reconciliation-and-github-desktop.md) | Safe synchronization of a multi-repo Windows workspace. |
| [Reusable file and asset workflows](tooling/reusable-file-workflows.md) | Contextual extraction, copy-only diagnostics, and versioned hardware-tier preparation. |
| [Snapshotted CLI suite](tooling/snapshotted-cli-suite.md) | Existing local-AI entry points across projects. |
| [TextSwell](tooling/textswell.md) | Deterministic large-file fixtures with explicit disk safety. |
| [TickGauge (BuildBench)](tooling/tickgauge-buildbench.md) | Trustworthy baseline records and calibration with unchanged runs. |

## Historical and retired work

| Project or workflow | Start here for |
| --- | --- |
| [App Remix](history/app-remix.md) | Abandoned Windows command-panel prototype. |
| [BackyardTestLab](history/backyardtestlab.md) | Closed RC-vehicle prototype; preserve lessons without reopening the project. |
| [Retired UI dependencies](history/retired-ui-dependencies.md) | Do not reintroduce TesselGUI or FluentGruv. |
| [Shatterfall and retired game ideas](history/shatterfall-and-retired-game-ideas.md) | Retired concepts kept out of active development. |
