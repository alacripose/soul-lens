"""Bake hidden stat interactions from the installed build's own data.

Reads the live `abilities.vdata`, `heroes.vdata` and English localization files
extracted from the installed VPK, plus the item catalogue in `data/items.json`,
and writes `data/interactions.json`. The output carries only the source names and
hashes: no machine path is written into a shipping file.

What is baked:
  * every item's own scaling properties (`m_subclassScaleFunction` / `m_eScaleType`),
    so the card can show which stats feed the hovered item
  * every signature ability's scaling properties and property upgrades, keyed by
    the hero the shop header names, plus hero-level `m_mapScalingStats`
  * which stats each item grants (`m_eProvidedPropertyType` and explicit props)
  * the two Magic Carpet flight-speed edges the transcript names, attributed to
    `transcript + abilities.vdata` because the vdata has no explicit scale field

usage:
  python tools/build_interactions.py --build 6913 \
      --abilities /path/scripts/abilities.vdata \
      --heroes /path/scripts/heroes.vdata \
      --localization /path/resource/localization \
      [--labels extracted-labels.json] \
      [--transcript /path/transcript.srt] \
      [--catalog data/items.json] [--out data/interactions.json]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kv3lite import parse_file  # noqa: E402

LOC_FILES = (
    "citadel_gc_mod_names/citadel_gc_mod_names_english.txt",
    "citadel_gc_hero_names/citadel_gc_hero_names_english.txt",
    "citadel_heroes/citadel_heroes_english.txt",
    "citadel_mods/citadel_mods_english.txt",
    "citadel_attributes/citadel_attributes_english.txt",
    "citadel_main/citadel_main_english.txt",
)
LINE = re.compile(r'^\s*"([^"]+)"\s+"((?:\\.|[^"\\])*)"')

STAT_LABELS = {
    "ETechPower": "Spirit Power",
    "ETechDuration": "Ability Duration",
    "ETechRange": "Ability Range",
    "ETechRadius": "Ability Radius",
    "ETechCooldown": "Cooldown Reduction",
    "EItemCooldown": "Item Cooldown Reduction",
    "ETechCooldownBetweenChargeUses": "Charge Cooldown",
    "EMaxChargesIncrease": "Ability Charges",
    "EMeleeRange": "Melee Range",
    "EHealingOutput": "Outgoing Healing",
    "ELevelUpBoons": "Level-Up Boons",
    "EBaseWeaponDamageIncrease": "Weapon Damage",
    "EReloadSpeed": "Reload Speed",
    "EWeaponDamageScale": "Weapon Damage Scaling",
    "ELightMeleeDamage": "Light Melee Damage",
    "EHeavyMeleeDamage": "Heavy Melee Damage",
    "EAirMoveDistanceScale": "Air Jump/Dash Distance",
    "EWeaponPower": "Weapon Power",
    "EParryCooldown": "Parry Cooldown",
    "EBulletDamage": "Bullet Damage",
    "EChannelDuration": "Channel Duration",
    "EBuildUpRate": "Build-Up Rate",
    "ETechDamageScale": "Spirit Damage",
    "EClipSizeIncrease": "Ammo",
    "EWeaponFalloffMaxRange": "Weapon Falloff Range",
    "ESprintSpeed": "Sprint Speed",
    "EMaxMoveSpeed": "Move Speed",
    "EUltimateCooldown": "Ultimate Cooldown Reduction",
}
INVALID_STATS = {"EStatsCount", "EStatsInvalid", "None", None}

# Web evidence used only to confirm what a live enum or property means. The
# interaction itself still comes from live build data; no coefficient is taken
# from a wiki page.
STAT_EVIDENCE = {
    "ELightMeleeDamage": "abilities.vdata + deadlock.wiki/Melee_Damage",
    "EHeavyMeleeDamage": "abilities.vdata + deadlock.wiki/Melee_Damage",
    "EParryCooldown": "abilities.vdata + deadlock.wiki/Rebuttal",
    "EAirMoveDistanceScale": "abilities.vdata + deadlock.wiki/Stamina_Mastery",
    "EUltimateCooldown": "abilities.vdata + heroes.vdata + deadlock.wiki/Diviner%27s_Kevlar",
}
WEB_EVIDENCE = {
    "melee_damage": "https://deadlock.wiki/Melee_Damage",
    "rebuttal": "https://deadlock.wiki/Rebuttal",
    "parry_base_cooldown": "https://deadlock.wiki/Melee_Attack",
    "stamina_mastery": "https://deadlock.wiki/Stamina_Mastery",
    "diviners_kevlar": "https://deadlock.wiki/Diviner%27s_Kevlar",
    "diviners_kevlar_history": "https://deadlock.wiki/Diviner%27s_Kevlar/Update_history",
    "ability_cooldown": "https://deadlock.wiki/Ability_Cooldown",
}
ABILITY_LABELS = {
    "citadel_ability_melee_parry": "Parry",
    "citadel_ability_dash": "Dash",
    "citadel_ability_sprint": "Sprint",
    "citadel_ability_jump": "Jump",
    "citadel_ability_jump_ratking": "Jump",
    "citadel_ability_slide": "Slide",
    "ability_punkgoat_slide": "Slide",
    "citadel_ability_mantle": "Mantle",
    "citadel_ability_zip_line": "Zip Line",
    "citadel_ability_zipline_boost": "Zip Line Boost",
    "citadel_ability_climb_rope": "Climb Rope",
}

# Scale functions whose class name is the only stat reference they carry.
CLASS_STATS = {
    "scale_function_tech_damage": "ETechPower",
    "scale_function_tech_duration": "ETechDuration",
    "scale_function_tech_range": "ETechRange",
    "scale_function_tech_range_rounded": "ETechRange",
    "scale_function_ability_recharge_time": "ETechCooldownBetweenChargeUses",
    "scale_function_ability_charges": "EMaxChargesIncrease",
    "scale_function_healing_spirit_scale": "ETechPower",
    "scale_function_healing_boon_scale": "ELevelUpBoons",
    "scale_function_base_weapon_damage": "EBulletDamage",
    "scale_function_ability_weapon_damage": "EBaseWeaponDamageIncrease",
    "scale_function_kinetic_carbine_damage": "EWeaponPower",
    "scale_function_nanotech_rounds_damage": "ETechPower",
}
COOLDOWN_STATS = {
    "ETechCooldown",
    "EItemCooldown",
    "ETechCooldownBetweenChargeUses",
    "EParryCooldown",
    "EUltimateCooldown",
}

# Item property name to the stat the player's stats screen names. Only explicit
# positive props count; UI display alone is not proof of a grant.
GRANT_PROPS = {
    "TechPower": "ETechPower",
    "SpiritPower": "ETechPower",
    "BonusSpirit": "ETechPower",
    "SpiritPowerInnate": "ETechPower",
    "TechPowerPercent": "ETechPower",
    "BonusAbilityDurationPercent": "ETechDuration",
    "TechRangeMultiplier": "ETechRange",
    "TechRangeMultiplierBuff": "ETechRange",
    "TechRadiusMultiplier": "ETechRadius",
    "TechRadiusMultiplierBuff": "ETechRadius",
    "CooldownReduction": "ETechCooldown",
    "ItemCooldownReduction": "EItemCooldown",
    "CooldownBetweenChargeReduction": "ETechCooldownBetweenChargeUses",
    "BonusAbilityCharges": "EMaxChargesIncrease",
    "BonusSprintSpeed": "ESprintSpeed",
    "StackingBonusSprintSpeed": "ESprintSpeed",
    "HealAmpCastPercent": "EHealingOutput",
    "HealAmpRegenPercent": "EHealingOutput",
    "BaseAttackDamagePercent": "EBaseWeaponDamageIncrease",
    "WeaponDamagePerStack": "EBaseWeaponDamageIncrease",
    "BonusClipSizePercent": "EClipSizeIncrease",
    "BonusMoveSpeed": "EMaxMoveSpeed",
    # Bonus Melee Damage feeds both light and heavy melee; the heavy-only prop
    # feeds heavy melee only. Enum meaning confirmed by deadlock.wiki/Melee_Damage.
    "BonusMeleeDamagePercent": ("ELightMeleeDamage", "EHeavyMeleeDamage"),
    "BonusHeavyMeleeDamage": "EHeavyMeleeDamage",
    "ParryCooldownReduction": "EParryCooldown",
    "AirMoveIncreasePercent": "EAirMoveDistanceScale",
    "UltimateCooldownReduction": "EUltimateCooldown",
}
PROV_GRANTS = {
    "MODIFIER_VALUE_SPRINT_SPEED_BONUS": "ESprintSpeed",
    "MODIFIER_VALUE_TECH_POWER": "ETechPower",
    "MODIFIER_VALUE_TECH_POWER_PERCENT": "ETechPower",
    "MODIFIER_VALUE_BONUS_ABILITY_DURATION_PERCENTAGE": "ETechDuration",
    "MODIFIER_VALUE_TECH_RANGE_PERCENT": "ETechRange",
    "MODIFIER_VALUE_TECH_RADIUS_PERCENT": "ETechRadius",
    "MODIFIER_VALUE_COOLDOWN_REDUCTION_PERCENTAGE": "ETechCooldown",
    "MODIFIER_VALUE_ITEM_COOLDOWN_REDUCTION_PERCENTAGE": "EItemCooldown",
    "MODIFIER_VALUE_COOLDOWN_BETWEEN_CHARGE_REDUCTION_PERCENTAGE": "ETechCooldownBetweenChargeUses",
    "MODIFIER_VALUE_BONUS_ABILITY_CHARGES": "EMaxChargesIncrease",
    "MODIFIER_VALUE_HEAL_AMP_CAST_PERCENT": "EHealingOutput",
    "MODIFIER_VALUE_HEAL_AMP_REGEN_PERCENT": "EHealingOutput",
    "MODIFIER_VALUE_WEAPON_DAMAGE_INCREASE": "EBaseWeaponDamageIncrease",
    "MODIFIER_VALUE_MOVEMENT_SPEED_MAX": "EMaxMoveSpeed",
    "MODIFIER_VALUE_MELEE_DAMAGE_INCREASE": ("ELightMeleeDamage", "EHeavyMeleeDamage"),
    "MODIFIER_VALUE_PARRY_COOLDOWN_REDUCTION_FIXED": "EParryCooldown",
    "MODIFIER_VALUE_AIR_MOVE_DISTANCE_INCREASE_PERCENT": "EAirMoveDistanceScale",
    "MODIFIER_VALUE_ULTIMATE_COOLDOWN_REDUCTION_PERCENTAGE": "EUltimateCooldown",
}

TRANSCRIPT_SPAN = "00:01:48,720-00:02:02,759"
TRANSCRIPT_QUOTE = (
    "Third, I found that sprint speed bonuses, such as the one from trophic collector, "
    "can increase magic carpet's flight speed more effectively than move speed bonuses "
    "from items like enduring speed. You can see the difference on the screen."
)


def parse_loc(root: pathlib.Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for rel in LOC_FILES:
        path = root / rel
        if not path.exists():
            continue
        with open(path, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                match = LINE.match(line)
                if match:
                    out[match.group(1)] = match.group(2)
    return out


def norm(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (value or "").lower()).strip()


def humanize(value: str) -> str:
    value = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", value or "")
    value = value.replace("_", " ").strip()
    return value[:1].upper() + value[1:] if value else value


def ability_name(key: str, loc: dict[str, str]) -> str:
    if loc.get(key):
        return loc[key]
    if key in ABILITY_LABELS:
        return ABILITY_LABELS[key]
    if key.startswith("citadel_weapon_") or key == "ability_deadpack_primary_weapon_charge":
        return "Primary Weapon"
    if key.startswith("ability_melee_") or key.startswith("citadel_ability_melee_"):
        return "Melee"
    return humanize(str(key).replace("ability_", ""))


def stat_label(stat: str) -> str:
    if stat in STAT_LABELS:
        return STAT_LABELS[stat]
    return humanize(stat[1:] if stat.startswith("E") else stat)


def prop_label(name: str, prop: object, loc: dict[str, str]) -> str:
    token = prop.get("m_strLocTokenOverride") if isinstance(prop, dict) else None
    keys = ([token + "_label"] if token else []) + [name + "_label", "StatDesc_" + name]
    for key in keys:
        if loc.get(key):
            return loc[key]
    return humanize(name)


def direction(stat: str, prop_name: str) -> str:
    if stat in COOLDOWN_STATS and (
        "Cooldown" in prop_name or prop_name in ("HelperDowntimeDuration", "HelperChoreCooldownDuration")
    ):
        return "down"
    return "up"


def num_value(raw: object) -> float | None:
    if isinstance(raw, (int, float)):
        return float(raw)
    if not isinstance(raw, str):
        return None
    match = re.match(r"^\s*(-?\d+(?:\.\d+)?)", raw)
    return float(match.group(1)) if match else None


def valid_stat(stat: object) -> bool:
    return isinstance(stat, str) and bool(stat) and stat not in INVALID_STATS


def scale_stats(prop: dict) -> list[str]:
    sub = prop.get("m_subclassScaleFunction")
    out: list[str] = []
    if isinstance(sub, dict) and sub.get("m_bFunctionDisabled") in (True, "true", 1, "1"):
        sub = None
    if isinstance(sub, dict):
        field = sub.get("m_eSpecificStatScaleType")
        if valid_stat(field):
            out.append(field)
        vec = sub.get("m_vecScalingStats") or []
        if isinstance(vec, list):
            for stat in vec:
                if valid_stat(stat) and stat not in out:
                    out.append(stat)
        if not out:
            fallback = CLASS_STATS.get(sub.get("_class") or "")
            if valid_stat(fallback):
                out.append(fallback)
    if not out:
        direct = prop.get("m_eScaleType")
        if valid_stat(direct):
            out.append(direct)
    return out


def collect_from_props(
    block_key: str, props: object, owner_name: str, kind: str, loc: dict[str, str]
) -> list[dict]:
    out: list[dict] = []
    if not isinstance(props, dict):
        return out
    for name, prop in props.items():
        if not isinstance(prop, dict):
            continue
        value = num_value(prop.get("m_strValue"))
        if value is None or value <= 0:
            continue
        for stat in scale_stats(prop):
            out.append({
                "stat": stat,
                "stat_label": stat_label(stat),
                "prop": name,
                "prop_label": prop_label(name, prop, loc),
                "owner": block_key,
                "owner_name": owner_name,
                "kind": kind,
                "dir": direction(stat, name),
                "value": prop.get("m_strValue"),
                "evidence": STAT_EVIDENCE.get(stat, "abilities.vdata"),
                "ref": f"{block_key}.m_mapAbilityProperties.{name}",
            })
    return out


def add_grant(out: dict[str, list[str]], stats: object, name: str) -> None:
    """Record one prop under one stat or every stat in a tuple/list."""
    if isinstance(stats, (tuple, list)):
        for stat in stats:
            out.setdefault(str(stat), []).append(name)
    elif isinstance(stats, str) and stats:
        out.setdefault(stats, []).append(name)


def item_grants(block: dict, loc: dict[str, str]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    props = block.get("m_mapAbilityProperties") or {}
    if not isinstance(props, dict):
        return out
    for name, prop in props.items():
        if not isinstance(prop, dict):
            continue
        if name in (
            "FlyMoveSpeed",  # Magic Carpet's own flight speed, not a granted stat
            "ImbuedTechPower", "ImbuedCooldownReduction", "ImbuedCooldownMultiplier",
            "CooldownReductionOnChargedAbilities", "CooldownReductionPerHit",
            "ProcBaseAttackDamagePercent", "ProcBaseAttackDamagePercentAltFire",
            "AmbushBonusWeaponDamage", "BaseAttackDamagePercentAtMaxDuration",
            "WeaponPowerPerStack", "WeaponPowerPerStackNonHero", "WeaponDamagePerStack",
        ):
            # Conditional or imbued-only props do not grant the general stat.
            continue
        value = num_value(prop.get("m_strValue"))
        if value is None or value <= 0:
            continue
        provided = prop.get("m_eProvidedPropertyType")
        display = prop.get("m_eDisplayType")
        stat = None
        if name in GRANT_PROPS:
            # Radiant Regeneration's BonusMoveSpeed carries display ESprintSpeed;
            # the display type alone was a false sprint trigger, so it is skipped.
            if name == "BonusMoveSpeed" and display == "ESprintSpeed":
                stat = None
            else:
                stat = GRANT_PROPS[name]
            if name in ("BonusSpirit", "SpiritPowerInnate", "TechPowerPercent") and display not in (
                None, "None", "ETechPower"
            ):
                stat = None
        if not stat and isinstance(provided, str) and provided in PROV_GRANTS:
            if provided == "MODIFIER_VALUE_TECH_POWER" and display not in ("ETechPower",):
                stat = None
            else:
                stat = PROV_GRANTS[provided]
        if stat:
            add_grant(out, stat, name)
    return {key: sorted(set(values)) for key, values in out.items()}


def sha256_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--abilities", required=True)
    parser.add_argument("--heroes", required=True)
    parser.add_argument("--localization", default="")
    parser.add_argument("--labels", default="",
                        help="JSON map of localization keys to strings, when the files were extracted earlier")
    parser.add_argument("--transcript", default="")
    parser.add_argument("--catalog", default="data/items.json")
    parser.add_argument("--out", default="data/interactions.json")
    parser.add_argument("--build", required=True)
    args = parser.parse_args()

    abilities_path = pathlib.Path(args.abilities)
    heroes_path = pathlib.Path(args.heroes)
    catalog_path = pathlib.Path(args.catalog)
    if not args.localization and not args.labels:
        print("REFUSED: pass --localization or --labels", file=sys.stderr)
        return 1
    paths_to_check = [(abilities_path, "abilities.vdata"), (heroes_path, "heroes.vdata"),
                      (catalog_path, "catalogue")]
    if args.localization:
        paths_to_check.append((pathlib.Path(args.localization), "localization"))
    if args.labels:
        paths_to_check.append((pathlib.Path(args.labels), "labels"))
    for path, label in paths_to_check:
        if not path.exists():
            print(f"REFUSED: {label} is not present", file=sys.stderr)
            return 1

    if args.localization:
        loc_path = pathlib.Path(args.localization)
        loc = parse_loc(loc_path)
        loc_source = {"files": [rel for rel in LOC_FILES if (loc_path / rel).exists()], "labels": len(loc)}
    else:
        loc = json.loads(pathlib.Path(args.labels).read_text(encoding="utf-8"))
        loc_source = {"labels": len(loc), "from": "extracted English localization"}
    if not loc:
        print("REFUSED: no English localization strings were read", file=sys.stderr)
        return 1
    abilities = parse_file(str(abilities_path))
    heroes_raw = parse_file(str(heroes_path))
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))

    items: dict[str, dict] = {}
    item_rows: dict[str, list[dict]] = {}
    for key, row in (catalog.get("items") or {}).items():
        class_name = row.get("class_name")
        block = abilities.get(class_name)
        if not isinstance(block, dict):
            continue
        items[key] = {"name": row.get("name") or key, "class_name": class_name, "block": block}
        item_rows[key] = collect_from_props(
            class_name, block.get("m_mapAbilityProperties"), row.get("name") or key, "item", loc
        )

    hero_by_norm: dict[str, list[tuple[str, dict, str]]] = {}
    for hero_key, hero_value in heroes_raw.items():
        if not isinstance(hero_value, dict) or "m_mapBoundAbilities" not in hero_value:
            continue
        name = loc.get(hero_key + ":n")
        if name:
            hero_by_norm.setdefault(norm(name), []).append((hero_key, hero_value, name))

    out_heroes: dict[str, dict] = {}
    for key, row in (catalog.get("heroes") or {}).items():
        hits = hero_by_norm.get(norm(row.get("name") or key)) or hero_by_norm.get(key)
        if not hits:
            continue
        hero_key, hero_value, loc_name = hits[0]
        hero_name = row.get("name") or loc_name
        bound = hero_value.get("m_mapBoundAbilities") or {}
        abilities_out = []
        for slot in sorted(bound):
            ability_key = bound[slot]
            block = abilities.get(ability_key)
            if not isinstance(block, dict):
                continue
            name = ability_name(str(ability_key), loc)
            entries = collect_from_props(
                ability_key, block.get("m_mapAbilityProperties"), name, "ability", loc
            )
            seen_base = {(entry["stat"], entry["prop"]) for entry in entries}
            for index, upgrade in enumerate(block.get("m_vecAbilityUpgrades") or []):
                if not isinstance(upgrade, dict):
                    continue
                for prop_upgrade in upgrade.get("m_vecPropertyUpgrades") or []:
                    if not isinstance(prop_upgrade, dict):
                        continue
                    stat = prop_upgrade.get("m_eScaleStatFilter")
                    if not valid_stat(stat):
                        continue
                    prop_name = prop_upgrade.get("m_strPropertyName")
                    if (stat, prop_name) in seen_base:
                        continue
                    base_prop = (block.get("m_mapAbilityProperties") or {}).get(prop_name)
                    entries.append({
                        "stat": stat,
                        "stat_label": stat_label(stat),
                        "prop": prop_name,
                        "prop_label": prop_label(
                            prop_name, base_prop if isinstance(base_prop, dict) else {}, loc
                        ),
                        "owner": ability_key,
                        "owner_name": name,
                        "kind": "ability_upgrade",
                        "tier": index + 1,
                        "upgrade_type": prop_upgrade.get("m_eUpgradeType"),
                        "dir": direction(stat, prop_name),
                        "value": base_prop.get("m_strValue") if isinstance(base_prop, dict) else None,
                        "evidence": STAT_EVIDENCE.get(stat, "abilities.vdata"),
                        "ref": f"{ability_key}.m_vecAbilityUpgrades[{index}].m_vecPropertyUpgrades.{prop_name}",
                    })
            # Diviner's Kevlar grants Ultimate Cooldown Reduction; the vdata has no
            # EUltimateCooldown stat enum, so the target is the hero's ultimate
            # (ESlot_Signature_4) and the changed property is its AbilityCooldown.
            if str(slot) == "ESlot_Signature_4":
                cd_prop = (block.get("m_mapAbilityProperties") or {}).get("AbilityCooldown")
                cd_value = num_value(cd_prop.get("m_strValue")) if isinstance(cd_prop, dict) else None
                if isinstance(cd_prop, dict) and cd_value is not None and cd_value > 0:
                    entries.append({
                        "stat": "EUltimateCooldown",
                        "stat_label": stat_label("EUltimateCooldown"),
                        "prop": "AbilityCooldown",
                        "prop_label": prop_label("AbilityCooldown", cd_prop, loc),
                        "owner": ability_key,
                        "owner_name": name,
                        "kind": "ability",
                        "dir": direction("EUltimateCooldown", "AbilityCooldown"),
                        "value": cd_prop.get("m_strValue"),
                        "evidence": STAT_EVIDENCE["EUltimateCooldown"],
                        "ref": f"{ability_key}.m_mapAbilityProperties.AbilityCooldown (ESlot_Signature_4 ultimate)",
                    })
            abilities_out.append({
                "name": name,
                "class_name": ability_key,
                "slot": int(slot.rsplit("_", 1)[1]) if str(slot).startswith("ESlot_Signature_") else None,
                "slot_name": slot,
                "entries": entries,
            })
        scalings = []
        for stat_name, scaling in (hero_value.get("m_mapScalingStats") or {}).items():
            if not isinstance(scaling, dict):
                continue
            stat = scaling.get("eScalingStat")
            if not valid_stat(stat):
                continue
            if stat_name == "EMaxMoveSpeed":
                label = "Move Speed"
            elif stat_name == "ESprintSpeed":
                label = "Sprint Speed"
            else:
                label = prop_label(stat_name, {}, loc)
            scalings.append({
                "stat": stat,
                "stat_label": stat_label(stat),
                "prop": stat_name,
                "prop_label": label,
                "owner": hero_key,
                "owner_name": hero_name,
                "kind": "hero",
                "dir": "up",
                "value": scaling.get("flScale"),
                "evidence": "heroes.vdata",
                "ref": f"{hero_key}.m_mapScalingStats.{stat_name}",
            })
        out_heroes[key] = {
            "name": hero_name,
            "hero_key": hero_key,
            "abilities": abilities_out,
            "scalings": scalings,
        }

    out_items: dict[str, dict] = {}
    for key, item in items.items():
        out_items[key] = {
            "name": item["name"],
            "class_name": item["class_name"],
            "incoming": item_rows[key],
            "grants": item_grants(item["block"], loc),
        }

    magic_key = "magic carpet"
    magic_block = items.get(magic_key, {}).get("block") or {}
    fly_prop = (magic_block.get("m_mapAbilityProperties") or {}).get("FlyMoveSpeed") or {}
    fly_label = loc.get("MagicCarpetMoveSpeed_label") or prop_label("FlyMoveSpeed", fly_prop, loc)
    fly_value = fly_prop.get("m_strValue") if isinstance(fly_prop, dict) else None
    specials = [
        {
            "id": "magic-carpet-sprint",
            "stat": "ESprintSpeed",
            "stat_label": "Sprint Speed",
            "target_key": magic_key,
            "target_name": "Magic Carpet",
            "prop": "FlyMoveSpeed",
            "prop_label": fly_label,
            "dir": "up",
            "evidence": "transcript + abilities.vdata",
            "quote": TRANSCRIPT_QUOTE,
            "ref": (
                "transcript " + TRANSCRIPT_SPAN + "; upgrade_magic_carpet.m_mapAbilityProperties.FlyMoveSpeed; "
                "upgrade_trophy_collector/upgrade_sprint_booster BonusSprintSpeed"
            ),
            "note": (
                "No explicit scale field in vdata. The transcript states the interaction; live item data "
                "confirms Magic Carpet has FlyMoveSpeed and sprint items grant ESprintSpeed. The auto-caption "
                "spells Trophy Collector as 'trophic collector'."
            ),
        },
        {
            "id": "magic-carpet-move-speed",
            "stat": "EMaxMoveSpeed",
            "stat_label": "Move Speed",
            "target_key": magic_key,
            "target_name": "Magic Carpet",
            "prop": "FlyMoveSpeed",
            "prop_label": fly_label,
            "dir": "up",
            "evidence": "transcript + abilities.vdata",
            "quote": TRANSCRIPT_QUOTE,
            "ref": (
                "transcript " + TRANSCRIPT_SPAN + "; upgrade_magic_carpet.m_mapAbilityProperties.FlyMoveSpeed; "
                "upgrade_cardio_calibrator BonusMoveSpeed"
            ),
            "note": (
                "The transcript says move speed bonuses from items like Enduring Speed also raise flight speed, "
                "less effectively than sprint speed bonuses. No explicit scale field in vdata; live data "
                "confirms Magic Carpet has FlyMoveSpeed and Enduring Speed grants BonusMoveSpeed."
            ),
        },
    ]
    special_added = []
    for special in specials:
        if magic_key not in item_rows or not isinstance(fly_prop, dict) or fly_value is None:
            continue
        item_rows[magic_key].append({
            "stat": special["stat"],
            "stat_label": special["stat_label"],
            "prop": special["prop"],
            "prop_label": special["prop_label"],
            "owner": "upgrade_magic_carpet",
            "owner_name": special["target_name"],
            "kind": "special",
            "dir": special["dir"],
            "value": fly_value,
            "evidence": special["evidence"],
            "ref": special["ref"],
        })
        special_added.append(special)

    sources: dict[str, object] = {
        "abilities": {
            "path": "scripts/abilities.vdata",
            "sha256": sha256_file(abilities_path),
        },
        "heroes": {
            "path": "scripts/heroes.vdata",
            "sha256": sha256_file(heroes_path),
        },
        "localization": loc_source,
        "transcript": {
            "path": "transcript.srt",
            "span": TRANSCRIPT_SPAN,
            "sha256": None,
        },
        "web_evidence": WEB_EVIDENCE,
    }
    if args.transcript:
        transcript_path = pathlib.Path(args.transcript)
        if transcript_path.exists():
            sources["transcript"]["sha256"] = sha256_file(transcript_path)

    summary = {
        "items": len(out_items),
        "item_incoming": sum(len(row["incoming"]) for row in out_items.values()),
        "items_with_incoming": sum(1 for row in out_items.values() if row["incoming"]),
        "heroes": len(out_heroes),
        "abilities": sum(len(hero["abilities"]) for hero in out_heroes.values()),
        "signature_abilities": sum(
            1 for hero in out_heroes.values() for ability in hero["abilities"]
            if str(ability.get("slot_name", "")).startswith("ESlot_Signature_")
        ),
        "hero_base_entries": sum(
            1 for hero in out_heroes.values() for ability in hero["abilities"]
            for entry in ability["entries"] if entry["kind"] == "ability"
        ),
        "hero_upgrade_entries": sum(
            1 for hero in out_heroes.values() for ability in hero["abilities"]
            for entry in ability["entries"] if entry["kind"] == "ability_upgrade"
        ),
        "ultimate_entries": sum(
            1 for hero in out_heroes.values() for ability in hero["abilities"]
            for entry in ability["entries"] if entry["stat"] == "EUltimateCooldown"
        ),
        "melee_scaling_entries": sum(
            1 for hero in out_heroes.values() for ability in hero["abilities"]
            for entry in ability["entries"] if entry["stat"] in ("ELightMeleeDamage", "EHeavyMeleeDamage")
        ),
        "hero_scalings": sum(len(hero["scalings"]) for hero in out_heroes.values()),
        "special_edges": len(special_added),
    }
    document = {
        "schema": "soul-lens.interactions/1",
        "build": args.build,
        "sources": sources,
        "stats": STAT_LABELS,
        "items": out_items,
        "heroes": out_heroes,
        "special": special_added,
        "summary": summary,
    }
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print("summary", json.dumps(summary, sort_keys=True))
    print("items granting Move Speed", sum(1 for row in out_items.values() if "EMaxMoveSpeed" in row["grants"]))
    print("items granting Sprint Speed", sum(1 for row in out_items.values() if "ESprintSpeed" in row["grants"]))
    print("Sinclair grants on Magic Carpet", out_items.get(magic_key, {}).get("grants"))
    print("wrote", out, len(out.read_bytes()), "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
