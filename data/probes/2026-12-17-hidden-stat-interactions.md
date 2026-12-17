# Hidden stat interactions probe (2026-12-17, extended by T-BUFFY-0012)

Earlier pass: ticket `T-BUFFY-0011` (repo copy `tickets/T-BUFFY-0011.md`) and
GitHub issue `alacripose/soul-lens#1`, branch `hidden-stat-interactions`.
Current extension: ticket `T-BUFFY-0012`, issue `alacripose/soul-lens#3`, branch
`soul-lens-overlay-release`, never `main`; the section now renders in the
separate native secondary tooltip overlay (`data/probes/2026-12-17-secondary-overlay.md`).

## Question

Can the Soul Lens overlay reveal the hidden stat interactions that live game
data and public web evidence support, naming source stat, target ability/item,
changed property, direction and evidence, without inventing numbers or guessing
an enum bridge?

## Sources read

- Live build 6913 `scripts/abilities.vdata`, SHA-256
  `db66b1dd5b11b1a008c2123ade1281c5399348081b45595de82f9e86b8a165dd`.
- Live build 6913 `scripts/heroes.vdata`, SHA-256
  `f3fb8c6c42bb14555e22f9bf268eb863324e2b825246c4c4213e6abb43865b90`.
- English localization labels extracted through the door, 173-item catalogue, and
  item grants from explicit positive properties plus `m_eProvidedPropertyType`.
- Transcript `C:/Users/ala/Downloads/[English (auto-generated)] Sinclair Instant
  Urn Delivery Tech!!  Deadlock [DownSub.com].srt`, SHA-256
  `bb94a3c5146ceb103321b7c89e989e08ef190e7a6288a06a7cf33299ce07e51d`, span
  `00:01:48,720-00:02:02,759` (a lead, not proof).
- Web evidence for missing enum bridges, read 2026-12-17:
  - `https://deadlock.wiki/Melee_Damage` — Bonus Melee Damage items and melee
    scaling.
  - `https://deadlock.wiki/Rebuttal` — Rebuttal: −1.25 s Parry Cooldown
    (4.5 s → 3.25 s).
  - `https://deadlock.wiki/Stamina_Mastery` — +23% Air Jump / Air Dash distance.
  - `https://deadlock.wiki/Diviner%27s_Kevlar` — +10% Ultimate Cooldown Reduction.
  - `https://deadlock.wiki/Ability_Cooldown` — cooldown reduction stat definitions.
  These URLs are recorded in `data/interactions.json.sources.web_evidence`.
- Live `abilities.vdata`/`heroes.vdata` remaining the shape judge; wiki pages only
  confirm the enum bridge/direction and the named stat values above, never invent
  a coefficient.

## Live data baked

`data/interactions.json` (schema `soul-lens.interactions/1`, build 6913) summary:

```
items 173 · item_incoming 346 · items_with_incoming 128
heroes 44 · abilities 663 (all bound ability slots; 176 signature)
hero_base_entries 1491 · hero_upgrade_entries 18
ultimate_entries 44 · melee_scaling_entries 3 · hero_scalings 16
special_edges 2
```

Every entry has `stat`/`stat_label` (source stat), `prop`/`prop_label` (changed
target property), `owner`/`owner_name`, `kind` (`item`, `ability`, `hero`,
`special`), `dir` (`up`/`down`), `value` (the live value or scale where vdata
carries one), `evidence` and `ref` (vdata path or transcript span). Incoming
entries use an item property's `m_subclassScaleFunction` or `m_eScaleType`;
ability entries cover every bound ability slot (not only signature abilities) and
`m_vecPropertyUpgrades` (`m_eScaleStatFilter`); hero entries use
`m_mapScalingStats`. Item grants exclude conditional, proc, ambush, stack-only and
imbued-only props.

New confirmed enum bridges in `tools/build_interactions.py`:

- `BonusMeleeDamagePercent` → `ELightMeleeDamage` + `EHeavyMeleeDamage`
  (three melee-scaling ability entries; wiki `Melee_Damage`).
