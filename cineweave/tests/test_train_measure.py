"""Tests for the training card (pipeline steps 2 and 5) and the measuring tools (step 6).
The texts here are tiny and made up: they test that the code counts right, not anyone's style.
Run: python3 -m unittest discover -s tests"""
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import memory as M  # noqa: E402
from authormem import measure, train_card  # noqa: E402

WUXIA = ROOT / "worlds" / "sample-wuxia"
MEDIEVAL = ROOT / "worlds" / "sample-medieval"

GOOD = {"place": {"name": "Bến Lau"}, "present": [{"name": "Lý Tam", "pronoun": "hắn"}, {"name": "Đỗ Nhạn"}],
        "pov": "Lý Tam", "events": ["Lý Tam chờ đò.", "Đỗ Nhạn đến muộn."]}
PASSAGE = ("Chiều xuống trên Bến Lau. Tam ngồi trên mũi thuyền, chờ mãi không thấy ai.\n"
           "- Ngươi đến muộn - hắn nói - trời sắp tối rồi.\n"
           "Nhạn không đáp. Nàng chỉ cười.")


class TrainCardShape(unittest.TestCase):
    def test_good_card_passes_and_renders_in_fixed_order(self):
        self.assertEqual(train_card.check(GOOD), [])
        text = train_card.render(GOOD)
        self.assertEqual(text.splitlines()[0], "Nơi: Bến Lau")
        self.assertIn("Có mặt: Lý Tam (hắn) | Đỗ Nhạn", text)
        self.assertIn("1. Lý Tam chờ đò.", text)
        self.assertNotIn("Độ dài", text)

    def test_shape_errors(self):
        bad = {**GOOD, "wound": "x"}
        self.assertTrue(any("trường lạ" in p for p in train_card.check(bad)))
        self.assertTrue(any("events" in p for p in train_card.check({**GOOD, "events": []})))
        self.assertTrue(any("pov" in p for p in train_card.check({**GOOD, "pov": "Ai Đó"})))
        self.assertTrue(any("value" in p for p in train_card.check({**GOOD, "value": {"name": "x", "in": "?", "out": "+"}})))
        self.assertTrue(any("value" in p for p in train_card.check({**GOOD, "value": {"name": "x"}})))
        self.assertTrue(any("mood" in p for p in train_card.check({**GOOD, "mood": {"Người Lạ": {"in": "a", "out": "b"}}})))
        self.assertTrue(any("tối đa" in p for p in train_card.check({**GOOD, "events": ["a"] * 13})))
        self.assertTrue(any("length" in p for p in train_card.check(GOOD, need_length=True)))

    def test_pair_takes_length_from_the_passage_not_the_extractor(self):
        pair, probs, warns = train_card.make_pair({**GOOD, "length": 9999}, PASSAGE)
        self.assertEqual(probs, [])
        self.assertIn("Độ dài: khoảng 50 chữ", pair["input"])
        self.assertEqual(pair["output"], PASSAGE)
        self.assertEqual(warns, [])

    def test_grounding_warns_when_a_name_is_not_in_the_passage(self):
        card = {**GOOD, "present": GOOD["present"] + [{"name": "Hồ Vạn"}]}
        _, _, warns = train_card.make_pair(card, PASSAGE)
        self.assertTrue(any("Hồ Vạn" in w for w in warns))

    def test_pairs_from_jsonl_reports_each_bad_line(self):
        lines = [json.dumps({"card": GOOD, "text": PASSAGE, "source": "w1 ch3"}), "{không phải json",
                 json.dumps({"card": {"place": {"name": "x"}}, "text": "y"})]
        out = list(train_card.pairs_from_jsonl(lines))
        self.assertIsNotNone(out[0][1])
        self.assertEqual(out[0][1]["source"], "w1 ch3")
        self.assertIsNone(out[1][1])
        self.assertIsNone(out[2][1])


