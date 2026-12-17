"""Build the soul-lens data the client overlay reads.

Three sources, each named in the output so the overlay never attributes a number to
the wrong one:

  live game       the installed build's ``steam.inf`` version; the hover itself
                  supplies the price at the moment of reading
  deadlock-api    ITEM_URL for cost, tier, slot and weapon terms; HERO_STATS_URL for
                  each hero's own win rate; HERO_ITEM_URL for that hero's item rows
                  (wins, losses, purchase time). WPA is derived from those wins and
                  losses, so it is measured rather than modelled.
  statlocker      WPA_URL with STATLOCKER_API_KEY, or a file from --statlocker-file.
                  When it answers, its WPA replaces the measured one and is labelled
                  as statlocker's; without a key the measured value stands and the
                  absent source is recorded.

The economy is item-local on purpose: souls per +1% weapon power, souls per +1% WPA
and souls per +1% DPS. WPA is the item's win rate minus the hero's own win rate, in
percentage points; DPS is a multiplier, (1+damage)(1+fire rate)-1, so it does not need
a base damage per hero and cannot silently invent one.

usage:
  python tools/ingest.py --out data/items.json --js panorama/scripts/soul_lens_data.js
  python tools/ingest.py --from-cache
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import hashlib
import json
import os
import pathlib
import re
import sys
import threading
import time
import urllib.error
import urllib.request

try:  # script form (python tools/ingest.py) and package import (tests) both work
    import statlocker
    import terms_archive
except ImportError:  # pragma: no cover - the package path
    from tools import statlocker, terms_archive

ITEM_URL = "https://api.deadlock-api.com/v1/assets/items"
STATS_URL = "https://api.deadlock-api.com/v1/analytics/item-stats"
HERO_URL = "https://api.deadlock-api.com/v1/assets/heroes"
HERO_STATS_URL = "https://api.deadlock-api.com/v1/analytics/hero-stats"
HERO_ITEM_URL = "https://api.deadlock-api.com/v1/analytics/item-stats?hero_id={id}"
# Two statlocker products, each its own source row in the output: the keyed pooled WPA listing
# (WPA_URL) and the keyless per-hero ranking the site's hero page draws (statlocker.ANALYSIS_URL).
WPA_URL = "https://statlocker.gg/api/info/wpa-filtered-items"
RANK_URL = statlocker.ANALYSIS_URL
STEAM_INF = pathlib.Path("D:/SteamLibrary/steamapps/common/Deadlock/game/citadel/steam.inf")
# The live item-stats endpoint buckets by enemy hero, so one request per hero answers
# every enemy at once (44 requests, not 44 x 43). The lift is a win-rate difference in
# percentage points: this hero's item win rate in matches against that enemy, minus
# the same item's win rate across all of the hero's matches.
VS_URL = HERO_ITEM_URL + "&enemy_hero_ids={enemy}&min_matches=500"
MIN_VS_MATCHES = 500
MIN_VS_LIFT = 1.0
VS_WORKERS = 8

# A win-rate delta from fewer matches than this is a reading of noise; the client
# prints the count and refuses the figure instead of spending souls on it.
MIN_WPA_MATCHES = 2000

# The weapon terms this economy reads. A conditional or on-active term is not a
# standing increase, so it is excluded and named in the legend instead.
WP_KEYS = ("BaseAttackDamagePercent", "WeaponPower")
FIRE_KEYS = ("BonusFireRate",)
EXCLUDED_PREFIXES = ("Active", "Fervor", "CloseRange", "LongRange", "Proc", "Ambush",
                     "Air", "WeaponPowerPerStack", "WeaponDamagePerStack", "BulletsBonus")


def _number(value) -> float | None:
    """A property cell is a string in the asset; anything else is not a number."""
    if isinstance(value, (int, float)):
        return float(value)
    if not isinstance(value, str):
        return None
    text = value.strip().rstrip("%").strip()
    try:
        return float(text)
    except ValueError:
        return None


def prop_number(props: dict, key: str) -> float:
    cell = props.get(key)
    if not isinstance(cell, dict):
        return 0.0
    value = _number(cell.get("value"))
    return value if value is not None else 0.0


def weapon_terms(props: dict) -> dict:
    """The item's standing weapon terms, as percentages."""
    wp = 0.0
    for key in WP_KEYS:
        wp += prop_number(props, key)
    fire = 0.0
    for key in FIRE_KEYS:
        fire += prop_number(props, key)
    dps = ((1.0 + wp / 100.0) * (1.0 + fire / 100.0) - 1.0) * 100.0
    return {"wp": round(wp, 4), "fire": round(fire, 4), "dps": round(dps, 4)}


