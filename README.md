## Two machine rule

The courts use two machines.

The Windows machine runs Freebuff Desktop.

The Windows machine is primary.

The Debian machine is the secondary.

A civilian like Marlowe moves the halo mouse.

Marlowe opens Freebuff on the Debian machine.

Marlowe reads every turn in full.

Extreme cases can use a family device like Mako.

Mako reads the chain of thought in the Android app.

The desktop app hid its chain of thought.

# Soul Lens

A single Deadlock mod. The game's own shop item card stays short; Soul Lens is a
real, separate secondary tooltip shown beside it by Deadlock's own custom-layout
tooltip overlay.

The stock card (`panorama/layout/tooltips/citadel_tooltip_mod_details.xml`) is the
live build 6913 file plus one script include and one marked block of two lines.
That script, `panorama/scripts/soul_lens_host.js`, changes nothing visually: it
marks the card as the Soul Lens host and calls

```
$.DispatchEvent("UIShowCustomLayoutTooltip", card, "SoulLensOverlay",
    "file://{resources}/layout/tooltips/soul_lens_overlay.xml")
```

when the card is visible and named, and `UIHideCustomLayoutTooltip` when it
closes. The game's `CitadelTooltipManager` draws the overlay in its native
`TooltipBase` shell: the same dark `#Contents` box, border, radius, padding and
arrow as the game's other custom-layout tooltips. Placement beside the item card
is done by the game's tooltip manager, not by this mod.

The overlay layout (`panorama/layout/tooltips/soul_lens_overlay.xml`) is a native
passive block under `#AbilityType_Passive`, reusing the live build's own
`citadel_tooltip_mod_details.vcss` classes — `CooldownHeader`,
`ActivePassiveLabel`, `AppliedAttributesContainer`, `ModInfoLabel`,
`StatsAppliedBackground`, `ImportantStatBox`, `ImportantStatContent`,
`ImportantStatType` and `ImportantStatLabel` — with the card's own `450px` width
and dark stat-box ground. The stock card therefore keeps everything it already
has, and Soul Lens gets the full native passive look in its own panel instead of
being pushed off the bottom of the main tooltip.

It is one Panorama VPK. There is no server, no companion app and no overlay
process. The mod replaces the details card layout (host include only) and adds
the overlay layout, host script, shared script and stylesheet. The narrower
`citadel_tooltip_mod_hover.xml` is untouched. Retail Panorama loads compiled
assets, so the build runs the CSDK resource compiler and packs the
`.vxml_c`/`.vjs_c`/`.vcss_c` output with Source2Viewer CLI.

## What the secondary overlay says

The overlay opens with a `Soul Lens` passive header and one sentence naming the
shop's hero and the headline, then six tiles in the card's two- or three-column
row, followed by the native passive sections for Imbue Target, Matchups,
Effective Stats and Hidden Interactions.

A worked example, Haze and Glass Cannon, from the catalogue this repository ships:

```
+85%              +8.81%
Weapon Power      WPA
75 souls / +1%    727 souls / +1% · dl-api

+85.0%            30:51
Standing DPS      Average Buy
75 souls / +1%    measured for Haze

#3/9              #69/168
Shop List         Statlocker
this shop         1.27% picked · statlocker
```

The shop tile's `#3/9` is the open list's shape at hover time, not a baked number.
`sl` is Statlocker's rank and pick rate for the hero, baked from the endpoint its
own hero page calls. The WPA and Statlocker notes name their source (`dl-api` or
`statlocker`); the other notes name what the number measures.

