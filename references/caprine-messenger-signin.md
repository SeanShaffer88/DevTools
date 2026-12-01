# Caprine Messenger sign-in reference

Captured: 2026-12-01T01:27:23Z  
Upstream: [Caprine](https://github.com/sindresorhus/caprine), version 2.61.0, commit [c3cbcf94e0c2f964fc9a709a8192625e57ce5206](https://github.com/sindresorhus/caprine/commit/c3cbcf94e0c2f964fc9a709a8192625e57ce5206). Its package metadata reports the MIT license; the upstream [license file](https://github.com/sindresorhus/caprine/blob/c3cbcf94e0c2f964fc9a709a8192625e57ce5206/license) remains authoritative.

## Relevant behavior observed

- [source/index.ts](https://github.com/sindresorhus/caprine/blob/c3cbcf94e0c2f964fc9a709a8192625e57ce5206/source/index.ts) loads https://www.messenger.com/login/ in an Electron BrowserWindow.
- The window allows Messenger navigation and Facebook's /checkpoint sign-in redirect; unrelated navigation opens externally.
- [source/util.ts](https://github.com/sindresorhus/caprine/blob/c3cbcf94e0c2f964fc9a709a8192625e57ce5206/source/util.ts) selects messenger.com for Messenger mode. The window does not configure a custom Electron session partition.
- [source/config.ts](https://github.com/sindresorhus/caprine/blob/c3cbcf94e0c2f964fc9a709a8192625e57ce5206/source/config.ts) exposes a keepMeSignedIn setting, defaulting to true.

## How this applies to Messenger Classic

Use Messenger.com as the embedded starting route, allow only HTTPS Messenger/Facebook sign-in navigation, and keep the session in the app's own WebView2 profile. Do not copy cookies from the default browser. Caprine uses Electron, so this is an auth-routing reference—not an explanation for Messenger Classic's WebView2 COM initialization failure. No Caprine source code was copied.

## WebView2 session persistence

The pinned Microsoft WinUI 3 guidance creates a custom environment with `CoreWebView2Environment.CreateWithOptionsAsync` and passes it to `WebView2.EnsureCoreWebView2Async(environment)`. For an unpackaged app, the default UDF is next to the EXE; an explicit LocalAppData path avoids depending on the executable's location. WebView2 stores cookies and other browser state in the UDF, so this app-owned folder must remain between runs. Do not copy cookies from the user's default browser or delete the UDF on exit.

- [WinUI 3 custom environments](https://github.com/MicrosoftDocs/edge-developer/blob/0e0140af28567c75f1c962998553b9187d8d2201/microsoft-edge/webview2/platforms/winui3-windows-app-sdk.md)
- [WebView2 user data folders](https://github.com/MicrosoftDocs/edge-developer/blob/0e0140af28567c75f1c962998553b9187d8d2201/microsoft-edge/webview2/concepts/user-data-folder.md)

Messenger Classic now uses `%LOCALAPPDATA%\MessengerClassic\WebView2`; the new profile starts empty, so sign in once again. The previous default profile is left untouched.