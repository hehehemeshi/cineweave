import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import discriminate as d  # noqa: E402


def gen(words, rnd, n=600):
    out = []
    for i in range(n):
        out.append(rnd.choice(words))
        if i % 12 == 11:
            out[-1] += "."
    return " ".join(out)


class DiscriminateTest(unittest.TestCase):
    def test_separates_different_styles_and_not_same(self):
        rnd = random.Random(1)
        a = ["and", "the", "thou", "of", "him", "said", "then"]
        b = ["you", "a", "was", "it", "the", "she", "very"]
        vocab = sorted(set(a + b))
        real = {f"c{i}": gen(a, rnd) for i in range(5)}
        other = {f"c{i}": gen(b, rnd) for i in range(5)}
        same = {f"c{i}": gen(a, rnd) for i in range(5)}
        self.assertGreater(d.cross_validate(real, other, vocab, 100)["accuracy"], 0.9)
        self.assertLess(d.cross_validate(real, same, vocab, 100)["accuracy"], 0.8)

    def test_common_words_drop_names(self):
        text = "Walter went and Walter saw the wood and the Maid. " * 5
        self.assertNotIn("walter", d.common_words(text, 5))
        self.assertIn("and", d.common_words(text, 5))


if __name__ == "__main__":
    unittest.main()
