import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import ingest  # noqa: E402


class WeaponTerms(unittest.TestCase):
    def test_damage_and_fire_rate_compose(self):
        terms = ingest.weapon_terms({
            "BaseAttackDamagePercent": {"value": "8"},
            "BonusFireRate": {"value": "10"},
        })
        self.assertEqual(terms["wp"], 8.0)
        self.assertEqual(terms["fire"], 10.0)
        self.assertAlmostEqual(terms["dps"], 18.8, places=3)

    def test_weapon_power_is_part_of_the_power_term(self):
        terms = ingest.weapon_terms({
            "BaseAttackDamagePercent": {"value": "5"},
            "WeaponPower": {"value": "7"},
        })
        self.assertEqual(terms["wp"], 12.0)

    def test_no_weapon_terms_is_zero_not_negative(self):
        self.assertEqual(ingest.weapon_terms({}), {"wp": 0.0, "fire": 0.0, "dps": 0.0})
        self.assertEqual(ingest.weapon_terms({"Bogus": {"value": "9"}})["wp"], 0.0)

    def test_a_percent_cell_is_read_as_a_number(self):
        self.assertEqual(ingest.prop_number({"X": {"value": "12%"}}, "X"), 12.0)
        self.assertEqual(ingest.prop_number({"X": {"value": "n/a"}}, "X"), 0.0)
        self.assertEqual(ingest.prop_number({}, "X"), 0.0)


class SoulsPer(unittest.TestCase):
    def test_ratio(self):
        self.assertEqual(ingest.souls_per(800, 8), 100.0)
        self.assertEqual(ingest.souls_per(1600, 8), 200.0)

    def test_no_gain_has_no_ratio(self):
        self.assertIsNone(ingest.souls_per(800, 0))
        self.assertIsNone(ingest.souls_per(800, None))
        self.assertIsNone(ingest.souls_per(None, 8))
        self.assertIsNone(ingest.souls_per(0, 8))


class Rows(unittest.TestCase):
    assets = [
        {"type": "upgrade", "shopable": True, "id": 1, "name": "Extended Magazine",
         "class_name": "upgrade_clip_size", "cost": 800, "item_tier": 1, "item_slot_type": "weapon",
         "properties": {"BaseAttackDamagePercent": {"value": "8"}}},
        {"type": "upgrade", "shopable": False, "id": 2, "name": "Hidden",
         "cost": 500, "properties": {"BaseAttackDamagePercent": {"value": "9"}}},
        {"type": "ability", "shopable": True, "id": 3, "name": "An Ability", "cost": 100,
         "properties": {}},
        {"type": "upgrade", "shopable": True, "id": 4, "name": "Spirit Thing",
         "cost": 1600, "properties": {"TechPower": {"value": "18"}}},
    ]
    stats = [
        {"item_id": 1, "avg_buy_time_s": 450.2},
        {"item_id": 1, "avg_buy_time_s": 430.0},
        {"item_id": 4, "avg_buy_time_s": 0},
    ]

    def test_only_shopable_upgrades_are_rows(self):
        rows = ingest.item_rows(self.assets, self.stats)
        self.assertIn("extended magazine", rows)
        self.assertIn("spirit thing", rows)
        self.assertNotIn("hidden", rows)
        self.assertNotIn("an ability", rows)

    def test_buy_time_keeps_the_earliest_measurement(self):
        rows = ingest.item_rows(self.assets, self.stats)
        self.assertEqual(rows["extended magazine"]["avg_buy_s"], 430.0)
        self.assertIsNone(rows["spirit thing"]["avg_buy_s"])

    def test_an_item_without_weapon_terms_has_no_ratio(self):
        rows = ingest.item_rows(self.assets, self.stats)
        row = rows["spirit thing"]
        self.assertEqual(row["wp"], 0.0)
        self.assertIsNone(row["souls_per_wp"])
        self.assertIsNone(row["souls_per_dps"])


