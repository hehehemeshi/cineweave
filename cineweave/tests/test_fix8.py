import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from fix8 import fault_paragraph, note_quotes, serious_notes  # noqa: E402


class Fix8Test(unittest.TestCase):
    def test_earliest_quoted_paragraph(self):
        text = "First calm paragraph here.\n\nThen he bent the bow that he had not.\n\nLast one, the dead man spoke aloud."
        notes = ["Later: 'the dead man spoke aloud' after his death.", "He has no bow but 'he bent the bow that he had not'."]
        self.assertEqual(fault_paragraph(text, notes), 1)
        self.assertIsNone(fault_paragraph(text, ["'nothing like this sentence here'"]))

    def test_possessive_does_not_break_quote(self):
        note = "Osric's own ship is towed out: 'the little one was towing the big one' as if unknown."
        self.assertEqual(note_quotes(note), ["the little one was towing the big one"])

    def test_only_serious_notes(self):
        fid = {"issues": [{"type": "missing", "note": "a"}, {"type": "invented", "note": "b"}]}
        coh = {"issues": [{"severity": "minor", "note": "c"}, {"severity": "major", "note": "d"}]}
        self.assertEqual(sorted(serious_notes(fid, coh)), ["b", "d"])


if __name__ == "__main__":
    unittest.main()
