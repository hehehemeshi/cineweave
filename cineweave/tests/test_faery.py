"""Tests for the faery pack on worlds/naravel-sands (a draft world): silent on the world, and each check
fires on a broken copy. Run: python3 -m unittest discover -s tests"""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import memory as M  # noqa: E402

WORLD = M.load_world(ROOT / "worlds" / "naravel-sands")


class Faery(unittest.TestCase):
    def setUp(self):
        self.w = copy.deepcopy(WORLD)

    def scene(self, sid):
        return next(sc for _, sc in M.scenes(self.w) if sc["id"] == sid)

    def drop(self, *types):
        for _, sc in M.scenes(self.w):
            for ev in sc["events"]:
                ev["changes"] = [c for c in ev["changes"] if c["type"] not in types]

    def codes(self):
        errs, warns = M.validate(self.w)
        return {e["code"] for e in errs}, {x["code"] for x in warns}

    def test_world_is_silent(self):
        self.assertEqual(M.validate(self.w), ([], []))

    def test_no_road_between_the_realms(self):
        self.w["canon"]["crossings"] = []
        self.assertIn("CROSSING", self.codes()[0])

    def test_road_shut_on_that_day(self):
        self.w["canon"]["crossings"][0]["open"] = {"from_day": 100, "to_day": 120}
        self.assertIn("CROSSING", self.codes()[0])

    def test_road_open_over_the_turn_of_the_year(self):
        self.w["canon"]["crossings"][0]["open"] = {"from_day": 350, "to_day": 22}
        self.assertEqual(self.codes(), (set(), set()))

    def test_thing_carried_out_unpaid(self):
        self.drop("leave", "leave_end")
        self.assertIn("UNPAID", self.codes()[0])

    def test_ended_price_loses_the_thing(self):
        for ev in self.scene("s3-2")["events"]:
            ev["changes"] = [c for c in ev["changes"] if c["type"] != "item" or c["to"]]
        errs = self.codes()[0]
        self.assertIn("UNPAID", errs)
        self.assertIn("SPILL", errs)

    def test_nobody_ends_her_own_price(self):
        for ev in self.scene("s3-2")["events"]:
            for c in ev["changes"]:
                if c["type"] == "leave_end":
                    c["by"] = "c_ilvane"
        self.assertIn("LEFT", self.codes()[0])

    def test_wonder_must_go_both_ways(self):
        ev = self.scene("s2-1")["events"][3]
        ev["changes"] = [c for c in ev["changes"] if c["type"] != "wonder"]
        self.assertIn("WONDER_ONE_WAY", self.codes()[1])

    def test_wish_needs_its_other_side(self):
        self.drop("wish_turned")
        self.assertIn("WISH_FLAT", self.codes()[1])
        self.drop("wish_granted")
        self.assertIn("WISH_OPEN", self.codes()[1])

    def test_spill_left_open(self):
        self.drop("spill_end")
        self.assertIn("SPILL_OPEN", self.codes()[1])

    def test_motif_must_return_and_name_real_scenes(self):
        self.w["canon"]["motifs"][0]["scenes"] = ["s1-2"]
        self.assertIn("MOTIF", self.codes()[1])
        self.w["canon"]["motifs"][0]["scenes"] = ["s1-2", "s9-9"]
        self.assertTrue(self.codes()[0])

    def test_medieval_rules_still_hold(self):
        self.scene("s1-1")["fight"] = True          # the Eve of Candlefall is a feast
        self.assertIn("FEAST_FIGHT", self.codes()[1])

    def test_card_tells_the_law_of_the_place(self):
        card = M.render_card(M.cut_card(self.w, "s2-2", allow_draft=True), "lines")
        self.assertIn("Nothing comes to its end", card)
        self.assertIn("a light over Ostrey", card)


if __name__ == "__main__":
    unittest.main()
