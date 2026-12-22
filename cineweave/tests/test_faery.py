"""Tests for the faery pack on a tiny made-up world kept in this file (no story, only what the checks
read): silent on that world, and each check fires on a broken copy.
Run: python3 -m unittest discover -s tests"""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import memory as M  # noqa: E402


def person(cid, name, place):
    return {"id": cid, "name": name, "age_at_start": 30, "gender": "female", "pronoun": "she", "faction": "f_near",
            "house": "none", "role": "tester", "want": "x", "wound": "x", "can_be_pov": True,
            "voice": {"register": "plain", "catchphrase": "", "address": {}}, "initial": {"place": place}}


def scene(sid, place, day, present, *changes):
    return {"id": sid, "place": place, "days_before": day, "present": present, "pov": present[0], "summary": "x",
            "events": [{"id": f"e{i}", "text": "x", "changes": list(c)} for i, c in enumerate(changes, 1)]}


def ch(kind, **k):
    return {"type": kind, **k}


# what the core says of a world without a story; not this pack's business
NO_STORY = {"VALUE", "LOOK", "ARC", "MOOD", "BLOCKS"}

WORLD = {
    "path": "test", "characters": [person("c_a", "Anna Test", "p_near"), person("c_b", "Bela Test", "p_far"),
                                   person("c_c", "Cora Test", "p_near")],
    "visual": {"style": {}, "shots": [], "keyframes": [], "cine": {"scenes": {}, "shots": {}, "keyframes": {}}},
    "canon": {
        "meta": {"name": "Test", "genre": "faery", "lang": "en", "calendar": {
            "days_per_year": 360, "seasons": ["winter", "spring", "summer", "autumn"],
            "named_days": [{"id": "d_feast", "name": "the feast", "day": 10, "kind": "feast"}]}},
        "regions": [{"id": "r_near", "name": "Near"}, {"id": "r_far", "name": "Far"}],
        "places": [{"id": "p_near", "name": "Near Place", "type": "village", "region": "r_near"},
                   {"id": "p_far", "name": "Far Place", "type": "village", "region": "r_far"}],
        "routes": [{"from": "p_near", "to": "p_far", "days": 1}],
        "factions": [{"id": "f_near", "name": "Near Folk", "type": "village", "base": "p_near"}],
        "items": [{"id": "i_x", "name": "the thing", "kind": "tool", "holder": "c_b", "detail": "x", "realm": "rm_far"}],
        "power": {"skills": []}, "secrets": [], "themes": [], "hard_rules": [],
        "realms": [{"id": "rm_near", "name": "the near land", "home": True, "regions": ["r_near"], "law": "near law", "marvels_at": "x"},
                   {"id": "rm_far", "name": "the far land", "regions": ["r_far"], "law": "far law", "marvels_at": "x", "price": True}],
        "crossings": [{"id": "x_way", "name": "the way", "a": "rm_near", "b": "rm_far", "days": 1,
                       "open": {"from_day": 10, "to_day": 22}}],
        "wishes": [{"id": "w_x", "who": "f_near", "text": "the test wish", "why": "x", "unseen": "x"}],
        "motifs": [{"id": "mo_x", "text": "x", "scenes": ["s1-1", "s1-2"]}]},
    "journey": {"start_day": 10, "complete": True, "chapters": [], "threads": [], "stages": [{"n": 1, "place": "p_near", "scenes": [
        scene("s1-1", "p_near", 0, ["c_a"], []),
        scene("s1-2", "p_far", 1, ["c_a", "c_b"],
              [ch("wonder", who="c_a", realm="rm_far", at="x")], [ch("wonder", who="c_b", realm="rm_near", at="x")],
              [ch("leave", id="l_x", who="c_a", what="x", **{"for": "i_x"}, realm="rm_far"), ch("item", item="i_x", to="c_a")]),
        scene("s1-3", "p_near", 2, ["c_a"],
              [ch("wish_granted", wish="w_x", text="x"), ch("spill", id="sp_x", item="i_x", text="x")]),
        scene("s1-4", "p_near", 1, ["c_a", "c_c"],
              [ch("wish_turned", wish="w_x", text="x")],
              [ch("leave_end", left="l_x", by="c_c", text="x"), ch("item", item="i_x", to=None)],
              [ch("spill_end", spill="sp_x")])]}]}}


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

    def pack_codes(self):
        errs, warns = self.codes()
        return errs | (warns - NO_STORY)

    def test_world_is_silent(self):
        self.assertEqual(self.pack_codes(), set())

    def test_no_road_between_the_realms(self):
        self.w["canon"]["crossings"] = []
        self.assertIn("CROSSING", self.codes()[0])

    def test_road_shut_on_that_day(self):
        self.w["canon"]["crossings"][0]["open"] = {"from_day": 100, "to_day": 120}
        self.assertIn("CROSSING", self.codes()[0])

    def test_road_open_over_the_turn_of_the_year(self):
        self.w["canon"]["crossings"][0]["open"] = {"from_day": 350, "to_day": 22}
        self.assertEqual(self.pack_codes(), set())

    def test_thing_carried_out_unpaid(self):
        self.drop("leave", "leave_end")
        self.assertIn("UNPAID", self.codes()[0])

    def test_ended_price_loses_the_thing(self):
        for ev in self.scene("s1-4")["events"]:
            ev["changes"] = [c for c in ev["changes"] if c["type"] != "item" or c["to"]]
        errs = self.codes()[0]
        self.assertIn("UNPAID", errs)
        self.assertIn("SPILL", errs)

    def test_nobody_ends_her_own_price(self):
        for ev in self.scene("s1-4")["events"]:
            for c in ev["changes"]:
                if c["type"] == "leave_end":
                    c["by"] = "c_a"
        self.assertIn("LEFT", self.codes()[0])

    def test_wonder_must_go_both_ways(self):
        ev = self.scene("s1-2")["events"][1]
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
        self.w["canon"]["motifs"][0]["scenes"] = ["s1-1"]
        self.assertIn("MOTIF", self.codes()[1])
        self.w["canon"]["motifs"][0]["scenes"] = ["s1-1", "s9-9"]
        self.assertTrue(self.codes()[0])

    def test_medieval_rules_still_hold(self):
        self.scene("s1-1")["fight"] = True          # day 10 is a feast
        self.assertIn("FEAST_FIGHT", self.codes()[1])

    def test_card_tells_the_law_of_the_place(self):
        card = M.render_card(M.cut_card(self.w, "s1-2", allow_draft=True), "lines")
        self.assertIn("far law", card)
        self.assertIn("the test wish", card)


if __name__ == "__main__":
    unittest.main()
