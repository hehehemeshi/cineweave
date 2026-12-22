"""Check every quote in authors/*/patterns.json that names a Project Gutenberg book, word for word.
Needs the network; books are kept in the folder given.   python3 scripts/check_quotes.py /tmp/books"""
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUOTES = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "_": ""})


def norm(s):
    return re.sub(r"\s+", " ", s.translate(QUOTES))


def main(folder):
    folder, books, n, bad = Path(folder), {}, 0, []
    folder.mkdir(parents=True, exist_ok=True)
    for f in sorted((ROOT / "authors").glob("*/patterns.json")):
        for p in json.loads(f.read_text(encoding="utf-8"))["patterns"]:
            for e in p["evidence"]:
                m = re.fullmatch(r"Gutenberg (\d+)", e["where"])
                if not m:
                    continue
                i, path = m[1], folder / f"{m[1]}.txt"
                if not path.exists():
                    with urllib.request.urlopen(f"https://www.gutenberg.org/cache/epub/{i}/pg{i}.txt", timeout=60) as r:
                        path.write_bytes(r.read())
                books.setdefault(i, norm(path.read_text(encoding="utf-8", errors="ignore")))
                n += 1
                if len(e["quote"]) < 15 or norm(e["quote"]) not in books[i]:
                    bad.append(f"{f.parent.name}/{p['id']}: {e['quote'][:60]!r} not in {i}")
    print(f"{n} quotes, {len(books)} books, {len(bad)} wrong", *bad, sep="\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
