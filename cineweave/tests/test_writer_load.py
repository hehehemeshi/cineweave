"""EVENT_LOAD and LOOK_INTRO (2026-12-15): soft checks for what one card can ask of the writer."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import memory as M  # noqa: E402

WORLD = ROOT / "worlds" / "sample-medieval"


def warns(world):
    return [w for w in M.validate(world)[1] if w["code"] in ("EVENT_LOAD", "LOOK_INTRO")]


class WriterLoad(unittest.TestCase):
    def setUp(self):
        self.world = M.load_world(WORLD)

    def first_scene(self, w):
        return next(sc for _, sc in M.scenes(w))

    def test_sample_is_silent(self):
        self.assertEqual(warns(self.world), [])

    def test_too_many_events_warns(self):
        w = copy.deepcopy(self.world)
        sc = self.first_scene(w)
        sc["events"] = sc["events"] + [{"id": f"x{i}", "text": "nothing much", "changes": []} for i in range(7)]
        self.assertIn(("EVENT_LOAD", sc["id"]), {(x["code"], x["where"]) for x in warns(w)})

    def test_too_many_key_events_warns(self):
        w = copy.deepcopy(self.world)
        sc = self.first_scene(w)
        for e in sc["events"][:4]:
            e["key"] = True
        if len(sc["events"]) >= 4:
            self.assertIn("EVENT_LOAD", {x["code"] for x in warns(w)})

    def test_first_scene_without_face_warns(self):
        w = copy.deepcopy(self.world)
        sc = self.first_scene(w)
        cid = sc["present"][0]
        ch = next(c for c in w["characters"] if c["id"] == cid)
        ch.setdefault("look", {})["face"] = "a crooked silver tooth, violet eyes"
        got = [x for x in warns(w) if x["code"] == "LOOK_INTRO" and x["where"] == sc["id"]]
        self.assertTrue(got)
        sc["events"][0]["text"] += " He has violet eyes."
        got = [x for x in warns(w) if x["code"] == "LOOK_INTRO" and ch["name"] in x["msg"]]
        self.assertEqual(got, [])


if __name__ == "__main__":
    unittest.main()