class TrainCardFromMemory(unittest.TestCase):
    """The card cut from memory has exactly the training shape, so the writer sees one format."""

    def test_every_scene_of_both_worlds_gives_a_valid_card(self):
        for path, draft in ((WUXIA, False), (MEDIEVAL, True)):
            w = M.load_world(path)
            for _, sc in M.scenes(w):
                card = train_card.from_world(w, sc["id"], allow_draft=draft)
                self.assertEqual(train_card.check(card), [], f"{path.name} {sc['id']}")
                self.assertLess(len(train_card.render(card).splitlines()), 30)

    def test_card_holds_no_world_facts_a_passage_cannot_show(self):
        w = M.load_world(WUXIA)
        text = json.dumps(train_card.from_world(w, "s4-3"), ensure_ascii=False)
        for word in ("want", "wound", "belief", "hard_rules", "Sợ mình trở thành"):
            self.assertNotIn(word, text)

    def test_unreviewed_memory_still_blocks_the_card(self):
        with self.assertRaises(M.CardError):
            train_card.from_world(M.load_world(MEDIEVAL), "s3-1")

    def test_cli_train_format(self):
        r = subprocess.run([sys.executable, str(ROOT / "memory.py"), "card", str(WUXIA), "s1-1", "--format", "train",
                            "--length", "800"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.startswith("Ngôi kể: ngôi thứ ba\nNơi: Vọng Nguyệt Trấn"))
        self.assertIn("Độ dài: khoảng 800 chữ", r.stdout)


class Style(unittest.TestCase):
    def test_sentences_and_words(self):
        self.assertEqual(measure.sentences("Một hai ba. Bốn năm!\nSáu… Bảy tám chín mười?"), [3, 2, 1, 4])
        self.assertEqual(measure.words("Lệnh-Hồ Xung, đi!"), ["lệnh-hồ", "xung", "đi"])

    def test_dialogue_dash_and_tag(self):
        s = measure.style(PASSAGE)
        speech, narration, tags = measure.split_speech(PASSAGE)
        self.assertEqual(measure.words(speech), "ngươi đến muộn trời sắp tối rồi".split())
        self.assertEqual(measure.words(tags), ["hắn", "nói"])
        self.assertEqual(s["tag_words"], [("nói", 1)])
        self.assertAlmostEqual(s["dialogue_share"], 7 / s["words"], places=3)
        self.assertIn("nàng", s["narrator_pronouns_per_1000"])

    def test_quotes_count_as_speech(self):
        speech, narration, tags = measure.split_speech("Hắn bảo: “Đi thôi.” Rồi quay lưng.")
        self.assertEqual(measure.words(speech), ["đi", "thôi"])
        self.assertEqual(measure.words(tags), ["hắn", "bảo"])
        self.assertIn("quay", measure.words(narration))


class Copying(unittest.TestCase):
    SRC = " ".join(f"chữ{i}" for i in range(200))

    def test_long_shared_run_is_found_with_its_place(self):
        cand = "mở đầu khác hẳn " + " ".join(f"chữ{i}" for i in range(50, 65)) + " rồi kết khác"
        c = measure.copying(cand, [("w1", self.SRC)], n=10)
        self.assertEqual(c["longest"], 15)
        self.assertEqual(c["copied_words"], 15)
        self.assertIn("w1, từ thứ 51", c["spans"][0]["source"])

    def test_short_shared_run_is_not_copying(self):
        cand = "a b c " + " ".join(f"chữ{i}" for i in range(5)) + " d e f g h i j k"
        self.assertEqual(measure.copying(cand, [("w1", self.SRC)], n=10)["copied_words"], 0)


class Delta(unittest.TestCase):
    """Two made-up 'authors' with different function-word habits; Delta must tell them apart."""

    @staticmethod
    def author(common, seed, n):
        rnd = random.Random(seed)
        filler = [f"x{i}" for i in range(400)]
        return " ".join(rnd.choice(common) if rnd.random() < 0.4 else rnd.choice(filler) for _ in range(n))

    def test_candidate_is_nearer_its_own_author(self):
        a_words, b_words = ["thì", "mà", "là", "đã"], ["những", "cũng", "lại", "rằng"]
        A = [self.author(a_words, s, 6000) for s in (1, 2)]
        B = [self.author(b_words, s, 6000) for s in (3, 4)]
        d = measure.delta(self.author(a_words, 9, 5000), {"A": A, "B": B}, mfw=50, chunk=2000)
        self.assertLess(d["to_groups"]["A"], d["to_groups"]["B"])
        self.assertEqual(d["chunks"]["A"], 6)
        self.assertFalse(d["short"])
        self.assertLessEqual(d["own_band"]["min"], d["own_band"]["max"])

    def test_short_candidate_is_flagged_and_few_chunks_refused(self):
        A = [self.author(["thì", "mà"], s, 6000) for s in (1, 2)]
        self.assertTrue(measure.delta("thì mà là", {"A": A}, mfw=20, chunk=2000)["short"])
        with self.assertRaises(ValueError):
            measure.delta("thì", {"A": ["thì mà " * 100]}, chunk=2000)

    def test_cli_compare_runs_on_files(self):
        with tempfile.TemporaryDirectory() as d:
            a1, a2, c = Path(d, "a1.txt"), Path(d, "a2.txt"), Path(d, "c.txt")
            a1.write_text(self.author(["thì", "mà"], 1, 6000), encoding="utf-8")
            a2.write_text(self.author(["thì", "mà"], 2, 6000), encoding="utf-8")
            c.write_text(PASSAGE, encoding="utf-8")
            r = subprocess.run([sys.executable, str(ROOT / "memory.py"), "compare", str(c), "--author", str(a1), str(a2),
                                "--chunk", "2000", "--mfw", "50"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("## Chép nguyên văn", r.stdout)
            self.assertIn("CHÚ Ý: bài chỉ có", r.stdout)


class EnglishStyle(unittest.TestCase):
    T = ('"You here, Moreau!" said a voice.\n'
         '"Ah, it is you," he said. "Why don\'t you speak?"\n'
         'Robin said, "Stay, my lord."\n'
         'Said Perion: "It is the memory."\n'
         'Then the king looked about the world.')

    def test_english_tags_not_speech(self):
        from authormem import measure as M
        tags = M.words(M.split_speech(self.T, "en")[2])
        self.assertEqual(tags.count("said"), 4)
        for w in ("moreau", "speak", "stay", "memory"):
            self.assertNotIn(w, tags)

    def test_english_pronouns_and_default_is_vietnamese(self):
        from authormem import measure as M
        self.assertIn("he", M.style("He went. He came back.", lang="en")["narrator_pronouns_per_1000"])
        self.assertEqual(M.style("He went. He came back.")["narrator_pronouns_per_1000"], {})


class DeltaShortFiles(unittest.TestCase):
    def test_many_short_texts_still_make_chunks(self):
        from authormem import measure as M
        a = ["the knight rode to the castle and the lady spoke " * 20] * 30     # 30 texts of 200 words
        b = ["a wizard sat in his tower reading of stars and wind " * 20] * 30
        r = M.delta(a[0], {"A": a, "B": b}, mfw=20, chunk=1000)
        self.assertEqual(r["chunks"], {"A": 6, "B": 6})


class EnglishLabels(unittest.TestCase):
    def test_english_labels(self):
        from authormem import train_card as T
        c = {"place": {"name": "Shoreby"}, "present": [{"name": "Dick"}], "events": ["He waits."], "length": 300}
        out = T.render(c, "en")
        self.assertIn("Place: Shoreby", out)
        self.assertIn("Events:", out)
        self.assertIn("Length: about 300 words", out)
        self.assertNotIn("Nơi", out)
        self.assertIn("Nơi: Shoreby", T.render(c))


if __name__ == "__main__":
    unittest.main()
