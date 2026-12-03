# 08 — Testing and Debugging

## In the client

- **Turn script errors on.** A Lua error with errors hidden is a
  silent dead feature. `/console scriptErrors 1` (and keep the
  error display enabled while developing).
- **`/dump`** evaluates and pretty-prints a value in chat — the
  zero-install inspection tool.
- **`/reload`** reloads the UI: the basic edit-test loop. Remember
  SavedVariables only persist across a real logout/reload cycle as
  declared in the `.toc`.
- **DevTool** ([`06`](06-tools-and-editors.md)) for structured
  inspection: watch tables live, log events as they fire, trace
  function calls — the debugger-shaped alternative to sprinkling
  `print()`.
- **WowLua** for trying API snippets against the live environment
  before committing them to addon code — the fastest way to check "is
  this function real on *this* client" (AGENTS.md rule 1).

## Headless / CI testing

**wowless** (https://github.com/wowless/wowless) loads an addon in a
simulated client — Lua + FrameXML interpreted, taint/security model
implemented — so load errors, event wiring, and pure-logic behavior
can be tested in CI without a game install, per product/flavor.
Build it from source (Docker/devcontainer), then run with the product
flag and `--addondir path/to/YourAddon`. Its test suite style
(luassert specs) is the model for addon-side tests. What headless
testing cannot prove: real rendering, real performance, and anything
needing the actual game world — label those **Unverified** until run
in the target client.

## Taint hunting

Symptoms: "Interface action failed because of an AddOn", blocked
protected calls in combat, secure frames misbehaving after your addon
loads. Method:

1. Reproduce with **only** your addon enabled.
2. Check the usual sources: writing into Blizzard frames' fields,
   hooking secure functions insecurely, modifying unit frames or
   action buttons outside secure templates, leaking globals
   ([`02`](02-lua-in-wow.md), [`03`](03-api-events-and-widgets.md)).
3. Fix by restructuring (secure templates, `hooksecurefunc` used
   correctly, no mutation of secure state), never by suppressing the
   error display.

## The test matrix that matters

- [ ] Loads clean on the **target flavor's** client, correct
      `## Interface:` ([`04`](04-flavors-and-interface-numbers.md))
- [ ] First run with no SavedVariables; second run with existing ones;
      run with SavedVariables from the *previous addon version*
- [ ] Combat: enter combat and exercise every protected-adjacent
      feature (taint check)
- [ ] `/reload` mid-session; logout/login; character switch
      (per-character variables)
- [ ] With the addons your users will run alongside (a big Ace3 addon,
      a UI suite) — global collisions and load order only show up in
      company
- [ ] Performance sanity: no heavy work in unthrottled `OnUpdate`
      handlers; large SavedVariables stay reasonable

## Widget-specific mocks and live layout checks

ForeverPulse beta.1 exposed a mock contract gap on WoW Forever 1.60.1, build 71139, Interface 16001, Lua 5.1. Its real export error identified `UI.lua:232`: `EditBox:SetWordWrap(true)` called a nil method. The offline mock had accepted unknown uppercase method names as no-ops. A method supported by FontString must not be assumed available on EditBox. Use widget-specific allowlists and let unsupported calls fail. For multiline EditBox wrapping, retain `SetMultiLine(true)` and explicit width, then inspect native wrapping; do not invent a replacement API.

Build a reusable window as an unnamed, hidden local candidate. Publish its shared reference and Escape registration only after complete construction. A deliberately injected setup error should propagate, leave the cache unpublished, and permit a fresh retry; suppressing the error can preserve a half-built frame.

Live Font 18 also exposed clipped controls and colliding headings at the minimum 560×390 tracker size. Mock text metrics enforce intended relationships, but cannot prove native glyph bounds. Use separate control rows, sufficient label width, measured title width and shared table-column widths. Recheck the real client at minimum size and maximum font, with export modes, reopening, font changes before/after opening, wrapping, scrolling and both resize grips. Preserve history and restore prior geometry/font settings. Report combat/group, taint, accessibility and performance evidence separately.

Provenance: original [ForeverPulse correction PR #3](https://github.com/SeanShaffer88/ForeverPulse/pull/3), source [`b2e19f2a33444e55fd33009a56951aa75134a6c1`](https://github.com/SeanShaffer88/ForeverPulse/commit/b2e19f2a33444e55fd33009a56951aa75134a6c1), user-supplied live stack and controller-observed client identity on 2026-12-03. No third-party implementation is copied. `npm test` exited 0 with 64 assertions plus three Lua 5.1 grammar checks after the title follow-up; luaparse 0.3.1 checks grammar and Fengari 0.1.5 executes Lua 5.3 semantic mocks. The expanded suite against unchanged beta.1 source `f7f10ab74821b97d487fe1628e76ba50de0b21dc` exited 1 and exposed the nil `SetWordWrap` method. This negative baseline proves the strict mock catches the observed API failure. Neither result establishes matching-interpreter or native-client qualification.

Native recheck of candidate `b2e19f2a33444e55fd33009a56951aa75134a6c1` on that exact client opened empty-history Plain Text, Markdown and CSV export without the previous error. The native Font slider changed 12→18; CSV text wrapped natively, export resizing reached 440×300, and the separate footer/Font controls and table headings remained readable at Font 18. These observations cover only the exercised UI state, not real populated combat sessions, group transitions, taint, accessibility or performance.

That recheck also exposed a second mock gap: title `GetStringWidth()` reflected text constrained by an existing width. [Follow-up source `28c7962255d69d8a072b971f44023d07817d4815`](https://github.com/SeanShaffer88/ForeverPulse/commit/28c7962255d69d8a072b971f44023d07817d4815) uses `GetUnboundedStringWidth()`, declared in the [Forever FontString API](https://github.com/Gethe/wow-ui-source/blob/d9c22e32cb240afb82bb2ecefbb78ef935333f59/Interface/AddOns/Blizzard_APIDocumentationGenerated/SimpleFontStringAPIDocumentation.lua). The refined mock distinguishes constrained from natural width, and label-fit assertions compare natural width. The previous candidate fails the new title-width regression (exit 1); the follow-up passes all 64 assertions and three grammar checks (exit 0). Final native title appearance is not established by those offline results.


### A declared texture method still needs a visible native result

The later [ForeverPulse 1.2.0-beta.1 release](https://github.com/SeanShaffer88/ForeverPulse/releases/tag/v1.2.0-beta.1), merged source [`9795bef3ec25cbb5bba3933be660fb724d2c57aa`](https://github.com/SeanShaffer88/ForeverPulse/commit/9795bef3ec25cbb5bba3933be660fb724d2c57aa), exposed another narrow native rendering gap on Forever build 71139, Interface 16001. `Texture:SetRotation` was declared, but rotating the solid-color resize-grip textures did not produce the intended visible diagonal strokes in the exercised client. A bounded fallback used 24 unrotated one-pixel textures to draw three strokes; the grip then rendered visibly and actual mouse dragging resized the window.

Treat this as a verified fallback for that client and widget state, not a universal explanation of texture UV behavior or a reason to ban rotation. Separate method presence, successful invocation, visible rendering and interactive behavior in test evidence. Bound the primitive count and avoid per-frame rebuilding. Preserve the original API trace and scope the result to the tested client; native visibility does not follow from a permissive mock or a declaration alone. Source/release provenance and expanded verification limits are retained in [resource reconciliation](16-resource-event-reconciliation.md#expanded-verification-limits). No private captures or game assets are copied.

### Native template text and font states need one owner

The cast-first ForeverPulse candidate extends the earlier widget lessons with stock template ownership. A native button can have different normal, highlight and disabled font objects. Scaling only the currently visible FontString can be undone by the next state transition; recursively scaling a template-owned label as well as its font owner can compound the size. Preserve native skins and copy their role fonts into a bounded set of addon-owned objects. Cache immutable base metrics before scaling; update the owned roles once per chosen scale and skip their label in recursive font scaling. Never mutate the shared game font objects. Reuse fixed roles across construction retries instead of creating names per button or failure.

Change dynamic semantic text through the native button's SetText, and obtain its one existing FontString through GetFontString. Do not overlay a second custom label or let a mock keep different owner and visible text. Test owner/label agreement, normal/hover/disabled font size, shared-source immutability, repeat slider changes and failed-construction retries. In strict mock metamethods, inspect an optional class discriminator with rawget; reading the missing field through the same __index being implemented can recurse and hide the real widget test.

Primary Forever source is pinned at d9c22e32cb240afb82bb2ecefbb78ef935333f59: [native panel templates](https://github.com/Gethe/wow-ui-source/blob/d9c22e32cb240afb82bb2ecefbb78ef935333f59/Interface/AddOns/Blizzard_SharedXML/Mainline/SharedUIPanelTemplates.xml), [Button API](https://github.com/Gethe/wow-ui-source/blob/d9c22e32cb240afb82bb2ecefbb78ef935333f59/Interface/AddOns/Blizzard_APIDocumentationGenerated/SimpleButtonAPIDocumentation.lua), [Font API](https://github.com/Gethe/wow-ui-source/blob/d9c22e32cb240afb82bb2ecefbb78ef935333f59/Interface/AddOns/Blizzard_APIDocumentationGenerated/SimpleFontAPIDocumentation.lua) and [explicit font creation/copy ownership](https://github.com/Gethe/wow-ui-source/blob/d9c22e32cb240afb82bb2ecefbb78ef935333f59/Interface/AddOns/Blizzard_SharedXML/FontableFrameMixin.lua). These declarations and mocked state transitions do not qualify exact-build appearance. The controller observed this candidate at minimum 560×390/Font 18, with readable stock-button hover/disabled text, native close/export controls, local threshold Tab/Shift+Tab/Enter/Escape and restored user settings. These are scoped UI observations; new natural fight capture remains pending. No screen-reader or WCAG qualification follows from readable labels or a nominal color calculation.

Keep the useful module boundary small: pure text helpers consume sanitized snapshots, while an explicitly invoked guarded keyboard binder installs only local field callbacks. Import itself creates no frames, timers, font objects, global bindings or SavedVariables writes. The composing UI owns geometry, lifecycle, validation/persistence and native skin adapters. The current candidate's [capability and fixture evidence](16-resource-event-reconciliation.md#cast-first-capability-provenance-and-portable-review--2026-12-03) remains pending final source/release reconciliation and new natural fight capture.
