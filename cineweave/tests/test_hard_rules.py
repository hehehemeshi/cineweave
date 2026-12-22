import copy
import unittest
from pathlib import Path

from authormem.checks import validate
from authormem.loader import load_world

W = Path(__file__).resolve().parent.parent / "worlds" / "elder-thirty"


def rule_errs(w):
    return [x for x in validate(w)[0] if x["code"] == "HARD_RULE"]


@unittest.skipUnless(W.exists(), "needs worlds/elder-thirty")
class HardRulesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = load_world(str(W))

    def _w(self):
        return copy.deepcopy(self.w)

    def _sc(self, w, sid):
        return next(sc for st in w["journey"]["stages"] for sc in st["scenes"] if sc["id"] == sid)

    def test_world_as_written_keeps_its_rules(self):
        self.assertEqual(rule_errs(self.w), [])
        self.assertEqual([x for x in validate(self.w)[1] if x["code"] == "HARD_RULE_UNCHECKED"], [])

    def test_cup_in_wrong_hand(self):          # h1: only a keeper
        w = self._w()
        self._sc(w, "s1-1")["uses_skills"][0]["who"] = "c_gerwin"
        w["characters"] = [dict(c, initial={**c["initial"], "skills": {**c["initial"].get("skills", {}), "k_cup": 1}})
                           if c["id"] == "c_gerwin" else c for c in w["characters"]]
        self.assertTrue(any("h1" in e["msg"] for e in rule_errs(w)))

    def test_keeper_too_old(self):             # h1: until her fiftieth winter
        w = self._w()
        next(c for c in w["characters"] if c["id"] == "c_ermyn")["age_at_start"] = 50
        self.assertTrue(any("h1" in e["msg"] and "tuổi" in e["msg"] for e in rule_errs(w)))

    def test_healing_without_hurt(self):       # h2: the keeper takes the hurt
        w = self._w()
        for ev in self._sc(w, "s1-1")["events"]:
            ev["changes"] = [c for c in ev.get("changes", []) if c.get("type") != "injury"]
        self.assertTrue(any("h2" in e["msg"] for e in rule_errs(w)))

    def test_cup_twice_in_thirty_days(self):   # h3: counted over everyone
        w = self._w()
        self._sc(w, "s3-1")["days_before"] = 25
        self.assertTrue(any("h3" in e["msg"] for e in rule_errs(w)))

    def test_dead_raised(self):                # h4
        w = self._w()
        sc = self._sc(w, "s3-3")
        sc["events"].append({"id": "e_x", "text": "x", "changes": [{"type": "status", "who": "c_odric", "to": "dead"}]})
        sc2 = copy.deepcopy(sc)
        sc2["id"], sc2["events"] = "s3-4", [{"id": "e_y", "text": "y", "changes": [{"type": "status", "who": "c_odric", "to": "alive"}]}]
        sc2["present"] = [c for c in sc2["present"] if c != "c_odric"]
        w["journey"]["stages"][-1]["scenes"].append(sc2)
        for ch in w["journey"].get("chapters", [])[-1:]:
            ch["scenes"].append("s3-4")
        self.assertTrue(any("h4" in e["msg"] for e in rule_errs(w)))

    def test_bad_check_is_an_error(self):
        w = self._w()
        w["canon"]["hard_rules"][0]["check"] = [{"kind": "teleport"}]
        self.assertTrue(any("teleport" in e["msg"] for e in rule_errs(w)))

    def test_rule_without_check_is_a_warning(self):
        w = self._w()
        w["canon"]["hard_rules"][0].pop("check")
        self.assertIn("HARD_RULE_UNCHECKED", [x["code"] for x in validate(w)[1]])

    def test_no_magic_world(self):
        w = self._w()
        w["canon"]["hard_rules"].append({"id": "h9", "text": "no magic", "check": [{"kind": "no_skill_with", "field": "magic"}]})
        self.assertTrue(any("h9" in e["msg"] for e in rule_errs(w)))


if __name__ == "__main__":
    unittest.main()
