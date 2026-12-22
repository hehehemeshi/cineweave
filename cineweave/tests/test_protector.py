import copy
import unittest
from pathlib import Path

from authormem.checks import validate
from authormem.loader import load_world

W = Path(__file__).resolve().parent.parent / "worlds" / "elder-thirty"


def idle(w):
    return [(x["where"], x["msg"].split(" ")[0]) for x in validate(w)[1] if x["code"] == "PROTECTOR_IDLE"]


@unittest.skipUnless(W.exists(), "needs worlds/elder-thirty")
class ProtectorTest(unittest.TestCase):
    """Ragnald watches from the hangings while Odric poisons his son (both cold readers, 2026-12-17)."""
    @classmethod
    def setUpClass(cls):
        cls.w = load_world(str(W))

    def _sc(self, w, sid):
        return next(sc for st in w["journey"]["stages"] for sc in st["scenes"] if sc["id"] == sid)

    def test_finds_the_father_who_watched(self):
        self.assertEqual(idle(self.w), [("s3-1", "c_ragnald")])

    def test_a_stated_reason_clears_it(self):
        w = copy.deepcopy(self.w)
        self._sc(w, "s3-1")["holds_back"] = {"c_ragnald": "he is not there: he left at dusk"}
        self.assertEqual(idle(w), [])

    def test_acting_clears_it(self):
        w = copy.deepcopy(self.w)
        self._sc(w, "s3-1").setdefault("uses_skills", []).append({"who": "c_ragnald", "skill": "k_sword"})
        w["characters"] = [dict(c, initial={**c["initial"], "skills": {**c["initial"].get("skills", {}), "k_sword": 1}})
                           if c["id"] == "c_ragnald" else c for c in w["characters"]]
        self.assertNotIn(("s3-1", "c_ragnald"), idle(w))

    def test_harm_without_a_doer_is_not_counted(self):
        w = copy.deepcopy(self.w)
        for ev in self._sc(w, "s3-1")["events"]:
            for c in ev["changes"]:
                c.pop("by", None)
        self.assertEqual(idle(w), [])

    def test_hatred_is_not_love(self):
        w = copy.deepcopy(self.w)
        self._sc(w, "s3-3")["holds_back"] = {}
        self.assertNotIn(("s3-3", "c_ermyn"), idle(w))     # Ermyn hates Odric; his death asks nothing of her
        self.assertIn(("s3-3", "c_gerwin"), idle(w))       # Gerwin is still fond of him


if __name__ == "__main__":
    unittest.main()
