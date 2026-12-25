"""Test cho phần không cần model: chia đoạn lời nói, BM25, RRF, đọc ghi chú.
Chạy từ cineweave/learn:  python -m unittest discover -s tests
"""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import watch  # noqa: E402
from mem3.retrieve import BM25, rrf, tokens  # noqa: E402
from mem3.store import skill_text, slug  # noqa: E402


class TestWatch(unittest.TestCase):
    def test_mmss(self):
        self.assertEqual(watch.mmss(125.4), "02:05")
        self.assertEqual(watch.parse_time("02:05"), 125)
        self.assertEqual(watch.parse_time("1:02:05"), 3725)

    def test_chunk_breaks_on_time_and_chapter(self):
        words = [(i * 0.5, f"w{i}.") for i in range(400)]   # 200 giây, câu nào cũng kết thúc
        chunks = watch.chunk_words(words, [{"start_time": 100.0, "title": "b"}])
        self.assertTrue(all(c["t1"] - c["t0"] <= 66 for c in chunks))
        self.assertIn(100.0, [c["t0"] for c in chunks])       # ranh giới chương là ranh giới đoạn
        self.assertEqual(sum(len(c["text"].split()) for c in chunks), 400)   # không mất từ nào

    def test_words_from_json3(self):
        p = ROOT / "tests" / "_tmp.json3"
        p.write_text(json.dumps({"events": [
            {"tStartMs": 1000, "dDurationMs": 2000, "segs": [{"utf8": "hello"}, {"utf8": " world", "tOffsetMs": 500}]},
            {"tStartMs": 3000, "segs": [{"utf8": "\n"}]},
            {"tStartMs": 4000, "dDurationMs": 1000, "segs": [{"utf8": "two words"}]}]}))
        try:
            w = watch.words_from_json3(p)
        finally:
            p.unlink()
        self.assertEqual([x[1] for x in w], ["hello", "world", "two", "words"])
        self.assertAlmostEqual(w[1][0], 1.5)
        self.assertAlmostEqual(w[3][0], 4.5)


class TestRetrieveParts(unittest.TestCase):
    def test_tokens_vietnamese(self):
        self.assertEqual(tokens("Tô bóng cel-shading, phím Ctrl+Tab"), ["tô", "bóng", "cel", "shading", "phím", "ctrl", "tab"])

    def test_bm25_ranks_exact_term_first(self):
        b = BM25(["fill tool closes gaps in line art", "onion skin shows neighbouring frames", "noise modifier makes line boil"])
        s = b.scores("onion skin")
        self.assertEqual(int(np.argmax(s)), 1)
        self.assertEqual(b.scores("khong co tu nao").sum(), 0)

    def test_rrf_prefers_items_ranked_high_in_both(self):
        f = rrf([np.array([2, 0, 1]), np.array([2, 1, 0])])
        self.assertEqual(int(np.argmax(f)), 2)

    def test_slug_and_skill_text(self):
        self.assertEqual(slug("Line of Action!"), "line-of-action")
        t = skill_text({"title": "A", "steps": ["b", "c"], "params": {"k": "v"}})
        self.assertIn("k: v", t)
        self.assertIn("b c", t)


class TestNotes(unittest.TestCase):
    def test_notes_follow_schema(self):
        for p in (ROOT / "notes").glob("*.json"):
            n = json.loads(p.read_text())
            self.assertTrue(n["source"]["id"].startswith(("yt:", "doc:")), p.name)
            ts = [o["t0"] for o in n["observations"] if o.get("t0") is not None]
            self.assertEqual(ts, sorted(ts), f"{p.name}: observations phải xếp theo t0")
            for s in n["skills"]:
                self.assertTrue(s.get("name") and s.get("steps"), f"{p.name}: {s.get('name')}")
                self.assertTrue(s.get("evidence"), f"{p.name}: {s.get('name')} thiếu bằng chứng")


if __name__ == "__main__":
    unittest.main()
