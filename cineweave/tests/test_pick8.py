import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from pick8 import choose, draft_stats, rank_key  # noqa: E402


class Pick8Test(unittest.TestCase):
    def test_serious_faults_beat_events_done(self):
        clean = draft_stats({"events": ["done", "missing"], "narration": "third"}, {"issues": []}, "third")
        messy = draft_stats({"events": ["done", "done"], "narration": "third"},
                            {"issues": [{"severity": "major"}]}, "third")
        self.assertGreater(rank_key(clean, 0), rank_key(messy, 0))

    def test_wrong_person_loses_first(self):
        wrong = draft_stats({"events": ["done"], "narration": "first"}, {"issues": []}, "third")
        right = draft_stats({"events": ["missing"], "narration": "third"},
                            {"issues": [{"severity": "major"}] * 3}, "third")
        self.assertFalse(wrong["narr_ok"])
        self.assertGreater(rank_key(right, 5), rank_key(wrong, 0))

    def test_style_picks_among_fault_free_only(self):
        def row(i, major, done, draft):
            st = draft_stats({"events": ["done"] * done + ["missing"] * (4 - done), "narration": "third"},
                             {"issues": [{"severity": "major"}] * major}, "third")
            return (rank_key(st, draft), st, {}, i)
        rows = [row("flat", 0, 4, 0), row("lively", 0, 3, 1), row("broken", 1, 4, 2), row("thin", 0, 1, 3)]
        style = {"flat": -2.0, "lively": 0.5, "broken": 3.0, "thin": 4.0}
        self.assertEqual(choose(rows, style)[3], "lively")
        self.assertEqual(choose(rows)[3], "flat")


if __name__ == "__main__":
    unittest.main()
