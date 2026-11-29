# Accessible Local Web Reference

Open [index.html](index.html) directly in a current browser. No server, package
installation, account, fetch request, telemetry or storage is needed. All scripts,
styles and four example dictionaries are local. The original
[mockup](mockup.svg) was created before implementation.

The example demonstrates a semantic tab list, visible focus, a skip link,
labelled controls, a native modal dialog, focus restoration, high-contrast and
reduced-motion preferences, and English/German/Spanish/French messages. Translation
examples have matching keys and simple `{name}` parameters; they are not reviewed
professional translations or complete locale data.

## Keyboard And Runtime Checks

Tab reaches the language selector and selected tab. Left/Right, Home and End
select/focus tabs; Tab continues into the active panel. Open Project Note uses
native `dialog.showModal()`. Escape or Close Note dismisses it; focus returns to
the opener. Browsers without native dialog support report Unsupported. The separate [local browser adapter](../../samples/browser-runtime/README.md)
checks actual Chrome 158 dialog inertness, focus restoration, local rendering,
CDP-dispatched keyboard events, CSS zoom and media emulation in a new profile.
These scoped browser checks do not certify physical keyboard, browser-chrome
zoom, OS display settings or screen-reader output. Node fixtures remain distinct
from actual browser and assistive-technology evidence.

```text
node --test development/examples/accessible-web/test.cjs
python development/tools/localization.py development/examples/accessible-web/locales
python development/examples/accessible-web/build_messages.py
python -m unittest discover -s development/tests -p test_localization.py -v
```

The first command uses Node's built-in runner, with pure logic and a bounded
in-memory host fixture. Tests exercise safe text insertion, keyboard state,
focus-restoration wiring, disposal and bundle identity. No DOM library is needed.
The two Python tools use the standard library (Python 3.11+). To intentionally
refresh the checked-in classic-script dictionary after reviewed JSON changes,
run `build_messages.py --write`; the default checks without writing.

## Reuse And Limits

`app.js` exports `translate(locale, key, values)`, `format(text, values)`,
`tabIndex(index, key, count)` and `init(host)`. Importing it does not access the
DOM. `init({document})` attaches listeners and returns `render()` and `dispose()`;
the small [bootstrap](bootstrap.js) explicitly initializes the browser page.
Initialization is intended once per host; call `dispose()` before reinitializing.
Dictionary lookup uses own properties; rendering uses `textContent`, not HTML
interpolation. Unknown locale/message keys fall back to English/the key itself.
Missing parameter values remain visible as `{name}`. Parameters are primitives.

The [localization checker](../../tools/localization.py) reads one explicitly
selected flat locale directory with nested string objects. It rejects duplicate
JSON keys, unsafe/ambiguous keys, links/reparse points, network roots, invalid
locale names, oversized/deep input, non-string values and unsupported ICU/plural
syntax. Limits: 32 locale files, 64 directory entries, 128 KiB per file, 1 MiB
total, depth 12 and 2,048 keys per locale. Only simple `{name}` placeholders are
supported. `--fallback` reports missing/extra/mismatched translations and emits
base-language replacements; incomplete parity still returns exit 2. Exit 0 means
exact key/placeholder parity, not translation quality or accessibility compliance.

The tab/dialog behavior is based on saved WAI-ARIA Authoring Practices sources:
[tabs](../../vendor/wai-aria-patterns/content/patterns/tabs/tabs-pattern.html) and
[modal dialog](../../vendor/wai-aria-patterns/content/patterns/dialog-modal/dialog-modal-pattern.html).
Those upstream files retain separate W3C terms; this original example and
checker use the scoped [MIT license](../../LICENSE). No upstream website assets
or runtime code are copied into this demo.
