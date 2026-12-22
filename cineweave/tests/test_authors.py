"""Author libraries: worlds connect to scene patterns; quotes are real; a world without links is unchanged."""
import re
import copy
import json
import unittest
from pathlib import Path

from authormem import authors, craft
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


    def test_every_library_is_whole(self):
        for f in sorted(authors.AUTHORS.glob("*/patterns.json")):
            ps = json.loads(f.read_text(encoding="utf-8"))["patterns"]
            self.assertEqual(len({p["id"] for p in ps}), len(ps))
            for p in ps:
                self.assertTrue(p["name"] and p["text"] and p["use_when"] and p["limit"], p["id"])
                self.assertTrue(p["evidence"] and all(len(e["quote"]) >= 15 for e in p["evidence"]), p["id"])

    def test_an_authors_memory_stays_the_authors_own(self):
        self.assertNotIn("morris /", authors.menu("dunsany"))
        self.assertNotIn("dunsany /", authors.menu("morris"))
        for p in authors.library("dunsany").values():     # nothing but Dunsany's own books, each habit shown twice
            self.assertTrue(all(e["where"].startswith("row ") for e in p["evidence"]), p["id"])
            self.assertGreaterEqual(len(p["evidence"]), 2, p["id"])
        w = copy.deepcopy(load_world(LINKED))
        w["canon"]["scene_patterns"] = [{"author": "dunsany", "pattern": "far_sound"}]
        self.assertNotIn("AUTHOR_MIX", {x["code"] for x in validate(w)[1]})
        w["canon"]["scene_patterns"].append({"author": "morris", "pattern": "silence_answers"})
        self.assertIn("AUTHOR_MIX", {x["code"] for x in validate(w)[1]})

    def test_chains_follow_the_order_of_the_authors_text(self):
        lib = json.loads((ROOT / "authors/dunsany/patterns.json").read_text(encoding="utf-8"))
        rows = {f"row {r['row']} seg {r['seg']}": norm(r["text"])
                for r in map(json.loads, open(ROOT / lib["source"], encoding="utf-8"))}
        at = lambda pid, where: min(rows[where].find(norm(e["quote"]))
                                    for e in authors.library("dunsany")[pid]["evidence"] if e["where"] == where)
        for c in lib["chains"]:
            self.assertLess(at(c["from"], c["where"]), at(c["to"], c["where"]), c)
            self.assertIn(f"{c['from']} -> {c['to']}", authors.menu("dunsany"))

    def test_a_pattern_without_its_ground_is_warned(self):
        w = copy.deepcopy(load_world(LINKED))
        self.assertEqual(authors.unmet(w), [])
        w["canon"]["scene_patterns"] = [{"author": "dunsany", "pattern": p} for p in authors.library("dunsany")]
        w["canon"].update(items=[], secrets=[], factions=[], power={"skills": []})
        for c in w["characters"]:
            c.pop("speaks", None)
        for sc in authors._scenes(w):
            sc.pop("time", None), sc.pop("light", None)
        self.assertEqual({n for _, n in authors.unmet(w)} | {"months_pass"}, set(authors.NEEDS))
        w = copy.deepcopy(load_world(LINKED))
        w["journey"]["complete"] = True
        w["canon"]["scene_patterns"] = [{"author": "dunsany", "pattern": "strange_by_degrees"}]
        self.assertIn("PATTERN_NEEDS", {x["code"] for x in validate(w)[1]})

    def test_craft_report_names_what_is_thin(self):
        w = load_world(str(ROOT / "worlds" / "sample-medieval"))
        before = craft.measures(w)
        self.assertEqual(set(before), {c["measure"] for c in craft.choices() if c["measure"]})
        for sc in (s for st in w["journey"]["stages"] for s in st["scenes"]):
            sc["thread"], sc["place"] = "one", "p_one"
        after = craft.measures(w)
        self.assertTrue(after["threads"][0] and after["places"][0])
        self.assertIn("MỎNG", craft.report(w))


if __name__ == "__main__":
    unittest.main()
