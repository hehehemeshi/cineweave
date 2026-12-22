"""Apply an independent card review to cards_with_text.jsonl (writes a new file; the original is kept).

  python3 scripts/apply_review.py CARDS.jsonl KEY.json REVIEW1.jsonl [REVIEW2.jsonl ...] --out CARDS_reviewed.jsonl

KEY maps review ids to card ids. A review line is {"id", "verdict": ok|fix|drop, "problems", "fixed_card"}.
Fixed cards are checked with train_card.check(); a fix that fails the check is not applied and is reported.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from authormem import train_card as T  # noqa: E402


def main(argv):
    i = argv.index("--out")
    cards_p, key_p, reviews, out = argv[0], argv[1], argv[2:i], argv[i + 1]
    key = json.load(open(key_p))
    rev = {}
    for p in reviews:
        for l in open(p, encoding="utf-8"):
            if l.strip():
                r = json.loads(l)
                rev[key[r["id"]]] = r
    n = {"ok": 0, "fix": 0, "drop": 0, "fix_rejected": 0, "not_reviewed": 0}
    with open(out, "w", encoding="utf-8") as f:
        for l in open(cards_p, encoding="utf-8"):
            x = json.loads(l)
            cid = f"{x['row']}:{x['seg']}"
            r = rev.get(cid)
            if r is None:
                n["not_reviewed"] += 1
            elif r["verdict"] == "drop":
                n["drop"] += 1
                continue
            elif r["verdict"] == "fix":
                fc = dict(r.get("fixed_card") or {})
                if x["card"].get("before"):
                    fc["before"] = x["card"]["before"]          # filled by code, never by the reviewer
                fc.pop("length", None) if "length" not in x["card"] else fc.__setitem__("length", x["card"]["length"])
                errs = T.check(fc)
                if errs:
                    n["fix_rejected"] += 1
                    print(f"{cid}: bản sửa không qua kiểm tra, giữ thẻ cũ: {errs}", file=sys.stderr)
                else:
                    n["fix"] += 1
                    x["card"] = fc
                    x["reviewed"] = "fixed"
            else:
                n["ok"] += 1
                x["reviewed"] = "ok"
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    print(n)


if __name__ == "__main__":
    if "--out" not in sys.argv:
        print(__doc__)
    else:
        main(sys.argv[1:])
