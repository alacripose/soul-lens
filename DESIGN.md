# DESIGN

## Surface

One separate secondary tooltip beside the game's stock shop item hover card. The
stock card stays short and untouched; the overlay is drawn by Deadlock's own
`CitadelTooltipManager` through `UIShowCustomLayoutTooltip`, in the game's native
`TooltipBase` shell (`#Contents` dark box, border, radius, padding and arrow).

The host script lives in the stock details layout, marks the card
`SoulLensHost`, reads the hovered item name from `#ModName`, and calls
`UIShowCustomLayoutTooltip(card, "SoulLensOverlay", layout)` while the card is
visible and named, and `UIHideCustomLayoutTooltip(card, "SoulLensOverlay")` when
it closes. It changes nothing visually in the stock card.

## Direction

The overlay uses the card's own passive language from live
`citadel_tooltip_mod_details.vcss`: `#AbilityType_Passive` wraps the block so
the native `#AbilityType_Passive .CooldownHeader` and
`#AbilityType_Passive .ActivePassiveLabel` rules apply; `ModInfoLabel` carries
the sentence; `AppliedAttributesContainer` and `StatsAppliedBackground` carry the
body and stat row; `ImportantStatBox`, `ImportantStatContent`, `ImportantStatType`
and `ImportantStatLabel` carry each tile; every lower section repeats that same
header-and-body pair. `soul_lens.css` adds only overlay widths, tile grid, and
compact type sizes on top of those native rules, never a second visual language.

The game's green (`deadlockGreen`) marks a gain, the card's ink marks a place or a
time, and the refusal red marks a negative WPA. Tile notes are the faintest line
because they are for when a number is questioned, not for the first read.

## States

- **Reading** — the stock card is created before the game fills it; the host does
  not show the overlay until the card is visible and holds a name.
- **Reading found** — the overlay shows the native passive header, sentence, six
  tiles and the lower native blocks.
- **No term** — Weapon Power and Standing DPS tiles collapse rather than print a
  zero for a missing build term.
- **Unknown item** — the Soul Lens sections collapse rather than draw an empty
  passive header.
- **Source absent** — a tile names the source's refusal; the rest of the overlay
  still draws.
- **Host closed** — the host dispatches `UIHideCustomLayoutTooltip`; the game's
  tooltip manager removes the overlay with the card.
- **Missing host / overlay** — the script logs once and leaves the stock card
  alone; a missing overlay cannot change the card.

## Numbers

- Souls are rounded to whole souls; a ratio is `souls / +1%`, so a smaller number
  is a better item.
- DPS is shown to one decimal because the multiplier composition produces
  fractions; weapon power follows the game's integer style.
- Buy time is `m:ss`, the game's own clock.
- Ratios that would divide by zero are `null` in the data and a refusal in the
  overlay. There is no `∞` and no `0`.

## 2026-11-22 — the WPA row is the recommendation row

Power and DPS price what the item does; WPA prices what happened when this hero
bought it. It sits between them because its source can be a recommendation
service rather than the game's own stat list; the right-hand tag keeps that
legible: `dl-api` for measured win-rate delta, `statlocker` when the keyed service
answered. A refusal (`under 2000`) reads as a refusal before it is read as a number.

## 2026-11-22 — the recommendation rows are two rows, not one score

`shop` and `sl` are separate because their populations differ: the shop's list is
the game's own recommendation for the selected hero; Statlocker's rank is purchase
share of that hero's recent matches. Each value keeps its source's unit: `#N/M`
for a place, `%` for a share. `#3/9` (found), `not listed` (answered but absent)
and `unavailable` (no answer) are three states, none a zero.

## 2026-11-23 — the stats are a passive block, not raw lines

The section uses the same hierarchy the game uses for a passive: a 32px
`offBlack&90` header with an italic half-opacity `ActivePassiveLabel`, a
`ModInfoLabel` sentence naming the hero and headline, and a two- or three-column
grid of `ImportantStatBox` tiles on the card's `#00000060` ground. The sentence
states the hero, the match count when the API supplied it, the WPA and its
souls-per-point price, and the measured buy time. A negative or refused WPA is a
sentence too. This superseded the raw-row shape of 2026-11-22.

## 2026-11-23 — the tile row uses the card's own grouping

Four visible tiles sit two across at 49%; three, five or six use the card's 3-up
row at 32.5%. Tile padding sits on the inner `ImportantStatContent` because
Panorama adds panel padding outside a percentage width.

## 2026-12-17 — hidden stat interactions, shown in the overlay

The shop card answers what an item gives; it does not say which other stats feed
it or which abilities an item's stats feed. The Hidden Interactions section sits
under Effective Stats as one auto-sized `html="true"` Label. Each line names the
target, source stat, changed property and direction (`↑`/`↓`) with the live value
or scale where the data carries one, plus the evidence tag.

The bake now covers every bound ability slot (663 abilities across 44 heroes,
including 176 signature abilities) and adds confirmed enum bridges from public
wiki evidence: melee damage percent → light/heavy melee scaling, heavy melee →
heavy melee scaling, parry cooldown reduction → `EParryCooldown`, air move
increase → `EAirMoveDistanceScale`, and ultimate cooldown reduction →
`EUltimateCooldown`, with a synthetic `EUltimateCooldown` entry for every
`ESlot_Signature_4` ultimate. Unconfirmed leads are named in the probe and left out.

The two Magic Carpet edges (Sprint Speed and Move Speed → Bonus Fly Speed) stay
`transcript + abilities.vdata`; the note line says transcript edges have no
explicit scale field. Pure data scalings carry `abilities.vdata` or `heroes.vdata`.

Build honesty follows the weapon-terms rule: interactions declare build `6913`
and draw only when `SoulLensLiveBuild` matches; a mismatch or missing bake is a
named refusal, never stale rows.

## 2026-12-17 — the section moved to its own native overlay

With every section in the main tooltip, the lower blocks ran off the screen and
lost the native look; the top Passive box stayed native. The stock card now keeps
only its own content and a host script include. The secondary overlay is a real
game tooltip created through `UIShowCustomLayoutTooltip` with the native
`TooltipBase` shell and the same `#AbilityType_Passive` classes as the stock
Passive box. The game positions the overlay beside the card; the main tooltip
stays short. `tools/check_live.py` proves the stock layout copy is still live
build 6913 plus the marked host additions, and the CSDK compile proves the new
overlay layout and host script compile as part of the VPK.

## 2026-11-22 — the copy is checked, not trusted

The mod's stock layout file is the live build's file plus additions, and
`tools/check_live.py` proves the difference is exactly the additions by removing
them and comparing digests. That check is a design constraint: the additions are
marked with one `soul-lens:begin`/`soul-lens:end` pair and the script include is a
single named line.