| Tile | What it shows | Where the number comes from |
|---|---|---|
| Weapon Power | `+N%` and `souls / +1%` | the item's `BaseAttackDamagePercent` and `WeaponPower`, from the live build's item catalogue (`/v1/assets/items`) |
| WPA | `+N%` and `souls / +1%` | the item's win rate for **this hero** minus the hero's own win rate, in percentage points, from recorded wins and losses (`/v1/analytics/item-stats?hero_id=…` and `/v1/analytics/hero-stats`) |
| Standing DPS | `+N%` and `souls / +1%` | `(1 + power/100) × (1 + fire rate/100) − 1`, the standing weapon multiplier the item adds |
| Average Buy | `m:ss` | the measured purchase time for the hero on the shop header, from that hero's own rows; the global average, noted `all matches`, when the hero has none |
| Shop List | `#N/M` | the hovered item's place in the shop's own recommended list (`#ShopModsRecommended`), read live from the panel tree; `not listed` when the open list does not name it |
| Statlocker | `#N/M` and `P% picked` | Statlocker's per-hero ranking: the item's place in that hero's table and the share of that hero's analyzed matches that bought it (`/api/info/eternus-item-analysis/<hero_id>`) |

The `souls / +1%` figure is the item's price divided by that percentage. The price
is read from the host card at hover time, so a changed price shows immediately.

### WPA is measured, not modelled

`WPA = item win rate − that hero's win rate`, in percentage points, from the wins
and losses the keyless analytics endpoint returns. It is not a causal estimate
and its tile names the source so it is not mistaken for one. A tile with fewer
than `model.min_matches` matches (2,000) prints its count and refuses the figure —
`1,432 matches` over `under 2,000 · no WPA` — and a negative delta prints `−0.4%`
over `no gain · dl-api`, with no souls ratio, because there is no gain to divide by.

Statlocker is the authoritative source *when it answers*: with `STATLOCKER_API_KEY`
set at bake time (or `--statlocker-file`), its WPA replaces the measured one for
the items it names and the WPA tile is noted `statlocker`. Without a key the
measured value stands and the tile records the refusal; the mod never needs the
key to be useful.

### The two recommendation tiles are not blended

`shop` and `sl` are separate tiles because they are separate sources and they
disagree, and a blended number would hide that. `shop` is the game's own list
read live from `#ShopModsRecommended`; `sl` is Statlocker's baked per-hero table.
A closed shop (`no shop`), a panel that is not there or holds no items (`no list`)
and an item the list does not name (`not listed`) are three different sentences.

### Under the tiles

The overlay's lower sections are native passive blocks too:

- **Imbue Target** — the live item asset's imbue target when the item names one.
- **Matchups** — up to three good-against and three bad-against hero cells from the
  baked per-hero match lift, each in an `ImportantStatBox` with square art and
  arrows; a hero or item with no measured lift names the refusal instead of inventing one.
- **Effective Stats** — the item's own properties plus the host card's stat line.
- **Hidden Interactions** — see below.

Unknown items collapse the Soul Lens blocks instead of drawing an empty passive.

### Where hidden interactions come from

`data/interactions.json` is baked by `tools/build_interactions.py` from the live
build 6913 VPK's `scripts/abilities.vdata`, `scripts/heroes.vdata`, English
localization and the item catalogue, plus the transcript and the public wiki pages
listed below. It records the source path and SHA-256 of each live file, and no
machine path. Current bake summary:

```
items 173 · item_incoming 346 · items_with_incoming 128 · heroes 44
abilities 663 (all bound ability slots, 176 signature)
hero_base_entries 1491 · hero_upgrade_entries 18 · ultimate_entries 44
melee_scaling_entries 3 · hero_scalings 16 · special_edges 2
```

Every entry names the source stat, the changed target property, the direction
(`up`/`down`), the live value or scale where the data carries one, the evidence
tag and the vdata reference. Incoming entries come from an item property's
`m_subclassScaleFunction` or `m_eScaleType`; ability entries cover every bound
ability slot, not only signature abilities, plus `m_vecPropertyUpgrades`
(`m_eScaleStatFilter`); hero entries come from `m_mapScalingStats`. Item grants
come from explicit positive properties and `m_eProvidedPropertyType`; conditional,
proc, ambush and imbued-only props are excluded.

