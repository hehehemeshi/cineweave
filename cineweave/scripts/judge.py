"""Fidelity judge (pipeline step 6, "does the passage follow its card?"). The judge is a model;
this script only packs its input and scores its output. Instructions: prompts/cham-bam-the.md.

  python3 scripts/judge.py pack data/rehearsal-morris RUN_DIR --out judge_in.jsonl   # cards + texts to judge
  python3 scripts/judge.py score judge_out.jsonl                                      # table by kind
  python3 scripts/judge.py drafts data/rehearsal-morris RUN_DIR --out drafts_in.jsonl  # all drafts, neutral ids; key in RUN_DIR
  python3 scripts/judge.py pick RUN_DIR drafts_out.jsonl                              # best draft per card -> RUN_DIR/write_picked.jsonl
  python3 scripts/judge.py pick RUN_DIR drafts_out.jsonl --cards data/rehearsal-morris/heldout_cards.jsonl  # + narration

Pick rule (pipeline step 5, draft-check): with --cards, a draft in the wrong narrative person loses first; then most card events done; then fewest contradicts + invented; then draft 0.
"""
import random
import re
import json
import sys
from collections import defaultdict
from pathlib import Path


def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def pack(data, runs, out):
    cards = {c["id"]: c["input"] for c in load(Path(data) / "heldout_cards.jsonl")}
    items = [{"id": r["id"], "kind": "real", "card": cards[r["id"]], "text": r["text"]}
             for r in load(Path(data) / "heldout_reference.jsonl") if r["id"] in cards]
    for rd in runs:
        for kind in ("base", "tuned"):
            f = Path(rd) / f"write_{kind}.jsonl"
            if f.exists():
                items += [{"id": x["id"], "kind": f"{Path(rd).name}/{kind}", "card": cards[x["id"]], "text": x["text"]}
                          for x in load(f) if x["id"] in cards]
    with open(out, "w", encoding="utf-8") as f:
        for x in items:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    print(f"{len(items)} bài cần chấm; đã ghi {out}")


def score(path):
    by = defaultdict(lambda: {"n": 0, "events": 0, "done": 0, "changed": 0, "missing": 0,
                              "contradicts": 0, "invented": 0, "order": 0})
    for x in load(path):
        s = by[x["kind"]]
        s["n"] += 1
        for e in x.get("events", []):
            s["events"] += 1
            s[e] = s.get(e, 0) + 1
        for i in x.get("issues", []):
            if i["type"] in ("contradicts", "invented", "order"):
                s[i["type"]] += 1
    print(f"{'kind':34} {'bài':>4} {'diễn biến đúng':>15} {'đổi':>5} {'thiếu':>6} {'trái thẻ':>9} {'bịa':>5} {'thứ tự':>7}")
    for k, s in sorted(by.items()):
        done = s["done"] / s["events"] if s["events"] else 0
        print(f"{k:34} {s['n']:4} {done:15.0%} {s['changed']:5} {s['missing']:6} {s['contradicts']:9} "
              f"{s['invented']:5} {s['order']:7}")


def clean(text):
    return re.split(r"\n\s*###", text)[0].strip()


def drafts(data, rd, out):
    cards = {c["id"]: c["input"] for c in load(Path(data) / "heldout_cards.jsonl")}
    rows = load(Path(rd) / "write_tuned_drafts.jsonl")
    random.Random(11).shuffle(rows)
    key = {}
    with open(out, "w", encoding="utf-8") as f:
        for n, x in enumerate(rows, 1):
            i = f"d{n:03d}"
            key[i] = {"id": x["id"], "draft": x["draft"]}
            f.write(json.dumps({"id": i, "kind": "?", "card": cards[x["id"]], "text": clean(x["text"])}, ensure_ascii=False) + "\n")
    (Path(rd) / "drafts_KEY.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    print(f"{len(rows)} bản nháp; khóa ở {Path(rd) / 'drafts_KEY.json'}")


NARR_WORD = {"first person": "first", "third person": "third", "third-person frame": "frame"}


def card_narration(cards_file):
    """Expected narration per card id, read from the card's Narration line."""
    out = {}
    for c in load(cards_file):
        line = next((l for l in c["input"].splitlines() if l.startswith("Narration:")), "")
        out[c["id"]] = next((v for k, v in NARR_WORD.items() if k in line), None)
    return out


def pick(rd, judged, cards_file=None):
    key = json.loads((Path(rd) / "drafts_KEY.json").read_text())
    want = card_narration(cards_file) if cards_file else {}
    texts = {(x["id"], x["draft"]): clean(x["text"]) for x in load(Path(rd) / "write_tuned_drafts.jsonl")}
    best = {}
    for j in load(judged):
        k = key[j["id"]]
        ev = j.get("events", [])
        bad = sum(i["type"] in ("contradicts", "invented") for i in j.get("issues", []))
        # a draft told in the wrong person loses to any draft told in the right one (frame cards
        # contain first-person tales, so only "first" vs "third" is enforced)
        got, exp = j.get("narration"), want.get(k["id"])
        narr_ok = not (exp in ("first", "third") and got in ("first", "third", "mixed") and got != exp)
        score = (narr_ok, sum(e == "done" for e in ev) / max(1, len(ev)), -bad, -k["draft"])
        if k["id"] not in best or score > best[k["id"]][0]:
            best[k["id"]] = (score, k["draft"])
    with open(Path(rd) / "write_picked.jsonl", "w", encoding="utf-8") as f:
        for cid, (score, d) in sorted(best.items()):
            f.write(json.dumps({"id": cid, "draft": d, "kind": "picked", "done_share": round(score[1], 3),
                                "narration_ok": score[0],
                                "text": texts[(cid, d)]}, ensure_ascii=False) + "\n")
    shares = [b[0][1] for b in best.values()]
    print(f"{len(best)} thẻ; tỉ lệ diễn biến đúng của bản được chọn, trung bình {sum(shares) / len(shares):.0%}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "pack" and len(sys.argv) >= 4 and "--out" in sys.argv:
        i = sys.argv.index("--out")
        pack(sys.argv[2], sys.argv[3:i], sys.argv[i + 1])
    elif cmd == "drafts" and "--out" in sys.argv:
        drafts(sys.argv[2], sys.argv[3], sys.argv[sys.argv.index("--out") + 1])
    elif cmd == "pick" and len(sys.argv) in (4, 6):
        pick(sys.argv[2], sys.argv[3], sys.argv[5] if len(sys.argv) == 6 and sys.argv[4] == "--cards" else None)
    elif cmd == "score" and len(sys.argv) == 3:
        score(sys.argv[2])
    else:
        print(__doc__)