- `BonusHeavyMeleeDamage` → `EHeavyMeleeDamage` (item grant mapped to heavy melee).
- `ParryCooldownReduction` → `EParryCooldown` (Rebuttal −1.25 s / 4.5 s → 3.25 s;
  `citadel_ability_melee_parry` entry; wiki `Rebuttal`).
- `AirMoveIncreasePercent` → `EAirMoveDistanceScale` (Stamina Mastery +23% air
  jump/dash distance; wiki `Stamina_Mastery`).
- `UltimateCooldownReduction` → `EUltimateCooldown` (Diviner's Kevlar +10%;
  wiki `Diviner%27s_Kevlar`). Every `ESlot_Signature_4` ultimate also receives a
  synthetic `EUltimateCooldown` entry (44 entries), so the item names the
  ultimates it affects.
- `STAT_EVIDENCE` tags entries whose stat bridge came from the wiki, while
  `ref`/`evidence` still name the live vdata path; every entry keeps a vdata
  source.

## Shown in the overlay

The Hidden Interactions section sits in the secondary overlay under Effective
Stats. It draws incoming entries for the hovered item, outgoing entries for all
bound abilities of the current shop hero plus hero-level scaling fed by the item's
grants, and the two Magic Carpet transcript edges when the item grants Sprint
Speed or Move Speed. It draws only when `SoulLensLiveBuild === interactions.build`;
otherwise it names the refusal. Each line shows target, source stat, changed
property and direction, live value/scale where present, and evidence; no invented
coefficient for transcript edges or answerless scalings.

## Unconfirmed leads, left out of the mod

- **General Weapon Power / Weapon Damage scale ability scalings.** Paradox Kinetic
  Carbine, Venator Consecrating Grenade and Ira Domini scale `EWeaponPower` /
  `EWeaponDamageScale`; no mapped general item provider was found, so no item
  entry claims the link.
- **Level-Up Boons and other non-item stats.** 26 ability scaling entries use
  `ELevelUpBoons`; other non-item stats such as `EMeleeRange` and
  `EChannelDuration` also exist. No shop item grants these, so they are not shown
  as outgoing rows on an item card; item-incoming Boons scalings do show.
- **Numeric Magic Carpet ratio.** The transcript says sprint is more effective
  than move speed; live data carries no coefficient, so only the direction is
  shown.
- **Conditional / imbued-only item props.** Excluded from general grants so the
  overlay never claims a buff the data does not generally grant.

## Checks and evidence

- `python tools/build_interactions.py` bake summary matches the numbers above;
  `tools/ingest.py --rebake` merges interactions into `data/items.json` and
  `panorama/scripts/soul_lens_data.js`; unittest 49 tests OK.
- Harness checks: summary counts; Bebop has a signature ultimate entry with
  `EUltimateCooldown`; `citadel_ability_melee_parry` has an `EParryCooldown` down
  entry; hidden interaction rendering asserts source/target/direction/evidence
  columns; no invented value for transcript edges.
- Live layout check: `details layout matches the installed build (6913):
  c8d20e5e74d6233313f37e9f764ddc4c`. CSDK compiled 7, failed 0; VPK packed 12
  files, 7,090,157 bytes, SHA-256
  `22862bf0081858bba5d23167fa18d8830eee4f1a110cb2dd6badf94342c5514c`,
  installed identical.
- Public release: `https://github.com/alacripose/soul-lens/releases/tag/v0.3.0`
  (CI release asset `pak01_dir.vpk`; asset digest verified against the built and
  installed VPK).

## Refusals and defects named

- `tools/build_addon.py` first compile of the overlay layout:
  `RESOURCE COMPILE ERROR: Found root panel with 'id' attribute, which is not
  permitted` at `soul_lens_overlay.xml(17,3)`; removed the root `id`, recompiled
  clean.
- Harness host-hide check initially failed because the fake Panel kept a stale
  `className` after `RemoveClass`; fixed fake class setters; harness PASS.
- `install.ps1` Windows `python.exe` alias fails on this machine; install ran
  through the door's WSL Debian Python script `install_vpk.py`.
- In-game hover not run this pass: Deadlock was closed and computer use was
  unavailable. The real layout check, CSDK compile, VPK verify, harness and static
  browser layout witness are the proof recorded; in-game view remains the owner's
  acceptance witness.
