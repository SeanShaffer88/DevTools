# Seeded Endless Worlds And Save Isolation

Original operational notes, December 3, 2026. Observed implementation context: JavaScript/Node.js 26.14.0, Three.js 0.187.0, Chrome 158 on Windows. These are reusable design and verification lessons; no private application source or reference artwork is copied here.

## Route Identity And Coordinates

- Removing a route modulo is only the first step. Scenery identity, district order, road noise, lamps, puddles, and landmark placement must also use absolute chunk identity and a persisted route seed.
- Mix both high and low limbs of safe-integer chunk indices. Truncating the index to a 32-bit bitwise value alone imposes a distant artificial repeat. A finite hash may still produce individual matching features; do not claim collision-free or mathematically infinite content.
- Two-scale signed value noise with quintic interpolation provides C2 joins and analytically bounded slope/curvature. Keep curve limits independent from vehicle acceleration, steering bounds, and recentering so visual variety does not accidentally change handling.
- Pure, randomly accessible generation avoids an ever-growing history cache. Seeded permutations can vary eight-theme groups; swapping a group's first two entries when its first equals the preceding group's last avoids adjacent duplicates. The raw preceding last entry is unchanged by that swap, so computing it needs no recursive history.
- Compute one floating origin per chunk and share it across camera, road, scenery, lights, ground, and reflection geometry. Rebase before rendering. The shader's wet-texture phase also needs a bounded origin correction so surface patterns do not jump at a rebase.
- Retained chunks must keep their absolute features. Select district structure and plaza membership from object positions, not the rider's current theme. Blend atmosphere separately over a travel interval.
- Numerical import/save horizons should reject unsafe checkpoints visibly rather than wrap them into earlier progress. State the practical precision limit honestly; it is not a route period.

## Landmark Visibility And Resource Bounds

- A landmark counter is not visual proof. In the observed game, clocks and domes existed but continuous frontage hid them. Actual approach screenshots exposed the problem.
- Deterministic side plazas around absolute landmark positions reveal them without camera-dependent disappearance. Search candidate landmarks beyond the visible window so recycling does not change the gap decision for retained buildings.
- Calculate worst-case instance capacity from district decorations plus overlapping landmark slots. An initial capacity of 20 decorative rose faces was insufficient under a conservative 30-face bound; reserving 32 kept allocations fixed without increasing active draws.
- Distinguish CPU structural probes from GPU/browser evidence. One observed run tested 504 scenery windows across 24 seeds, all eight districts, all non-empty landmark families, the former route boundary, large origins, high index limbs, and a near-horizon position. Comparing retained matrices across rebases found only Float32-scale rounding, not feature swaps.
- Do not use strict equality for reconstructed fractional world coordinates. An observed test compared −39.99000000000001 with −39.99; a small distance-aware ULP tolerance corrected the test while retaining local bounds and continuity assertions.

## Save Migration With Older Builds Still Open

- A new reader's conflict guard cannot stop an older build from blindly writing the old primary key. Putting a new schema in that same key can therefore lose the new record when an old tab closes.
- Use an isolated new primary key. Read it first; consult the legacy key only when the new primary is absent. Preserve an exact, bounded imported raw snapshot before the first new-format write. Never modify the old primary or its existing recovery record.
- Track the compare-before-write baseline against the new primary, including a null baseline during legacy import. Late writes to the old key then cannot replace the new record.
- An unsupported future primary must remain untouched, with no fallback to legacy. Quota denial, occupied recovery storage, oversized/corrupt input, and competing new-primary writes need explicit preservation outcomes while the game remains playable.
- Read/compare/write using localStorage is best-effort conflict detection, not atomic compare-and-swap. Document that limitation.

Observed validation included 34 domain tests plus real-browser old-tab isolation, legacy import, unsupported-version preservation, actual travel beyond the former loop boundary, and floating-origin crossings around 100,000,000 m. Physical-device performance, GPU timing, accessibility, and subjective comfort are separate qualifications.

## Resident Landmark Descriptors

Later effects should consume canonical metadata emitted alongside actual generated geometry rather than independently guessing landmark layouts from type names. In a later local case, guessed bridge heights and memorial offsets produced misplaced glows; a bounded immutable resident registry fixed that discrepancy.

Publish the registry atomically after a complete scenery/road/reflection-origin rebuild. Include a stable identity, actual structural theme, absolute route distance, geometry-derived anchor/extent in the current local frame, and only resident objects. Reuse the frozen array until the next rebuild. Reveal effects intersect their desired IDs with that registry; absent resident means no halo/light. A postcard journal can consume the same descriptors after render and persist metadata while excluding transient local coordinates.

Independent CPU probes checked 320 windows, 1,279 actual descriptors, frozen anchors, unknown-target hiding, bounded disposal, and nearby-journal deduplication. Actual browser checks separately confirmed generated-landmark references and far rebasing. These observations do not turn CPU mocks into GPU evidence, or metadata counters into proof of visible effects.
