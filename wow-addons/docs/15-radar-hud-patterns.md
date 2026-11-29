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

Store independent positions for circle/line and HUD/window views. Given guarded
positive frame and root effective scales `F` and `R`, let `q = F/R`:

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
