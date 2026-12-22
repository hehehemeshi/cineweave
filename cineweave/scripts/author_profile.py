"""Draft an author profile (authors/<code>/profile.json) from a labelled set, in the item shape of
docs/nguon-thiet-ke/2026-12-12-dac-ta-ho-so-tac-gia.md section 2. Only countable items and the author's own
names are written; every item is "draft" until a person reviews it. Standard library only.

  python3 scripts/author_profile.py dunsany "Lord Dunsany" data/dunsany-books/cards_with_text.jsonl \\
      --contrast "William Morris" data/rehearsal-morris/train_pairs.jsonl --out authors/dunsany/profile.json
"""
import argparse
import collections
import json
import re
from pathlib import Path

SPEECH = re.compile(r'"[^"]*"|“[^”]*”')
NOT_NAMES = set("the of and mr mrs miss don dona king queen captain lieutenant messrs old bad god lord lady sir prince "
                "land inn castle street square valley house room where man goeth world end north no shadow bloody".split())


def texts_of(path):
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    return rows, [r.get("text") or r["output"] for r in rows]


def measures(texts):
    words = sum(len(t.split()) for t in texts)
    sents = [s for t in texts for s in re.split(r"(?<=[.!?])\s+", t) if s.strip()]
    narr = [SPEECH.sub(" ", t) for t in texts]
    per1k = lambda pat, src: round(1000 * sum(len(re.findall(pat, t)) for t in src) / words, 2)
    return {"words": words,
            "sentence_words_mean": round(words / len(sents), 1),
            "dialogue_share": round(sum(len(" ".join(SPEECH.findall(t)).split()) for t in texts) / words, 2),
            "thou_per_1000": per1k(r"\b(thou|thee|thy|thine)\b", texts),
            "yea_nay_per_1000": per1k(r"\b([Yy]ea|[Nn]ay)\b", texts),
            "narrator_I_per_1000": per1k(r"\bI\b", narr)}


def quotes(rows, pat, n=3):
    out, seen = [], set()
    for r in rows:
        book = r["source"].split("--")[-1].strip()
        if book in seen:
            continue
        for s in re.split(r"(?<=[.!?])\s+", SPEECH.sub(" ", r["text"])):
            if re.search(pat, s) and len(s.split()) <= 60:
                out.append({"work": book, "where": f"row {r['row']} seg {r['seg']}", "quote": " ".join(s.split())})
                seen.add(book)
                break
        if len(out) == n:
            break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("code")
    ap.add_argument("author")
    ap.add_argument("cards")
    ap.add_argument("--contrast", nargs=2, metavar=("AUTHOR", "PAIRS"), required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows, texts = texts_of(a.cards)
    m, c = measures(texts), measures(texts_of(a.contrast[1])[1])
    books = collections.Counter(r["source"].split("--")[-1].strip() for r in rows)
    names = collections.Counter()
    for r in rows:
        for label in [x["name"] for x in r["card"]["present"]] + [r["card"].get("place", {}).get("name", "")]:
            if label[:1].isupper():
                for w in re.findall(r"[A-Za-zÀ-ÿ-]+", label.replace("'s", "")):
                    if w[:1].isupper() and len(w) >= 3 and w.lower() not in NOT_NAMES:
                        names[w] += 1

    def item(id_, kind, text, name, per, ev=None):
        d = {"id": id_, "kind": kind, "text": text, "layer": "unsure",
             "measure": {"name": name, "value": m[name], "per": per},
             "contrast": f"{a.contrast[0]}: {c[name]} ({a.contrast[1]})", "status": "draft"}
        if ev:
            d["evidence"] = ev
        return d

    prof = {"author": a.code, "name": a.author, "lang": "en", "status": "draft",
            "note": "Machine-measured draft. layer is 'unsure' everywhere: one contrast author is not enough to call an "
                    "item the author's own (spec section 4). authormem/authors.py reads only the names.",
            "corpus": {"source": a.cards, "passages": len(rows), "words": m["words"], "works": dict(books)},
            "narrative": [
                item("nar.sentence_length", "narrative", "Mean sentence length in words", "sentence_words_mean", "sentence"),
                item("nar.dialogue_share", "narrative", "Share of words inside quoted speech", "dialogue_share", "word"),
                item("nar.thou", "narrative", "thou/thee/thy/thine per 1000 words", "thou_per_1000", "1000 words"),
                item("nar.yea_nay", "narrative", "yea/nay per 1000 words", "yea_nay_per_1000", "1000 words"),
                item("nar.narrator_I", "narrative", "Narrator says 'I' outside speech, per 1000 words",
                     "narrator_I_per_1000", "1000 words", quotes(rows, r"\bI\b")),
                {"id": "nar.reader_address", "kind": "narrative", "text": "The narrator speaks to the reader directly",
                 "layer": "unsure", "evidence": quotes(rows, r"\breader\b"), "status": "draft"},
            ],
            "naming": {"id": "nam.own_names", "kind": "naming", "layer": "author", "status": "draft",
                       "text": "Names of this author's own people and places: banned in any world written in this voice, "
                               "so the writer does not retell the source books. Add them to world/rules.json naming.banned_names.",
                       "banned_names": sorted(names, key=lambda w: (-names[w], w))}}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    json.dump(prof, open(a.out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(json.dumps({k: (m[k], c[k]) for k in m}, indent=1))
    print(len(prof["naming"]["banned_names"]), "banned names; first:", prof["naming"]["banned_names"][:25])
    for it in prof["narrative"][-2:]:
        print(it["id"], len(it.get("evidence", [])), "quotes")


if __name__ == "__main__":
    main()