Confirmed enum bridges added from the wiki evidence, each in `tools/build_interactions.py`:

- `BonusMeleeDamagePercent` (items granting it, e.g. melee damage items) →
  `ELightMeleeDamage` + `EHeavyMeleeDamage`; wiki `deadlock.wiki/Melee_Damage`.
- `BonusHeavyMeleeDamage` → `EHeavyMeleeDamage`.
- `ParryCooldownReduction` (Rebuttal, −1.25 s parry cooldown, base 4.5 s → 3.25 s)
  → `EParryCooldown`; wiki `deadlock.wiki/Rebuttal`.
- `AirMoveIncreasePercent` (Stamina Mastery, +23% air jump/dash distance) →
  `EAirMoveDistanceScale`; wiki `deadlock.wiki/Stamina_Mastery`.
- `UltimateCooldownReduction` (Diviner's Kevlar, +10% ultimate cooldown reduction)
  → `EUltimateCooldown`; wiki `deadlock.wiki/Diviner%27s_Kevlar`.
  Every `ESlot_Signature_4` ultimate also gets a synthetic `EUltimateCooldown`
  entry (44 entries), so Diviner's Kevlar names the ultimates it speeds up.

The two Magic Carpet edges remain `transcript + abilities.vdata`: the transcript
at 00:01:48,720-00:02:02,759 says sprint speed bonuses raise flight speed more
effectively than move speed bonuses; live data confirms Magic Carpet's
`FlyMoveSpeed` (localized `Bonus Fly Speed`) and that items grant sprint/move
speed. The vdata has no scale field for this edge, so the overlay shows only the
direction and says transcript edges have no explicit scale field.

Unconfirmed leads are named and left out: general `EWeaponPower` /
`EWeaponDamageScale` ability scalings without a mapped item provider; level-up
boons and other non-item stats on item cards (item-incoming boons scalings do
show); a numeric Magic Carpet ratio; conditional/imbued-only item props. These
are recorded in `data/probes/2026-12-17-hidden-stat-interactions.md`.

Build honesty follows the weapon-terms rule: interactions declare build `6913`
and draw only when `SoulLensLiveBuild` matches; a mismatch is a named refusal in
the overlay, never stale rows.

## Install

Close Deadlock first (the game reads `gameinfo.gi` at launch). `install.ps1` is
the documented installer; on this machine its Windows `python.exe` alias cannot
launch, so the install in this pass used the same steps through the devkit door:

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1
```

The install packs `panorama/` into `dist/soul_lens/pak01_dir.vpk`, copies it to
`game/citadel/addons/soul_lens/pak01_dir.vpk`, adds one line to the `SearchPaths`
block of `game/citadel/gameinfo.gi`:

```
game			citadel/addons/soul_lens
```

It backs the file up once as `gameinfo.gi.soul-lens-bak`, and refuses when the
SearchPaths block does not look like the build it was written for. To remove the
mod, delete that `pak01_dir.vpk` and that one SearchPaths line.

## Refresh the data

The catalogue and per-hero outcome data are baked into the VPK so the client never
needs the network and a card cannot hang:

```bash
python tools/ingest.py                       # live network; writes data/items.json, data/provenance.json and the baked script
python tools/ingest.py --from-cache          # rebuild from data/cache
python tools/ingest.py --no-statlocker       # skip statlocker's per-hero ranking
python tools/build_interactions.py --build 6913 --abilities scripts/abilities.vdata \
    --heroes scripts/heroes.vdata --localization resource/localization \
    --transcript transcript.srt --out data/interactions.json
python tools/ingest.py --rebake              # merge data/interactions.json into data/items.json and the baked script
python tools/check_live.py --write-report    # compare the override with the installed build
```

Endpoints read at bake time, all keyless except the optional Statlocker WPA:

| Purpose | Endpoint |
|---|---|
| item catalogue: cost, tier, slot, weapon terms | `api.deadlock-api.com/v1/assets/items` |
| global purchase time per item | `.../v1/analytics/item-stats` |
| hero list and ids | `.../v1/assets/heroes` |
| each hero's own win rate (the WPA baseline) | `.../v1/analytics/hero-stats` |
| each hero's item wins, losses and purchase time | `.../v1/analytics/item-stats?hero_id=<id>` |
| statlocker WPA (optional, keyed) | `statlocker.gg/api/info/wpa-filtered-items` |
| statlocker per-hero ranking (keyless) | `statlocker.gg/api/info/eternus-item-analysis/<hero_id>?minRank=-2` |

`data/provenance.json` records, per hero, the endpoint, the cache file and its
SHA-256, and the baseline the WPA was measured against.

## Builds, bakes and refusals

Weapon terms belong to a build; a patch can change them under a bake that still
looks current. `python tools/terms_archive.py` keeps one immutable terms snapshot
per build under `data/builds/<build>.json`, bound with a digest and listed in
`data/builds/index.json`; a re-bake of the same build with different terms is
refused. `python tools/stamp_build.py` reads the installed `steam.inf` at install
time and writes the build into `panorama/scripts/soul_lens_build.js`. The overlay
draws terms only for that build: the current bake, or an archived snapshot for
that build; otherwise the Weapon Power tile reads `no <build>` and empty tiles
collapse. deadlock-api serves only the current build, so the archive grows forward
one patch at a time.

## The live-layout check

The mod ships a copy of the game's item details layout. `tools/check_live.py`
extracts the same file from the installed VPK through Source 2 Viewer, removes
the Soul Lens additions from the copy, and compares the rest line by line. When
Valve edits the details layout the check refuses and names the first differing
line, so a stale copy cannot quietly replace a newer stock tooltip.

```bash
python tools/check_live.py
python tools/check_live.py --write-report   # writes data/live-layout.json
python tools/check_live.py --base saved.xml # compare against a saved live copy
```

The stock details layout is copied from live build 6913; its only additions are
the marked `SoulLensHost` marker and the `soul_lens_host.js` include. The overlay
layout is a separate new file and does not touch the stock bare `TooltipBase`
layout.

## Gate and release

```bash
python tools/gate.py                # unit, harness, live, no-heredoc and shipped
python tools/gate.py --skip-live    # CI runner: no game install
python -m unittest discover -s tests
node tools/tests/test_soul_lens.js
python tools/build_addon.py         # CSDK compile + S2V pack into dist/soul_lens/pak01_dir.vpk
python tools/verify_vpk.py          # every required compiled/raw path mounted
```

`.github/workflows/ci.yml` runs the gate (live leg skipped on a runner without the
game), builds and verifies the VPK, and uploads it as a workflow artifact on main
and pull requests. A pushed `v*` tag publishes a GitHub release with the built
`pak01_dir.vpk` asset; the workflow writes the release notes and the asset digest.

## What is here

| Path | What it is |
|---|---|
| `panorama/layout/tooltips/citadel_tooltip_mod_details.xml` | live details layout plus the host marker and `soul_lens_host.js` include; no visible in-card section |
| `panorama/layout/tooltips/soul_lens_overlay.xml` | separate native secondary tooltip layout shown through `UIShowCustomLayoutTooltip` |
| `panorama/scripts/soul_lens_host.js` | host script: marks the card, reads its name, shows/hides the secondary tooltip |
| `panorama/scripts/soul_lens.js` | overlay script: reads host card and shop tree, fills the native overlay sections |
| `panorama/styles/soul_lens.css` | overlay widths, tile grid and type sizes on top of native classes |
| `panorama/scripts/soul_lens_data.js` | generated catalogue and interactions the overlay reads |
| `tools/build_interactions.py` | live vdata + wiki evidence bake for `data/interactions.json` |
| `tools/build_addon.py` | CSDK resource compile and S2V VPK pack |
| `tools/verify_vpk.py` | checks the built VPK contains every required path |
| `tools/check_live.py` | proves the stock layout copy is live build 6913 plus the marked host additions |
| `tools/tests/test_soul_lens.js` | browser-less Panorama tree harness: stock host, separate overlay, show/hide events, layout classes, interactions |
| `docs/soul-lens-surface.html` | static browser layout witness: short stock card beside the separate native-styled Soul Lens overlay |
| `data/interactions.json` | baked hidden stat interactions with source, target, direction, value, evidence and ref |

## Boundaries

- No network request from the client; everything is baked into the VPK.
- No invented numbers or guessed enum bridges: every interaction is traceable to a
  vdata reference or a named wiki page, and unconfirmed leads are left out.
- No secrets in the repository, VPK, issues or logs.
- No commit on `main`; changes go through a branch, a PR opened and merged by
  Buffy, and a `v*` tag for the CI release.
- No claim of an unrun in-game hover: the real layout check, CSDK compile, VPK
  verification and browser witness are named separately from an in-game view.

## Evidence

- Ticket `T-BUFFY-0012`, GitHub issue `alacripose/soul-lens#3` (closed
  2026-12-17T11:47:46Z), branch `soul-lens-overlay-release`, PR #4
  (`https://github.com/alacripose/soul-lens/pull/4`) opened and merged by Buffy
  at `4c6bcce1368e2a0fae1bda1c67e9e141242e0df6`, tag `v0.3.0`, tag CI run
  `https://github.com/alacripose/soul-lens/actions/runs/50045676776` (gate
  success, release success).
