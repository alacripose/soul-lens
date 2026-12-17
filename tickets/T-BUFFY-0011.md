# T-BUFFY-0011: Reveal hidden stat interactions in Soul Lens

Status: implemented on branch `hidden-stat-interactions`, checks completed,
PR/merge pending. Opened 2026-12-17 by Buffy, an orchestrating civilian (she and
her), on Ala's words of 2026-12-17, citing GitHub issue `alacripose/soul-lens#1`.

Ala's words, verbatim (2026-12-17): "I have file C:\Users\<user>\Downloads[English
(auto-generated)] Sinclair Instant Urn Delivery Tech!!  Deadlock
[DownSub.com].srt I need the deadlock soul lens mod to be updated so all hidden
stat interactions like those from effects like magic carpet here where sprint
speed affects carpet movespeed, across abilities and upgrades to have some kind of
way of revealing themself"

Real transcript path: `C:/Users/ala/Downloads/[English (auto-generated)]
Sinclair Instant Urn Delivery Tech!!  Deadlock [DownSub.com].srt`.

Branch: `hidden-stat-interactions`, never a commit on `main`. Buffy opens and
merges the pull request; Ala does not merge or review.

This repo copy carries the final findings and unconfirmed leads. The older door
ticket at `F:/Documents/systems_orchestration_manager/tickets/T-BUFFY-0011.md`
could not be updated through door `write`/`ticket`: `agents-stale` (it carries
the soul-lens AGENTS digest `c561…`, while systems `AGENTS.md` carries
`ff914…`). It stays untouched.

| Clause 17 item | Value |
|---|---|
| 1. Ticket ID and project | `T-BUFFY-0011`, `soul-lens` |
| 2. Owner instruction | Ala's words above, verbatim, of 2026-12-17; public half at GitHub issue `alacripose/soul-lens#1` |
| 3. Governing clause | contract revision 1.2 (`blake3:ac4a8497980eeeb4cd2729784f65b8a3853363dd39731a3986c92a2a97ec6c81`), clauses 9-20, 35-46, 50-54, 61; Soul Lens `AGENTS.md` (`blake3:c561881e4f28708143b62465e5ddbf1f7c6c76c01b816400537a9b1b3539e8bd`) |
| 4. Exact objective | Update the Soul Lens mod at `C:/Users/ala/Documents/soul-lens` so hidden stat interactions across abilities and upgrades are revealed in its Soul Lens section. Each entry names source stat, target ability or upgrade, direction and evidence. Confirm every entry from live game build data and the transcript where it points to a lead. Put unconfirmed leads in this ticket and keep them out of the mod. Keep the one-file override, stock tooltip, no-network client and named-refusal rules. Run gate, build, VPK verify, live-layout check, PR on `hidden-stat-interactions`, merge as Buffy. |
| 5. Authorized roots | `C:/Users/ala/Documents/soul-lens`, `F:/Documents/systems_orchestration_manager`, `C:/Users/ala/Documents/deadlock-model-forge`, `D:/SteamLibrary/steamapps/common/Deadlock` |
| 6. Permitted tools | `read`, `list`, `search`, `hash`, `write`, `prove-write`, `replace`, `ticket`, `issue`, `commit`, `push`, `worktree`, `run`, `gate`, `record`, `scope`, `language`, `repo-check`, `merge`, `remove` |
| 7. Source material | Soul Lens source, data, tests, prose and history; installed Deadlock build 6913 `scripts/abilities.vdata` and `scripts/heroes.vdata`; the transcript; family contract and registers; GitHub issue `alacripose/soul-lens#1` |
| 8. Dependencies | devkit door `F:/Documents/systems_orchestration_manager/orchestration-devkit/target/release/devkit-example.exe`; installed Deadlock build; CSDK resource compiler and Source2Viewer CLI; existing Soul Lens tools |
| 9. Expected changes | `tools/kv3lite.py`, `tools/build_interactions.py`, `data/interactions.json`; `tools/ingest.py`, `tools/overlay_details.py`, `tools/gate.py`, `tools/check_live.py`, `tools/build_addon.py`; layout, script, styles, build stamp, baked data; tests; README, DESIGN, witness; probe, records, this ticket; dist and installed VPK; PR |
| 10. Acceptance criteria | Every confirmed hidden stat interaction across abilities and upgrades appears in the Soul Lens section with source stat, target, direction and named evidence; no invented numbers or guessed interactions; unconfirmed leads named in the ticket and left out; existing rules hold; gate, build, VPK verify and live-layout checks pass; card checked in game if available, otherwise the unrun check is named; PR opened and merged by Buffy, never committed on `main` |
| 11. Tests and probes | live-data searches, kept probe `data/probes/2026-12-17-hidden-stat-interactions.md`, `tools/gate.py`, `tools/build_addon.py`, `tools/verify_vpk.py`, `tools/check_live.py`, 49 unit tests, 112 harness checks |
| 12. Evidence requirements | this ticket; GitHub issue `#1`; source SHA-256s; transcript SHA-256; test/build outputs; dist and installed VPK SHA-256; probe; PR URL and merge commit; record line |
| 13. External side effects | GitHub pull request on `alacripose/soul-lens`; local install of the built VPK into Deadlock |
| 14. Required human approvals | none; Buffy opens and merges the PR |
| 15. Delegation permissions | none |
| 16. Known risks and unresolved matters | auto-caption transcript is a lead only; live data has no explicit Magic Carpet scale field; some stat enums have ambiguous item bridges; game was closed and computer use unavailable for the in-game hover; systems ticket update refused `agents-stale` |
| 17. Completion and refusal conditions | complete when confirmed entries are in the mod with evidence and tests, checks pass, in-game check is done or named unrun, and the PR is merged by Buffy; refuse entries without evidence, invented numbers or guesses, commits on `main`, and routing around a refusal |

