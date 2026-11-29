# Radar HUD Patterns And Verification Boundaries

Target evidence: **WoW Forever, Interface 16001, client 1.60.1.71139**,
using Lua 5.1-compatible code. These are reusable design recipes derived from
RadarRing, not a portable API implementation or a claim about other clients.
Recheck the target flavor's generated API contracts before adapting them.

## Keep Screen Geometry And World Claims Separate

A fixed `UIParent` HUD can show useful planar bearings without tracking the
character's physical feet. Character facing, camera orientation, screen position
and terrain projection are separate inputs. A readable player nameplate may
provide an optional anchor; a missing or restricted anchor needs an explicit
fallback. It does not justify inventing a model-feet or ground projector.

RadarRing's earlier strict feet-alignment requirement failed at low camera angles;
the accepted design became a fixed HUD. Record failed acceptance separately from
the replacement requirement. A normal camera view cannot qualify every view.

For readable planar deltas `(dx, dy)` and character facing `f`, derive:

```text
lateral = -dy*cos(f) + dx*sin(f)
forward =  dx*cos(f) + dy*sin(f)
distance = sqrt(dx*dx + dy*dy)
```

The circle projects these components through its yard range. The folded line
uses `x = radius*lateral/distance` for nonzero distance, with fixed front/rear
rows selected by the sign of `forward`; coincident positions need a defined
fallback. This preserves horizontal bearing while separating front and behind.
It is not a distance axis: changing circle range must not move a line bearing.
Distance labels and alerts use the raw distance, not packed or smoothed pixels.
Camera motion must not alter this character-facing model.

## Convert Coordinates At Explicit Boundaries

Historical RadarRing 1.0 stored independent circle/line and HUD/window positions.
The HUD-only 1.2 design stores one position per selected HUD view; it does not
require a standalone window or native player-anchor mode. The scale-conversion
lesson still applies: given guarded positive frame and root effective scales
`F` and `R`, let `q = F/R`:

- A saved root-space offset becomes a frame anchor offset by dividing by `q`.
- A frame center becomes a root-space offset by multiplying by `q`, then
  subtracting the root center expressed in root units.
- Physical cursor pixels and native frame rectangles require their own matching
  scale and coordinate origin; screenshot coordinates are not interchangeable.

Validate finite coordinates, scale bounds and native object readability before
arithmetic. Test unequal effective scales, viewport changes and invalid reads.
For an apparent input failure, verify the owned widget's mouse flag, rectangle,
effective scale and actual hit target before changing event logic. The observed
Alpha 7 missed-click case was resolved by correcting the click, without a source
patch; it did not establish a delayed text-change defect.

## Let Native Sizing Own The Gesture

This is a historical window-sizing recipe from the 1.0 implementation, not an
active feature requirement for the HUD-only 1.2 design.

Capture a validated pre-gesture snapshot once. Pin the passive resize corner,
start native sizing and accept bounded size observations. During a circle sizing
gesture, defer height normalization, layout and rendering writes that would feed
back into native width. Stop sizing first, normalize the committed shape, save
the resulting center, then refresh and commit Undo once.

Handle hide, scale and viewport transitions as explicit gesture termination.
Document whether cancellation keeps the last valid geometry or restores the
previous value; do not make a test adapter silently start a new gesture to pass
a commit assertion. Circle and landscape-line bounds are different contracts.

## Pool Graphics And Share One Composite Footprint

Allocate a bounded marker pool and its textures/font strings up front. Reset
inactive atlas, portrait, symbol, badge, outline and pulse state when reusing a
marker. Cache safe appearance inputs and unchanged text writes. A region-pool
plateau does not mean zero Lua allocations or measured zero idle CPU.

For an assigned icon of size `s`, primary half-size `p` and positive effective
scale `F`, a one-physical-pixel outline has local stroke `o = 1/F`. Eight black
copies of the same native sprite, offset around the main untinted sprite, form a
silhouette; a square backplate is a different visual. Forty pooled markers need
at most 320 extra outline textures for this pattern.

An adjacent right badge with an outer gap of 3 UI units has outer right bound
`p + 3 + s + 2*o`; its vertical half-extent is `max(p, s/2 + o)`. Use the same
pure metrics for painting, packing, labels, hit containment and clipping. Flip
the badge side when necessary; if neither side fits, retain a truthful normal
marker and explain the suppressed assignment on demand. Oversized centered
icons can require a shared plot-radius cap, not an arbitrary per-point bearing
shift. Never merge folded-line hemispheres or borrow an absorbed member's mark.
`+N` counts additional represented members, not extra visible icons.

## Treat Identity And Assignment As Readable Data

