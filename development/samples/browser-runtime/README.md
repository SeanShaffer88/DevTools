# Local Browser Verification

Original MIT harness, using `development/samples/LICENSE`. Read the PowerShell
runner's help before use. It requires Node 26, Python 3.11+ and an explicit
installed Chrome executable; no browser driver, font or extension is installed.

```powershell
./development/samples/Test-LocalWeb.ps1 -WorkRoot C:/tmp/local-web-new `
  -ChromePath 'C:/Program Files/Google/Chrome/Application/chrome.exe' `
  -ResourceRoot C:/DevTools -AllowHostActions
```

`ResourceRoot` is a full DevTools checkout containing the pinned JetBrains Mono
and Lucide acquisition ZIPs. The helper checks exact ZIP hashes and extracts only
one OFL font, one icon and their retained licenses to the new owned root.

The runner uses Node's standard-library HTTP/WebSocket interfaces and native
Chrome DevTools Protocol with a new `--user-data-dir`. It never attaches to an
existing browser or real profile. The loopback server exposes only fixed fixture
files; page requests outside its origin are rejected. Browser background/vendor
traffic and OS state are not a network or host-write sandbox. Chrome needs its
normal Windows KnownFolder context for custom-profile security checks, so global
APPDATA/HOME redirection is not claimed. The explicit test profile is deleted
after Browser.close and process exit; failure artifacts may retain their owned
profile for diagnosis. The outer process job bounds Node and its Chrome descendants.

Actual Chrome 158 checks cover browser-dispatched Tab/arrows/Home/End, native
dialog Enter/Escape/focus restoration and inert background controls, four local
languages, inert text insertion, forced-colors/reduced-motion emulation, and 200%
CSS zoom. A native modal can cycle through browser chrome before returning;
this is not represented as background-document focus leakage. CSS zoom and media
emulation do not certify browser-chrome zoom, physical display modes, keyboards
or screen readers.

The original userscript is explicitly injected into the owned DOM; idempotence,
button behavior and removal are checked. The original userstyle's manager-only
`@-moz-document` wrapper is parsed as data by a narrow test host, then its inner
CSS is injected and computed styles checked. URL scope has a separate host-parser
negative control. These are DOM/style integration subsets, **not** an installed
Violentmonkey/Stylus manager, metadata matching, grants or persistent storage proof.
No valid manager format is rewritten merely for Chrome.

The font is loaded through FontFace, used for DOM/canvas rendering, and checked
for monospace metrics and nonempty pixels. The local SVG is decoded and rendered
into an owned canvas. No Windows font installation occurs. Output includes
identities/licenses, per-check results, command exits and an owned page screenshot.

Official APIs: [CDP Input](https://chromedevtools.github.io/devtools-protocol/tot/Input/),
[CDP Emulation](https://chromedevtools.github.io/devtools-protocol/tot/Emulation/),
[custom-profile remote debugging](https://developer.chrome.com/blog/remote-debugging-port).
