import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from pick_context import drafts, order, pack, tally, write_tale  # noqa: E402


def make_run(d):
    """Two rounds: tale1 has s1-1, s1-2, s2-1; tale2 has two more s1-2 drafts."""
    rounds = {"tale1": {"a1": ("s1-1|t0.80", "open"), "a2": ("s1-2|t0.80", "old bridge"), "a3": ("s2-1|t0.80", "wood")},
              "tale2": {"b1": ("s1-2|t0.65", "new bridge"), "b2": ("s1-2|t0.80", "other bridge")}}
    for r, ds in rounds.items():
        key, out = {}, []
        for k, (did, (sid, text)) in enumerate(ds.items()):
            key[did] = {"id": sid, "k": k}
            out.append({"id": sid, "k": k, "text": text})
        json.dump(key, open(f"{d}/{r}_KEY.json", "w"))
        with open(f"{d}/{r}_out.jsonl", "w") as f:
            for x in out:
                f.write(json.dumps(x) + "\n")


class PickContextTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        make_run(self.d)
        self.tale = {"s1-1": "a1", "s1-2": "b1", "s2-1": "a3"}

    def tearDown(self):
        self.tmp.cleanup()

    def test_drafts_span_rounds(self):
        d = drafts(self.d)
        self.assertEqual(d["a2"], {"scene": "s1-2", "text": "old bridge"})
        self.assertEqual(d["b2"]["text"], "other bridge")
        self.assertEqual(order({"s2-1": 0, "s10-1": 0, "s1-2": 0}), ["s1-2", "s2-1", "s10-1"])

    def test_pack_puts_candidates_between_chosen_neighbours_blind(self):
        out = f"{self.d}/ctx.jsonl"
        items, key = pack(self.d, None, self.tale, {"s1-2": ["b1", "a2", "b2"], "s2-1": ["a3"]}, out,
                          sheet=lambda sc: "facts " + sc)
        self.assertEqual(len(items), 1)  # a single candidate needs no choice
        it = items[0]
        self.assertEqual((it["before"], it["after"], it["facts"]), ("open", "wood", "facts s1-2"))
        self.assertEqual(sorted(c["text"] for c in it["candidates"]), ["new bridge", "old bridge", "other bridge"])
        self.assertNotIn("b1", json.dumps(it))  # draft ids never reach the judge
        self.assertEqual(json.load(open(f"{self.d}/ctx_KEY.json")), key)
        self.assertEqual(key["s1-2"]["rank"], ["b1", "a2", "b2"])

    def test_tally_fewest_in_place_majors_then_votes_then_rank(self):
        key = {"s1-2": {"cid": {"A": "b1", "B": "a2", "C": "b2"}, "rank": ["b1", "a2", "b2"]}}
        maj = {"severity": "major"}
        j1 = [{"id": "s1-2", "best": "B", "candidates": [{"cid": "A", "issues": [maj, maj]},
                                                        {"cid": "B", "issues": []}, {"cid": "C", "issues": []}]}]
        j2 = [{"id": "s1-2", "best": "C", "candidates": [{"cid": "A", "issues": []},
                                                        {"cid": "B", "issues": []}, {"cid": "C", "issues": [maj]}]}]
        best, rows = tally(key, [j1, j2])["s1-2"]
        self.assertEqual(best, "a2")  # the per-scene favourite b1 loses on seams
        self.assertEqual(rows[0], ("a2", 0.0, 1))
        j3 = [{"id": "s1-2", "best": "C", "candidates": [{"cid": c, "issues": []} for c in "ABC"]}]
        self.assertEqual(tally(key, [j3])["s1-2"][0], "b2")  # tie on majors: the vote decides
        j4 = [{"id": "s1-2", "candidates": [{"cid": c, "issues": []} for c in "ABC"]}]
        self.assertEqual(tally(key, [j4])["s1-2"][0], "b1")  # no vote: the per-scene rank decides

    def test_write_tale_groups_scenes_by_chapter(self):
        out = f"{self.d}/t.md"
        write_tale(self.d, self.tale, out, "note")
        md = Path(out).read_text()
        self.assertIn("## Chapter 1. The Pilgrim at the Loom\nopen\n\n* * *\n\nnew bridge", md)
        self.assertIn("## Chapter 2. Mirkhollow\nwood", md)


if __name__ == "__main__":
    unittest.main()