def souls_per(cost: float | None, gain: float | None) -> float | None:
    """Souls per +1 unit of gain. Zero, missing or negative gain has no ratio."""
    if not cost or gain is None or gain <= 0:
        return None
    return round(cost / gain, 1)


def normalize(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (name or "").lower()).strip()


def item_rows(assets: list[dict], stats: list[dict]) -> dict[str, dict]:
    buy: dict[int, float] = {}
    for row in stats:
        item_id = row.get("item_id")
        seconds = row.get("avg_buy_time_s")
        if isinstance(item_id, int) and isinstance(seconds, (int, float)) and seconds > 0:
            current = buy.get(item_id)
            if current is None or seconds < current:
                buy[item_id] = float(seconds)

    rows: dict[str, dict] = {}
    for item in assets:
        if item.get("type") != "upgrade" or not item.get("shopable"):
            continue
        props = item.get("properties") or {}
        if not isinstance(props, dict):
            continue
        terms = weapon_terms(props)
        cost = item.get("cost")
        if not isinstance(cost, (int, float)) or cost <= 0:
            cost = None
        seconds = buy.get(item.get("id"))
        rows[normalize(item.get("name", ""))] = {
            "name": item.get("name"),
            "class_name": item.get("class_name"),
            "cost": int(cost) if cost else None,
            "tier": item.get("item_tier"),
            "slot": item.get("item_slot_type"),
            "wp": terms["wp"],
            "fire": terms["fire"],
            "dps": terms["dps"],
            "souls_per_wp": souls_per(cost, terms["wp"]),
            "souls_per_dps": souls_per(cost, terms["dps"]),
            "avg_buy_s": round(seconds, 1) if seconds is not None else None,
            "item_id": item.get("id"),
            "upgrades_to": item.get("upgrades") or [],
        }
    return rows


def hero_baselines(hero_stats: list[dict]) -> dict[int, dict]:
    """Each hero's overall win rate, the line WPA is measured against."""
    out: dict[int, dict] = {}
    for row in hero_stats:
        hero_id = row.get("hero_id")
        wins = row.get("wins")
        losses = row.get("losses")
        if isinstance(hero_id, int) and isinstance(wins, int) and isinstance(losses, int) and wins + losses > 0:
            out[hero_id] = {
                "wins": wins,
                "losses": losses,
                "winrate": round(100.0 * wins / (wins + losses), 4),
            }
    return out


def wpa(item_wins: int, item_losses: int, baseline: dict | None) -> dict | None:
    """Win probability added: the item's win rate minus the hero's own, in points."""
    total = item_wins + item_losses
    if total <= 0 or not baseline:
        return None
    item_rate = 100.0 * item_wins / total
    return {
        "wpa": round(item_rate - baseline["winrate"], 4),
        "item_winrate": round(item_rate, 4),
        "matches": total,
    }


def hero_analytics(heroes: list[dict], rows: dict[str, dict], baselines: dict[int, dict],
                   cache: pathlib.Path, *, use_cache: bool, min_matches: int,
                   progress=None) -> tuple[dict[str, dict], dict, dict]:
    """Per-hero purchase time and WPA, one request per hero.

    The same item is bought at a different minute by a Haze and by an Abrams, and its
    win rate differs too, so the hero the player is on decides both numbers. A hero
    the API has no rows for is left out rather than given the global average or a
    zero under its name.
    """
    item_id_to_key = {row["item_id"]: key for key, row in rows.items() if row.get("item_id") is not None}
    out: dict[str, dict] = {}
    source = {"state": "read", "heroes": 0, "rows": 0, "wpa_rows": 0, "small": 0,
              "skipped": 0, "reason": None, "min_matches": min_matches}
    provenance: dict[str, dict] = {}
    for hero in heroes:
        hero_id = hero.get("id")
        name = hero.get("name") or ""
        if not isinstance(hero_id, int) or not name or hero.get("disabled"):
            source["skipped"] += 1
            continue
        cache_file = cache / f"hero-{hero_id}.json"
        try:
            payload = fetch(HERO_ITEM_URL.format(id=hero_id), cache_file, use_cache=use_cache)
        except Exception as error:
            source["reason"] = f"hero {name}: {error}"
            continue
        if not isinstance(payload, list):
            source["skipped"] += 1
            continue
        baseline = baselines.get(hero_id)
        buy: dict[str, float] = {}
        wpa_rows: dict[str, dict] = {}
        for row in payload:
            item_key = item_id_to_key.get(row.get("item_id"))
            seconds = row.get("avg_buy_time_s")
            if item_key and isinstance(seconds, (int, float)) and seconds > 0:
                current = buy.get(item_key)
                if current is None or seconds < current:
                    buy[item_key] = float(seconds)
            wins = row.get("wins")
            losses = row.get("losses")
            if item_key and isinstance(wins, int) and isinstance(losses, int):
                measured = wpa(wins, losses, baseline)
                if measured is not None:
                    wpa_rows[item_key] = measured
                    source["wpa_rows"] += 1
                    if measured["matches"] < min_matches:
                        source["small"] += 1
        if not buy and not wpa_rows:
            source["skipped"] += 1
            continue
        out[normalize(name)] = {"name": name, "buy": {k: round(v, 1) for k, v in buy.items()},
                                "wpa": wpa_rows}
        source["heroes"] += 1
        source["rows"] += len(buy)
        digest = hashlib.sha256(cache_file.read_bytes()).hexdigest()[:16] if cache_file.exists() else None
        provenance[normalize(name)] = {
            "hero_id": hero_id,
            "url": HERO_ITEM_URL.format(id=hero_id),
            "cache": f"data/cache/hero-{hero_id}.json",
            "sha256_16": digest,
            "baseline": baseline,
        }
        if progress:
            progress(name, len(buy), len(wpa_rows))
    if not out and source["state"] == "read":
        source["state"] = "refused"
        source["reason"] = source["reason"] or "no hero answered with item rows"
    return out, source, provenance


