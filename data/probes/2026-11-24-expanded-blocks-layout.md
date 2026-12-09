# 2026-11-24 — the expanded blocks in the game witness

## What was attempted

The details overlay gained three blocks under the six tiles: the measured imbue
target, the good/bad hero tiers, and the expanded effective-stat table. They were
built, packed and installed (build 6865, sha256 `76596575…`). The browser witness
showed all three reading correctly from `data/items.json`.

## What the game showed

The owner's screenshot of the See Details overlay in build 6865:

- the Imbue-target heading and its ability line drew over the Matchups heading;
- the Matchups heading drew over the "no matchup rows" sentence;
- the Effective-stats heading drew over the first `Max Health` row.

The values themselves were correct (`Max Health 855`, `base 780 · this item`;
`Ability Range 5%`, `640 souls / +1%`; WPA -6.71% for Lash, Statlocker #71/167).

## Measurement

The new containers are `flow-children` panels with no `height`. In Panorama a panel
without an explicit height, `fit-children`, or a `min-height` occupies zero rows, so
the next sibling in `SoulLensBody` starts at the same y. The existing grid worked
because `.SoulLensGrid` already carried `height: fit-children`; the new blocks copied
the flow but not that line. The browser witness cannot catch this: a DOM `div` sizes
itself from its children, so the same CSS renders correctly there.

## Fix

`panorama/styles/soul_lens.css` now gives every new flow container a height:

- `.SoulLensSubHead` — `height: fit-children; min-height: 22px`
- `.SoulLensImbue`, `.SoulLensImbueRow`, `.SoulLensImbueText` — `height: fit-children`;
  the row keeps `min-height: 48px` for its 40 px icon
- `.SoulLensMatch`, `.SoulLensMatchTier` — `height: fit-children`/`46px`
- `.SoulLensDetail`, `.SoulLensDetailRows`, `.SoulLensDetailRow` — `height: fit-children`;
  rows keep `min-height: 20px`

The screenshot is kept as `data/shots/2026-11-24-expanded-blocks-overlap.webp`.

## Second witness: the card runs past 1080p

The owner sent three more shots from the same installed build (still the old CSS),
two of them showing the expanded table cut off at the bottom of a 1080p card:
Glass Cannon's list ends at `Weapon Damage`; Hunter's Aura's ends at `Stun Duration`.
The stock details layout has no scroll container and no height cap (grepped
`data/live2/panorama/layout/tooltips/citadel_tooltip_mod_details.xml` for
`overflow|scroll|max-height|height` — no matches), so a taller section simply leaves
the viewport.

Fix: `.SoulLensDetailRows` is `flow-children: right-wrap` and item-property rows
carry `SoulLensDetailHalf` at 49% width, two per line, with the per-point note moved
to the row `hint`. Effective lines keep the full width because their note is the
basis ("base 780 · this item"). A twelve-property item plus six effective lines is
then ten rows instead of eighteen. Shots: `2026-11-24-glass-cannon-clipped.webp`,
`2026-11-24-hunters-aura-clipped.webp`.

## Rebuild and install

`python tools/build_addon.py` compiled 5, packed 9, 4,547,029 bytes;
`python tools/verify_vpk.py` reports all required paths mounted. Deadlock closed
between the second and third attempt, `install.ps1` then installed the fixed VPK;
installed copy sha256 `8a3340f6…`, byte-identical to `dist/`. The in-game hover on
this build is the acceptance witness and has not been seen yet.

## Third witness: fit-children was not enough

The owner's next shot (`f0500bcf…webp`) shows the same three collisions, so the
`height: fit-children` fix is recorded as insufficient. The panels were still flow
containers with no intrinsic height; Panorama laid each block's Labels on top of
the next block instead of stacking them.

Fix: stop using flow Panels for content. `tools/overlay_details.py` now writes
`Label`s for the Imbue, Matchups and Effective-stats headings, for the lines under
them, and for the expanded table. The table is one `html="true"` Label
(`SoulLensDetailText`), so its `<br/>` rows grow it; properties are paired on a
line with `·` instead of three width-constrained columns. The hero rows are the
only fixed Panels left (46 px). `renderDetail` builds the HTML, and the old
20-row `SoulLensDetailRow`/`SoulLensDetailHalf` code is gone.

The harness now reads `panorama/layout/tooltips/citadel_tooltip_mod_details.xml`:
it fails if the three headings are not `Label`s, if `SoulLensDetailRow` is present,
if `SoulLensDetailText` is missing, and it checks that an unknown item hides every
piece of the target block, not just its heading. Browser witness:
`docs/layout-witness.png` (measured zero overlaps on all four cards).

After the build: 4,548,327 bytes, installed sha256 `33d785ee…`, byte-identical
to `dist/`. Deadlock was running during the install, so the next launch and item
hover is still the in-game acceptance witness.
