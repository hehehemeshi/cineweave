import json
import shutil
import tempfile
import unittest
from pathlib import Path

from authormem import canon, visual
from authormem.checks import validate
from authormem.loader import load_world

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "worlds" / "drowned-mere"


def prop(*ops, task="t1"):
    return {"project_id": "mere", "task_id": task, "role": "story_architect", "artifact_type": "scene",
            "schema_version": "1.0", "content": {"ops": list(ops)}}


def op(o, file, path, value=None):
    d = {"op": o, "file": file, "path": path}
    if value is not None:
        d["value"] = value
    return d


APPROVE = {"task_id": "t1", "decision": "approve"}
ST1 = "journey/stage-01.json"
LIGHT = {"sources": [{"what": "fish-oil lamp in a horn", "placed_at": "sp_hutdoor", "lit": True}],
         "sky": "fog", "moon": "none"}


class CanonTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.w = Path(self.tmp) / "w"
        shutil.copytree(SRC, self.w, ignore=shutil.ignore_patterns(".history", "visual"))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_view_cuts_state(self):
        v = canon.view(self.w, "visual", "s1-4")
        self.assertIn("a torn left shoulder", v["state_before"]["c_corvin"]["injuries"])
        self.assertEqual([s["id"] for s in v["scenes"]], ["s1-4"])
        self.assertEqual(len(canon.view(self.w, "story", "1")["scenes"]), 4)

    def test_good_proposal_needs_review_then_writes(self):
        before = json.loads((self.w / ST1).read_text())["scenes"][1].get("time")
        p = prop(op("set", ST1, ["scenes", "id=s1-2", "time"], "midnight"),
                 op("set", ST1, ["scenes", "id=s1-2", "light"], LIGHT))
        self.assertTrue(canon.apply(self.w, p)["ok"])
        self.assertFalse(canon.apply(self.w, p, None, commit=True)["ok"])          # no review
        r = canon.apply(self.w, p, APPROVE, commit=True)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["version"], 1)
        sc = json.loads((self.w / ST1).read_text())["scenes"][1]
        self.assertEqual(sc["time"], "midnight")
        canon.rollback(self.w, 1)
        self.assertEqual(json.loads((self.w / ST1).read_text())["scenes"][1].get("time"), before)

    def test_bad_op_and_schema_are_blocked(self):
        r = canon.apply(self.w, prop(op("set", ST1, ["scenes", "id=s9-9", "time"], "night")))
        self.assertEqual(r["errors"][0]["code"], "OP")
        r = canon.apply(self.w, prop(op("set", ST1, ["scenes", "id=s1-2", "time"], "teatime")))
        self.assertEqual(r["errors"][0]["code"], "SCHEMA")

    def test_stale_base_version_blocked(self):
        p = prop(op("set", ST1, ["scenes", "id=s1-2", "time"], "night"))
        p["base_version"] = 3
        self.assertEqual(canon.apply(self.w, p)["errors"][0]["code"], "STALE")

    def test_script_must_cover_key_events_and_speakers(self):
        lines = [{"beat": "b1", "kind": "dialogue", "speaker": "c_wolf", "text": "Come down!", "events": ["e1"]}]
        r = canon.apply(self.w, prop(op("set", ST1, ["scenes", "id=s1-3", "script"], lines)))
        codes = {e["code"] for e in r["errors"]}
        self.assertIn("SCRIPT_KEY", codes)        # e2, e3, e4 are key and not covered
        self.assertIn("SCRIPT_SPEAKER", codes)    # the wolf has no speech

    def test_moon_on_moonless_night(self):
        lines = [{"beat": "b1", "kind": "action", "text": "the moonbeam falls on the reed-bank",
                  "events": ["e2", "e3", "e4"]}]
        r = canon.apply(self.w, prop(op("set", ST1, ["scenes", "id=s1-3", "light"], LIGHT),
                                     op("set", ST1, ["scenes", "id=s1-3", "script"], lines)))
        self.assertIn("LIGHT_MOON", {e["code"] for e in r["errors"]})

    def _visual(self, entities=("c_corvin", "c_wolf"), region_entity="c_corvin"):
        shots = {"shots": [{"id": "sh1", "scene": "s1-3", "beats": [], "entities": list(entities), "size": "wide",
                            "angle": "low", "movement": "handheld", "duration_s": 4, "action": "the beast leaps"}]}
        kfs = {"keyframes": [{"id": "kf1", "shot": "sh1", "light": "horn lamp from above", "state": {},
                              "description": "Corvin braced on the mud, the grey beast in mid-leap",
                              "composition": [{"entity": region_entity, "region": "left", "depth": "foreground"}]}]}
        return prop(op("create", "visual/shots-01.json", [], shots), op("create", "visual/keyframes-01.json", [], kfs))

    def test_visual_entities_checked(self):
        self.assertTrue(canon.apply(self.w, self._visual())["ok"])
        r = canon.apply(self.w, self._visual(entities=("c_corvin", "c_thurstan")))
        self.assertIn("SHOT_ENTITY", {e["code"] for e in r["errors"]})
        r = canon.apply(self.w, self._visual(region_entity="c_hild"))
        self.assertIn("KF_ENTITY", {e["code"] for e in r["errors"]})

    def test_storyboard_and_state_from_replay(self):
        canon.apply(self.w, self._visual(), APPROVE, commit=True)
        w = load_world(self.w)
        kfs = visual.fill_states(w)
        self.assertIn("i_sword", kfs[0]["state"]["c_corvin"]["holds"])
        w["visual"]["keyframes"] = kfs
        sb = visual.storyboard(w, 1)
        self.assertEqual(len(sb["panels"]), 1)
        self.assertIn("Storyboard", visual.storyboard_md(sb, w))

    def test_time_order_warning(self):
        p = prop(op("set", ST1, ["scenes", "id=s1-2", "time"], "night"),
                 op("set", ST1, ["scenes", "id=s1-3", "time"], "afternoon"))
        r = canon.apply(self.w, p)
        self.assertIn("TIME_ORDER", {w["code"] for w in r["warnings"]})


