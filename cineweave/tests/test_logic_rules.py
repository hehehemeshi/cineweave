import copy
import unittest
from pathlib import Path

from authormem.checks import validate
from authormem.loader import load_world

W = Path(__file__).resolve().parent.parent / "worlds" / "tale-e2e"


def codes(w):
    return [x["code"] for x in validate(w)[1]]


@unittest.skipUnless(W.exists(), "needs worlds/tale-e2e")
class LogicRulesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = load_world(str(W))

    def _scene(self, w, sid):
        for st in w["journey"]["stages"]:
            for sc in st["scenes"]:
                if sc["id"] == sid:
                    return sc

    def _broken(self):
        """The Elder Cup as it was before the fixes of 2026-12-16: no teacher, no reason, rule told late."""
        w = copy.deepcopy(self.w)
        w["canon"]["prehistory"] = [p for p in w["canon"]["prehistory"] if p["id"] != "pre2"]
        self._scene(w, "s3-2")["extras"][0].pop("holds_back", None)
        return w

    def test_both_rules_fire_on_the_elder_cup(self):
        c = codes(self._broken())
        self.assertIn("SKILL_SOURCE", c)
        self.assertIn("THREAT_IDLE", c)
        self.assertEqual(codes(self.w), [])

    def test_rule_told_only_at_the_climax(self):
        w = copy.deepcopy(self.w)
        sc = self._scene(w, "s1-1")
        import re
        drop = re.compile(r"\b(spilled|filled|filleth|fills|lost)\b")
        for x in sc["script"] + sc["events"]:
            x["text"] = drop.sub("", x["text"])
        self.assertIn("RULE_SETUP", codes(w))

    def test_skill_source_quiet_once_recorded(self):
        w = self._broken()
        w["canon"]["prehistory"].append({"id": "pre9", "when": "x", "involves": ["c_ermyn"],
                                         "text": "Ashild had the words of the Elder Well from her sister and taught them to the child at the well."})
        self.assertNotIn("SKILL_SOURCE", codes(w))

    def test_ordinary_craft_needs_no_source(self):
        self.assertNotIn("k_sword", " ".join(x["msg"] for x in validate(self.w)[1] if x["code"] == "SKILL_SOURCE"))

    def test_threat_idle_quiet_with_reason_or_fight(self):
        w = self._broken()
        self._scene(w, "s3-2")["extras"][0]["holds_back"] = "they will not lay hands on a keeper at her own well"
        self.assertNotIn("THREAT_IDLE", codes(w))
        w = self._broken()
        self._scene(w, "s3-2")["fight"] = True
        self.assertNotIn("THREAT_IDLE", codes(w))


if __name__ == "__main__":
    unittest.main()