def statlocker_hero_ranks(heroes: list[dict], rows: dict[str, dict], cache: pathlib.Path,
                          *, use_cache: bool, retry_delay: float = 1.5):
    """Statlocker's ranking for each hero, from the per-hero endpoint its hero page calls.

    One request per hero, cached under `data/cache/`. A hero the site refuses is counted and named;
    no neighbouring hero's rows are used in its place, because a rank is a fact about one hero.
    """
    item_keys = {normalize(row.get("name", "")): key for key, row in rows.items() if row.get("name")}
    out: dict[str, dict] = {}
    provenance: dict[str, dict] = {}
    source = {"state": "absent", "heroes": 0, "rows": 0, "skipped": 0, "refused_heroes": 0,
              "reason": None, "url": RANK_URL, "items": 0, "matches": 0, "cohort_min_rank": None}
    for hero in heroes:
        hero_id = hero.get("id")
        name = hero.get("name") or ""
        if not isinstance(hero_id, int) or not name or hero.get("disabled"):
            continue
        cache_file = cache / f"statlocker-{hero_id}.json"
        payload = None
        for attempt in (1, 2):
            try:
                payload = fetch(statlocker.analysis_url(hero_id), cache_file,
                                headers=statlocker.HEADERS, use_cache=use_cache)
                break
            except Exception as error:
                if attempt == 2:
                    source["refused_heroes"] += 1
                    source["reason"] = f"hero {name}: {error}"
                else:
                    time.sleep(retry_delay)
        if payload is None:
            continue
        try:
            parsed, parsed_source = statlocker.parse_analysis(payload, item_keys, hero_id=hero_id)
        except Exception as error:  # a changed shape is a refusal for this hero
            source["refused_heroes"] += 1
            source["reason"] = f"hero {name}: {error}"
            continue
        source["skipped"] += parsed_source["skipped"]
        source["items"] = max(source["items"], parsed_source["items"])
        if parsed_source["cohort_min_rank"] is not None:
            source["cohort_min_rank"] = parsed_source["cohort_min_rank"]
        if parsed_source["matches"]:
            source["matches"] += parsed_source["matches"]
        if not parsed:
            continue
        out[normalize(name)] = {"name": name, "rows": parsed}
        source["heroes"] += 1
        source["rows"] += len(parsed)
        digest = hashlib.sha256(cache_file.read_bytes()).hexdigest()[:16] if cache_file.exists() else None
        provenance[normalize(name)] = {
            "hero_id": hero_id,
            "url": statlocker.analysis_url(hero_id),
            "cache": f"data/cache/statlocker-{hero_id}.json",
            "sha256_16": digest,
            "rows": len(parsed),
            "items": parsed_source["items"],
            "matches": parsed_source["matches"],
        }
    if out:
        source["state"] = "read"
    elif source["refused_heroes"]:
        source["state"] = "refused"
    return out, source, provenance


