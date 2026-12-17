# Websites

Original workflow and a dependency-free local example. Local page checks do not establish production hosting, authentication or accessibility compliance.

## Intake and architecture

Choose semantic HTML/CSS and a small script when the interaction fits. Add a framework for a concrete routing/state/team need. Decide static publishing, server rendering or authenticated service before selecting deployment tools. A frontend cannot keep a secret or authorize a privileged backend operation.

List user tasks, pages, browser support, content ownership, privacy, offline expectations and hosting constraints. Separate content/data, presentation and server authority. Design loading, empty, error and cancellation states before fetch logic. Progressive enhancement should preserve core content and navigation when scripts fail.

## Build a small working surface

The [three-file example](../templates/websites/index.html) contains no dependencies, network, persistence or telemetry. Copy it to a new destination before adapting it. It uses labels, a status region and text-only dynamic rendering. These demonstrate techniques rather than certify the result. Avoid remote fonts and trackers by default.

For a plain page, local opening can test basic behavior; file origins differ from HTTP for modules and security rules. For a package-managed project, inspect declared scripts, lockfile and runtime versions before invoking existing test/build entrypoints. Unreviewed package scripts are executable code. Offline builds need a complete dependency cache and compatible tools, not an unexplained copied node_modules tree.

## Verification and trust

Check semantic structure, keyboard sequence, zoom/reflow, focus visibility, reduced motion, forced colors, useful errors and actual browser behavior. Use textContent for page/user text. Treat HTML rendering and URL navigation as distinct trust boundaries. Accounts require server-side authentication/authorization, bounded uploads and deliberate session/CSRF handling. Do not put privileged credentials in browser storage.

Measure production payloads, image dimensions, layout shifts and interaction latency. Retry requests within a finite budget and handle cancellation. Service-worker caching needs explicit privacy, update and rollback rules; do not cache private responses indiscriminately. Offline UI and offline business capability are separate requirements.

## Release and evidence

Require reproducible output, link checks, production-host headers, privacy review, fallback behavior and rollback. Verify DNS/TLS/hosting separately. Browser fixture tests do not prove deployment. Record exact build commands, browser versions, accessibility observations, network requests and remaining gaps. Reuse existing [quality resources](../../resources/index.json) without executing their adapters automatically.

Official API context checked 2026-11-21: [MDN status role](https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Roles/status_role). A status region announces updates without needing a focus jump; the sample retains the user's interaction focus. No vendor text is reproduced.

## Stateless URL scratchpads

