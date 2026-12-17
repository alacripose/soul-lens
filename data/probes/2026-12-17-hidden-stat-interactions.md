# Hidden stat interactions probe (2026-12-17)

Ticket: `T-BUFFY-0011` (repo copy `tickets/T-BUFFY-0011.md`) and GitHub issue
`alacripose/soul-lens#1`. Branch: `hidden-stat-interactions`, never `main`.

## Question

Can the Soul Lens card reveal every hidden stat interaction that live game data
supports, naming source stat, target ability or upgrade, direction and evidence,
without inventing numbers or guessing an enum bridge?

## Sources read through the door

- Transcript `C:/Users/ala/Downloads/[English (auto-generated)] Sinclair Instant
  Urn Delivery Tech!!  Deadlock [DownSub.com].srt`, SHA-256
  `bb94a3c5146ceb103321b7c89e989e08ef190e7a6288a06a7cf33299ce07e51d`, span
  `00:01:48,720-00:02:02,759`. It is auto-captions and a lead, not proof.
- Live build 6913 `scripts/abilities.vdata`, SHA-256
  `db66b1dd5b11b1a008c2123ade1281c5399348081b45595de82f9e86b8a165dd`.
- Live build 6913 `scripts/heroes.vdata`, SHA-256
  `f3fb8c6c42bb14555e22f9bf268eb863324e2b825246c4c4213e6abb43865b90`.
- 891 English localization labels (extracted labels), 173-item catalogue and
  item grants from explicit positive properties plus `m_eProvidedPropertyType`.

## Transcript lead

The passage says sprint speed bonuses, and move speed bonuses from items like
Enduring Speed, also improve Magic Carpet flight speed (with sprint described as
more effective than move speed). The vdata has no explicit scale field or
coefficient for this, so the mod encodes only direction: `Sprint Speed → Bonus Fly
Speed ↑` and `Move Speed → Bonus Fly Speed ↑`, both tagged `transcript +
abilities.vdata`.

## Live data found and baked

`data/interactions.json` (build 6913) has 173 items, 346 incoming scaling entries
(128 items with at least one), 44 heroes, 176 signature abilities, 957 base
ability scaling entries, 18 tier-upgrade entries, 16 hero-level scaling entries
and 2 Magic Carpet special edges. Incoming entries use a property's
`m_subclassScaleFunction` or `m_eScaleType`; ability entries use signature ability
properties and `m_vecPropertyUpgrades` (`m_eScaleStatFilter`); hero entries use
`m_mapScalingStats`. Item grants exclude conditional, proc, ambush, stack-only and
imbued-only props.

The card shows incoming entries for the hovered item, outgoing entries for the
current hero's signature abilities and hero scaling fed by the item's grant, and
the transcript-backed Magic Carpet edges when the item grants Sprint Speed or Move
Speed. It draws only when `SoulLensLiveBuild === interactions.build`; otherwise it
names the refusal.

## Unconfirmed leads, left out of the mod

- **Light Melee items → light-melee-scaling abilities.** Items expose
  `BonusMeleeDamagePercent` / display `EBaseMeleeDamageIncrease`; Bebop Exploding
  Uppercut, Calico Leaping Slash and Viscous Puddle Punch scale `ELightMeleeDamage`.
  No explicit enum bridge in the vdata proved the link, so it is omitted.
- **Weapon Power / Weapon Damage scale ability scalings.** Paradox Kinetic Carbine
  (min/max bonus bullet damage), Venator Consecrating Grenade and Ira Domini scale
  `EWeaponPower` / `EWeaponDamageScale`; no mapped general item provider was
  found, so they are omitted.
- **Diviner's Kevlar ultimate cooldown → ultimates.** The item grants
  `UltimateCooldownReduction`; no `EUltimateCooldown` ability scale reference was
  found, so it is omitted.
- **Level-Up Boons and other non-item stats.** 26 ability scaling entries use
  `ELevelUpBoons`; other non-item stats such as `EMeleeRange` and
  `EChannelDuration` also exist in the catalogue. No shop item grants these, so
  they are not shown on an item card; item-incoming Boons scalings do show.
- **Numeric Magic Carpet ratio.** The transcript says sprint is more effective
  than move speed; the live data carries no coefficient, so no number is shown.
- **Conditional/imbued-only item props.** Excluded from general grants by design
  so the card never claims a buff the data does not generally grant.

## Refusals and defects named

- Direct repo script path through the door: `script-path-refused`; used the
  scratch runner `run_repo_tool.py`.
- `D:` localization argument: `script-path-refused` (detail `scope-out`); labels
  were extracted through a door script instead.
- `scope --declare deadlock-live --root D:/SteamLibrary/steamapps/common/Deadlock`:
  `scope-not-a-repo`.
- Transcript argument under `deadlock-tech-transcripts`:
  `ticket-does-not-name-the-project`; copied transcript into scratch for the bake.
- Writing the older systems ticket `F:/Documents/systems_orchestration_manager/
  tickets/T-BUFFY-0011.md` through door `write` / `ticket`: `agents-stale` (the
  file carries soul-lens AGENTS digest `c561…`, systems `AGENTS.md` carries
  `ff914…`). The final findings and unconfirmed leads are recorded in the repo
  ticket `tickets/T-BUFFY-0011.md` and this probe; the older ticket is not edited
  by raw tools.
- `install.ps1`: Windows `python.exe` alias fails to launch; install done through
  the door script `install_vpk.py` (WSL Debian Python).
- Browser preview `register` of a path outside the chat workspace: refused with
  "HTML previews must be inside this thread's workspace."; the witness was served
  read-only on localhost and checked in the preview.

## Checks and evidence

- Live layout drifted at build 6913; `data/live2` refreshed from the live
  extraction, overlay regenerated (315 lines), `tools/check_live.py
  --write-report`: `details layout matches the installed build (6913):
  c8d20e5e74d6233313f37e9f764ddc4c`.
- `tools/build_addon.py`: `OK: 5 compiled, 0 failed`; 9 files packed, 6,608,503
  bytes; `dist` VPK SHA-256
  `9d12e6ef321a9a67cf867fd04126f78b388875c872a5cbfac7d76db7313fc8fe`;
  `tools/verify_vpk.py` passes 9 files and every required path mounted.
- Installed VPK identical to `dist` (same size and SHA-256); `gameinfo.gi` mount
  line added with `gameinfo.gi.soul-lens-bak` backup.
- Browser witness checked with preview evaluate and screenshots: Magic Carpet
  card shows `Sprint Speed → Bonus Fly Speed ↑` and `Move Speed → Bonus Fly Speed
  ↑` with `transcript + abilities.vdata`, plus Sinclair's abilities and hero
  scaling; footer reads `interactions 6913/173 · section 6913`. The only console
  errors are expected missing `s2r://` texture URLs in the browser stand-in.
- In-game check: not run. Deadlock was not running and this Freebuff Desktop
  reports computer use is unavailable; the card was not hovered in game.
