# SOURCES.md — The seed list, verified

## Independent Layer Opacity Harvest — 2026-11-29

The opacity-composition addition to [Radar HUD Patterns](docs/15-radar-hud-patterns.md)
is original reusable guidance derived from published [RadarRing 1.2.1](https://github.com/SeanShaffer88/RadarRing/releases/tag/v1.2.1),
pinned [source e212680179177b501c34df64828fdcc2ef79191a](https://github.com/SeanShaffer88/RadarRing/tree/e212680179177b501c34df64828fdcc2ef79191a).
Scope: Forever Interface 16001 and Lua 5.1.5. The release records 244,514 total
offline assertions, including five focused transparency scenario groups; that
total is not an opacity-only count. Native alpha behavior and new slider fit
remain untested. Retained lessons concern scalar ownership, canonical base alpha,
component-specific fade policy, pooled-view resets and strict preview boundaries.
No private captures, SavedVariables, roster identities or runtime code are copied.
Original source attribution remains MIT, copyright 2026 Malikor; this does not
establish a blanket library or Blizzard-source license.

## Native Label Measurement Harvest — 2026-11-29

The measured-label and HUD-only scope additions to [Radar HUD Patterns](docs/15-radar-hud-patterns.md)
are original reusable notes derived from published [RadarRing 1.2.0](https://github.com/SeanShaffer88/RadarRing/releases/tag/v1.2.0),
pinned [source 9b4cd8a37a17a799d6204b4999da477d1474ff80](https://github.com/SeanShaffer88/RadarRing/tree/9b4cd8a37a17a799d6204b4999da477d1474ff80).
Scope: Forever Interface 16001 and the matching Lua 5.1.5 offline interpreter.
The pinned [SimpleFontString GetStringWidth contract](https://github.com/Gethe/wow-ui-source/blob/d9c22e32cb240afb82bb2ecefbb78ef935333f59/Interface/AddOns/Blizzard_APIDocumentationGenerated/SimpleFontStringAPIDocumentation.lua#L339-L351)
declares a UI-unit result that can be secret when anchoring is secret. Guarded
calls, finite bounds, successful-only pooled text/font caching and final Focus
rectangle placement are the retained lessons; no universal font-width claim is made.

The release verification records bounded native 1920x1080 synthetic-party views,
short-label fitting, Focus containment and minimap access, plus separate offline
width/edge reproductions. It does not qualify real-group/raid behavior, combat/taint,
all fonts/DPI, accessibility or native performance. Earlier PR #20 visual-draft,
pooling and reduced-motion notes remain canonical rather than being duplicated.
No private images, SavedVariables, roster identities, runtime code or new helpers
are copied. Original source attribution remains MIT, copyright 2026 Malikor;
no blanket library or Blizzard-source license is inferred.

## Classic Polish Recipe Extension — 2026-11-29

The additional Classic-polish sections in [Radar HUD Patterns](docs/15-radar-hud-patterns.md)
are original reusable notes derived from the reviewed RadarRing `1.1.0-beta.1`
candidate, source [7a647c19e3b87fc884178987be59f945b1a0097c](https://github.com/SeanShaffer88/RadarRing/tree/7a647c19e3b87fc884178987be59f945b1a0097c).
They retain Forever Interface 16001 / Lua 5.1.5 offline scope, canonical theme
tokens, cached synthetic appearance drafts, atomic Apply/Undo boundaries and
effective reduced-motion/invalidation patterns. Source links point to the
original public specification, concept SVG and test modules; no runtime, asset,
tool, private image, SavedVariables or roster identity is copied here.

The source project's original code/art attribution remains MIT, copyright 2026
Malikor; this does not relicense the existing library or Blizzard reference
material. Candidate mockups and strict native mocks are not in-game captures or
proof of native font/layer appearance, combat/taint, accessibility, grouped
readability or performance. No new live or optimization qualification is claimed.

## Radar HUD Recipe Contribution — 2026-11-28

[Radar HUD Patterns](docs/15-radar-hud-patterns.md) is original reusable prose
derived from [RadarRing source revision 4e2897f1c4f5584e33aef08bd669f0d88d658ab1](https://github.com/SeanShaffer88/RadarRing/tree/4e2897f1c4f5584e33aef08bd669f0d88d658ab1)
and its recorded Alpha 6/7 development observations, scoped to Forever
Interface 16001 / client 1.60.1.71139 and Lua 5.1-compatible code. Release
anchor: [v1.0.0](https://github.com/SeanShaffer88/RadarRing/releases/tag/v1.0.0).
RadarRing's original code/art is MIT, copyright 2026 Malikor; its
[provenance notes](https://github.com/SeanShaffer88/RadarRing/blob/4e2897f1c4f5584e33aef08bd669f0d88d658ab1/docs/PROVENANCE.md)
distinguish original content from references to installed game assets.
No runtime source/assets, private images, SavedVariables or roster identities
were imported. No library-wide or Blizzard-source license is inferred.

Primary traceability retained by that project includes the pinned Forever
[region geometry contracts](https://github.com/Gethe/wow-ui-source/blob/d9c22e32cb240afb82bb2ecefbb78ef935333f59/Interface/AddOns/Blizzard_APIDocumentationGenerated/SimpleScriptRegionAPIDocumentation.lua)
and [unit/identity contracts](https://github.com/Gethe/wow-ui-source/blob/d9c22e32cb240afb82bb2ecefbb78ef935333f59/Interface/AddOns/Blizzard_APIDocumentationGenerated/UnitDocumentation.lua).
Its 2026-11-28 API audit also read Forever
[raid markers](https://github.com/Gethe/wow-ui-source/blob/forever/Interface/AddOns/Blizzard_APIDocumentationGenerated/RaidMarkersDocumentation.lua),
[native profiler results](https://github.com/Gethe/wow-ui-source/blob/forever/Interface/AddOns/Blizzard_APIDocumentationGenerated/AddOnProfilerDocumentation.lua)
and [native font objects](https://github.com/Gethe/wow-ui-source/blob/forever/Interface/AddOns/Blizzard_APIDocumentationGenerated/SimpleFontAPIDocumentation.lua).
The latter branch links are reference pointers, not immutable API captures;
reverify them for a later client. No API implementation was copied.

Evidence limits: initial native solo/synthetic UI smoke does not establish real
grouped restrictions, combat/taint, full accessibility or Alpha 7 performance.
The recorded synthetic native benchmark comparison established no CPU or
allocation improvement. Offline replay/argument checks establish their supplied
contracts, not live raid behavior.

This repo was built from a resource list supplied on 2026-11-17. The
list is preserved here in full, entry by entry, with the verification
status of each item checked against its live source the same day.
Statuses: **Verified** (exists as described) · **Corrected** (exists,
but the description needed fixing — see the note) · **Stale** (exists,
no longer current) · **Dead** (gone) · **Unverified** (could not be
confirmed with the tools available).

## API documentation & reference

| Resource | Status | Note |
|---|---|---|
| Warcraft Wiki (UI API) — https://warcraft.wiki.gg/wiki/UI_API | Corrected | The wiki is the living home of the API docs (community fork from Wowpedia, Oct 2023). The verifiable API hub is https://warcraft.wiki.gg/wiki/World_of_Warcraft_API, with Classic on its `/Classic` subpage. The `UI_API` page's own contents were Unverified in this pass (transient fetch failure, not a 404). |
| Gethe/wow-ui-source — https://github.com/Gethe/wow-ui-source | Corrected | Exists and is automated/current. The branch layout is a whole family — `live`, `ptr`, `ptr2`, `beta`, `classic`, `classic_era`, `classic_anniversary`, `classic_titan`, `classic_ptr`, `classic_era_ptr`, `classic_beta`, **`forever`**, `automation` — not just a `classic` branch. No LICENSE file in the repo root; treat as a read-only reference. |
| Wowpedia (Fandom) — https://wowpedia.fandom.com/wiki/World_of_Warcraft_API | Stale | The pre-fork copy. Its API page states automated updates ceased from patch 10.1.7 (2023). Useful as a frozen historical snapshot only. |
| Wowpedia HOWTOs — https://wowpedia.fandom.com/wiki/HOWTOs | Verified | The tutorial index; the same collection lives on Warcraft Wiki (prefer those copies). |
| wowprogramming.com — http://wowprogramming.com/ | Stale | Companion site to the book. Its API reference froze around Warlords of Draenor (no `C_AddOns`/`C_AuctionHouse`/`C_Container`); still useful for widget script handlers, the secure template attribute reference, and CVar defaults. |
| Wowpedia UI FAQ / AddOn Author Resources | Stale | A historical link hub: its pointers to the Lua 5.1 manual and BLP tools are still right; its editor recommendations are mid-2000s artifacts. |
| Lua 5.1 Reference Manual — https://www.lua.org/manual/5.1/ | Verified | The language ground truth. WoW implements a *subset* of 5.1 (client on 5.1.1 since patch 2.0.1) — the manual documents the full language, so pair it with Warcraft Wiki's Lua pages. |

## Tutorials, guides & learning paths

| Resource | Status | Note |
|---|---|---|
| Create a WoW AddOn in 15 Minutes | Verified | Exists on both wikis; listed under Getting Started on the HOWTOs index. Fandom copy tracks the current interface number; prefer the wiki.gg HOWTOs index. |
| Introduction to Lua | Verified | Exists on both wikis; explicitly notes WoW uses Lua 5.1. |
| WoWInterface "How do I get started in Addon programming?" | Unverified | The forum and its Developer Discussions area are verified active; this specific thread was not individually fetched. |
| Reddit r/wowaddondev | Verified | Exists; known for multi-part written tutorial series. Size/activity Unverified. |
| Wowhead "How to make addons" forum post | Unverified | Not individually fetched in this pass. Note the related verified fact: Wowhead's forums board is named "UI & Macros" (see Communities). |
| DevHQ "How to Create a WoW Addon" | Unverified | Not individually fetched in this pass. |

## Development tools & IDEs

| Resource | Status | Note |
|---|---|---|
| VS Code + WoW Bundle extension | Corrected | WoW Bundle is by **Septh** (`Septh.wow-bundle`), not Ketho — and its repo is archived, last release 2018, API data targets WoW 8.0.1. Ketho's separate **WoW API** extension (`ketho.wow-api`, for LuaLS) is actively maintained. EmmyLua is by Tangzx (`tangzx.emmylua`). |
| AddOn Studio — https://addonstudio.org/ | Verified | Full IDE on the Visual Studio Shell: visual FrameXML designer, IntelliSense, TOC management, deployment. Editions are named by shell year (2022/2015/2010); supports Retail and Classic. |
| ZeroBrane Studio | Verified | Lightweight cross-platform Lua IDE (current, v2.01). A *general* Lua IDE — no built-in WoW API knowledge. |
| WoW Lua API (IntelliJ IDEA) | Corrected | The canonical stubs are Ellypse/IntelliJ-IDEA-Lua-IDE-WoW-API, used with the EmmyLua plugin (ID 9768). Stale — last pushed 2024-01-24. |
| DevTool (brittyazel/DevTool) | Corrected | An **in-game runtime inspection/debugging addon** (tables, events, function-call log) — it does **not** do packaging or zip generation; that description belongs to BigWigsMods/packager. GitHub repo now archived; latest release 1.3.0. |
| WowLua | Verified | In-game Lua interpreter + script editor by James Whitehead II; maintained (CurseForge update 2026-04). A 1.12 fork (laytya/WowLuaVanilla) exists. |
| Lua Browser | Stale | In-game environment browser; dormant — last updated 2020-10-31. |

## Libraries & frameworks

| Resource | Status | Note |
|---|---|---|
| Ace3 — https://github.com/WoWUIDev/Ace3 | Corrected | Verified, maintained, 14 modules (see docs/05). One emphasis fix: the GitHub repo is the development mirror — Ace3's README names the WoWAce SVN (`https://repos.wowace.com/wow/ace3/trunk`) as the primary authority and what `.pkgmeta` should reference. Its .toc spans Era 11508/11509, Forever 16001, and Retail 120100–120107. |
| RGX-Framework | Verified | Real: RGXMods/RGX-Framework. A standalone dependency addon (deliberately not LibStub) with events, timers, options, DB profiles, and a design system; advertises Retail, Classic Era, and WoW Forever (beta). Very young and small (v2.18.3, Nov 2026; 1 GitHub star) — claims check out, maturity is the caveat. |
| LibMasterAddons | Corrected | Real, and the feature claims (dependency injection, locales, timers, Classic focus) check out — but it is **CurseForge-only**; no GitHub repo exists. A single-file LibStub library (`LibMasterAddons-1.0`) each addon embeds; its client detection even has an `isForever` flag. |
| WeakAuras2 | Corrected | **Not archived** — release 5.22.1 (2026-10-10), repo pushed 2026-11-16. But it is a standalone end-user addon, not an embeddable framework: read its code to learn, don't build on it. |
| Foundry | Verified | Real: Royaleint/Foundry — a small native-first library wrapping the modern Settings API/menus, explicitly positioned as an Ace3 alternative with incremental adoption. Brand new (repo created 2026-05-30, 0 stars); the description is its own tagline, not an established position. |

## Communities, forums & Discord

| Resource | Status | Note |
|---|---|---|
| WoWUIDev Discord | Verified | The central dev chat (began as IRC #wowuidev). Invite linked from the Warcraft Wiki navigation: discord.gg/txUg39Vhc6 (invite validity via text fetch Unverified — Discord pages need JavaScript). No wowuidev.com site was found. |
| WoWInterface Forums — https://www.wowinterface.com/forums/ | Verified | Active. Developer Discussions category: Tutorials & Other Helpful Info, Dev Tools, General Authoring Discussion, Lua/XML Help, Graphics Help, Wish List; plus PTR API changes and Classic AddOn Help areas. |
| Blizzard UI & Macro Forums | Corrected | The forum category is "UI and Macro" on forums.blizzard.com. The UI Add-On Development Policy's canonical home is a forum thread (US: us.forums.blizzard.com/en/wow/t/ui-add-on-development-policy/24534), not a support article. Its 8 rules are in docs/09. |
| MMO-Champion forum | Corrected | The board is named **"Interface & Macros"**, not "UI & Macros" (that is the Wowhead board name, and the old Blizzard one). Mostly player-facing discussion. |
| Reddit r/wowaddons | Verified | The general addon subreddit. Size/activity Unverified. |
| Stack Overflow (tags `world-of-warcraft`, `lua`) | Verified | The tag exists. Best used as a searchable archive of specific problems, not a learning path. |
| AddOn Studio Discord | Unverified | Not individually verified in this pass. |

## Code repositories & curated lists

| Resource | Status | Note |
|---|---|---|
| GitHub topic `world-of-warcraft-addon` | Verified | Topic page resolves; ~890 repositories. |
| GitHub topic `wow-addon` | Corrected | ~2,145 repositories carry the tag and it works as a search filter (`topic:wow-addon`), but https://github.com/topics/wow-addon returns 404 — don't link the topic page. |
| JuanjoSalvador/awesome-wow | Stale | Real but untouched since 2019-07-16; a few dozen links, not hundreds; still promotes the discontinued Atom editor. Historical starting point only. |
| Xerrion/wow-addon-skills | Verified | Real: an OpenCode configuration pack — agent definition, a wow-addon skill with five research references, and a working MCP server for API lookup/source browsing. AI-workflow tooling, not in-game code. |
| liuwu0623/wow-addon-dev | Verified | Real: a SKILL.md pack for the 3.80.1 "Timewalking" Classic client, with API-change comparisons and a starter addon template. Repo description is in Chinese. |
| BigWigsMods/packager | Verified | The standard release packager (release.sh + GitHub Action), v2.7.0 (2026-11-05). Full treatment in docs/09. |

## YouTube & video

| Resource | Status | Note |
|---|---|---|
| EsfandTV & ThePrimeagen | Corrected | Real — but a **one-day live-stream event** (2026-10-20, Twitch) plus VODs, not a series. ThePrimeagen taught Esfand (zero coding experience) to "vibe code" custom **WoW Forever** addons with AI assistance. YouTube VOD: youtube.com/watch?v=eWcYcMyEsgA. |
| "Creating WoW AddOns" series | Corrected | This is **Mayron's** 2014 YouTube playlist (11 videos, Lua + XML), not confirmed as an MMO-Champion thread. A different MMO-Champion thread, "Creating Your Own WoW Addon", does exist. Parts are outdated. |
| Ellesmere (YouTube) | Unverified | EllesmereUI itself is verified (full UI suite, Retail + WoW Forever versions, ellesmereui.com). A personal YouTube channel for Ellesmere could not be confirmed with text-fetch tools — do not link one without a live check. |

## Books

| Resource | Status | Note |
|---|---|---|
| World of Warcraft Programming (Whitehead II & Roe) | Verified | Latest and final edition is the **2nd Edition (Feb 2010, Wiley)** — no 3rd edition exists. Companion site wowprogramming.com is frozen (see above). |
| Beginning Lua with World of Warcraft Add-ons (Paul Emmerich) | Verified | Apress, 2009, single edition. Emmerich is a Deadly Boss Mods programmer. |
| Programming in Lua (Ierusalimschy) | Verified | The edition note in the seed list was exactly right: 1st edition covers Lua 5.0; the **2nd edition covers Lua 5.1** — the one relevant to WoW. The 1st edition and the 5.1 manual are free at lua.org. |

## Specialized utilities

| Resource | Status | Note |
|---|---|---|
| WoW.tools — https://wow.tools/ | Dead | Shut down May 2025; the front page is a retirement notice pointing to the successors: **wago.tools** (online) and **Marlamin/wow.tools.local** (local app, current — v0.9.10, Oct 2026). |
| BLPConverter / Blpc | Corrected | "BLPConverter" is **three different tools**: the classic WoWInterface CLI exe (info14110), Kanma's GitHub C++ tool (stale), and Kkthnx's modern Tauri app (current). Blpc (WoWInterface info18810) is a separate graphical converter; JPEG-encoded BLP is not implemented in it. See docs/07. |
| WoW Programming Art Browser — http://wowprogramming.com/utils/artbrowser | Dead | Returns 404 today. It existed historically; where it moved is Unverified. |
| WowBench | Dead | Defunct 2006-era API emulator; WoWInterface files it under "Discontinued and Outdated Mods". |
| wowless | Corrected | The modern headless emulator — but at **https://github.com/wowless/wowless**, not `lua-wow/wowless` (that URL does not exist). Actively maintained. See docs/08. |

## ForeverPulse resilient analytics harvest — 2026-12-03

The expanded [resource reconciliation notes](docs/16-resource-event-reconciliation.md#resilient-analytics-and-local-offline-review--2026-12-03) retain original lessons from the [ForeverPulse PR #4](https://github.com/SeanShaffer88/ForeverPulse/pull/4), reviewed source [`105fbb4f826bece4b254192f0107efb159facf3b`](https://github.com/SeanShaffer88/ForeverPulse/commit/105fbb4f826bece4b254192f0107efb159facf3b): secret player power outside combat on the exercised build, one-shot callback ownership across resets, recovery denominators that include zero-change coverage, bounded local imports, formula-safe textual CSV and conditional paired benchmark inference. Published [ForeverPulse v1.2.0-beta.1](https://github.com/SeanShaffer88/ForeverPulse/releases/tag/v1.2.0-beta.1) resolves to merged source [`9795bef3ec25cbb5bba3933be660fb724d2c57aa`](https://github.com/SeanShaffer88/ForeverPulse/commit/9795bef3ec25cbb5bba3933be660fb724d2c57aa).

Scope: WoW Forever 1.60.1.71139, Interface 16001; Lua 5.1 grammar and Fengari 5.3 semantic mocks; standalone browser tooling. Final controller verification reported 254 semantic/frame assertions (94 + 82 + 78), 13 offline domain cases, nine headless-browser checks, five Lua 5.1 grammar checks and an actual JSON export/import round trip (one session, three events). Native build 71139 checks covered secret out-of-combat player mana with a paused outlook, all three views, diagnostics/JSON, rejected invalid 75/80 thresholds, minimum-size Font 18 layout and actual resizing. Readable-mana forecast accuracy, real populated encounters, group transitions, taint, accessibility and intense-combat performance remain unqualified. The source project's `docs/VERIFICATION.md` remains the owning evidence record. These are newly authored prose, with MIT source-project provenance; no raw screenshots, saved player data, runtime code or third-party implementation is imported, and no blanket library or game-source license is inferred. Existing widget-specific lessons remain canonical in [testing and debugging](docs/08-testing-and-debugging.md#widget-specific-mocks-and-live-layout-checks).

## ForeverPulse cast-first and native ownership follow-up — 2026-12-03

Original follow-up prose extends the existing resource reconciliation and widget-testing notes rather than introducing another catalog or implementation. Source: [ForeverPulse PR #5](https://github.com/SeanShaffer88/ForeverPulse/pull/5), reviewed immutable head [`3a8606763532f4a56af0b74e1825f0612f1286d1`](https://github.com/SeanShaffer88/ForeverPulse/commit/3a8606763532f4a56af0b74e1825f0612f1286d1), with shared inert Lua/browser fixtures, per-capability null/schema semantics and native button font/text ownership. ForeverPulse PR #5 merged as [`b0da3a21fad56fc0e112ac18d371e4dd806f6cb2`](https://github.com/SeanShaffer88/ForeverPulse/commit/b0da3a21fad56fc0e112ac18d371e4dd806f6cb2) after its CI passed. Fresh natural capture and release reconciliation remain pending; no 1.3 release publication is claimed. Current controller evidence records 554 executed semantic/frame assertions, 20 offline domain cases, six grammar checks and 15 browser checks; these are not unique test counts or native qualification. Scoped build 71139 native UI, stock font-state, local keyboard, close/export and settings-restoration checks were observed; fresh natural capture and release reconciliation remain pending.

The project targets Forever 1.60.1/build 71139, Interface 16001, Lua 5.1-compatible addon code; semantic mocks execute in Fengari 5.3. New notes are original operational guidance with MIT source-project provenance; no raw user logs, screenshots, game art, third-party runtime code or dependencies are imported. Prior published release/native evidence remains historical and is not silently upgraded to the new candidate.

## Character-stat context reference follow-up — 2026-12-03

The [measurement-context notes](docs/16-resource-event-reconciliation.md#measurement-context-survives-derivation--2026-12-03) add a bounded author-page/source comparison of SinStats, CharacterStatsClassic, SwiftStats, Recommended Stats and StatBlock_MeleeStats, with adjacent ExtendedCharacterStats, DejaClassicStats, pinned Lixard CharacterStats and native Camelot PaperDoll references. They distinguish an author's Forever distribution claim from exact build 71139 validation and retain each source's license/reuse limits. Original guidance separates measurement-time provenance from export-time identity and preserves context through local derived results. Published [ForeverPulse source 8aa454fa](https://github.com/SeanShaffer88/ForeverPulse/tree/8aa454faff263048b56f1193ba114d736f3a40e7) is the inspected baseline; proposed automatic context capture is not implemented or runtime-qualified. No external code, assets or private data were copied, and references were not executed.
