# Secondary tooltip overlay probe (2026-12-17)

Ticket: `T-BUFFY-0012` (systems ticket file and repo copy
`tickets/T-BUFFY-0012.md`), GitHub issue `alacripose/soul-lens#3`. Branch:
`soul-lens-overlay-release`, never `main`.

## Question

Ala's complaint: with everything in Soul Lens rendering in the main item tooltip,
it pushes content off the screen; the top Passive box uses Deadlock's native
elements but the lower sections drop off in quality/native elements. Can Soul
Lens render in a real, separate secondary tooltip shown beside the original item
tooltip using Deadlock's own tooltip overlay and native elements, with the main
card staying short?

## Live build evidence read through the door

- Live build 6913 `panorama/layout/tooltips/citadel_tooltip_mod_details.vxml`
  (installed VPK, extracted `data/live2/…` and
  `live6913/tooltips/panorama/layout/tooltips/citadel_tooltip_mod_details.xml`,
  digest `c8d20e5e74d6233313f37e9f764ddc4c` after the marked host additions are
  removed).
- Live `citadel_tooltip_mod_details.vcss`: `#AbilityType_Passive .CooldownHeader`
  (`offBlack&90`, 32px), `#AbilityType_Passive .ActivePassiveLabel` (italic,
  semi-bold, 0.5 opacity, 10px left margin), `.AppliedAttributesContainer`,
  `.StatsAppliedBackground`, `.ImportantStatBox`/`.ImportantStatContent`,
  `.ImportantStatType`, `.ImportantStatLabel`, `.ModInfoLabel`. The overlay
  layout reuses these exact class/ID hooks under `#AbilityType_Passive`.
- Live `tooltip_base.xml` / `tooltip_base.vcss`: `TooltipBase` wrapper with
  `#Contents` (`background-color: #181716`, 1px light border, 8px radius,
  `padding: 8px 16px 10px 16px`, arrows and `.TooltipVisible` fade). The game's
  tooltip manager wraps every custom-layout tooltip in this shell.
- Live XML use of the game's own custom-layout overlay:
  `citadel_shop_mods_build.xml:28`
  `onmouseover="UIShowCustomLayoutTooltip( BuildDetailsTooltip,
  file://{resources}/layout/tooltips/citadel_tooltip_build_details.xml )"` /
  `onmouseout="UIHideCustomLayoutTooltip( BuildDetailsTooltip )"`, and
  `citadel_db_post_game_scoreboard_new.xml:69` with the same pair. The manager
  is `<CitadelTooltipManager id="TooltipManager" />` in `hud.xml`,
  `dashboard.xml` and `citadel_hud_and_db_overlay.xml`.
- JavaScript dispatch signature confirmed against the Dota/Source 2 panel-event
  form used by a shipped custom-game script, `ZLOY5/LiA` `glyph.js`:
  `$.DispatchEvent("UIShowCustomLayoutTooltip", glyphButton, "GlyphTooltip",
  "file://{resources}/layout/custom_game/glyph_tooltip.xml")`, and against the
  Deadlock Panorama browser mock in `paralin/modlock` (`panorama/browser/tooltips.ts`),
  which documents `UIShowCustomLayoutTooltip` as taking the tooltip id and layout
  path after the owner panel, and `UIHideCustomLayoutTooltip` the tooltip id after
  the owner panel.
- Live build 6913 `citadel_tooltip_mod_details.css` was read directly; probe
  extraction lives in the scratch `live6913/` tree. No game data or layout file
  was edited outside the mod's VPK.

## Implemented shape

- Stock details layout: only the marked `SoulLensHost` marker and the
  `soul_lens_host.js` include; no visible in-card Soul Lens section. The stock
  card stays short.
- `panorama/scripts/soul_lens_host.js`: runs in the stock card context, sets
  `SoulLensHost` on the card, reads `#ModName` / `.ModName`, and dispatches
  `UIShowCustomLayoutTooltip(root, "SoulLensOverlay",
  "file://{resources}/layout/tooltips/soul_lens_overlay.xml")` once while the
  card is visible (`TooltipVisible` on the card or an ancestor) and named, and
  `UIHideCustomLayoutTooltip(root, "SoulLensOverlay")` when it closes. The game
  positions the overlay beside the owner card.
- `panorama/layout/tooltips/soul_lens_overlay.xml`: new overlay layout. Root
  is a plain `Panel` (no root `id`, which CSDK refuses), inside it
  `#AbilityType_Passive` with the native `CooldownHeader` +
  `ActivePassiveLabel` header, `AppliedAttributesContainer` + `ModInfoLabel`
  summary, `StatsAppliedBackground` + `ImportantStatBox`/`ImportantStatContent`/
  `ImportantStatType`/`ImportantStatLabel` six-tile row, and the same native
  header/body pairs for Imbue Target, Matchups, Effective Stats and Hidden
  Interactions. It includes live `citadel_tooltip_mod_details.vcss` and the
  mod's `soul_lens.css`.
