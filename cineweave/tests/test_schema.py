import copy
import glob
import json
import unittest
from pathlib import Path

from authormem.schema import check_world, load_schema, validate

ROOT = Path(__file__).resolve().parent.parent


class SchemaTest(unittest.TestCase):
    def setUp(self):
        self.root = load_schema()

    def test_every_world_fits(self):
        for w in sorted(glob.glob(str(ROOT / "worlds" / "*" / ""))):
            self.assertEqual(check_world(w, self.root), {}, w)

    def _stage(self):
        return json.load(open(ROOT / "worlds/drowned-mere/journey/stage-01.json", encoding="utf-8"))

    def test_unknown_change_type_fails(self):
        st = self._stage()
        st["scenes"][0]["events"][0]["changes"] = [{"type": "teleport", "who": "c_corvin"}]
        errs = validate(st, {"$ref": "#/$defs/stage"}, self.root)
        self.assertTrue(any("teleport" in e for e in errs), errs)

    def test_missing_required_key_fails(self):
        st = self._stage()
        st["scenes"][0]["events"][0]["changes"] = [{"type": "item", "item": "i_torch"}]
        errs = validate(st, {"$ref": "#/$defs/stage"}, self.root)
        self.assertTrue(any("thiếu 'to'" in e for e in errs), errs)

    def test_new_scene_fields(self):
        st = self._stage()
        sc = st["scenes"][1]
        sc["time"] = "night"
        sc["light"] = {"sources": [{"what": "fish-oil lamp in a horn", "placed_at": "sp_hutdoor", "lit": True}],
                       "sky": "fog", "moon": "none"}
        sc["script"] = [{"beat": "b1", "kind": "dialogue", "speaker": "c_hild", "text": "Wilt thou burn me?"}]
        self.assertEqual(validate(st, {"$ref": "#/$defs/stage"}, self.root), [])
        sc["time"] = "teatime"
        self.assertTrue(validate(st, {"$ref": "#/$defs/stage"}, self.root))

    def test_visual_parts(self):
        shot = {"id": "sh1", "scene": "s1-3", "beats": ["b1"], "entities": ["c_corvin", "c_wolf"],
                "size": "wide", "angle": "low", "movement": "handheld", "duration_s": 4, "action": "the beast leaps"}
        self.assertEqual(validate(shot, {"$ref": "#/$defs/shot"}, self.root), [])
        kf = {"id": "kf1", "shot": "sh1", "light": "horn lamp from above", "state": {},
              "composition": [{"entity": "c_corvin", "region": "left", "depth": "foreground"}]}
        self.assertEqual(validate(kf, {"$ref": "#/$defs/keyframe"}, self.root), [])
        kf["composition"][0]["region"] = "somewhere"
        self.assertTrue(validate(kf, {"$ref": "#/$defs/keyframe"}, self.root))

    def test_proposal_and_review(self):
        prop = {"project_id": "mere", "task_id": "t1", "role": "story_architect", "artifact_type": "stage",
                "schema_version": "1.0", "content": {"ops": [{"op": "set", "file": "journey/stage-01.json", "path": ["scenes", "id=s1-2", "time"], "value": "night"}]}}
        self.assertEqual(validate(prop, {"$ref": "#/$defs/proposal"}, self.root), [])
        bad = copy.deepcopy(prop)
        bad["role"] = "producer"
        self.assertTrue(validate(bad, {"$ref": "#/$defs/proposal"}, self.root))
        rev = {"task_id": "t1", "decision": "revise", "requests": [
            {"target_role": "visual_designer", "artifact_id": "kf1", "issue": "moonlight on a moonless night",
             "required_change": "light from the horn lamp only"}]}
        self.assertEqual(validate(rev, {"$ref": "#/$defs/review"}, self.root), [])


if __name__ == "__main__":
    unittest.main()
