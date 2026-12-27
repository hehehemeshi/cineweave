"""Make the stage-1 raw file safe: drop every paragraph that shares a 10-word run with the validation
passages or the held-out reference, so neither the validation loss nor the final test has been read.
Standard library only.

  python3 -I scripts/clean_raw.py data/morris-books/raw_books.txt data/rehearsal-morris --out data/rehearsal-morris/raw_author.txt
"""
import argparse
import hashlib
import json
import re
from pathlib import Path


def grams(text, n=10):
    w = re.findall(r"[a-z]+", text.lower())
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw")
    ap.add_argument("rehearsal")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    reh = Path(a.rehearsal)
    banned = set()
    for l in open(reh / "val_pairs.jsonl", encoding="utf-8"):
        if l.strip():
            banned |= grams(json.loads(l)["output"])
    for l in open(reh / "heldout_reference.jsonl", encoding="utf-8"):
        if l.strip():
            banned |= grams(json.loads(l)["text"])
    paras = Path(a.raw).read_text(encoding="utf-8").split("\n\n")
    keep = [p for p in paras if not (grams(p) & banned)]
    text = "\n\n".join(keep)
    Path(a.out).write_text(text, encoding="utf-8")
    left = grams(text) & banned
    m_path = reh / "manifest.json"
    m = json.loads(m_path.read_text())
    m["raw"] = {"source": a.raw, "paragraphs_kept": len(keep), "paragraphs_dropped": len(paras) - len(keep),
                "words": len(text.split()), "leak_10grams_left": len(left),
                "sha256_16": hashlib.sha256(Path(a.out).read_bytes()).hexdigest()[:16]}
    m_path.write_text(json.dumps(m, indent=1, ensure_ascii=False))
    print(json.dumps(m["raw"], indent=1))


if __name__ == "__main__":
    main()