if __name__ == "__main__":
    unittest.main()


class PortableTest(unittest.TestCase):
    """The same checks must work on another story and another language."""

    def test_vietnamese_moon_and_speaks_flag(self):
        from authormem.loader import scenes as all_scenes
        w = load_world(ROOT / "worlds" / "sample-wuxia")
        _, sc = all_scenes(w)[0]
        ev = [e["id"] for e in sc["events"]]
        sc["light"] = {"sources": [], "sky": "overcast", "moon": "none"}
        sc["script"] = [{"beat": "b1", "kind": "action", "text": "ánh trăng rọi xuống hiên", "events": ev}]
        errs, _ = validate(w)
        self.assertIn("LIGHT_MOON", {e["code"] for e in errs})
        sc["script"][0]["text"] = "đèn dầu leo lét dưới hiên Vọng Nguyệt"
        errs, _ = validate(w)
        self.assertNotIn("LIGHT_MOON", {e["code"] for e in errs})
        talker = sc["present"][0]
        sc["script"].append({"beat": "b2", "kind": "dialogue", "speaker": talker, "text": "..."})
        next(c for c in w["characters"] if c["id"] == talker)["speaks"] = False
        w2 = w
        from authormem.loader import index as _ix
        errs, _ = validate(w2)
        self.assertIn("SCRIPT_SPEAKER", {e["code"] for e in errs})


class BeatStateTest(unittest.TestCase):
    def test_item_moves_within_scene(self):
        w = load_world(SRC)
        sc = next(s for _, s in __import__("authormem.loader", fromlist=["scenes"]).scenes(w) if s["id"] == "s1-1")
        e5 = next(e for e in sc["events"] if e["id"] == "e5")
        self.assertTrue(any(c.get("item") == "i_torch" for c in e5["changes"]))
        sc["script"] = [{"beat": "b1", "kind": "action", "text": "x", "events": ["e1"]},
                        {"beat": "b2", "kind": "action", "text": "y", "events": ["e5"]}]
        self.assertEqual(visual.keyframe_state(w, "s1-1", ["i_torch"], beats=["b1"])["i_torch"]["held_by"], "c_odo")
        self.assertEqual(visual.keyframe_state(w, "s1-1", ["i_torch"], beats=["b2"])["i_torch"]["held_by"], "c_corvin")

    def test_event_lands_at_its_last_beat(self):
        w = load_world(SRC)
        sc = next(s for _, s in __import__("authormem.loader", fromlist=["scenes"]).scenes(w) if s["id"] == "s1-1")
        sc["script"] = [{"beat": "b1", "kind": "action", "text": "x", "events": ["e5"]},
                        {"beat": "b2", "kind": "action", "text": "y", "events": ["e5"]}]
        self.assertEqual(visual.keyframe_state(w, "s1-1", ["i_torch"], beats=["b1"])["i_torch"]["held_by"], "c_odo")
        self.assertEqual(visual.keyframe_state(w, "s1-1", ["i_torch"], beats=["b2"])["i_torch"]["held_by"], "c_corvin")
