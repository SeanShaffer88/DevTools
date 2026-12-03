# Game Asset Sources and Licenses

Provenance ledger for the curated free Godot game assets in [`vendor/`](vendor/).
Every file is an exact upstream copy pinned to a commit and SHA-256 (see [`manifest.json`](manifest.json) for the cryptographic inventory).
License evidence was read from each original source on **2026-12-03**. Nothing here was executed, installed or imported into Godot; these are data files only.

## License summary

| Source | Repository license | Asset license | Attribution required |
| --- | --- | --- | --- |
| Kenney Starter Kits (official `KenneyNL` GitHub) | MIT | **CC0-1.0** (2D sprites, 3D models, sound effects, per each README) | No (CC0); courtesy credits preserved below |
| Godot Demo Projects (`godotengine/godot-demo-projects`) | MIT | MIT | Retain MIT notice (kept in each pack `LICENSE`) |

CC0-1.0: https://creativecommons.org/publicdomain/zero/1.0/ — public-domain dedication, free for any use including commercial, no attribution required, redistribution permitted.
MIT: full text retained in every pack's `LICENSE`. Kenney asset CC0 grant is stated verbatim in each pack's `SOURCE-README.md`.

## Verification

```text
python -m unittest discover -s development/tests -p test_game_assets.py -v
```
The offline test re-hashes every vendored file against `manifest.json`, confirms each pack carries a `LICENSE`, and rejects unlisted or oversized files. It performs no network access and runs no asset code.

## Kenney Starter Kit — Racing (`kenney-racing`)

- **Original source:** https://github.com/KenneyNL/Starter-Kit-Racing/tree/2f2e5f2646dda89cb21d4e8539bab60c6e955dc8
- **Repository:** `KenneyNL/Starter-Kit-Racing` @ `2f2e5f2646dda89cb21d4e8539bab60c6e955dc8`
- **License:** repository MIT; assets **CC0-1.0**. See [`vendor/kenney-racing/LICENSE`](vendor/kenney-racing/LICENSE) and [`vendor/kenney-racing/SOURCE-README.md`](vendor/kenney-racing/SOURCE-README.md).
- **Files:** 21 (1,492,372 bytes)
- **Notes:** 3D track/vehicle models, colormap texture, smoke VFX sprite and engine/impact/skid audio. The skid sound (audio/skid.ogg) was made by Landeplage and is CC0. FBX collision meshes (proprietary format) and branding images excluded.

| File | Category | Bytes |
| --- | --- | --- |
| `models/decoration-empty.glb` | 3d-model | 55,764 |
| `models/decoration-forest.glb` | 3d-model | 189,784 |
| `models/decoration-tents.glb` | 3d-model | 168,004 |
| `models/track-bump.glb` | 3d-model | 17,888 |
| `models/track-corner.glb` | 3d-model | 103,480 |
| `models/track-finish.glb` | 3d-model | 24,544 |
| `models/track-straight.glb` | 3d-model | 11,080 |
| `models/track-tents.glb` | 3d-model | 167,988 |
| `models/vehicle-motorcycle.glb` | 3d-model | 97,172 |
| `models/vehicle-truck-green.glb` | 3d-model | 104,228 |
| `models/vehicle-truck-purple.glb` | 3d-model | 78,552 |
| `models/vehicle-truck-red.glb` | 3d-model | 92,436 |
| `models/vehicle-truck-yellow.glb` | 3d-model | 93,480 |
| `models/Textures/colormap.png` | texture | 10,219 |
| `sprites/smoke.png` | vfx | 3,655 |
| `audio/engine-motorcycle.ogg` | audio | 104,279 |
| `audio/engine.ogg` | audio | 111,411 |
| `audio/impact.ogg` | audio | 11,616 |
| `audio/skid.ogg` | audio | 42,919 |
| `LICENSE` | license | 1,063 |
| `SOURCE-README.md` | doc | 2,810 |

## Kenney Starter Kit — Match-3 (`kenney-match3`)