def statlocker_rows(payload, rows: dict[str, dict]) -> tuple[dict[str, dict], dict]:
    """Read statlocker's WPA listing, whatever row shape it uses, by item name.

    Their published endpoint answers with an array of objects that carry an item
    name and a WPA-like number. Every field is optional here: a row that does not
    name its item is skipped and counted, so a changed shape is a refusal and not
    a silent zero.
    """
    source = {"state": "absent", "rows": 0, "skipped": 0, "reason": None}
    if payload is None:
        source["reason"] = "no STATLOCKER_API_KEY and no --statlocker-file"
        return {}, source
    if isinstance(payload, dict):
        for key in ("data", "items", "results"):
            if isinstance(payload.get(key), list):
                payload = payload[key]
                break
    if not isinstance(payload, list):
        source["state"] = "refused"
        source["reason"] = "unrecognised payload shape"
        return {}, source
    out: dict[str, dict] = {}
    for row in payload:
        if not isinstance(row, dict):
            source["skipped"] += 1
            continue
        name = row.get("name") or row.get("item_name") or row.get("itemName")
        value = None
        for key in ("wpa", "WPA", "win_probability_added", "winProbabilityAdded", "winrate_delta"):
            candidate = row.get(key)
            if isinstance(candidate, (int, float)):
                value = float(candidate)
                break
        if not name or value is None:
            source["skipped"] += 1
            continue
        key = normalize(str(name))
        if key in rows:
            out[key] = {"wpa": value}
            source["rows"] += 1
        else:
            source["skipped"] += 1
    source["state"] = "read" if out else "refused"
    if not out:
        source["reason"] = "no row named an item in the catalog"
    return out, source


def live_build() -> dict:
    if not STEAM_INF.exists():
        return {"state": "absent", "reason": f"{STEAM_INF} not found"}
    text = STEAM_INF.read_text(encoding="utf-8", errors="replace")
    values = {}
    for line in text.splitlines():
        key, _, value = line.partition("=")
        if key.strip() in ("ClientVersion", "ServerVersion", "VersionDate", "ProductName"):
            values[key.strip()] = value.strip()
    if not values:
        return {"state": "absent", "reason": "steam.inf carried no version keys"}
    values["state"] = "read"
    # The install root is a machine detail and stays out of a file that ships.
    values["path"] = "game/citadel/steam.inf"
    return values


def hero_icon(hero: dict) -> str:
    """The live hero's small art as an s2r path, from the asset's own filename."""
    small = ((hero.get("images") or {}).get("icon_image_small") or "").rsplit("/", 1)[-1]
    if small.endswith(".png"):
        return "s2r://panorama/images/heroes/" + small[:-4] + "_psd.vtex"
    return ""


def item_props(raw_by_id: dict[int, dict], rows: dict[str, dict]) -> None:
    """Every labelled, non-zero property an item carries, with its imbue role.

    This is the table the expanded details block reads: the same property names the
    game's own card uses, so a value in the block can be matched to the stock row
    above it. Values that are zero or carry no label are not lines: a refusal is not
    a zero, and the card does not print one either.
    """
    for key, row in rows.items():
        raw = raw_by_id.get(row.get("item_id"))
        if not raw:
            row["props"] = []
            row["imbue"] = False
            continue
        props = []
        for name, cell in (raw.get("properties") or {}).items():
            if not isinstance(cell, dict):
                continue
            label = cell.get("label")
            value = _number(cell.get("value"))
            if not label or value is None or value == 0:
                continue
            props.append({
                "k": name,
                "label": str(label),
                "v": cell.get("value"),
                "post": str(cell.get("postfix") or ""),
                "sec": str(cell.get("tooltip_section") or ""),
                "imp": bool(cell.get("tooltip_is_important")),
                "imb": name.lower().startswith("imbue"),
            })
        props.sort(key=lambda prop: (not prop["imb"], not prop["imp"], prop["label"]))
        row["props"] = props[:18]
        row["imbue"] = bool(raw.get("imbue"))
        row["target_stats"] = [prop for prop in row["props"] if prop["imb"]][:8]


