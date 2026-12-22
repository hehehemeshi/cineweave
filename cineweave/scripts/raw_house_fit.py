"""Build the stage-1 raw file of a second author from all_chunks.jsonl files, keeping only chunks that fit
the house worlds: not from a held-out book, no modern setting, no gods tales (the rules of
filter_house_fit.py), and no narrator who says "I" as a habit (more than 3 "I" per 1000 words outside
speech). Run clean_raw.py on the result afterwards. Standard library only.

  python3 scripts/raw_house_fit.py OUT.txt --hold "Book Title" CHUNKS.jsonl [CHUNKS.jsonl ...]
"""
import argparse
import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from filter_house_fit import GODS, MODERN  # noqa: E402

SPEECH = re.compile(r'"[^"]*"|“[^”]*”')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("chunks", nargs="+")
    ap.add_argument("--hold", action="append", default=[])
    a = ap.parse_args()
    keep, why = [], collections.Counter()
    for path in a.chunks:
        for l in open(path, encoding="utf-8"):
            if not l.strip():
                continue
            c = json.loads(l)
            t = c["text"]
            if c.get("dup"):
                why["duplicate"] += 1
            elif any(h in c["book"] for h in a.hold):
                why["held-out book"] += 1
            elif MODERN.search(t):
                why["modern"] += 1
            elif GODS.search(t):
                why["gods"] += 1
            elif 1000 * len(re.findall(r"\bI\b", SPEECH.sub(" ", t))) > 3 * len(t.split()):
                why["narrator I"] += 1
            else:
                keep.append(c)
    Path(a.out).write_text("\n\n".join(c["text"] for c in keep) + "\n", encoding="utf-8")
    print(f"kept {len(keep)} chunks, {sum(len(c['text'].split()) for c in keep)} words")
    print("kept by book:", dict(collections.Counter(c["book"] for c in keep)))
    print("dropped:", dict(why))


if __name__ == "__main__":
    main()