Guard native calls and secret/type checks before comparison, formatting, indexing
or arithmetic. A readable GUID is a useful canonical identity across token
reordering and reconnects. Revalidate identity while sampling: token replacement
can occur without the event a cache expected. A restricted GUID must not reuse
the previously cached readable identity. Name fallback is explicitly weaker;
unqualified manual names must resolve uniquely across the full roster.

For raid marks, accept only a readable integer 1 through 8. Distinguish readable
unmarked, unreadable assignment and known assigned state. Single-member failure
must not hide valid peers. Keep unavailable identity/position, filtered members,
offline/dead members, out-of-range members and authoritative absence distinct.
Never describe unknown data as proof that nobody is nearby.

Keep transient alert latches, pulses and interpolation keyed by canonical
identity. Replacements must not inherit them. Small optional smoothing is
presentation-only; large jumps, sharp facing changes, restrictions and context
changes snap or clear it. Alerts retain raw positions, silent first baselines,
hysteresis, a bounded cooldown and explicit clock-reversal recovery.

## Separate Configuration From Activation

Use inert versioned sharing with strict key/type and size limits. RadarRing's
`RRRAID1` recipe uses sorted typed fields and percent-encoded string bytes, with
32 KiB encoded, 12 KiB decoded and 64-field caps. Reject malformed escapes,
duplicate/unknown keys, nonfinite/out-of-bounds numbers, metatables and nested
objects; never evaluate pasted text. Preview is nonmutating; Save stores a named
preset; Apply is a separate user action. The UI checks the exact previewed text
again before Save.

Only explicitly configured manual names/preferences may be shared. Do not collect
roster GUIDs, history or private identity pins into export data. Prepared stack
anchor/distance values are separate from active mechanic mode. Load/zoning stops
the manual monitor, and import, preset Apply or Undo must not reactivate it.

One-level Undo captures validated preferences/positions, not preset collections
or session profiling/test state. Rejects and no-ops preserve the existing entry.
Notify visible controls after committing history, so a native Undo button becomes
enabled immediately; consuming history updates it immediately too. Appearance
changes should not reset unrelated proximity latches or cooldowns.

## Measure And Replay Without Inflating The Claim

Native `C_AddOnProfiler.MeasureCall` reports `elapsedMilliseconds`,
`allocatedBytes` and `deallocatedBytes`. Guard every required finite nonnegative
field; unsupported/error data aborts rather than becoming a fake measurement.
Do not substitute heap deltas, mock timers or forced global collection.

RadarRing's RRBench1 used circle/line cases with 5/20/40 synthetic members,
100 warm calls and 300 measured calls per case. Source identities and settings
must match before comparing runs. Its recorded baseline/after comparison
**established no CPU or allocation improvement**; context changes and variance
limited the inference. Reduced provider reads and unchanged setter calls were
separate functional evidence. Synthetic native profiling does not qualify real
raid performance, GPU cost or combat taint.

Use named deterministic virtual-time replays for roster reorder/replacement,
per-member restrictions and recovery, scale/gesture transitions, fresh runtime
reload, per-character persistence, combat visibility and alert lifecycle. Drive
the actual module/handler boundary rather than duplicate production policy in a
test model. An isolated copied-source mutation should make a meaningful replay
fail. Report named scenario counts separately from repeated primitive guards.

## Provenance And Limits