## What is confirmed and in the mod

`data/interactions.json` (build 6913) is baked from live `abilities.vdata`
(SHA-256 `db66b1dd…`), live `heroes.vdata` (SHA-256 `f3fb8c6c…`), 891 English
localization labels, the 173-item catalogue and the transcript (SHA-256
`bb94a3c5…`, span `00:01:48,720-00:02:02,759`). It holds 173 items, 346 incoming
item scaling entries (128 items with at least one), 44 heroes, 176 signature
abilities, 957 base ability scaling entries, 18 tier-upgrade entries, 16
hero-level scaling entries and 2 Magic Carpet special edges.

The card's **Hidden interactions** block lists, for the hovered item: the item's
own incoming scalings, the current hero's signature ability/upgrade and hero
scaling entries fed by the stats the item grants, and the transcript-backed
Magic Carpet edges `Sprint Speed → Bonus Fly Speed ↑` and `Move Speed → Bonus Fly
Speed ↑` (`transcript + abilities.vdata`). Every line names target, source stat,
changed value, direction and evidence tag. The block draws only when the live
build matches the bake and otherwise names the refusal. Conditional, proc,
ambush, stack-only and imbued-only item props are excluded from general grants.

## Unconfirmed leads, left out of the mod

- **Light Melee items → light-melee-scaling abilities.** Items expose
  `BonusMeleeDamagePercent` / display `EBaseMeleeDamageIncrease`; Bebop Exploding
  Uppercut, Calico Leaping Slash and Viscous Puddle Punch scale
  `ELightMeleeDamage`. No explicit enum bridge in the vdata proved the link.
- **Weapon Power / Weapon Damage scale ability scalings.** Paradox Kinetic Carbine
  (min/max bonus bullet damage), Venator Consecrating Grenade and Ira Domini scale
  `EWeaponPower` / `EWeaponDamageScale`; no mapped general item provider found.
- **Diviner's Kevlar ultimate cooldown → ultimates.** The item grants
  `UltimateCooldownReduction`; no `EUltimateCooldown` ability scale reference was
  found.
- **Level-Up Boons and other non-item stats.** 26 ability scaling entries use
  `ELevelUpBoons`; other non-item stats (`EMeleeRange`, `EChannelDuration`) are in
  the catalogue. No shop item grants them, so they are not shown on an item card;
  item-incoming Boons scalings do show.
- **Numeric Magic Carpet ratio.** The transcript says sprint is more effective
  than move speed; live data has no coefficient, so no number is shown.
- **Interactive behavior from the transcript** (holding forward or looking
  up/down changing flight speed) is input behavior, not a stat interaction.

## Checks and evidence

- `python tools/check_live.py --write-report`: layout matches installed build
  6913; digest `c8d20e5e74d6233313f37e9f764ddc4c`; `data/live-layout.json` same.
- `python tools/gate.py`: unit, harness, live, no-heredoc and shipped all pass;
  shipped reports 173 items, build 6865 terms and 6913 interactions.
- `python -m unittest discover -s tests`: 49 tests OK. `node
  tools/tests/test_soul_lens.js`: 112 check calls, PASS.
- `python tools/build_addon.py`: `OK: 5 compiled, 0 failed`; 9 files, 6,608,503
  bytes; dist SHA-256 `9d12e6ef321a9a67cf867fd04126f78b388875c872a5cbfac7d76db7313fc8fe`.
- `python tools/verify_vpk.py`: passes 9 files, every required path mounted.
- Installed VPK identical to dist (6,608,503 bytes, SHA-256 `9d12e6ef…`);
  `gameinfo.gi` mount line added, backup `gameinfo.gi.soul-lens-bak`.
- Browser witness checked in the preview at localhost: five cards; Magic Carpet
  card shows the two Magic Carpet edges, Sinclair's abilities and hero scaling;
  footer `interactions 6913/173 · section 6913`.
- In-game check not run: Deadlock was not running at install time and this
  Freebuff Desktop reports computer use unavailable; the card has not been hovered
  in game.

## Refusals named

`script-path-refused` (direct repo script; `D:` localization scope-out),
`scope-not-a-repo` (`--declare deadlock-live --root D:/...`),
`ticket-does-not-name-the-project` (transcript under
`deadlock-tech-transcripts`), `agents-stale` (older systems ticket update),
`install.ps1` Windows `python.exe` alias failure, and the preview workspace
boundary refusal. No refusal was bypassed; work used the door's authorized paths
and scratch runner.
