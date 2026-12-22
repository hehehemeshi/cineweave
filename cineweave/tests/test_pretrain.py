"""Pre-training fixes (research/2026-12-13-chuan-bi-truoc-train.md): corpus prep, "before", label checks."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from authormem import corpus as C, train_card as T, assemble as A
from authormem.loader import load_world

ROOT = Path(__file__).resolve().parents[1]
SENT = "The knight rode on through the dark wood and said nothing to anyone at all that day. "


class Clean(unittest.TestCase):
    def test_gutenberg_marks(self):
        t = C.clean_text("He was _very_ wood [*demented], and then\n\n\n\nhe went.")
        self.assertEqual(t, "He was very wood , and then\n\nhe went.")

    def test_trim_broken_start_and_end(self):
        t = "began to look for her. " + SENT * 5 + "And then the"
        out = C.trim_fragments(t)
        self.assertTrue(out.startswith("The knight"))
        self.assertTrue(out.endswith("day."))

    def test_unwrap_keeps_verse(self):
        prose = "\n".join(["word " * 14] * 4)
        verse = "Short line one\nShort line two"
        out = C.unwrap(prose + "\n\n" + verse)
        self.assertEqual(out.split("\n\n")[0].count("\n"), 0)
        self.assertIn("Short line one\nShort line two", out)


class BookPassages(unittest.TestCase):
    def book(self):
        head = "*** START OF THE PROJECT GUTENBERG EBOOK X ***\nTitle\n\nCONTENTS\n\nCHAPTER I. A long title of the chapter.\n\n"
        body = "".join(f"CHAPTER {r}.\n\n" + "\n\n".join([SENT * 4] * 12) + "\n\n" for r in ("I", "II", "III"))
        gloss = "GLOSSARY\n\n" + "\n".join(f"Word{i}, meaning," for i in range(200))
        return head + body + gloss + "\n*** END OF THE PROJECT GUTENBERG EBOOK X ***\nlicence text"

    def test_passages_are_prose_contiguous_and_linked(self):
        ps = C.book_passages(self.book(), target=600, low=400)
        self.assertGreaterEqual(len(ps), 3)
        joined = "\n\n".join(p["text"] for p in ps)
        for bad in ("CHAPTER", "GLOSSARY", "licence", "CONTENTS"):
            self.assertNotIn(bad, joined)
        self.assertEqual(ps[0]["before"], "")
        self.assertTrue(all(p["before"] for p in ps[1:]))
        self.assertTrue(ps[0]["text"].split()[-5:] == ps[1]["before"].split()[-5:])


class BeforeField(unittest.TestCase):
    W = " ".join(["word"] * 210)

    def test_assemble_fills_before_from_previous_segment_and_passage(self):
        text = "Alpha " + self.W + ". Now turn we unto Accolon. " + self.W + "."
        card = {"place": {"name": "x"}, "present": [{"name": "Alpha"}], "events": ["e"]}
        out = list(A.assemble({1: {"text": text, "source": "s", "before": "the end of the last part."}},
                              [{"row": 1, "segments": [{"start": None, "card": card},
                                                       {"start": "Now turn we unto Accolon", "card": card}]}]))
        lines = out[0][1]
        self.assertEqual(lines[0]["card"]["before"], "the end of the last part.")
        self.assertTrue(lines[1]["card"]["before"].endswith("word word."))

    def test_render_and_check(self):
        c = {"before": "he shut the door.", "place": {"name": "x"}, "present": [{"name": "A"}], "events": ["e"]}
        self.assertEqual(T.check(c), [])
        self.assertTrue(T.render(c, "en").startswith("Previous text ends: …he shut the door."))
        self.assertTrue(T.check({**c, "before": 3}))

    def test_memory_card_carries_previous_draft(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            w = tmp / "w"
            shutil.copytree(ROOT / "worlds" / "sample-wuxia", w)
            (w / "drafts").mkdir(exist_ok=True)
            world = load_world(str(w))
            from authormem.loader import telling_order
            told = telling_order(world)
            prev, cur = told[2][1]["id"], told[3][1]["id"]
            (w / "drafts" / f"{prev}.txt").write_text("xa xa " * 100 + "cuối cùng hắn bước ra.", encoding="utf-8")
            card = T.from_world(load_world(str(w)), cur, allow_draft=True)
            self.assertTrue(card["before"].endswith("cuối cùng hắn bước ra."))
            self.assertLessEqual(len(card["before"].split()), T.BEFORE_WORDS)
        finally:
            shutil.rmtree(tmp)


class LabelChecks(unittest.TestCase):
    def test_outside_knowledge_warning(self):
        c = {"place": {"name": "the hall"}, "present": [{"name": "Robin"}],
             "events": ["Robin sees the people of Benwick arrive."]}
        w = T.grounding(c, "Robin sat in the hall and saw the people arrive.")
        self.assertTrue(any("Benwick" in x for x in w))
        c["events"] = ["Then Robin sees the people arrive."]       # sentence-initial words are not names
        self.assertFalse(any("ngoài đoạn" in x for x in T.grounding(c, "Robin sat in the hall and saw the people arrive.")))

    def test_memory_card_shape_matches_training(self):
        world = load_world(str(ROOT / "worlds" / "sample-medieval"))
        c = T.from_world(world, "s3-1", allow_draft=True, length=900, lang="en")
        # roles stay inside the training shape (<= 2 commas, <= 14 words; see ROLE_MAX_*)
        self.assertTrue(all(x.get("role", "").count(",") <= 2 and len(x.get("role", "").split()) <= 14
                            for x in c["present"]))
        self.assertTrue(all(any(k in line for k in (" knows: ", " suspects: ", " does not know: ")) for line in c["known"]))
        self.assertLess(T.density(c), T.MIN_DENSITY)                # 2 events for 900 words: the CLI warns
        self.assertIn("Who knows what:", T.render(c, "en"))


class RehearsalData(unittest.TestCase):
    def test_manifest_has_no_leak_and_val_is_separate(self):
        d = ROOT / "data" / "rehearsal-morris"
        m = json.loads((d / "manifest.json").read_text())
        self.assertEqual(m["leakage_10gram_share"], 0.0)
        tr = {json.loads(l)["output"][:200] for l in (d / "train_pairs.jsonl").read_text().splitlines()}
        va = {json.loads(l)["output"][:200] for l in (d / "val_pairs.jsonl").read_text().splitlines()}
        self.assertFalse(tr & va)


if __name__ == "__main__":
    unittest.main()


class Narration(unittest.TestCase):
    def test_field_checked_and_rendered_first(self):
        c = {"narration": "third", "place": {"name": "x"}, "present": [{"name": "A"}], "events": ["e"]}
        self.assertEqual(T.check(c), [])
        self.assertTrue(T.render(c, "en").startswith("Narration: third person"))
        self.assertTrue(T.check({**c, "narration": "second"}))

    def test_memory_card_defaults_to_third(self):
        world = load_world(str(ROOT / "worlds" / "sample-medieval"))
        self.assertEqual(T.from_world(world, "s3-1", allow_draft=True, lang="en")["narration"], "third")
        self.assertEqual(T.from_world(world, "s3-1", allow_draft=True, lang="en", narration="first")["narration"], "first")