- **Original source:** https://github.com/KenneyNL/Starter-Kit-Match-3/tree/4ddb3d2a50cbf247c79cafe9e7884d7d8f99c012
- **Repository:** `KenneyNL/Starter-Kit-Match-3` @ `4ddb3d2a50cbf247c79cafe9e7884d7d8f99c012`
- **License:** repository MIT; assets **CC0-1.0**. See [`vendor/kenney-match3/LICENSE`](vendor/kenney-match3/LICENSE) and [`vendor/kenney-match3/SOURCE-README.md`](vendor/kenney-match3/SOURCE-README.md).
- **Files:** 12 (392,248 bytes)
- **Notes:** 2D gem/grass/spikes tiles, hand cursors, sparkle VFX, background and tile sound effects. Brand-logo tiles tile-godot.png (Godot logo by Kay Lousberg) and tile-kenney.png excluded to avoid Godot-logo CC-BY/trademark ambiguity.

| File | Category | Bytes |
| --- | --- | --- |
| `sprites/backgrounds/background.png` | sprite | 347,500 |
| `sprites/cursors/cursor-hand-closed.png` | sprite | 743 |
| `sprites/cursors/cursor-hand-open.png` | sprite | 986 |
| `sprites/tiles/tile-gem.png` | sprite | 2,718 |
| `sprites/tiles/tile-grass.png` | sprite | 5,448 |
| `sprites/tiles/tile-spikes.png` | sprite | 10,455 |
| `sprites/particles/sparkle.png` | vfx | 2,147 |
| `sounds/tile-land.ogg` | audio | 5,720 |
| `sounds/tile-match.ogg` | audio | 6,785 |
| `sounds/tile-swap.ogg` | audio | 6,669 |
| `LICENSE` | license | 1,063 |
| `SOURCE-README.md` | doc | 2,014 |

## Kenney Starter Kit — 3D Platformer (`kenney-platformer`)

- **Original source:** https://github.com/KenneyNL/Starter-Kit-3D-Platformer/tree/3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0
- **Repository:** `KenneyNL/Starter-Kit-3D-Platformer` @ `3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0`
- **License:** repository MIT; assets **CC0-1.0**. See [`vendor/kenney-platformer/LICENSE`](vendor/kenney-platformer/LICENSE) and [`vendor/kenney-platformer/SOURCE-README.md`](vendor/kenney-platformer/SOURCE-README.md).
- **Files:** 27 (464,270 bytes)
- **Notes:** Platforms, bricks, coins, cloud, flag, grass; character.glb carries 4 animation clips (static/idle/walk/jump); dust/brick-particle VFX meshes; particle/blob-shadow/coin sprites; jump/coin/land/walking/break/fall audio. Lilita One font (OFL) and 3.9 MB skybox excluded.

| File | Category | Bytes |
| --- | --- | --- |
| `models/block-coin.glb` | 3d-model | 66,092 |
| `models/brick.glb` | 3d-model | 22,408 |
| `models/cloud.glb` | 3d-model | 23,788 |
| `models/coin.glb` | 3d-model | 22,124 |
| `models/flag.glb` | 3d-model | 13,276 |
| `models/grass-small.glb` | 3d-model | 9,048 |
| `models/grass.glb` | 3d-model | 9,028 |
| `models/platform-falling.glb` | 3d-model | 17,048 |
| `models/platform-grass-large-round.glb` | 3d-model | 11,316 |
| `models/platform-large.glb` | 3d-model | 24,064 |
| `models/platform-medium.glb` | 3d-model | 17,908 |
| `models/platform.glb` | 3d-model | 13,352 |
| `models/character.glb` | animation | 87,624 |
| `sprites/blob_shadow.png` | sprite | 15,168 |
| `sprites/coin.png` | sprite | 5,062 |
| `models/Textures/colormap.png` | texture | 10,108 |
| `models/brick-particle.glb` | vfx | 6,648 |
| `models/dust.glb` | vfx | 34,372 |
| `sprites/particle.png` | vfx | 1,750 |
| `sounds/break.ogg` | audio | 10,784 |
| `sounds/coin.ogg` | audio | 6,620 |
| `sounds/fall.ogg` | audio | 11,313 |
| `sounds/jump.ogg` | audio | 5,805 |
| `sounds/land.ogg` | audio | 5,885 |
| `sounds/walking.ogg` | audio | 10,929 |
| `LICENSE` | license | 1,062 |
| `SOURCE-README.md` | doc | 1,688 |

