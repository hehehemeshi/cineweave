import unittest
from authormem import assemble as A

W = " ".join(["word"] * 210)


class Split(unittest.TestCase):
    def test_one_segment(self):
        segs, probs = A.split_passage("Alpha " + W, [])
        self.assertEqual(probs, [])
        self.assertEqual(len(segs), 1)

    def test_split_at_exact_start(self):
        text = "Alpha " + W + " Now turn we unto Accolon. " + W
        segs, probs = A.split_passage(text, ["Now turn we unto Accolon"])
        self.assertEqual(probs, [])
        self.assertTrue(segs[1].startswith("Now turn we unto Accolon"))
        self.assertEqual("".join(s.replace(" ", "") for s in segs), text.replace(" ", ""))   # no text lost

    def test_start_not_found_or_repeated(self):
        self.assertTrue(A.split_passage("Alpha " + W, ["Missing words here"])[1])
        self.assertTrue(A.split_passage("x " + W + " x " + W, ["x"])[1])

    def test_short_segment_rejected(self):
        segs, probs = A.split_passage("Alpha " + W + " Then a short end.", ["Then a short end."])
        self.assertTrue(any("tối thiểu" in p for p in probs))

    def test_first_segment_must_have_null_start(self):
        out = list(A.assemble({1: {"text": W, "source": "s"}}, [{"row": 1, "segments": [{"start": "word", "card": {}}]}]))
        self.assertTrue(out[0][2])

    def test_skip_gives_no_lines_and_no_error(self):
        out = list(A.assemble({1: {"text": W, "source": "s"}}, [{"row": 1, "skip": "scenery only"}]))
        self.assertEqual(out, [(1, [], [])])


if __name__ == "__main__":
    unittest.main()
