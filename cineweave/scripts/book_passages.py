"""Cut whole Project Gutenberg books into passages for card extraction, and write the raw text for stage 1.
Standard library only. Run with python3 -I.

  python3 -I scripts/book_passages.py OUT_DIR --book "Title" pg169.txt --book "Title 2" pg234.txt ... \
      --author "William Morris" --avoid data/gutenberg3-medieval/cards_with_text.jsonl --per-book 25

Writes into OUT_DIR:
  passages.jsonl    {"row", "source", "text"}  the sampled passages (row numbers start at --row0)
  all_chunks.jsonl  every prose chunk of every book, with its book (for the raw file and leak checks)
  raw_books.txt     all chapters of all books as plain text, verse kept with its line breaks
  report.json       counts per book

Rules:
  - The Gutenberg header and licence are cut at the START/END markers.
  - The body starts at the first chapter heading followed by a prose paragraph (skips the contents list).
  - Chunks never cross a chapter heading; they are cut at paragraph ends near --words words.
  - A chunk with verse (short broken lines) is never sampled as a passage, but stays in the raw text.
  - A chunk that shares any 10-word run with a passage in --avoid is never sampled (no duplicates of
    passages that already have cards).
"""
import argparse
import json
import random
import re
from pathlib import Path

HEAD = re.compile(r"^(CHAPTER|Chapter|BOOK|Book|PART|Part)\b[\s\dIVXLC.\-—:]*")


def body(raw):
    s = raw.find("*** START OF")
    e = raw.find("*** END OF")
    raw = raw[raw.index("\n", s) + 1 if s >= 0 else 0: e if e >= 0 else len(raw)]
    paras = [p for p in re.split(r"\n\s*\n", raw.replace("\r", "")) if p.strip()]
    out = []
    for p in paras:
        lines = [l.rstrip() for l in p.strip("\n").split("\n")]
        words = len(p.split())
        is_head = words <= 25 and (HEAD.match(lines[0].strip()) is not None
                                   or (p.strip().upper() == p.strip() and words <= 15))
        verse = len(lines) >= 3 and sum(len(l.strip()) for l in lines) / len(lines) < 52
        if is_head:
            out.append(("head", p.strip()))
        elif verse:
            out.append(("verse", "\n".join(l.strip() for l in lines)))
        else:
            out.append(("prose", " ".join(l.strip() for l in lines)))
    # skip front matter and the contents list: start at the first heading followed by prose of 40+ words
    # (a chapter title may sit on its own line between the heading and the prose)
    for i, (k, t) in enumerate(out):
        if k == "prose" and len(t.split()) >= 40:
            heads = [j for j in range(max(0, i - 3), i) if out[j][0] == "head"]
            if heads and all(len(x[1].split()) <= 25 for x in out[heads[0]:i]):
                return out[heads[0]:]
    return out


def chunks(paras, target):
    cur, n, out = [], 0, []
    for k, t in paras + [("head", "")]:
        if k == "head":
            if cur:
                out.append(cur)
            cur, n = [], 0
            continue
        cur.append((k, t))
        n += len(t.split())
        if n >= target:
            out.append(cur)
            cur, n = [], 0
    return [c for c in out if sum(len(t.split()) for _, t in c) >= 400]


def grams(text, n=10):
    w = re.findall(r"[a-z]+", text.lower())
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--book", nargs=2, action="append", metavar=("TITLE", "FILE"), required=True)
    ap.add_argument("--author", required=True)
    ap.add_argument("--avoid", help="jsonl with a 'text' field: passages already carded")
    ap.add_argument("--per-book", type=int, default=25)
    ap.add_argument("--words", type=int, default=900)
    ap.add_argument("--row0", type=int, default=5000)
    ap.add_argument("--seed", type=int, default=29)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    avoid = set()
    if a.avoid:
        for l in open(a.avoid, encoding="utf-8"):
            if l.strip():
                avoid |= grams(json.loads(l)["text"])
    rnd = random.Random(a.seed)
    row, report, raw_parts = a.row0, {}, []
    with open(out / "passages.jsonl", "w", encoding="utf-8") as fp, \
            open(out / "all_chunks.jsonl", "w", encoding="utf-8") as fa:
        for title, f in a.book:
            source = f"[FANTASY] {a.author} -- {title}"
            paras = body(Path(f).read_text(encoding="utf-8", errors="replace"))
            raw_parts.append("\n\n".join(t for k, t in paras if k != "head"))
            cs = chunks(paras, a.words)
            prose = []
            for i, c in enumerate(cs):
                text = "\n\n".join(t for _, t in c)
                has_verse = any(k == "verse" for k, _ in c)
                dup = bool(grams(text) & avoid)
                fa.write(json.dumps({"book": title, "i": i, "verse": has_verse, "dup": dup, "text": text},
                                    ensure_ascii=False) + "\n")
                if not has_verse and not dup:
                    prose.append(text)
            pick = sorted(rnd.sample(range(len(prose)), min(a.per_book, len(prose))))
            for i in pick:
                fp.write(json.dumps({"row": row, "source": source, "text": prose[i]}, ensure_ascii=False) + "\n")
                row += 1
            report[title] = {"chunks": len(cs), "prose_free": len(prose), "picked": len(pick),
                             "words": sum(len(t.split()) for k, t in paras if k != "head")}
    (out / "raw_books.txt").write_text("\n\n\n".join(raw_parts) + "\n", encoding="utf-8")
    (out / "report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