## Kenney Starter Kit — City Builder (`kenney-city`)

- **Original source:** https://github.com/KenneyNL/Starter-Kit-City-Builder/tree/4535092b740b378b700efd9df9e27a631815b84a
- **Repository:** `KenneyNL/Starter-Kit-City-Builder` @ `4535092b740b378b700efd9df9e27a631815b84a`
- **License:** repository MIT; assets **CC0-1.0**. See [`vendor/kenney-city/LICENSE`](vendor/kenney-city/LICENSE) and [`vendor/kenney-city/SOURCE-README.md`](vendor/kenney-city/SOURCE-README.md).
- **Files:** 31 (1,680,548 bytes)
- **Notes:** Buildings, roads, pavement, grass/trees 3D models; selector/coin sprites; ambience loop plus placement/removal/rotate/toggle audio. Lilita One font (OFL), instructions overlay and branding excluded.

| File | Category | Bytes |
| --- | --- | --- |
| `models/building-garage.glb` | 3d-model | 19,204 |
| `models/building-small-a.glb` | 3d-model | 39,660 |
| `models/building-small-b.glb` | 3d-model | 49,764 |
| `models/building-small-c.glb` | 3d-model | 70,088 |
| `models/building-small-d.glb` | 3d-model | 39,348 |
| `models/grass-trees-tall.glb` | 3d-model | 47,016 |
| `models/grass-trees.glb` | 3d-model | 38,160 |
| `models/grass.glb` | 3d-model | 4,604 |
| `models/pavement-fountain.glb` | 3d-model | 14,076 |
| `models/pavement.glb` | 3d-model | 3,620 |
| `models/road-corner.glb` | 3d-model | 11,096 |
| `models/road-intersection.glb` | 3d-model | 13,140 |
| `models/road-split.glb` | 3d-model | 9,400 |
| `models/road-straight-lightposts.glb` | 3d-model | 18,216 |
| `models/road-straight.glb` | 3d-model | 6,148 |
| `sprites/coin.png` | sprite | 5,062 |
| `sprites/selector.png` | sprite | 791 |
| `models/Textures/colormap.png` | texture | 10,108 |
| `sounds/ambience.ogg` | audio | 1,197,592 |
| `sounds/placement-a.ogg` | audio | 7,021 |
| `sounds/placement-b.ogg` | audio | 7,030 |
| `sounds/placement-c.ogg` | audio | 6,773 |
| `sounds/placement-d.ogg` | audio | 6,762 |
| `sounds/removal-a.ogg` | audio | 11,203 |
| `sounds/removal-b.ogg` | audio | 10,397 |
| `sounds/removal-c.ogg` | audio | 10,543 |
| `sounds/removal-d.ogg` | audio | 10,781 |
| `sounds/rotate.ogg` | audio | 4,350 |
| `sounds/toggle.ogg` | audio | 4,180 |
| `LICENSE` | license | 1,062 |
| `SOURCE-README.md` | doc | 3,353 |

## Kenney Starter Kit — Basic Scene (Mini Arena) (`kenney-arena`)

- **Original source:** https://github.com/KenneyNL/Starter-Kit-Basic-Scene/tree/a6927e66ff8dd8e173660ce4825abe773c65f683
- **Repository:** `KenneyNL/Starter-Kit-Basic-Scene` @ `a6927e66ff8dd8e173660ce4825abe773c65f683`
- **License:** repository MIT; assets **CC0-1.0**. See [`vendor/kenney-arena/LICENSE`](vendor/kenney-arena/LICENSE) and [`vendor/kenney-arena/SOURCE-README.md`](vendor/kenney-arena/SOURCE-README.md).
- **Files:** 25 (560,650 bytes)
- **Notes:** Mini Arena medieval kit: walls, columns, stairs, statue, tree, trophy, weapons and banner. character-soldier.glb carries 32 animation clips (idle/walk/sprint/jump/fall/crouch/sit/drive/die/pick-up/emotes/holding and more).

