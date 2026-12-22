"""journey/twists.json: a turn needs clues before it, and its secret kept until it."""
import unittest
from pathlib import Path
from authormem import checks
from authormem.loader import index, load_world

WORLD = Path(__file__).resolve().parents[1] / "worlds" / "unpaid-loaf"


class Twists(unittest.TestCase):
    def codes(self, twist, reveal=None):
        w = load_world(WORLD)
        w["journey"]["twists"] = [twist]
        for st in w["journey"]["stages"]:
            for sc in st["scenes"]:
                for ev in sc["events"]:
                    ev["changes"] = [c for c in ev.get("changes", []) if c.get("secret") != twist["secret"]]
                if sc["id"] == reveal:
                    sc["events"][0]["changes"].append({"type": "reveal", "secret": twist["secret"], "to": "knows"})
        errs, warns = [], []
        checks._twist_checks(w, index(w), errs, lambda c, where, msg: warns.append(c))
        return [e["code"] for e in errs] + warns

    def test_twists(self):
        w = load_world(WORLD)
        sid = w["canon"]["secrets"][0]["id"]
        clue = lambda s: {"scene": s, "what": "x", "reads_as": "a joke"}
        t = {"id": "tw", "reader_believes": "a", "truth": "b", "secret": sid, "changes": "c", "revealed_in": "s2-3",
             "clues": [clue("s1-1"), clue("s1-2"), clue("s2-1")]}
        self.assertEqual(self.codes(t, "s2-3"), [])
        self.assertEqual(self.codes(t, "s1-1"), ["TWIST_EARLY", "TWIST_REVEAL"])
        self.assertEqual(self.codes({**t, "clues": t["clues"][:2]}, "s2-3"), ["TWIST_CLUES"])
        self.assertEqual(self.codes({**t, "revealed_in": "s9-9"}), ["TWIST_REF"])


if __name__ == "__main__":
    unittest.main()