def battle_rows(hero_rows: dict[str, dict], rows: dict[str, dict],
                heroes: list[dict], cache: pathlib.Path, *, use_cache: bool,
                min_matches: int = MIN_VS_MATCHES, min_lift: float = MIN_VS_LIFT,
                workers: int = VS_WORKERS, cache_only: bool = False) -> dict[str, dict]:
    """Per hero: base stats and the live per-enemy item win-rate tiers.

    One request per hero/enemy pair (the endpoint takes one enemy filter at a time)
    is cached under `data/cache/vs-<hero>-<enemy>.json`. The tier is the item's win
    rate in matches against that enemy minus its win rate across the hero's matches,
    both from the live game's own item-stats rows; a pair below `min_matches` or a
    lift inside `min_lift` is not a tier.
    """
    by_name = {normalize(hero.get("name", "")): hero for hero in heroes}
    by_id = {row.get("item_id"): key for key, row in rows.items() if row.get("item_id")}
    hero_by_id = {hero.get("id"): hero for hero in heroes}
    out: dict[str, dict] = {}
    for hero_key, hero_row in hero_rows.items():
        hero = by_name.get(hero_key)
        if not hero:
            continue
        hero_id = hero.get("id")
        baseline = {}
        for item_key, measured in (hero_row.get("wpa") or {}).items():
            rate = measured.get("item_winrate")
            if isinstance(rate, (int, float)):
                baseline[item_key] = float(rate)

        pairs = [enemy.get("id") for enemy in heroes
                 if enemy.get("id") is not None and enemy.get("id") != hero_id]

        def read(enemy_id: int) -> tuple[int, list]:
            url = VS_URL.format(id=hero_id, enemy=enemy_id)
            path = cache / f"vs-{hero_id}-{enemy_id}.json"
            if cache_only and not path.exists():
                return enemy_id, []
            data = paced_fetch(url, path, use_cache=use_cache)
            return enemy_id, data if isinstance(data, list) else []

        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            responses = list(pool.map(read, pairs))

        lifts: dict[str, list] = {}
        for enemy_id, data in responses:
            enemy = hero_by_id.get(enemy_id)
            if not enemy:
                continue
            icon = hero_icon(enemy)
            for row in data:
                item_key = by_id.get(row.get("item_id"))
                matches = row.get("matches") or 0
                wins = row.get("wins") or 0
                base = baseline.get(item_key)
                if not item_key or base is None or matches < min_matches:
                    continue
                lift = (wins / matches) * 100.0 - base
                lifts.setdefault(item_key, []).append({
                    "n": enemy.get("name") or str(enemy_id), "i": icon,
                    "l": round(lift, 2), "m": int(matches)})
        tiers = {}
        for item_key, found in lifts.items():
            good = sorted((row for row in found if row["l"] >= min_lift),
                          key=lambda row: row["l"], reverse=True)[:3]
            bad = sorted((row for row in found if row["l"] <= -min_lift),
                         key=lambda row: row["l"])[:3]
            if good or bad:
                tiers[item_key] = {"g": good, "b": bad}
        starting = hero.get("starting_stats") or {}
        base = {}
        for key, name in (("max_health", "health"), ("light_melee_damage", "light"),
                          ("heavy_melee_damage", "heavy"), ("stamina", "stamina"),
                          ("base_health_regen", "regen"), ("max_move_speed", "speed")):
            cell = starting.get(key)
            if isinstance(cell, dict) and isinstance(cell.get("value"), (int, float)):
                base[name] = cell["value"]
        hero_row["base"] = base
        hero_row["match"] = tiers
        out[hero_key] = hero_row
    return out


# The live item-stats endpoint allows 200 requests per minute. A thread pool that
# bursts every hero/enemy pair at once earns HTTP 429 and loses the whole bake, so
# the matchup reader paces uncached requests under that ceiling and retries a 429.
_VS_PACE = threading.Lock()
_VS_NEXT = [0.0]
VS_PACE_S = 0.34


def paced_fetch(url: str, cache: pathlib.Path, *, use_cache: bool) -> object:
    cached = use_cache and cache.exists()
    if not cached:
        with _VS_PACE:
            now = time.monotonic()
            wait = max(0.0, _VS_NEXT[0] - now)
            _VS_NEXT[0] = max(now, _VS_NEXT[0]) + VS_PACE_S
        if wait:
            time.sleep(wait)
    for attempt in range(6):
        try:
            return fetch(url, cache, use_cache=use_cache)
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 5:
                raise
            time.sleep(5.0 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError):
            if attempt == 5:
                raise
            time.sleep(5.0 * (attempt + 1))
    raise RuntimeError("unreachable")


def fetch(url: str, cache: pathlib.Path, *, headers: dict | None = None, use_cache: bool) -> object:
    if use_cache and cache.exists():
        try:
            return json.loads(cache.read_text(encoding="utf-8"))
        except Exception:
            pass
    request = urllib.request.Request(url, headers=headers or {"User-Agent": "soul-lens/1"})
    with urllib.request.urlopen(request, timeout=60) as response:
        body = response.read()
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_bytes(body)
    return json.loads(body.decode("utf-8"))