| File | Category | Bytes |
| --- | --- | --- |
| `models/banner.glb` | 3d-model | 22,108 |
| `models/block.glb` | 3d-model | 2,804 |
| `models/border-corner.glb` | 3d-model | 11,124 |
| `models/border-straight.glb` | 3d-model | 6,520 |
| `models/bricks.glb` | 3d-model | 13,192 |
| `models/column-damaged.glb` | 3d-model | 14,308 |
| `models/column.glb` | 3d-model | 17,140 |
| `models/floor-detail.glb` | 3d-model | 6,484 |
| `models/floor.glb` | 3d-model | 1,796 |
| `models/stairs-corner-inner.glb` | 3d-model | 7,584 |
| `models/stairs-corner.glb` | 3d-model | 8,752 |
| `models/stairs.glb` | 3d-model | 5,244 |
| `models/statue.glb` | 3d-model | 51,012 |
| `models/tree.glb` | 3d-model | 34,164 |
| `models/trophy.glb` | 3d-model | 23,752 |
| `models/wall-corner.glb` | 3d-model | 22,476 |
| `models/wall-gate.glb` | 3d-model | 31,064 |
| `models/wall.glb` | 3d-model | 16,000 |
| `models/weapon-rack.glb` | 3d-model | 20,056 |
| `models/weapon-spear.glb` | 3d-model | 7,152 |
| `models/weapon-sword.glb` | 3d-model | 9,340 |
| `models/character-soldier.glb` | animation | 215,704 |
| `models/Textures/colormap.png` | texture | 10,306 |
| `LICENSE` | license | 1,063 |
| `SOURCE-README.md` | doc | 1,505 |

## Kenney Starter Kit — FPS (`kenney-fps`)

- **Original source:** https://github.com/KenneyNL/Starter-Kit-FPS/tree/185fd2326d74a5cf858cffc616f87cf9696f9cc0
- **Repository:** `KenneyNL/Starter-Kit-FPS` @ `185fd2326d74a5cf858cffc616f87cf9696f9cc0`
- **License:** repository MIT; assets **CC0-1.0**. See [`vendor/kenney-fps/LICENSE`](vendor/kenney-fps/LICENSE) and [`vendor/kenney-fps/SOURCE-README.md`](vendor/kenney-fps/SOURCE-README.md).
- **Files:** 18 (322,550 bytes)
- **Notes:** Blaster weapons, flying enemy and wall models; crosshair/hit/burst sprites; blaster/enemy/weapon-change audio. Lilita One font (OFL), skybox and environment models duplicated from other kits excluded.

| File | Category | Bytes |
| --- | --- | --- |
| `models/blaster-repeater.glb` | 3d-model | 66,288 |
| `models/blaster.glb` | 3d-model | 59,552 |
| `models/enemy-flying.glb` | 3d-model | 57,828 |
| `models/wall-high.glb` | 3d-model | 20,492 |
| `models/wall-low.glb` | 3d-model | 17,456 |
| `sprites/crosshair-repeater.png` | sprite | 3,165 |
| `sprites/crosshair.png` | sprite | 3,512 |
| `models/Textures/colormap.png` | texture | 9,265 |
| `sprites/burst.png` | vfx | 6,292 |
| `sprites/hit.png` | vfx | 3,808 |
| `sounds/blaster.ogg` | audio | 14,032 |
| `sounds/blaster_repeater.ogg` | audio | 13,024 |
| `sounds/enemy_attack.ogg` | audio | 8,989 |
| `sounds/enemy_destroy.ogg` | audio | 17,737 |
| `sounds/enemy_hurt.ogg` | audio | 6,135 |
| `sounds/weapon_change.ogg` | audio | 11,694 |
| `LICENSE` | license | 1,062 |
| `SOURCE-README.md` | doc | 2,219 |

