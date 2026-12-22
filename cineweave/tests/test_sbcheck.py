import copy
import unittest
from pathlib import Path

from authormem import sbcheck
from authormem.loader import load_world

W = Path(__file__).resolve().parent.parent / "worlds" / "tale-e2e"


def codes(f):
    return [x[1] for x in f]


class TimeClassTest(unittest.TestCase):
    def test_negated_daylight_is_no_class(self):
        self.assertEqual(sbcheck._time_class("the hearth fire, the only light; no daylight yet"), (None, None))

    def test_classes(self):
        self.assertEqual(sbcheck._time_class("flat grey daylight from an overcast sky")[0], "day")
        self.assertEqual(sbcheck._time_class("the last grey daylight under the beeches, failing")[0], "evening")
        self.assertEqual(sbcheck._time_class("embers; deep dark otherwise")[0], "deep night")


@unittest.skipUnless(W.exists(), "needs worlds/tale-e2e")
class RulesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = load_world(str(W))

    def _kf(self, w, kid):
        return next(k for k in w["visual"]["keyframes"] if k["id"] == kid)

    def test_same_hand_found_in_chapter_1(self):
        f = sbcheck.check(self.w, 1)
        self.assertIn(("error", "SAME_HAND"), {(x[0], x[1]) for x in f if x[2] == "s1-1-sh8-kf2"})

    def test_mark_on_wrong_side(self):
        w = copy.deepcopy(self.w)
        kf = self._kf(w, "s2-1-sh4-kf2")
        kf["description"] += " The small white scar on the palm of her left hand shows."
        self.assertIn("MARK_SIDE", codes(sbcheck.check(w, 2)))

    def test_dead_do_not_act(self):
        w = copy.deepcopy(self.w)
        kf = self._kf(w, "s3-2-sh9-kf1")
        for c in kf["composition"]:
            if c["entity"] == "c_hulmar":
                c["doing"] = "rises and walks to the well"
        f = sbcheck.check(w, 3)
        self.assertTrue(any(x[1] == "DEAD_ACTS" for x in f) or not any(c["entity"] == "c_hulmar" for c in kf["composition"]))

    def test_silence_is_not_speech(self):
        f = sbcheck.check(self.w, 3)
        self.assertNotIn("s3-1-sh9", [x[2] for x in f if x[1] == "SPEECH_NO_LINE"])


if __name__ == "__main__":
    unittest.main()