def write_bake(document: dict, out: pathlib.Path, js: pathlib.Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    js.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(document, ensure_ascii=False, separators=(",", ":"))
    # Panorama's JS context has no browser `window`; assigning through it throws and
    # the overlay then reports the data file missing. The value is a bare global,
    # with the window form kept for the browser witness.
    js.write_text(
        "// generated by tools/ingest.py; do not hand-edit\n"
        f"var SoulLensData = {payload};\n"
        "try { if (typeof window !== 'undefined') window.SoulLensData = SoulLensData; } catch (e) {}\n",
        encoding="utf-8",
    )


def attach_interactions(document: dict, path: str) -> None:
    interactions = pathlib.Path(path)
    if not interactions.exists():
        document["sources"]["interactions"] = {
            "state": "absent", "reason": f"no interactions bake at {interactions.as_posix()}"}
        return
    data = json.loads(interactions.read_text(encoding="utf-8"))
    document["interactions"] = data
    document["sources"]["interactions"] = {
        "state": "read",
        "schema": data.get("schema"),
        "build": data.get("build"),
        "items": len(data.get("items") or {}),
        "heroes": len(data.get("heroes") or {}),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/items.json")
    parser.add_argument("--js", default="panorama/scripts/soul_lens_data.js")
    parser.add_argument("--interactions", default="data/interactions.json")
    parser.add_argument("--rebake", action="store_true",
                        help="merge data/interactions.json into the existing bake without the network")
    parser.add_argument("--cache", default="data/cache")
    parser.add_argument("--from-cache", action="store_true")
    parser.add_argument("--cache-only", action="store_true",
                        help="use cached matchup pairs and skip a missing one instead of fetching it")
    parser.add_argument("--no-heroes", action="store_true",
                        help="skip the per-hero rows (one request per hero)")
    parser.add_argument("--min-wpa-matches", type=int, default=MIN_WPA_MATCHES)
    parser.add_argument("--min-vs-matches", type=int, default=MIN_VS_MATCHES,
                        help="matches an item needs against one enemy hero to be a matchup row")
    parser.add_argument("--min-vs-lift", type=float, default=MIN_VS_LIFT,
                        help="win-rate lift in percentage points a matchup tier needs")
    parser.add_argument("--vs-workers", type=int, default=VS_WORKERS,
                        help="parallel live item-stats requests for the matchup bake")
    parser.add_argument("--statlocker-file", default="")
    parser.add_argument("--no-statlocker", action="store_true",
                        help="skip statlocker's per-hero rankings (one request per hero)")
    parser.add_argument("--statlocker-retry-s", type=float, default=1.5,
                        help="wait before the one retry after a statlocker request fails")
    parser.add_argument("--replace-terms", action="store_true",
                        help="replace this build's archived terms instead of refusing a changed bake")
    args = parser.parse_args()

    if args.rebake:
        out = pathlib.Path(args.out)
        js = pathlib.Path(args.js)
        if not out.exists():
            print(f"REFUSED: {out} is not present; run a full ingest first", file=sys.stderr)
            return 1
        document = json.loads(out.read_text(encoding="utf-8"))
        attach_interactions(document, args.interactions)
        write_bake(document, out, js)
        source = document["sources"].get("interactions") or {}
        print(f"rebaked {out} and {js} (interactions {source.get('state')}, build {source.get('build')})")
        return 0

    cache = pathlib.Path(args.cache)
    try:
        assets = fetch(ITEM_URL, cache / "items.json", use_cache=args.from_cache)
        stats = fetch(STATS_URL, cache / "item-stats.json", use_cache=args.from_cache)
    except Exception as error:  # network is a refusal, not a crash
        print(f"REFUSED network: {error}", file=sys.stderr)
        return 1

    if not isinstance(assets, list) or not isinstance(stats, list):
        print("REFUSED: an asset endpoint did not answer with a list", file=sys.stderr)
        return 1

    rows = item_rows(assets, stats)
    if not rows:
        print("REFUSED: no shopable upgrade rows in the catalog", file=sys.stderr)
        return 1

    heroes: list[dict] = []
    hero_source = {"state": "skipped", "heroes": 0, "rows": 0, "wpa_rows": 0, "small": 0,
                   "skipped": 0, "reason": "--no-heroes", "min_matches": args.min_wpa_matches}
    hero_rows: dict[str, dict] = {}
    provenance: dict[str, dict] = {}
    baselines: dict[int, dict] = {}
    if not args.no_heroes:
        try:
            heroes = fetch(HERO_URL, cache / "heroes.json", use_cache=args.from_cache)
            hero_stats = fetch(HERO_STATS_URL, cache / "hero-stats.json", use_cache=args.from_cache)
            if not isinstance(heroes, list) or not isinstance(hero_stats, list):
                raise ValueError("heroes or hero-stats was not a list")
            baselines = hero_baselines(hero_stats)
            hero_rows, hero_source, provenance = hero_analytics(
                heroes, rows, baselines, cache, use_cache=args.from_cache,
                min_matches=args.min_wpa_matches)
            hero_source["hero_stats_url"] = HERO_STATS_URL
            hero_source["hero_item_url"] = HERO_ITEM_URL
            hero_source["baselines"] = len(baselines)
        except Exception as error:
            hero_source = {"state": "refused", "reason": str(error), "heroes": 0, "rows": 0,
                           "wpa_rows": 0, "small": 0, "skipped": 0,
                           "min_matches": args.min_wpa_matches}

    statlocker_payload = None
    key = os.environ.get("STATLOCKER_API_KEY", "").strip()
    sl_error = ""
    if args.statlocker_file:
        statlocker_payload = json.loads(pathlib.Path(args.statlocker_file).read_text(encoding="utf-8"))
    elif key:
        try:
            statlocker_payload = fetch(WPA_URL, cache / "statlocker-wpa.json",
                                       headers={"X-API-Key": key, "User-Agent": "soul-lens/1"},
                                       use_cache=args.from_cache)
        except Exception as error:
            statlocker_payload = None
            sl_error = str(error)
    sl_rows, sl_source = statlocker_rows(statlocker_payload, rows)
    if statlocker_payload is None and key and not args.statlocker_file:
        sl_source["reason"] = sl_error or "request failed"
    for item_key, extra in sl_rows.items():
        rows[item_key].update(extra)
    sl_source["url"] = WPA_URL

    # Statlocker's per-hero ranking is a second, separate source: the site's own hero page draws
    # its item table from it, and it answers without a key. It rides on each hero's block so the
    # strip can print "#4/168 · 89%" for the hero the shop header names and for no other hero.
    rank_source = {"state": "skipped", "heroes": 0, "rows": 0, "skipped": 0, "refused_heroes": 0,
                   "reason": "--no-statlocker or --no-heroes", "url": RANK_URL, "items": 0,
                   "matches": 0, "cohort_min_rank": None}
    rank_provenance: dict[str, dict] = {}
    if not args.no_statlocker and not args.no_heroes and heroes:
        try:
            ranks, rank_source, rank_provenance = statlocker_hero_ranks(
                heroes, rows, cache, use_cache=args.from_cache,
                retry_delay=args.statlocker_retry_s)
        except Exception as error:  # the whole source is a refusal, not a crash
            ranks = {}
            rank_source = {"state": "refused", "reason": str(error), "heroes": 0, "rows": 0,
                           "skipped": 0, "refused_heroes": 0, "url": RANK_URL, "items": 0,
                           "matches": 0, "cohort_min_rank": None}
        for hero_key, block in ranks.items():
            hero_row = hero_rows.setdefault(hero_key, {"name": block["name"], "buy": {}, "wpa": {}})
            hero_row["sl"] = block["rows"]

    # The expanded lines and the matchup tiers are read off assets this bake already
    # fetched, plus the live per-enemy item-stats requests. A missing property table
    # is a refusal the block states; a failed matchup source leaves the tier block as
    # a refusal, never as an empty-looking pass.
    raw_by_id = {asset.get("id"): asset for asset in assets
                 if isinstance(asset, dict) and isinstance(asset.get("id"), int)}
    item_props(raw_by_id, rows)
    match_source = {"state": "refused", "url": VS_URL, "pairs": 0, "rows": 0,
                    "heroes": 0, "reason": "not read", "min_matches": args.min_vs_matches,
                    "min_lift": args.min_vs_lift}
    try:
        if hero_rows and heroes:
            battle_rows(hero_rows, rows, heroes, cache, use_cache=args.from_cache,
                        min_matches=args.min_vs_matches, min_lift=args.min_vs_lift,
                        workers=args.vs_workers, cache_only=args.cache_only)
        match_source = {
            "state": "read", "url": VS_URL,
            "pairs": len(heroes) * max(0, len(heroes) - 1),
            "heroes": sum(1 for hero in hero_rows.values() if hero.get("match")),
            "match_rows": sum(len(hero.get("match") or {}) for hero in hero_rows.values()),
            "reason": None, "min_matches": args.min_vs_matches,
            "min_lift": args.min_vs_lift, "cache_only": args.cache_only,
            "cached_pairs": len(list(cache.glob("vs-[0-9]*-[0-9]*.json"))),
        }
    except Exception as error:
        match_source["reason"] = str(error)

    build = live_build()
    sources = {
        "deadlock-api": {"state": "read", "items": len(rows), "stats_rows": len(stats),
                         "url": ITEM_URL, "stats_url": STATS_URL},
        "deadlock-api-heroes": hero_source,
        "statlocker": sl_source,
        "statlocker-ranks": rank_source,
        "live-matchups": match_source,
        "live-game": build,
    }
    document = {
        "schema": "soul-lens.data/1",
        "generated": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat(),
        "build": build.get("ClientVersion") or build.get("ServerVersion") or "unknown",
        "build_date": build.get("VersionDate", ""),
        "model": {
            "wp": "sum of BaseAttackDamagePercent and WeaponPower",
            "wpa": "item win rate minus the hero's own win rate, in percentage points, "
                   "from the recorded wins and losses",
            "dps": "(1 + wp/100) * (1 + fire_rate/100) - 1, in percent of current weapon DPS",
            "souls": "cost / gain; a zero, missing or negative gain is refused as null",
            "buy": "measured average purchase time across the matches deadlock-api holds",
            "min_matches": args.min_wpa_matches,
            "excluded": list(EXCLUDED_PREFIXES),
            "matchup": "live item-stats filtered by enemy_hero_ids: this hero's item "
                       "win rate against that enemy minus its item win rate across the "
                       f"hero's matches, in percentage points; a tier needs at least "
                       f"{args.min_vs_lift:g} pp over at least {args.min_vs_matches} "
                       "matches against that enemy",
            "imbue": "the item's target-only properties from the live item asset; the "
                     "card does not name a target ability because the target is the "
                     "player's current imbue, not a baked choice",
            "effective": "hero starting stats plus the item's own labelled properties; "
                         "only stats the bake can name are drawn",
        },
        "sources": sources,
        "items": dict(sorted(rows.items())),
        "heroes": dict(sorted(hero_rows.items())),
    }
    attach_interactions(document, args.interactions)

    # The forge's VPK tracker keeps one immutable snapshot per build and looks a
    # build up in its index; this is the same contract for the only part of the
    # bake a patch can silently stale. A second bake of one build with other terms
    # is a refusal, not an overwrite.
    try:
        snapshot = terms_archive.write_snapshot(document["build"], document["build_date"], rows,
                                                replace=args.replace_terms)
    except terms_archive.TermsConflict as error:
        print(str(error), file=sys.stderr)
        return 1
    archived = terms_archive.load()
    document["term_builds"] = {build: row.get("items") for build, row in archived.items()
                               if build != document["build"]}
    print(f"terms archive: build {snapshot['build']} {snapshot['digest']}, "
          f"{len(document['term_builds'])} other build(s)")

    out = pathlib.Path(args.out)
    js = pathlib.Path(args.js)
    write_bake(document, out, js)

    provenance_document = {
        "schema": "soul-lens.provenance/1",
        "generated": document["generated"],
        "build": document["build"],
        "endpoints": {
            "items": ITEM_URL,
            "item_stats": STATS_URL,
            "heroes": HERO_URL,
            "hero_stats": HERO_STATS_URL,
            "hero_item_stats": HERO_ITEM_URL,
            "statlocker": WPA_URL,
            "statlocker_ranks": RANK_URL,
            "statlocker_rank_heroes": dict(sorted(rank_provenance.items())),
        },
        "wpa": document["model"]["wpa"],
        "heroes": dict(sorted(provenance.items())),
    }
    provenance_path = out.parent / "provenance.json"
    provenance_path.write_text(json.dumps(provenance_document, indent=1) + "\n", encoding="utf-8")

    with_wp = sum(1 for row in rows.values() if row["wp"] > 0)
    with_dps = sum(1 for row in rows.values() if row["dps"] > 0)
    print(f"items {len(rows)} with weapon power {with_wp} with dps {with_dps}")
    print(f"heroes {hero_source['heroes']} rows={hero_source['rows']} wpa_rows={hero_source['wpa_rows']} "
          f"small={hero_source['small']} ({hero_source['state']})")
    print(f"statlocker {sl_source['state']} rows={sl_source['rows']} reason={sl_source['reason']}")
    print(f"statlocker ranks {rank_source['state']} heroes={rank_source['heroes']} "
          f"rows={rank_source['rows']} items={rank_source['items']} "
          f"refused={rank_source['refused_heroes']} reason={rank_source['reason']}")
    print(f"live matchups {match_source['state']} heroes={match_source.get('heroes', 0)} "
          f"items_with_tiers={match_source.get('match_rows', 0)} "
          f"floor={args.min_vs_matches} lift={args.min_vs_lift:g}pp "
          f"reason={match_source['reason']}")
    print(f"live build {document['build']} {document['build_date']}")
    print(f"wrote {out}, {js} and {provenance_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
