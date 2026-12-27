"""Copy blind-reading pair folders with the held-out book's names replaced by neutral ones, the same way
in both passages of a pair, so a reader cannot recognise the book from its names.

  python3 scripts/mask_names.py SRC_DIR DST_DIR
"""
import re
import sys
from pathlib import Path

# longest first; applied with word boundaries, case-sensitive
NAMES = [
    ("Wood beyond the World", "Greywood"), ("Wood Beyond the World", "Greywood"),
    ("Langton on Holm", "Wendham on Lea"), ("Bartholomew Golden", "Hugh Hallam"), ("Golden Walter", "Osric Hallam"),
    ("Walter Golden", "Osric Hallam"), ("Arnold Penstrong", "Ivo Tregar"), ("Golden House", "Hallam House"),
    ("King's Son", "Prince"), ("King’s Son", "Prince"),
    ("Bear-country", "Hill-country"), ("Bear-folk", "Hill-folk"), ("Bears", "Hill-men"), ("Bear", "Hill-man"),
    ("Stark-wall", "Highmoor"), ("Reddings", "Greenhithe"),
    ("Walter", "Osric"), ("Bartholomew", "Hugh"), ("Goldings", "Hallams"), ("Golden", "Hallam"),
    ("Langton", "Wendham"), ("Holm", "Lea"), ("Katherine", "Margaret"), ("Arnold", "Ivo"), ("Penstrong", "Tregar"),
    ("Dwarf", "Hunchback"), ("Maid", "Damsel"), ("Mistress", "Dame"), ("Lady", "Dame"),
]
PAT = re.compile(r"\b(" + "|".join(re.escape(a) for a, _ in NAMES) + r")\b")
MAP = dict(NAMES)


def mask(text):
    return PAT.sub(lambda m: MAP[m.group(1)], text)


if __name__ == "__main__":
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    dst.mkdir(parents=True, exist_ok=True)
    for f in sorted(src.glob("*.txt")):
        (dst / f.name).write_text(mask(f.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"{len(list(dst.glob('*.txt')))} files masked into {dst}")