## Godot Demo Projects — 2D Platformer (`godot-demo-platformer`)

- **Original source:** https://github.com/godotengine/godot-demo-projects/tree/281a99f02178db944bcddef39aa694e3bfbe354a/2d/platformer
- **Repository:** `godotengine/godot-demo-projects` @ `281a99f02178db944bcddef39aa694e3bfbe354a`
- **Subdirectory:** `2d/platformer`
- **License:** repository MIT; assets **MIT**. See [`vendor/godot-demo-platformer/LICENSE`](vendor/godot-demo-platformer/LICENSE) and [`vendor/godot-demo-platformer/SOURCE-README.md`](vendor/godot-demo-platformer/SOURCE-README.md).
- **Files:** 36 (479,791 bytes)
- **Notes:** Pixel-art tileset (tiles.webp), robot/enemy/coin/bullet sprites, platforms, props, backgrounds, touch-button UI and jump/shoot/coin/explode/hit sound effects. Music "Pompy" by Hubert Lamontagne (third-party) and kenney_mini_square.ttf font excluded.

| File | Category | Bytes |
| --- | --- | --- |
| `level/tiles.webp` | tileset | 10,654 |
| `enemy/enemy.webp` | sprite | 9,930 |
| `gui/touch_button_fire.webp` | sprite | 670 |
| `gui/touch_button_jump.webp` | sprite | 560 |
| `gui/touch_button_left.webp` | sprite | 532 |
| `gui/touch_button_right.webp` | sprite | 536 |
| `level/background/cloud_1.webp` | sprite | 830 |
| `level/background/cloud_2.webp` | sprite | 7,808 |
| `level/background/cloud_3.webp` | sprite | 1,064 |
| `level/background/distant_platforms_1.webp` | sprite | 9,810 |
| `level/background/distant_platforms_2.webp` | sprite | 9,116 |
| `level/background/sky.webp` | sprite | 26,934 |
| `level/coin.webp` | sprite | 1,318 |
| `level/platforms/moving_platform.webp` | sprite | 1,404 |
| `level/platforms/one_way_platform.webp` | sprite | 1,324 |
| `level/props/bush_1.webp` | sprite | 726 |
| `level/props/fern_1.webp` | sprite | 850 |
| `level/props/flower_1.webp` | sprite | 190 |
| `level/props/grass_1.webp` | sprite | 294 |
| `level/props/grass_2.webp` | sprite | 276 |
| `level/props/grass_3.webp` | sprite | 294 |
| `level/props/ground_flowers_1.webp` | sprite | 90 |
| `level/props/rock_1.webp` | sprite | 656 |
| `level/props/tree_1.webp` | sprite | 2,474 |
| `level/props/tree_2.webp` | sprite | 2,472 |
| `level/props/vine_1.webp` | sprite | 156 |
| `level/props/vine_2.webp` | sprite | 178 |
| `player/bullet.webp` | sprite | 154 |
| `player/robot.webp` | sprite | 13,070 |
| `enemy/explode.wav` | audio | 75,832 |
| `enemy/hit.wav` | audio | 71,932 |
| `player/coin_pickup.wav` | audio | 63,952 |
| `player/jump.wav` | audio | 82,076 |
| `player/shoot.wav` | audio | 78,888 |
| `LICENSE` | license | 1,134 |
| `SOURCE-README.md` | doc | 1,607 |

## Godot Demo Projects — 2D Isometric (`godot-demo-isometric`)

