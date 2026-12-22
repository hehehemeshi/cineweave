import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from authormem.loader import load_world  # noqa: E402
from authormem.train_card import KNOW_TEXT, _know_status, from_world  # noqa: E402


class KnowStatusTest(unittest.TestCase):
    def test_change_in_scene_is_english(self):
        self.assertEqual(_know_status("không biết → biết trong cảnh này"), "none>knows")
        self.assertEqual(_know_status("nghi"), "suspects")
        self.assertEqual(KNOW_TEXT["en"][_know_status("biết (bị buộc giữ kín)")], "knows but is bound to keep it secret")
        self.assertEqual(KNOW_TEXT["en"][_know_status("nghi → biết trong cảnh này")], "comes to know for sure in this scene")



class AliasTest(unittest.TestCase):
    def test_pov_who_does_not_know_sees_the_name_in_use(self):
        w = load_world(ROOT / "worlds" / "weaver-wending")
        names = lambda sid: [x["name"] for x in from_world(w, sid, allow_draft=True, length=900, lang="en")["present"]]
        self.assertIn("Wat the Pilgrim", names("s1-1"))
        self.assertNotIn("Hamond", names("s1-1"))
        self.assertIn("Hamond", names("s2-1"))          # the point of view is Hamond himself

    def test_alias_gets_an_age_word_and_relations_survive(self):
        w = load_world(ROOT / "worlds" / "weaver-wending")
        rows = {x["name"]: x.get("role") for x in from_world(w, "s1-1", allow_draft=True, length=900, lang="en")["present"]}
        self.assertTrue(rows["Wat the Pilgrim"].startswith("a young man"))
        self.assertIn("Elfled's grandmother", rows["Gunnild"])
        self.assertIn("Gunnild's granddaughter", rows["Elfled"])
        rows2 = {x["name"]: x.get("role") for x in from_world(w, "s2-1", allow_draft=True, length=900, lang="en")["present"]}
        self.assertNotIn("Gunnild", rows2["Elfled"])    # Gunnild is not on stage there


class StateTest(unittest.TestCase):
    """Tier 1: dress and wounds carried in from earlier scenes reach the role slot."""
    def test_wound_and_dress_carry_over(self):
        w = load_world(ROOT / "worlds" / "weaver-wending")
        rows = lambda sid, **kw: {x["name"]: x.get("role", "") for x in
                                  from_world(w, sid, allow_draft=True, length=900, lang="en", **kw)["present"]}
        self.assertNotIn("arrow wound", rows("s2-1")["Hamond"])     # hurt during s2-1, not before it
        self.assertIn("an arrow wound in the left arm", rows("s4-1")["Hamond"])
        self.assertIn("blind since the dawn of the weaving", rows("s4-1")["Elfled"])
        self.assertIn("in green leather", rows("s3-2")["Gaut"])
        self.assertNotIn("in green leather", rows("s3-2", state=False)["Gaut"])
        self.assertIn("in a red cloak", rows("s4-1")["Osbert of Ravenhold"])
        self.assertNotIn("lined", rows("s4-1")["Osbert of Ravenhold"])

    def test_roles_keep_training_shape(self):
        w = load_world(ROOT / "worlds" / "weaver-wending")
        for sid in ["s1-1", "s1-2", "s2-1", "s2-2", "s3-1", "s3-2", "s4-1", "s4-2"]:
            for x in from_world(w, sid, allow_draft=True, length=900, lang="en")["present"]:
                r = x.get("role", "")
                self.assertLessEqual(len(r.split()), 14, r)
                self.assertLessEqual(r.count(","), 2, r)


if __name__ == "__main__":
    unittest.main()