- Live layout check: `python tools/check_live.py --base …` → `details layout matches
  the installed build (6913): c8d20e5e74d6233313f37e9f764ddc4c`.
- CSDK compile: 7 inputs compiled, 0 failed; S2V packed 12 files (7,090,157 bytes)
  into `dist/soul_lens/pak01_dir.vpk`; `tools/verify_vpk.py` passes every required
  compiled and raw path, including `panorama/layout/tooltips/soul_lens_overlay.vxml_c`
  and `panorama/scripts/soul_lens_host.vjs_c`/`.js`.
- Installed VPK: byte-identical to `dist/`, 7,090,157 bytes, SHA-256
  `22862bf0081858bba5d23167fa18d8830eee4f1a110cb2dd6badf94342c5514c`; mount line
  `Game			citadel/addons/soul_lens` present in `gameinfo.gi` (backup
  `gameinfo.gi.soul-lens-bak`).
- Public release: `https://github.com/alacripose/soul-lens/releases/tag/v0.3.0`
  published 2026-12-17T11:48:29Z with asset `pak01_dir.vpk`, 7,090,157 bytes;
  GitHub asset digest, the downloaded asset SHA-256, the built dist VPK and the
  installed VPK are all
  `22862bf0081858bba5d23167fa18d8830eee4f1a110cb2dd6badf94342c5514c`.
- In-game hover: not viewed in this pass. Deadlock was closed and computer use was
  unavailable; the real layout check, CSDK compile, VPK verification, dual
  host/overlay test harness and browser layout witness are the proof recorded here.
  `data/probes/2026-12-17-secondary-overlay.md` and `data/probes/2026-12-17-hidden-stat-interactions.md`
  keep the exact checks, commands, refusal names and receipts.
- Web evidence for the new enum bridges: `deadlock.wiki/Melee_Damage`,
  `deadlock.wiki/Rebuttal`, `deadlock.wiki/Stamina_Mastery`,
  `deadlock.wiki/Diviner%27s_Kevlar`, `deadlock.wiki/Ability_Cooldown`, plus live
  build 6913 `abilities.vdata`/`heroes.vdata` SHA-256 receipts in
  `data/interactions.json`.