class Statlocker(unittest.TestCase):
    rows = {"extended magazine": {}, "hollow point": {}}

    def test_no_payload_is_an_absent_source_with_a_reason(self):
        out, source = ingest.statlocker_rows(None, self.rows)
        self.assertEqual(out, {})
        self.assertEqual(source["state"], "absent")
        self.assertIn("STATLOCKER_API_KEY", source["reason"])

    def test_a_list_of_named_rows_is_read(self):
        payload = {"data": [
            {"name": "Extended Magazine", "wpa": 0.42},
            {"item_name": "Hollow Point", "win_probability_added": 0.11},
            {"name": "Not In Catalog", "wpa": 1.0},
            {"wpa": 0.9},
        ]}
        out, source = ingest.statlocker_rows(payload, self.rows)
        self.assertEqual(out["extended magazine"]["wpa"], 0.42)
        self.assertEqual(out["hollow point"]["wpa"], 0.11)
        self.assertEqual(source["state"], "read")
        self.assertEqual(source["rows"], 2)
        self.assertEqual(source["skipped"], 2)

    def test_a_changed_shape_is_refused_not_zero_filled(self):
        out, source = ingest.statlocker_rows({"unexpected": True}, self.rows)
        self.assertEqual(out, {})
        self.assertEqual(source["state"], "refused")
        self.assertIn("unrecognised", source["reason"])

    def test_rows_that_name_nothing_are_refused(self):
        out, source = ingest.statlocker_rows([{"wpa": 0.5}], self.rows)
        self.assertEqual(out, {})
        self.assertEqual(source["state"], "refused")


class ShippedData(unittest.TestCase):
    def setUp(self):
        path = ROOT / "data" / "items.json"
        if not path.exists():
            self.skipTest("data/items.json has not been ingested")
        self.document = json.loads(path.read_text(encoding="utf-8"))
        self.items = self.document["items"]

    def test_schema_and_sources(self):
        self.assertEqual(self.document["schema"], "soul-lens.data/1")
        self.assertEqual(self.document["sources"]["deadlock-api"]["state"], "read")
        self.assertIn("statlocker", self.document["sources"])
        self.assertIn("live-game", self.document["sources"])

    def test_every_ratio_agrees_with_its_terms(self):
        for key, row in self.items.items():
            if row["wp"] > 0:
                self.assertAlmostEqual(row["souls_per_wp"], round(row["cost"] / row["wp"], 1))
            else:
                self.assertIsNone(row["souls_per_wp"], key)

    def test_no_machine_path_is_shipped(self):
        text = json.dumps(self.document)
        self.assertNotIn(":\\", text)
        self.assertNotIn(":\\", (ROOT / "panorama" / "scripts" / "soul_lens_data.js").read_text(encoding="utf-8"))
        self.assertNotIn(":\\", (ROOT / "data" / "interactions.json").read_text(encoding="utf-8"))

    def test_interactions_carry_named_evidence_offline(self):
        interactions = self.document.get("interactions") or {}
        self.assertEqual(interactions.get("schema"), "soul-lens.interactions/1")
        self.assertEqual(interactions.get("build"), "6913")
        self.assertEqual(self.document["sources"]["interactions"]["state"], "read")
        self.assertEqual(len(interactions.get("heroes") or {}), 44)
        self.assertEqual(len(interactions.get("items") or {}), len(self.items))
        for key, item in interactions["items"].items():
            for entry in item.get("incoming") or []:
                self.assertTrue(entry.get("stat_label"), key)
                self.assertTrue(entry.get("owner_name"), key)
                self.assertIn(entry.get("dir"), ("up", "down"), key)
                self.assertTrue(entry.get("evidence"), key)
        for key, hero in interactions["heroes"].items():
            for ability in hero.get("abilities") or []:
                for entry in ability.get("entries") or []:
                    self.assertTrue(entry.get("stat_label"), key)
                    self.assertTrue(entry.get("owner_name"), key)
                    self.assertIn(entry.get("dir"), ("up", "down"), key)
                    self.assertTrue(entry.get("evidence"), key)
            for entry in hero.get("scalings") or []:
                self.assertTrue(entry.get("stat_label"), key)
                self.assertTrue(entry.get("owner_name"), key)
                self.assertIn(entry.get("dir"), ("up", "down"), key)
                self.assertTrue(entry.get("evidence"), key)
        special = interactions.get("special") or []
        self.assertEqual({row["id"] for row in special},
                         {"magic-carpet-sprint", "magic-carpet-move-speed"})
        self.assertIn("transcript", interactions["sources"]["transcript"]["path"])


class Normalize(unittest.TestCase):
    def test_names_meet_in_the_middle(self):
        self.assertEqual(ingest.normalize("High-Velocity Rounds"), "high velocity rounds")
        self.assertEqual(ingest.normalize("  high velocity   rounds "), "high velocity rounds")
        self.assertEqual(ingest.normalize(""), "")


