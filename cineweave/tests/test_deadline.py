import copy
import unittest
from pathlib import Path

from authormem.checks import validate
from authormem.loader import load_world

W = Path(__file__).resolve().parent.parent / "worlds" / "elder-thirty"


def deadline(w):
    return [x for x in validate(w)[1] if x["code"] == "DEADLINE"]


@unittest.skipUnless(W.exists(), "needs worlds/elder-thirty")
class DeadlineTest(unittest.TestCase):
    """The vow to hang Gerwin at sunrise on the thirtieth morning; the Cup heals only that afternoon."""
    @classmethod
    def setUpClass(cls):
        cls.w = load_world(str(W))

    def _sc(self, w, sid):
        return next(sc for st in w["journey"]["stages"] for sc in st["scenes"] if sc["id"] == sid)

    def _oath(self, w):
        return next(c for ev in self._sc(w, "s2-3")["events"] for c in ev["changes"]
                    if c["type"] == "oath" and c.get("deadline"))

    def test_finds_what_the_readers_found(self):
        d = deadline(self.w)
        self.assertEqual([x["where"] for x in d], ["s3-2"])
        self.assertIn("602", d[0]["msg"])

    def test_healing_before_sunrise_is_clean(self):
        w = copy.deepcopy(self.w)
        self._sc(w, "s3-2")["time"] = "small_hours"
        self.assertEqual(deadline(w), [])

    def test_later_deadline_is_clean(self):
        w = copy.deepcopy(self.w)
        self._oath(w)["deadline"]["time"] = "dusk"
        self.assertEqual(deadline(w), [])

    def test_never_settled(self):
        w = copy.deepcopy(self.w)
        self._oath(w).pop("unless")
        for ev in self._sc(w, "s3-2")["events"]:
            ev["changes"] = [c for c in ev["changes"] if not (c["type"] == "oath" and c.get("act") == "release")]
        d = deadline(w)
        self.assertEqual([x["where"] for x in d], ["s2-3"])

    def test_no_deadline_no_warning(self):
        w = copy.deepcopy(self.w)
        self._oath(w).pop("deadline")
        self.assertEqual(deadline(w), [])


if __name__ == "__main__":
    unittest.main()
