# Reconciling unordered resource events in WoW addons

Original operational guidance retained after the ForeverPulse audit and fix verification on 2026-12-03.

## Provenance and scope

Original project: [ForeverPulse](https://github.com/SeanShaffer88/ForeverPulse). Initial audited revision: `a12901326039e53c10d3773f835e5a429cf9e37f` (v1.1.0). The audited implementation is in `ForeverPulse/Core.lua`; the original repository carries an MIT license. This note is newly authored operational guidance, not copied third-party implementation.

The project declares WoW Forever build 1.60.1.71139, Interface 16001. Event-order examples below are constructed scenarios. They establish accounting requirements without claiming that every sequence occurs in that client.

Verified fix branch content on 2026-12-03: [ForeverPulse PR #1](https://github.com/SeanShaffer88/ForeverPulse/pull/1), source commit [`24400a5258a4db8d24dfb4755984704d812ef8cc`](https://github.com/SeanShaffer88/ForeverPulse/commit/24400a5258a4db8d24dfb4755984704d812ef8cc); developer verification document committed as [`fe1c626abfbf451fddf548de82efa9dc3768a613`](https://github.com/SeanShaffer88/ForeverPulse/commit/fe1c626abfbf451fddf548de82efa9dc3768a613). Canonical regression files: `tests/regression.lua` and `tests/run.cjs`; parser/runtime pins and complete dependency identities are in `package.json` and `package-lock.json`. The application ships no Node dependency. Developer evidence and client limits live in docs/VERIFICATION.md.

## Residual credits after reconciliation

A successful spell event may precede or follow its corresponding power change. If a declared 100-mana cost has already matched an observed loss of 100, enqueue no future credit. If it matches only 40, enqueue the remaining 60. Enqueuing the full declared cost after matching can swallow a later independent drain.

Regression: observe loss 100, then its cost-100 spell, then independent loss 50. The session must record 150. Include the opposite event order and partial matches as controls. The matching window and credit expiry are explicit application policies, not universal WoW timing guarantees.

## Observation time and delayed attribution

Record the timestamp relevant to five-second-rule timing when the spend is observed. A later callback may decide which counter receives the amount; callback execution time must not replace the observation timestamp or erase the intervening interval.

Keep independently buffered losses as separate entries with their own remaining amounts and timestamps. A newer loss must not postpone or relabel an older loss. Session completion drains pending amounts before persistence, and stale callbacks must check session identity before changing state.

Avoid registering one spend twice. In ForeverPulse's selected convention, a raw loss first consumes future cost credits. Only the unmatched part creates a new FSR timestamp. A positive-cost cast creates an FSR timestamp only if no earlier loss matched it; partial earlier matches retain their observed timing. Consuming a future credit creates no additional FSR interval. This is the project's accounting convention, not measured client timing.

Regressions: loss at 1s, delayed attribution at 1.4s, finish at 6s yields 5s inside FSR. Finish at 1.2s before attribution yields 0.2s. Also cover distinct losses, partially matched costs, callback after reset, and callback after a new session starts.

## Membership changes are session boundaries

A solo-only tracker must enforce membership throughout a session. Checking only when combat begins permits grouped activity to enter a solo record.

ForeverPulse's selected policy saves the solo prefix on group entry and stops grouped accounting. Leaving a group during combat starts a fresh session using current mana as baseline. A roster event handles prompt transitions; accounting guards protect against event-order gaps. Repeated transitions must not double-save, and combat-end processing must not restart a session.

## Verification layers

- A Lua 5.1 syntax parser can reject syntax outside that grammar; it does not execute the addon or establish native client API availability.
- Deterministic Lua 5.3 mocks can verify the exercised generic accounting and UI-adapter contracts. They do not replace a matching Lua runtime or actual client execution.
- TOC/load-graph checks establish structure and declared Interface identity only.
- Native mouse resizing, real event signatures/order, taint, protected execution, accessibility, and measured performance require separate client evidence.

## Observed verification

Run from the ForeverPulse repository with Node 22 or newer:

```powershell
npm ci --ignore-scripts --no-audit --no-fund
npm test
$toolkitPath = '<path-to-DevTools>'
$addonPath = Join-Path (Get-Location) 'ForeverPulse'
& (Join-Path $toolkitPath 'Test-WowAddon.ps1') -AddonPath $addonPath -InterfaceVersion 16001 -Json
```

- Clean dependency installation exited 0. `luaparse` 0.3.1 parsed all three addon files with Lua 5.1 grammar. This is grammar checking, not matching-interpreter syntax execution.
- `fengari` 0.1.5 executed 34 passing semantic/frame-mock assertions; `npm test` exited 0. Cases cover both resource event orders, independent and same-timestamp losses, partial cost matching, FSR completion before attribution, stale timers, group entry/exit, 47-spell pagination, noncumulative export font scaling, restored size bounds and resizing lifecycle.
- The same regression suite against unchanged audited revision `a12901326039e53c10d3773f835e5a429cf9e37f`, exported into an independent directory, exited 1 at the reversed-order case: expected mana spent 150, actual 100. The normal-order control passed first.
- The Interface 16001 TOC/load graph helper returned valid with no findings and exited 0. Its Lua/API/runtime checks explicitly remained NotPerformed. `git diff --check` exited 0.

The runner checks Fengari's `luaL_dofile` result directly and returns nonzero on Lua errors. Do not assume a CLI process's exit status proves its Lua assertions passed: validate the error path using a known negative baseline.

The approved Lua 5.1.5 executable was absent during this verification, and no exact client Lua/API profile was resolved. No live-client, native resizing, real event ordering, taint, accessibility or performance qualification occurred. Current Forever branch API declarations were reviewed separately; those declarations do not certify the exact documented client build. Five development dependency components were inventoried without an online advisory audit; no clean security-advisory claim is made.

## Resilient analytics and local offline review — 2026-12-03

The expanded ForeverPulse release adds lessons beyond the historical reconciliation checks above. Source: [ForeverPulse PR #4](https://github.com/SeanShaffer88/ForeverPulse/pull/4), reviewed source [`105fbb4f826bece4b254192f0107efb159facf3b`](https://github.com/SeanShaffer88/ForeverPulse/commit/105fbb4f826bece4b254192f0107efb159facf3b); implementation and evidence entrypoints are `ForeverPulse/Safety.lua`, `Analytics.lua`, `Core.lua`, `tests/core-analysis.lua`, `tests/offline/` and `docs/VERIFICATION.md`. Published [ForeverPulse v1.2.0-beta.1](https://github.com/SeanShaffer88/ForeverPulse/releases/tag/v1.2.0-beta.1) resolves to merged source [`9795bef3ec25cbb5bba3933be660fb724d2c57aa`](https://github.com/SeanShaffer88/ForeverPulse/commit/9795bef3ec25cbb5bba3933be660fb724d2c57aa). These are original operational notes; no runtime code, private capture, character data or third-party implementation is copied.

### Player-owned values still need restriction checks

On the exercised Forever 1.60.1.71139 / Interface 16001 client, the controller observed `issecretvalue(UnitPower("player", 0))` returning true outside combat. This is a narrow runtime observation, not a promise that every player power read is always secret. Player ownership and out-of-combat status are not permission checks.

A successful protected call only establishes that the call returned. Before arithmetic, ordering, formatting, serialization or using a result as a table key, establish that both the value and any containing table are readable using the exact client's available restriction predicates. Then validate the expected type, finite bounds and domain constraints. A missing or failing predicate must leave the observation unavailable; a mock that omits predicates must not silently approve data. Never stringify a raw exception to make diagnostics: keep bounded operation/reason codes and counters.

Keep API access, forecasting, persistence, UI and export at explicit operation boundaries. Publish freshly sanitized snapshots rather than mutable internal tracking tables. Unknown costs remain unknown, not free casts. Failed or restricted reads interrupt continuity and invalidate forecasts/alerts; they must not poison a successful-value cache or leave a stale alert active. Error containment reduces disruption, but does not establish an error-free addon.

### Coalesce one-shot work across context resets

Generation checks stop a stale callback from mutating a replacement session, but do not stop its timer from existing. If every reset clears a scheduling flag and arms another uncancellable one-shot timer, rapid resets can accumulate callbacks even though each callback later declines to act.

Separate logical context identity from ownership of already scheduled work. Keep at most one pending callback for each required job, coalesce updates into the current due time/state, and release scheduling ownership when that callback actually fires or scheduling fails. The callback must re-read the current context and guarded clock, then either finish or arrange the next bounded wake-up. Context resets clear logical queues without pretending an existing callback was cancelled. Stop when no work remains; this is not a perpetual idle ticker.

Use deterministic scenarios with repeated reset/group transitions before any timer fires. Assert the outstanding callback count as well as unchanged old-session accounting. Also cover scheduling failure, a missing timer API, a clock jump and a callback that fires after all logical work disappears. Such mocks establish a bound under their adapter; they do not measure live frame cost.

### Include eligible zero-change time in recovery rates

Regeneration can arrive in discrete ticks. Dividing each positive change by only the interval immediately preceding that change discards the waiting time between ticks and produces an optimistic recovery estimate. For a constructed example, a 20-mana increase after two eligible seconds is 10 mana/second, even if the final sampling interval was only half a second.

Carry eligible zero-change elapsed time into the denominator of the next accepted gain. Reset that accumulation on spending, capacity changes, continuity gaps or other invalidating contexts; do not count time spent at full mana as measured regeneration opportunity. Bound the window and reject unexplained large jumps under an explicit application policy. If recovery stops arriving, suppress or dilute the estimate using elapsed coverage rather than reusing an old positive-only rate indefinitely. Preserve observation windows and sample counts, and label empirical ranges as observed variation rather than probability intervals.

### Treat local exports as untrusted imports

A local-only browser page still parses untrusted player-supplied data. Validate byte size before parsing, then bound nesting, sessions, total events, per-session events, strings and numeric domains. Enforce exact keys, enums, ordering and declared partial quality before atomically replacing the existing view. Reject executable SavedVariables imports; render labels through literal DOM text, never HTML or code. Clear every dependent chart, statistic and explanatory label when a valid empty recording replaces a previous session.

CSV quoting does not prevent spreadsheet formulas. For textual cells beginning with formula-significant characters, apply a declared neutralization policy before ordinary CSV escaping. Keep validated numeric negative deltas numeric rather than corrupting them as dangerous text. Test hostile labels, formula-like text, ordinary negative numbers, invalid-import atomicity, empty imports and the actual downloaded bytes. Run offline review without HTTP dependencies; no-network checks must observe the shipped HTML rather than a separate test implementation.

### Keep stat inference conditional on controlled measurements

Mana/cast recordings do not identify damage or causal stat weights. A paired dummy benchmark must declare its objective, matching build/target/rotation/buffs and duration rule, and exactly one changed stat. Require repeated complete baseline/variant pairs; the ForeverPulse policy uses at least three per stat. For a mana-efficiency objective, hold the spell mix and cadence fixed explicitly. A manual DPS objective requires independently measured damage. The tool cannot establish that a player's declarations are true or recover undeclared confounders.

A paired finite difference is `(variant objective - baseline objective) / (variant stat - baseline stat)`. A median with a min/max empirical range describes those pairs; it is not a confidence interval or a universal weight. Candidate gear scores inherit the measured context, linearity assumptions, supplied candidates and explicit treatment of procs/set effects. Report excluded effects, slot/uniqueness constraints, search bounds and cancellation. A capped search reports best found with incomplete search, not optimal equipment.

### Expanded verification limits

The final controller verification reported 254 passing Lua semantic/frame assertions (94 regression, 82 Core/analytics, 78 UI), 13 offline domain cases, nine headless-browser checks and five Lua 5.1 grammar checks. An actual addon JSON export round-tripped through the shipped offline importer with one session and three detailed events. The final package verified 22 files against exact Git blobs; the extracted package passed the same 254 semantic/frame assertions, 13 offline cases, five grammar checks and nine browser checks. All three downloaded release assets matched their approved local bytes. These are source/package checks, not native encounter-performance measurements. Lua grammar parsing used the 5.1 grammar; Fengari execution remains Lua 5.3 mocks with an explicit `unpack` compatibility alias. The alias belongs in the harness, not target addon code. Browser checks exercise the standalone deliverable, including literal labels, import atomicity, downloads, constrained search and no HTTP requests.

On the actual build 71139 client, player mana remained secret outside combat; the outlook correctly paused and no readable-mana forecast was qualified. Analysis, Spells, Alerts, diagnostics and JSON export opened. An invalid 75% reserve / 80% readiness edit was rejected. Minimum-size Font 18 layout and actual mouse resizing passed the exercised native checks. This evidence does not qualify readable-mana forecasting accuracy, populated real encounters, real group transitions, combat taint, accessibility or intense-combat performance. Read the final source project's verification record for exact commands, exit codes and artifact revision before carrying these results into a later release. The earlier 34-assertion results above remain historical evidence for their pinned revision.

## Cast-first capability provenance and portable review — 2026-12-03

Follow-up to the published 1.2.0 lessons above, prepared from [ForeverPulse PR #5](https://github.com/SeanShaffer88/ForeverPulse/pull/5), reviewed immutable head [`3a8606763532f4a56af0b74e1825f0612f1286d1`](https://github.com/SeanShaffer88/ForeverPulse/commit/3a8606763532f4a56af0b74e1825f0612f1286d1). Its source project owns the version-2 schema, shared inert cadence fixtures and final verification record. Candidate tests are recorded below; ForeverPulse PR #5 merged as [`b0da3a21fad56fc0e112ac18d371e4dd806f6cb2`](https://github.com/SeanShaffer88/ForeverPulse/commit/b0da3a21fad56fc0e112ac18d371e4dd806f6cb2) after its CI passed. A fresh natural fight and release reconciliation remain pending. No 1.3 release publication is claimed. This section is original reusable guidance, not copied implementation or player data.

### Separate evidence by dimension

A resource failure must not erase an independently readable cast. Keep explicit cast, cost, mana and FSR capability states such as complete, partial, unavailable and legacy; those states qualify distinct evidence. A readable player token with an unreadable spell ID can support one anonymous cast, not a fabricated ID or cost. An unreadable unit token cannot establish player attribution. Missing cost or name alone does not interrupt an otherwise intact cast chain. Same-time observed successes remain separate casts; do not invent deduplication or divide by their zero interval.

Define continuity gaps by scope: resource-only failure interrupts resource continuity, while cast, clock, context and missing-detail gaps interrupt the affected cast chain. Coalesce repeated failure transitions by scope/state/reason rather than appending an identical gap for every restricted event. A later valid resource sample establishes a fresh baseline; it cannot reconstruct missing history or upgrade earlier coverage to complete. Preserve old records and unrelated settings; lack of provenance is a legacy view, not permission to erase values or assume complete coverage.

Aggregate count and sampled interval coverage have different denominators. A full-fight cast rate uses observed aggregate count × 60 / full recorded fight duration, including periods without readable mana. Median/longest intervals use only intact recorded cast chains and include legitimate zero intervals. Missing detail can leave interval statistics partial even when an aggregate count is retained. Live cadence belongs only to the current fight; no active fight produces fresh empty cadence, while selected historical review is labelled explicitly.

### Carry uncertainty through every presentation boundary

Known spell cost is declared API evidence, not measured resource spending. Keep its qualified subtotal separate from actual resource observations; never use base cost ×cast count or an old field named actualSpent as a presentation fallback. A partial subtotal is a lower bound when costs are missing. A readable zero cost remains a known zero; unknown cost remains unknown.

Version a schema change when nullability and provenance change. New exports can use nullable resource summaries and per-capability states while an older strict schema remains separately accepted as legacy/unqualified input. Validate each version's exact keys rather than silently accepting mixtures. Preserve null through JSON, imports, displays, CSV and derived calculations. Only complete resource coverage supports full-duration resource rates or FSR percentage; partial amounts are observed-only subtotals. Source damage, causal attribution and complete resource coverage cannot be inferred from declared costs.

Cross-field validation matters as much as type validation: recorded unknown-cost casts cannot exceed the summary's unknown-cost count, unavailable capability cannot grant plotted measured FSR coverage, and resource-derived benchmark inputs must reject missing/incomplete required evidence. Raw event retention and permission to present a verified measurement are separate concerns. A permissive chart or tooltip can undo truthful serialization.

### Share inert fixtures across language boundaries

Keep one bounded fixture set of ordinary JSON inputs and expected cadence results for both Lua and browser implementations. Cover casts-only null resources, mana-only versus cast-chain gaps, anonymous casts, equal-time casts, zero duration, legacy records and overflow. Matching implementations need not share literal runtime source, but they must agree on semantics. JSON null maps to absent/nil Lua values; the harness must preserve that meaning instead of supplying zeros.

Execute the real addon helper and the actual standalone HTML engine, including a source override that consumes the extracted release files. Do not test a duplicate implementation or let a package check silently load the checkout's HTML. Count repeated execution honestly: the current harness executes GUI assertions in both the combined regression and isolated GUI suites, so its total is executed assertions, not unique test cases.

### Candidate evidence and limits

Controller-recorded candidate evidence: 554 executed Lua semantic/frame assertions (161 combined regression, 226 Core/analytics, 145 GUI and 22 isolated presentation/keyboard), 20 offline domain cases, six Lua 5.1 grammar checks and 15 headless-browser checks. Two actual-exporter/standalone-importer synthetic cases also passed 42 round-trip assertions. These establish the exercised synthetic contracts. Scoped build 71139 native UI checks observed minimum 560×390/Font 18 views, stock-button hover/disabled text, local Tab/Shift+Tab/Enter/Escape behavior, native close/export controls and preserved historical records with nullable legacy resources. User settings were restored. A new natural fight after deployment is still pending; these UI observations do not qualify new event capture, readable-mana forecast accuracy, real group transitions, taint, accessibility or intense-combat performance. The earlier published 1.2.0 results and native observations remain scoped to that prior revision. No raw user log, screenshot, game art, runtime implementation or dependency is copied into this library.

## Measurement context survives derivation — 2026-12-03

A benchmark's context is part of its evidence, not just an input-form label. Preserve original measurement build, target, rotation, buffs, stat inputs, objective and capability quality through derived weights, export/import and candidate gear scenarios. Keep export-time client identity separate: exporting an old recording on a newer client cannot establish the build that produced it. Keep unknown context unknown and require an explicit schema evolution path when adding fields to a strict interchange format.

This is an original design recommendation from inspecting published [ForeverPulse 1.3.0-beta.1 source](https://github.com/SeanShaffer88/ForeverPulse/tree/8aa454faff263048b56f1193ba114d736f3a40e7). Its local tool already requires matching manual benchmark conditions and repeated pairs; the new opportunity is carrying the complete original context into derived results. These notes do not claim the proposed snapshot or context-preserving export is implemented.

If automatic context is later added, validate availability independently for class/level, specialization, equipment, selected stat totals and relevant buffs. Restricted current mana does not establish that all static stats are unreadable; a readable stat likewise cannot reconstruct missing mana observations. Prefer an explicitly fresh cache at measurement start, invalidate it on verified relevant events and coalesce refresh work. Avoid expensive per-cast inspection. Preserve manual declarations and expose unavailable/stale dimensions. Test complete-context round trips, incompatible contexts and stale-cache rejection before claiming comparable results.

Bounded primary references inspected on 2026-12-03:

| Source | Useful reference | Compatibility and reuse limit |
|---|---|---|
| [SinStats](https://www.curseforge.com/wow/addons/sinstats) | Target-aware modular stats illustrate context-dependent values. | Author lists a Forever flavor; exact build 71139 was not tested. All Rights Reserved; no code/formula copying. |
| [CharacterStatsClassic pinned core](https://github.com/getov/CharacterStatsClassic/blob/9cc46e7cf607d8afec682355677daf3dd2067d99/CharacterStatsClassicCore.lua) | Event/visibility gating and one-frame queued refresh that clears its handler. | Author-linked Classic/TBC reference, not verified Forever behavior. Page says All Rights Reserved; no separate source license established. Audit event payloads for the actual client. |
| [SwiftStats](https://www.curseforge.com/wow/addons/swiftstats) | Compact configurable secondary-stat display. | Retail listing, no Forever evidence. Page labels MIT; no code imported. |
| [Recommended Stats pinned README](https://github.com/VaughanT31/recommendedstats/blob/e51f7e7df2825916d6f6a765c69fe5fae842d9b8/README.md) | Sample/freshness/context and fallback provenance for externally sampled recommendations. | MIT; matrix says Forever coming soon. Population associations are not causal local weights; external services need not be adopted. |
| [StatBlock_MeleeStats](https://www.curseforge.com/wow/addons/stat-block_melee-stats) | Separates a stat producer from DataBroker presentation. | Historical Retail 8.0.1 listing; All Rights Reserved; implementation and Forever behavior unverified. |
| [ExtendedCharacterStats pinned source](https://github.com/BreakBB/ExtendedCharacterStats/tree/c48ccf8cab7ef4171209aa49fcdf49b07e83600c) | Missing character-pane stat categories and a Classic-oriented source reference. | MIT; Forever support/exact-client behavior not established. Source reference only, no code copied or executed. |
| [DejaClassicStats](https://www.curseforge.com/wow/addons/dejaclassicstats) | Expanded character-pane categories and gear information; companion dashboard reference. | All Rights Reserved; author states Forever support is coming. No current Forever execution or author source repository established. |
| [Lixard CharacterStats pinned source](https://github.com/lixard-wow/CharacterStats/tree/ac709c0953cbb129d4246b90091fa48ec93bab50) | TOC includes Interface 16001; compatibility code distinguishes flavor/capability availability. | MIT source reference, not exact-client execution evidence. Do not infer observed specialization identity from a heuristic. |
| [Native Camelot PaperDoll source](https://github.com/Gethe/wow-ui-source/blob/d9c22e32cb240afb82bb2ecefbb78ef935333f59/Interface/AddOns/Blizzard_UIPanels_Game/Camelot/PaperDollFrame.lua) | Stat/aura/equipment events and a queued update that clears itself before refresh. | Native UI access is not proof of addon permission. Source reference only; no Blizzard code/art redistribution claim. |

These sources establish described mechanisms, distribution claims or inspected structure, not benefit measurements or current-client compatibility. No third-party addon was installed/executed, no API probes were run, and no private logs, screenshots, game art or third-party implementations were retained. Another stat dashboard, secret-value reconstruction and universal optimal-weight claims are outside this recommendation.
