"""Author libraries: worlds connect to scene patterns; quotes are real; a world without links is unchanged."""
import re
import copy
import json
import unittest
from pathlib import Path

from authormem import authors
from authormem.card import cut_card, render_card
from authormem.checks import validate
from authormem.loader import load_world, render_parts

ROOT = Path(__file__).resolve().parent.parent
LINKED = str(ROOT / "worlds" / "weaver-wending")
norm = lambda s: " ".join(s.replace("’", "'").split())


class Authors(unittest.TestCase):
    def test_every_quote_is_in_the_source_passage(self):
        lib = json.loads((ROOT / "authors/dunsany/patterns.json").read_text(encoding="utf-8"))
        rows = {}
        for l in open(ROOT / lib["source"], encoding="utf-8"):
            r = json.loads(l)
            rows[f"row {r['row']} seg {r['seg']}"] = norm(r["text"])
        for p in lib["patterns"] + lib["world_patterns"]:
            self.assertTrue(p["evidence"], p["id"])
            for e in p["evidence"]:
                self.assertIn(norm(e["quote"]), rows[e["where"]])

    def test_linked_patterns_reach_card_and_parts(self):
        w = load_world(LINKED)
        text = render_card(cut_card(w, "s1-1", allow_draft=True))
        for p in authors.linked(w):
            self.assertIn(p["text"], text)
        self.assertIn("Khuôn dựng cảnh (nối tới authors/) | world/rules.json (scene_patterns) | 3", render_parts(w))

    def test_broken_link_is_an_error(self):
        w = copy.deepcopy(load_world(LINKED))
        w["canon"]["scene_patterns"] = [{"author": "dunsany", "pattern": "nope"}]
        self.assertIn("PATTERN", {e["code"] for e in validate(w)[0]})

    def test_source_authors_own_name_is_warned(self):
        w = copy.deepcopy(load_world(LINKED))
        w["characters"][0]["name"] = "Alveric"
        self.assertIn("AUTHOR_NAME", {x["code"] for x in validate(w)[1]})
        w["canon"]["scene_patterns"] = []
        self.assertNotIn("AUTHOR_NAME", {x["code"] for x in validate(w)[1]})


    def test_dunsany_world_is_clean_and_uses_none_of_the_authors_names(self):
        w = load_world(str(ROOT / "worlds" / "naravel-sands"))
        errs, warns = validate(w)
        self.assertEqual((errs, warns), ([], []))

    def test_world_ways_only_exist_for_the_authors_own_adapter(self):
        self.assertIn("household", authors.world_menu("dunsany"))
        self.assertEqual(authors.world_menu("v5-unit"), "")


    def test_elements_can_be_drawn_and_hold_none_of_the_authors_names(self):
        e = authors.elements("dunsany")
        self.assertEqual(authors.draw("dunsany", 7), authors.draw("dunsany", 7))
        self.assertEqual(len(authors.draw("dunsany", 7)), len(e["groups"]))
        text = " ".join(o for g in e["groups"] for o in g["options"])
        self.assertEqual([n for n in authors.own_names("dunsany") if re.search(rf"\b{re.escape(n)}\b", text)], [])
        self.assertIn("Never retell", authors.elements_menu("dunsany"))


if __name__ == "__main__":
    unittest.main()
