"""Author libraries: worlds connect to scene patterns; quotes are real; a world without links is unchanged."""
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
        for p in lib["patterns"]:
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


if __name__ == "__main__":
    unittest.main()
