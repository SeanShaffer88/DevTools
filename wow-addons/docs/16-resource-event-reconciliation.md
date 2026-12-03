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