class Properties(unittest.TestCase):
    def test_only_labelled_non_zero_properties_are_lines(self):
        assets = [{"id": 7, "imbue": "imbue_active", "properties": {
            "ImbueAbilityLifesteal": {"label": "Imbued Lifesteal", "value": "22", "postfix": "%"},
            "TechDamagePercent": {"label": "Damage", "value": "50", "postfix": "%"},
            "ZeroThing": {"label": "Nothing", "value": "0"},
            "Unlabelled": {"value": "9"},
        }}]
        rows = {"reverb": {"item_id": 7}}
        ingest.item_props({asset["id"]: asset for asset in assets}, rows)
        self.assertTrue(rows["reverb"]["imbue"])
        self.assertEqual([prop["k"] for prop in rows["reverb"]["props"]],
                         ["ImbueAbilityLifesteal", "TechDamagePercent"])
        self.assertEqual([prop["k"] for prop in rows["reverb"]["target_stats"]],
                         ["ImbueAbilityLifesteal"])

    def test_a_missing_item_asset_is_not_a_zero(self):
        rows = {"unknown": {"item_id": 99}}
        ingest.item_props({}, rows)
        self.assertFalse(rows["unknown"]["imbue"])
        self.assertEqual(rows["unknown"]["props"], [])


class BattleRows(unittest.TestCase):
    heroes = [
        {"id": 13, "name": "Haze", "starting_stats": {
            "max_health": {"value": 730}, "light_melee_damage": {"value": 50},
            "heavy_melee_damage": {"value": 116}}},
        {"id": 3, "name": "Vindicta", "images": {
            "icon_image_small": "https://example.test/images/heroes/hornet_sm.png"}},
        {"id": 6, "name": "Abrams"},
    ]
    rows = {
        "mystic reverb": {"item_id": 7},
        "glass cannon": {"item_id": 8},
        "tiny sample": {"item_id": 9},
    }
    hero_rows = {"haze": {"name": "Haze", "wpa": {
        "mystic reverb": {"item_winrate": 50.0},
        "glass cannon": {"item_winrate": 50.0},
        "tiny sample": {"item_winrate": 50.0},
    }}}

    @staticmethod
    def fake_fetch(url, cache, *, headers=None, use_cache=True):
        if "enemy_hero_ids=3" in url:
            return [
                {"item_id": 7, "wins": 600, "losses": 400, "matches": 1000},
                {"item_id": 8, "wins": 400, "losses": 600, "matches": 1000},
                {"item_id": 9, "wins": 99, "losses": 1, "matches": 100},
            ]
        if "enemy_hero_ids=6" in url:
            return [{"item_id": 7, "wins": 450, "losses": 550, "matches": 1000}]
        return []

    def test_live_matchup_tiers_use_the_win_rate_lift(self):
        from unittest import mock
        rows = {key: dict(value) for key, value in self.hero_rows.items()}
        with mock.patch.object(ingest, "fetch", side_effect=self.fake_fetch):
            ingest.battle_rows(rows, self.rows, self.heroes, pathlib.Path("unused"),
                               use_cache=True, min_matches=500, min_lift=1.0, workers=2)
        tiers = rows["haze"]["match"]
        self.assertEqual([row["n"] for row in tiers["mystic reverb"]["g"]], ["Vindicta"])
        self.assertEqual(tiers["mystic reverb"]["g"][0]["l"], 10.0)
        self.assertEqual([row["n"] for row in tiers["mystic reverb"]["b"]], ["Abrams"])
        self.assertEqual([row["n"] for row in tiers["glass cannon"]["b"]], ["Vindicta"])
        # The 99% win rate over 100 matches is below the match floor, not a tier.
        self.assertNotIn("tiny sample", tiers)
        self.assertEqual(tiers["mystic reverb"]["g"][0]["m"], 1000)

    def test_the_hero_icon_is_the_live_asset_name(self):
        self.assertEqual(ingest.hero_icon(self.heroes[1]),
                         "s2r://panorama/images/heroes/hornet_sm_psd.vtex")
        self.assertEqual(ingest.hero_icon({"images": {}}), "")

    def test_base_stats_come_from_the_live_hero(self):
        from unittest import mock
        rows = {"haze": dict(self.hero_rows["haze"], wpa={})}
        with mock.patch.object(ingest, "fetch", side_effect=self.fake_fetch):
            ingest.battle_rows(rows, self.rows, self.heroes, pathlib.Path("unused"),
                               use_cache=True, workers=2)
        self.assertEqual(rows["haze"]["base"]["health"], 730)
        self.assertEqual(rows["haze"]["base"]["heavy"], 116)


if __name__ == "__main__":
    unittest.main()
