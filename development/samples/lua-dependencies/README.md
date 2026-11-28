# Offline Lua Dependency Kit

An original Lua 5.1 consumer uses pinned LuaUnit, LibSerialize and LibDeflate from
an independently extracted `lua.zip`. It verifies table serialization, compressed
serialization round trips, malformed-input rejection and deliberate failure
detection. No WoW API, client, addon installation or network service is used.

Run the sibling [dependency-kit builder](../native-dependencies/README.md). It
uses the saved official Lua 5.1.5 interpreter in a zero-capability AppContainer.
The positive run must report four tests with zero failures; the deliberate
negative run must report four tests, one failure, and exit 1. Both logs remain
under the new root's `outputs/logs/`; the full runner exits 0 only after both
expected outcomes and process/ACL/profile cleanup pass.

The source archive retains every selected source file, upstream README/TOC and
license, with pinned revisions and SHA-256 values in `bundle.json`. LibSerialize
and LibDeflate return standalone library tables; the fixture loads those tables
with `dofile`. LuaUnit executes the explicitly selected original test table.
No upstream CLI or package manager is invoked.

Original fixture: [MIT](../LICENSE). Upstream libraries retain their separate
MIT/BSD terms. Standalone Lua tests do not establish live WoW client behavior,
taint safety, compatibility with every client flavor, performance or security
for arbitrary serialized/compressed data.
