"""Keep only the card/passage rows of a second author that fit the house worlds (worlds/*/world/rules.json):
third-person narration, no modern-day setting, no pantheon of gods. Standard library only.

  python3 scripts/filter_house_fit.py IN_cards_with_text.jsonl OUT.jsonl [--report FILE]

A row is dropped when its card's narration is not "third", or its text has a modern-setting word, or a
word of the gods-and-prophets tales. The report lists every dropped row with the reason, per book.
"""
import argparse
import collections
import json
import re

MODERN = re.compile(r"\b(London|taxi|motor|telephone|railway|train|club|policeman|newspaper|America|New York|Piccadilly|"
                    r"omnibus|electric|revolver|rifle|gun|whiskey|cigarette|hotel)\b")
GODS = re.compile(r"\b(gods|Pegana|prophets?|idol)\b")


def reason(row):
    if row["card"].get("narration") != "third":
        return "narration " + str(row["card"].get("narration"))
    m = MODERN.search(row["text"])
    if m:
        return "modern: " + m.group(1)
    m = GODS.search(row["text"])
    if m:
        return "gods: " + m.group(1)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--report")
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(a.src, encoding="utf-8") if l.strip()]
    kept, dropped = [], []
    for r in rows:
        why = reason(r)
        (dropped if why else kept).append((r, why))
    with open(a.out, "w", encoding="utf-8") as f:
        for r, _ in kept:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    book = lambda r: r["source"].split("--")[-1].strip()
    rep = {"in": len(rows), "kept": len(kept),
           "kept_by_book": dict(collections.Counter(book(r) for r, _ in kept)),
           "dropped_by_book": dict(collections.Counter(book(r) for r, _ in dropped)),
           "dropped": [{"row": r["row"], "seg": r["seg"], "book": book(r), "why": why} for r, why in dropped]}
    if a.report:
        json.dump(rep, open(a.report, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"{len(rows)} rows in, {len(kept)} kept, {len(dropped)} dropped")
    print("kept:", rep["kept_by_book"])


if __name__ == "__main__":
    main()
