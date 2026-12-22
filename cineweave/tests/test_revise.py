import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import revise as R  # noqa: E402

TEXT = "First para about the wood.\n\nSecond para where the Dwarf shot his bow at Walter.\n\nThird para, the end."


class CutPoint(unittest.TestCase):
    def test_no_fault_no_revision(self):
        self.assertEqual(R.cut_point(TEXT, {"events": ["done"], "issues": []}), (None, "no fault"))

    def test_cut_before_quoted_fault(self):
        j = {"events": ["done", "changed"], "issues": [
            {"type": "changed", "where": "event 2", "note": "He shoots: 'the Dwarf shot his bow at Walter'."}]}
        self.assertEqual(R.cut_point(TEXT, j), ("First para about the wood.", "fault"))

    def test_unquoted_missing_event_placed_by_share(self):
        j = {"events": ["done", "done", "done", "missing"], "issues": [
            {"type": "missing", "where": "event 4", "note": "No offer is made."}]}
        prefix, why = R.cut_point(TEXT, j)
        self.assertEqual(why, "fault")
        self.assertTrue(TEXT.startswith(prefix) and len(prefix) < len(TEXT))

    def test_truncated_keeps_whole_paragraphs(self):
        cut = TEXT[:-1] + " and then he"
        self.assertEqual(R.cut_point(cut, {"events": ["done"], "issues": []}),
                         ("First para about the wood.\n\nSecond para where the Dwarf shot his bow at Walter.", "truncated"))

    def test_quotes_split_at_ellipsis(self):
        self.assertEqual(R.quotes("text 'till the roof shook ... with all their shouting loud'"),
                         ["with all their shouting loud", "till the roof shook"])


if __name__ == "__main__":
    unittest.main()