- **Original source:** https://github.com/godotengine/godot-demo-projects/tree/281a99f02178db944bcddef39aa694e3bfbe354a/2d/isometric
- **Repository:** `godotengine/godot-demo-projects` @ `281a99f02178db944bcddef39aa694e3bfbe354a`
- **Subdirectory:** `2d/isometric`
- **License:** repository MIT; assets **MIT**. See [`vendor/godot-demo-isometric/LICENSE`](vendor/godot-demo-isometric/LICENSE) and [`vendor/godot-demo-isometric/SOURCE-README.md`](vendor/godot-demo-isometric/SOURCE-README.md).
- **Files:** 20 (486,693 bytes)
- **Notes:** Isometric tileset (isotiles.png) and dungeon decorations (fire/glow/sparkle VFX among them). The 3 MB goblin.png player spritesheet excluded to keep the pack lean.

| File | Category | Bytes |
| --- | --- | --- |
| `tileset/isotiles.png` | tileset | 227,977 |
| `decorations/banner.png` | sprite | 11,751 |
| `decorations/bone_pile_1.png` | sprite | 4,616 |
| `decorations/bone_pile_2.png` | sprite | 4,275 |
| `decorations/candle.png` | sprite | 4,008 |
| `decorations/coin_pile.png` | sprite | 5,132 |
| `decorations/crow_looking.png` | sprite | 79,267 |
| `decorations/crow_sleep.png` | sprite | 51,784 |
| `decorations/drape_1.png` | sprite | 9,403 |
| `decorations/paw_prints.png` | sprite | 6,974 |
| `decorations/rug_1.png` | sprite | 35,132 |
| `decorations/shadow_gradient.png` | sprite | 5,244 |
| `decorations/vase_1.png` | sprite | 6,262 |
| `decorations/vase_2.png` | sprite | 4,081 |
| `decorations/wall_skull.png` | sprite | 14,174 |
| `decorations/fire.png` | vfx | 5,204 |
| `decorations/glow.png` | vfx | 2,307 |
| `decorations/sparkle.png` | vfx | 6,741 |
| `LICENSE` | license | 1,134 |
| `SOURCE-README.md` | doc | 1,227 |

## Godot Demo Projects — 2D Hexagonal Map (`godot-demo-hex`)

- **Original source:** https://github.com/godotengine/godot-demo-projects/tree/281a99f02178db944bcddef39aa694e3bfbe354a/2d/hexagonal_map
- **Repository:** `godotengine/godot-demo-projects` @ `281a99f02178db944bcddef39aa694e3bfbe354a`
- **Subdirectory:** `2d/hexagonal_map`
- **License:** repository MIT; assets **MIT**. See [`vendor/godot-demo-hex/LICENSE`](vendor/godot-demo-hex/LICENSE) and [`vendor/godot-demo-hex/SOURCE-README.md`](vendor/godot-demo-hex/SOURCE-README.md).
- **Files:** 29 (522,744 bytes)
- **Notes:** 26 hexagon terrain tiles (WWT-01..26) and a troll character sprite.

| File | Category | Bytes |
| --- | --- | --- |
| `tiles/WWT-01.png` | tileset | 18,818 |
| `tiles/WWT-02.png` | tileset | 20,256 |
| `tiles/WWT-03.png` | tileset | 20,761 |
| `tiles/WWT-04.png` | tileset | 19,069 |
| `tiles/WWT-05.png` | tileset | 20,513 |
| `tiles/WWT-06.png` | tileset | 20,986 |
| `tiles/WWT-07.png` | tileset | 20,629 |
| `tiles/WWT-08.png` | tileset | 20,525 |
| `tiles/WWT-09.png` | tileset | 20,476 |
| `tiles/WWT-10.png` | tileset | 20,584 |
| `tiles/WWT-11.png` | tileset | 20,076 |
| `tiles/WWT-12.png` | tileset | 20,131 |
| `tiles/WWT-13.png` | tileset | 18,330 |
| `tiles/WWT-14.png` | tileset | 18,928 |
| `tiles/WWT-15.png` | tileset | 19,825 |
| `tiles/WWT-16.png` | tileset | 19,175 |
| `tiles/WWT-17.png` | tileset | 19,156 |
| `tiles/WWT-18.png` | tileset | 20,600 |
| `tiles/WWT-19.png` | tileset | 19,941 |
| `tiles/WWT-20.png` | tileset | 19,510 |
| `tiles/WWT-21.png` | tileset | 19,593 |
| `tiles/WWT-22.png` | tileset | 19,622 |
| `tiles/WWT-23.png` | tileset | 19,269 |
| `tiles/WWT-24.png` | tileset | 18,315 |
| `tiles/WWT-25.png` | tileset | 19,399 |
| `tiles/WWT-26.png` | tileset | 19,779 |
| `troll.png` | sprite | 7,056 |
| `LICENSE` | license | 1,134 |
| `SOURCE-README.md` | doc | 288 |