- `panorama/scripts/soul_lens.js`: moved to the overlay layout; finds the
  visible `SoulLensHost` in the outer panel tree, reads the hover card's live
  name and price, and fills the overlay. Existing IDs/classes under `#SoulLens`
  are preserved; original in-card CSS was replaced by overlay layout CSS.
- The narrower `citadel_tooltip_mod_hover.xml` was not changed.

## Checks run and results

- `python tools/check_live.py --base data/live2/panorama/layout/tooltips/citadel_tooltip_mod_details.xml`
  (through the gate runner): `details layout matches the installed build (6913):
  c8d20e5e74d6233313f37e9f764ddc4c`.
- CSDK 13 compile: `OK: 7 compiled, 0 failed` (main details layout, overlay
  layout, host script, build stamp, overlay script, data script, stylesheet).
  First compile failed with `RESOURCE COMPILE ERROR: Found root panel with 'id'
  attribute, which is not permitted` on `soul_lens_overlay.xml(17,3)`; removed
  `id="SoulLensOverlay"` from the root Panel and recompiled clean.
- Source2Viewer pack: `packed 12 file(s) into dist/soul_lens/pak01_dir.vpk
  (7090157 bytes)`; `tools/verify_vpk.py`: `7090157 bytes, v2, 12 file(s),
  every required path mounted`, including
  `panorama/layout/tooltips/soul_lens_overlay.vxml_c`,
  `panorama/scripts/soul_lens_host.vjs_c` and raw `soul_lens_host.js`.
- `python -m unittest discover -s tests`: 49 tests OK.
- `node tools/tests/test_soul_lens.js`: `harness: PASS`. The harness loads both
  scripts over a fake Panorama tree with a stock host card and separate overlay
  context, asserts the overlay layout uses the native `#AbilityType_Passive`,
  `CooldownHeader`, `ActivePassiveLabel`, `AppliedAttributesContainer`,
  `ModInfoLabel`, `StatsAppliedBackground`, `ImportantStatBox`/`Content`/`Type`/
  `Label` hooks, checks `UIShowCustomLayoutTooltip` is dispatched once with the
  overlay id/path and `UIHideCustomLayoutTooltip` is dispatched when the card
  closes. One harness failure found a stale fake `className` after
  `RemoveClass`; fixed the fake panel's class setters to keep className in sync.
- `python tools/gate.py --skip-live`: unit OK, harness PASS, no-heredoc PASS,
  shipped PASS (173 items, build 6865, interactions 173 items/44 heroes on build
  6913, statlocker ranks read on 44 heroes, no machine path).
- Built VPK SHA-256:
  `22862bf0081858bba5d23167fa18d8830eee4f1a110cb2dd6badf94342c5514c`.
- Installed VPK (`game/citadel/addons/soul_lens/pak01_dir.vpk`): 7,090,157
  bytes, SHA-256 same `22862b…`, identical True; mount line already present in
  `gameinfo.gi` (backup `gameinfo.gi.soul-lens-bak`). Deadlock was not running;
  no process held the VPK.
- Public release: PR #4 (`https://github.com/alacripose/soul-lens/pull/4`) merged
  by Buffy at `4c6bcce1368e2a0fae1bda1c67e9e141242e0df6`; issue #3 closed
  2026-12-17T11:47:46Z. Tag `v0.3.0` pushed on the merge commit; tag CI run
  `https://github.com/alacripose/soul-lens/actions/runs/50045676776` shows
  `gate` success and `release` success. Release
  `https://github.com/alacripose/soul-lens/releases/tag/v0.3.0` published
  2026-12-17T11:48:29Z with asset `pak01_dir.vpk`, 7,090,157 bytes, GitHub
  digest `sha256:22862bf0081858bba5d23167fa18d8830eee4f1a110cb2dd6badf94342c5514c`.
  The downloaded public asset was hashed locally: its SHA-256 is
  `22862bf0081858bba5d23167fa18d8830eee4f1a110cb2dd6badf94342c5514c`, identical
  to `dist/soul_lens/pak01_dir.vpk` and the installed
  `game/citadel/addons/soul_lens/pak01_dir.vpk` (all 7,090,157 bytes).

## What was not done / unconfirmed

- In-game hover was not viewed in this pass: Deadlock was closed and computer use
  was unavailable. The proof is the real live-layout check (digest match), CSDK
  compile with the new overlay layout, VPK path verification, dual host/overlay
  test harness, and the static browser layout witness
  `docs/soul-lens-surface.html`; the in-game check remains the owner's acceptance
  witness. The overlay's runtime placement beside the card is the game
  `CitadelTooltipManager`'s job and was not visually confirmed in game.
- The overlay uses `#AbilityType_Passive` inside the game's native `TooltipBase`
  `#Contents` shell rather than re-creating `#ModTooltipContainer`; the lower
  sections reuse the same native classes, but the exact on-screen spacing inside
  the game's tooltip shell is unmeasured in game.
- Terms archive still has no build 6913 snapshot (bake build 6865), so the Weapon
  Power / Standing DPS tiles withhold weapon terms on build 6913 as designed;
  WPA, purchase time, Statlocker and hidden interactions draw on 6913. This is a
  pre-existing data-state limit, not an overlay failure.