This original recipe was prepared on 2026-11-28 from the
[RadarRing implementation](https://github.com/SeanShaffer88/RadarRing/tree/4e2897f1c4f5584e33aef08bd669f0d88d658ab1),
its source/API notes and recorded Alpha 6/7 observations. RadarRing's original
code and generated art carry [MIT, copyright 2026 Malikor](https://github.com/SeanShaffer88/RadarRing/blob/4e2897f1c4f5584e33aef08bd669f0d88d658ab1/LICENSE).
The release anchor is [RadarRing v1.0.0](https://github.com/SeanShaffer88/RadarRing/releases/tag/v1.0.0).
No addon runtime, game assets, screenshots, SavedVariables or private roster data
are copied into this knowledge library. This attribution does not assign a
blanket license to the existing library or Blizzard reference material.

The initial Alpha 7 native smoke observed page opening, explicit solo controls,
export/preview/save without Apply, and synthetic circle/line marker views.
Real grouped coordinate/marker restrictions, combat/taint, full accessibility
and Alpha 7 native performance remained unqualified. Offline checks and a
published artifact do not close those gaps. Primary flavor-specific references
and their retained revision notes are listed in [SOURCES.md](../SOURCES.md).

## Classic Polish: Keep Theme Data Separate From Painting

The later `1.1.0-beta.1` candidate used one canonical theme-token map for rings,
window surfaces, readable text, muted labels, focus, shadows and marker plates.
Treat resolved token tables as immutable shared data: painters consume their
values and keep per-marker state in the marker's own cache. Theme selection must
not change bearings, role filters, positions or manual mechanic activation.

For a small visual fingerprint, compare cached scalar fields directly: theme,
size, backplate flag, focus state, assignment mode/size and outline stroke. This
avoids creating a temporary table and concatenated key merely to decide that the
new decoration is unchanged. It is a local paint-cache pattern, not proof that
the entire renderer allocates nothing; other caches and model work can still
allocate. Measure before claiming a speed or allocation improvement.

Pool ring/guide segments, marker plates, highlights, shadows and focus brackets.
Resolution-appropriate native line tessellation can sharpen a circular guide
without redistributing custom copies of Blizzard artwork. Original concept SVGs
are design artifacts, not gameplay textures. Keep one canonical composite metric
for decoration bounds and preserve the representative's own assignment.

Replacement icons are a useful boundary test: focus decoration must be above the
assigned sprite and its outline, yet remain within native layer/sublevel limits.
Its footprint must follow the effective replacement size instead of a stale
primary-marker size. Test the reverse transition too: pooled decoration must
return to the primary footprint after replacement is disabled. Contrast, clipping
and native font/layer rendering still require separate live observations.

## Appearance Drafts: Sample Locally, Apply Once

Project current settings into a fresh, complete, flat appearance-only draft.
Validate a strict whitelist rather than reusing the whole live database. Reject
unknown or missing fields, secret values, invalid types/enums, nested objects and
metatables; return a second isolated copy for preview. A preview operation must
not change live preferences, history, pins, alerts, sampling or private identity.

Create the synthetic preview's frames/textures once. Repaint cached fake circle,
folded-line, standalone-window and icon samples from the validated draft. Do not
temporarily swap the live database, invoke the live renderer or query real unit
positions. Page exit, close and Cancel discard the draft; reopening starts from
current preferences while reusing the same region pool.

Apply validates the entire draft before any write, modifies only its explicit
appearance fields and creates one Undo transaction. Reject an active gesture or
benchmark rather than silently altering that operation. A no-op or rejected draft
preserves history; an unexpected repaint failure restores the previous appearance
preferences and reports failure. Preserve live tracking/geometry, locks, filters,
manual activation, pins and proximity state. Saving/importing appearance data must
not become an indirect mechanic-activation path. Keep shared field-count limits
explicit when adding new preferences.

## Reduced Motion Is An Effective Presentation Policy

A reduced-motion preference can suppress interpolation, periodic pulse modulation
and optional marker fades without rewriting the user's saved smoothing or
reduced-flashing choices. Turning it off then exposes those original preferences.
Alerts continue to use raw positions and their existing cooldown/hysteresis logic.

Identity-aware fades need bounded duration and a bounded marker pool. Clear or
hide immediately on unavailable/restricted data, identity replacement, world/view
changes and other invalidation boundaries; do not fade stale members as if they
were still tracked. Reuse the already-visible update loop and stop all hidden
work. No timer should remain alive solely to complete decorative motion.

## Offline Visual Evidence Has A Deliberate Ceiling

The Classic-polish candidate was checked with Lua 5.1.5 / Interface 16001 offline
contracts. Its original [specification](https://github.com/SeanShaffer88/RadarRing/blob/7a647c19e3b87fc884178987be59f945b1a0097c/docs/SPEC-classic-visual-polish.md),
[concept SVG](https://github.com/SeanShaffer88/RadarRing/blob/7a647c19e3b87fc884178987be59f945b1a0097c/docs/classic-visual-polish-mockup.svg),
[draft-control tests](https://github.com/SeanShaffer88/RadarRing/blob/7a647c19e3b87fc884178987be59f945b1a0097c/tests/visual-settings.lua)
and [pooled-render tests](https://github.com/SeanShaffer88/RadarRing/blob/7a647c19e3b87fc884178987be59f945b1a0097c/tests/visual-polish.lua)
are reference artifacts, not bundled runtime code.

Useful checks include strict native argument/layer boundaries, composite sizes,
unchanged tracking settings, one-Undo Apply, Cancel/close/page-exit isolation,
preview pool reuse, zero preview provider reads, effective motion overrides and
immediate invalidation cleanup. A mockup proves design intent; a native mock proves
its supplied contracts. Neither proves actual font fit, texture/layer appearance,
combat/taint, accessibility, grouped readability or measured performance. No new
live qualification or optimization gain is asserted by these candidate notes.

## Measure Native Text Before Applying An Intentional Cap

The 1.2.0 correction uses the existing pooled FontString with its actual text,
font, size and outline style. Character count and a nominal per-character width
do not reliably fit proportional glyphs, UTF-8 names or suffixes. The target
Forever [GetStringWidth contract](https://github.com/Gethe/wow-ui-source/blob/d9c22e32cb240afb82bb2ecefbb78ef935333f59/Interface/AddOns/Blizzard_APIDocumentationGenerated/SimpleFontStringAPIDocumentation.lua#L339-L351)
returns UI units and can be secret when anchored to secret data. That contract
does not establish equivalent behavior on every client or flavor.

Use the project's guarded native-call boundary, then reject unreadable, failed,
negative, nonfinite or unreasonable width results before arithmetic or cache
use. For the tested styling, `ceil(width) + 2` UI units supplies the measured
natural width plus a small margin. Apply a documented intentional maximum only
after this measurement; do not confuse that cap with the text's natural width
or promise every arbitrarily long name will fit.

Cache just the latest exact text, current font-style identity and successful
width on each existing pooled FontString. A changed text/style must be measured
again; failed reads must remain retryable. This bounds name-churn state without
allocating another measuring region or retaining an ever-growing name table.
If a measurement is unavailable, suppress that label and explain the limitation
on demand while retaining a currently valid readable member marker.

Reserve the measured final **Focus** or **Focus +N** rectangle before secondary
labels. Clamp the label's center using its final half-width and the HUD's inner
edge, symmetrically on both sides. Do not clamp the marker, change its true
bearing or merge front/rear hemispheres to make text fit. Validate the final
rectangle again after any count, font or size change.

The [published 1.2.0 source](https://github.com/SeanShaffer88/RadarRing/tree/9b4cd8a37a17a799d6204b4999da477d1474ff80),
[measurement implementation](https://github.com/SeanShaffer88/RadarRing/blob/9b4cd8a37a17a799d6204b4999da477d1474ff80/Appearance.lua),
[label placement policy](https://github.com/SeanShaffer88/RadarRing/blob/9b4cd8a37a17a799d6204b4999da477d1474ff80/Model.lua)
and [HUD regressions](https://github.com/SeanShaffer88/RadarRing/blob/9b4cd8a37a17a799d6204b4999da477d1474ff80/tests/hud-views.lua)
retain the concrete pattern. Recorded 1920x1080 native synthetic-party observations
showed four synthetic short-name labels fitting their measured native widths and
size-16 Focus text contained at both edges. Together with offline width/edge
reproductions, these are bounded evidence, not real-group,
all-font/all-DPI, accessibility, combat/taint or performance qualification. The
[verification record](https://github.com/SeanShaffer88/RadarRing/blob/9b4cd8a37a17a799d6204b4999da477d1474ff80/docs/LIVE-VERIFICATION.md)
must govern any stronger claim about what was actually rechecked in the client.

For auxiliary access such as a minimap options icon, keep the owned button under
the relevant native UI parent rather than the hidden/locked/click-through HUD.
Use geometry appropriate to the actual minimap shape instead of assuming a
round rim. Missing host UI must leave the slash/options path available. Source
and mock checks do not prove the native hit region or tooltip fit.

## Compose independent opacity from owned base state

Separate guide opacity from member-marker opacity when users need independent controls. Validate each ordinary percent preference, then derive its layer factor as `1 - percent / 100`. Repaint from canonical style color and vertex alpha; never multiply the previously rendered alpha on each refresh. The resulting opacity is the style alpha times the layer factor, the component's existing outside/fade policy, and inherited overall HUD opacity. Apply each factor once at its owning level.

Hierarchy determines ownership. Marker children can inherit the marker frame's outside/fade composition. Connectors and dots parented directly to the HUD need the marker layer factor explicitly, while retaining their own existing outside/fade policy. A Focus arrow and member name belong to member presentation; a Status summary, alert, test banner, settings panel, and minimap button do not. Reset pooled text alpha when changing from Focus to Status so a previous view cannot dim the next one.

Keep these ordinary Display preferences outside a strict appearance-draft Apply whitelist when they are not part of that transaction. A detached synthetic preview can read their validated live base factors without gaining permission to overwrite them. Test repeated and alternating 0/50/100 values across views and themes, pooled-view transitions, existing fades and outside markers, reduced-motion behavior, and preset/pin/share boundaries. Check effective output against base inputs rather than against the previous output.

RadarRing 1.2.1 demonstrates this separation for Forever Interface 16001 and Lua 5.1.5. Its opacity changes have offline coverage; native slider fit and alpha behavior remain untested. Earlier native label/layout observations do not qualify the new opacity controls. See the [published release](https://github.com/SeanShaffer88/RadarRing/releases/tag/v1.2.1), [guide/member composition](https://github.com/SeanShaffer88/RadarRing/blob/e212680179177b501c34df64828fdcc2ef79191a/Radar.lua), [style and preview painting](https://github.com/SeanShaffer88/RadarRing/blob/e212680179177b501c34df64828fdcc2ef79191a/Appearance.lua), and [five focused regression groups](https://github.com/SeanShaffer88/RadarRing/blob/e212680179177b501c34df64828fdcc2ef79191a/tests/transparency.lua).