## Godot Demo Projects — 2D Particles (`godot-demo-particles`)

- **Original source:** https://github.com/godotengine/godot-demo-projects/tree/281a99f02178db944bcddef39aa694e3bfbe354a/2d/particles
- **Repository:** `godotengine/godot-demo-projects` @ `281a99f02178db944bcddef39aa694e3bfbe354a`
- **Subdirectory:** `2d/particles`
- **License:** repository MIT; assets **MIT**. See [`vendor/godot-demo-particles/LICENSE`](vendor/godot-demo-particles/LICENSE) and [`vendor/godot-demo-particles/SOURCE-README.md`](vendor/godot-demo-particles/SOURCE-README.md).
- **Files:** 7 (26,987 bytes)
- **Notes:** Particle/VFX textures: fire, smoke, spark, an explosion flipbook and a mask.

| File | Category | Bytes |
| --- | --- | --- |
| `fire_particle.png` | vfx | 1,722 |
| `flipbook.png` | vfx | 16,846 |
| `mask.png` | vfx | 2,929 |
| `smoke_particle.png` | vfx | 3,463 |
| `spark_particle2.png` | vfx | 211 |
| `LICENSE` | license | 1,134 |
| `SOURCE-README.md` | doc | 682 |

## Excluded candidates (and why)

| Candidate | Reason for exclusion |
| --- | --- |
| **Quaternius** 3D packs (quaternius.com) | As of 2026-08-28 the original source uses the custom **Quaternius Asset License (QAL) v1.0**, which expressly forbids redistributing the assets themselves as standalone/bundled asset packs. Older packs were CC0, but per-file historical licensing could not be verified, so nothing was copied. |
| Kenney brand-logo tiles (`tile-godot.png`, `tile-kenney.png`) | The Godot logo is CC-BY-4.0/trademarked by the Godot Foundation; avoided to keep the pack unambiguously CC0/MIT. |
| Lilita One font (Kenney kits) | SIL Open Font License — separate copyleft-style notice obligations; not needed for the asset pack. |
| Kenney `skybox.png` (3.9 MB) and Godot isometric `goblin.png` (3 MB) | Excluded to keep the pack lean; available at the pinned sources if needed. |
| Godot 2D platformer music "Pompy" (Hubert Lamontagne) | Third-party music credited only via a SoundCloud link; explicit redistribution grant not established from the original source. |
| Kenney Racing `.fbx` collision meshes | Proprietary Autodesk format; GLB track pieces included instead. |
| KayKit-Hexagons (KenneyNL mirror) | Godot 3.3.2 project; original model source is an itch.io page (KayKit Medieval Builder Pack) whose terms could not be verified from an allowed host. |
| `godot-demo-projects` `squash_the_creeps` | Models are static (0 animation clips); its music is CC-BY-3.0 (HorrorPen) and font OFL, adding attribution overhead with no animation benefit. |

## Relationship to other DevTools asset material

- This pack is **third-party** free art/audio, distinct from the original procedural media in [`development/starter-assets/`](../../development/starter-assets/README.md) (DevTools MIT, generated).
- It complements the discovery references in [`godot/docs/07-asset-store.md`](../docs/07-asset-store.md); unlike those link-only catalogs, these are verified local payloads with pinned provenance.
- The machine-local `GodotAssets` library referenced in the asset-store guide is external to this repository and is not modified here.