Original lessons from [SeanShaffer88/textarea](https://github.com/SeanShaffer88/textarea), [pull request #1](https://github.com/SeanShaffer88/textarea/pull/1), branch `feature/shareable-scratchpads`, checked December 3, 2026. These notes inherit this library's MIT license; no upstream source or private user content is reproduced.

- Keep URL codecs and text transforms independent of DOM adapters. Validate versioned JSON envelopes before interpreting them as state; preserve other decompressed text literally. Compression is neither encryption nor authorization, and read-only links prevent accidental editing only.
- Capture immutable document snapshots before asynchronous compression. Use revision checks to stop stale saves or loads from replacing newer edits or navigation. Share buttons must encode current text rather than copy a URL that still awaits debounce.
- Render untrusted text with text nodes and create only validated HTTP(S) anchors. Imported inline styling needs an allowlist of inert properties and values; reject external loads and layout overrides. Apply the same trust rules to exported HTML.
- Classic scripts can support direct `file:` opening without a server. Service workers require a supported secure HTTP(S) context; skip registration on disk. Test file opening and offline PWA reload separately, including deployment beneath a project subpath.
- Scope cache ownership with a delimiter-terminated application prefix so nested application caches and unrelated caches survive cleanup. Cache only declared production assets. Stage an explicit production asset allowlist so tests, package metadata, and development dependencies are not published.
- Diagnose fixture assumptions before changing working code: distinguish an assertion or test-server setup error from a product failure. Keep real failures and corrected fixture evidence separate; a later passing run does not make an earlier failed run disappear.

Recorded project evidence: 20 Playwright checks passed with exit code 0 using Playwright 1.65.2, Chromium 159, Node 26.14.0, and Windows. Coverage included legacy and Unicode payloads, inert rendering/style imports and Unicode exports, view/clone/Back, URL-budget boundaries, subpath offline reload with cache preservation, and a staged `file:` app. Firefox, Safari, physical devices, screen readers, hosted deployment, and PWA installation were not qualified. This evidence applies to the tested project inputs and browser; it is not universal browser compatibility or accessibility certification.

### Typed documents and encrypted sharing

Original follow-up lessons from the same [public repository](https://github.com/SeanShaffer88/textarea), branch [feature/hashpad-modules](https://github.com/SeanShaffer88/textarea/tree/feature/hashpad-modules), checked December 3, 2026. Follow-up provenance: [pull request #2](https://github.com/SeanShaffer88/textarea/pull/2). Runtime implementations remain canonical in that repository; these notes do not duplicate them.

- Let multiple views interpret one shared plaintext buffer instead of hiding unrelated drafts in a URL. Markdown task operations should patch source slices under a revision guard, preserving unknown lines, notes, duplicate task text, and formatting. Derived calculation results should recompute from source; settings that affect results need a reproducible source representation.
- A compact plaintext v2 envelope carries `v`, `type`, `mode`, `theme`, `enc:false`, and a string `data`. Its encrypted counterpart uses `enc:true` and `data:{salt,iv,ciphertext}`. Encrypt the complete inner document before compression, authenticate the visible outer metadata with canonical AAD, and compare authenticated inner/outer fields after decryption. Recognized encrypted markers or envelopes fail closed; malformed ciphertext must never become a plaintext fallback.
- Freeze immutable inputs and generation/session identity across cryptographic transitions. A stale encryption, unlock, or clipboard completion must not overwrite newer navigation or leak decrypted text through an old copy action. Commit successful ciphertext before scrubbing the single buffer; on failure preserve recoverable state. Keep passwords/keys out of URLs, storage, logs, and titles; releasing references is not guaranteed physical memory erasure.
- Use a bounded expression parser without evaluation APIs, finite arithmetic, explicit unit dimensions, and Map-based variables. Bound actual LCS table allocation, including sentinel rows/columns, before comparing lines. Limits and typed failure states are public behavior rather than silent truncation.

The expanded candidate completed 50 checks with process and runner exit code 0. Final local independent review approved the source, production ZIP, and extracted consumer; nine contrast measurements passed, and a mutation check caught removal of the encrypted-input guard. [Remote CI](https://github.com/SeanShaffer88/textarea/actions/runs/47254987825) passed 51 of 51 tests; [pull request #2](https://github.com/SeanShaffer88/textarea/pull/2) merged as `55ee02d527fa00f809a33fdf60bf0a670ab7f380`. The clean local master tree matched the reviewed head. At that review stage, hosted deployment remained a separate unqualified gate because the observed deployment attempt lacked the required Cloudflare token; subsequent hosted evidence is recorded below. This establishes the observed test run, not cryptographic certification, accessibility certification, hosted deployment, installation, or universal browser/device qualification. Prior browser/toolchain scope and unperformed-engine limits above still apply. [MDN deriveKey](https://developer.mozilla.org/en-US/docs/Web/API/SubtleCrypto/deriveKey) and [OWASP password-storage guidance](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) informed the fixed PBKDF2/AES interface and work-factor choice; those references do not independently certify this implementation.

Subsequent [Pages provisioning fix, PR #3](https://github.com/SeanShaffer88/textarea/pull/3), created the missing project through a fixed-account/project CI helper with bounded requests and generic errors, without retrieving deployment secrets onto the host; its CI passed 23 unit and 51 browser checks before uploading 17 public assets. Use the actual returned subdomain because Pages may append a suffix: the observed canonical [HashPad site](https://textarea-my-b9v.pages.dev/) returned HTTPS 200 and passed isolated Chromium Note, calculation (`$151.20`), and Vault encrypt/reload/unlock checks with process and runner exit code 0. Verify canonical HTTPS separately from ephemeral deployment certificates: an ephemeral URL failed TLS before the canonical URL passed, and no certificate bypass was used; this scoped hosted evidence does not establish other engines, devices, installation, or accessibility certification.
