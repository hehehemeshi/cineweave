"""Pipeline step 5b, check and revise: cut a judged draft before its first fault and let the writer model
continue from there several times; the judge then picks the best version. Standard library only.

The writer was trained only on card -> passage, so it cannot follow written feedback. What it can do is
continue a passage. So the revision is: keep the text up to the paragraph where the first fault is,
and sample new continuations from that point. A draft cut off mid-sentence is continued from its last
whole paragraph.

  python3 -I scripts/revise.py plan RUN_DIR JUDGED.jsonl --cards data/rehearsal-morris/heldout_cards.jsonl --n 4
      -> RUN_DIR/revise_in.jsonl  (upload next to the run on Drive; colab/revise_writer.ipynb reads it)
  python3 -I scripts/revise.py pack RUN_DIR --out cands_in.jsonl
      -> judge input: for each card the original and every continuation, neutral ids; key in RUN_DIR/revise_KEY.json
  python3 -I scripts/revise.py pick RUN_DIR cands_judged.jsonl --cards data/rehearsal-morris/heldout_cards.jsonl
      -> RUN_DIR/write_revised.jsonl  (ties keep the original)

JUDGED.jsonl is the judge output on the drafts (judge.py drafts); the draft revised for each card is the
one in RUN_DIR/write_picked.jsonl.
"""
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from judge import card_narration, clean, load  # noqa: E402

END = re.compile(r"[.!?;:\"”’')\]]\s*$")
BAD = ("contradicts", "invented", "order")


def paragraphs(text):
    """(start offset, paragraph) for each paragraph."""
    out, pos = [], 0
    for p in text.split("\n\n"):
        out.append((pos, p))
        pos += len(p) + 2
    return out


def quotes(note):
    """Quoted snippets in a judge note, split at ellipses, longest first."""
    qs = re.findall(r"'([^']{12,})'|\"([^\"]{12,})\"|“([^”]{12,})”", note)
    parts = []
    for q in qs:
        s = next(x for x in q if x)
        parts += [x.strip(" ,.") for x in re.split(r"\.\.\.|…", s) if len(x.strip()) >= 12]
    return sorted(parts, key=len, reverse=True)


def first_fault(text, judged):
    """Character offset of the earliest located fault, or None when the judge found none."""
    ev = judged.get("events", [])
    spots = []
    for i in judged.get("issues", []):
        for q in quotes(i.get("note", "")):
            p = text.find(q)
            if p >= 0:
                spots.append(p)
                break
        else:
            m = re.match(r"event (\d+)", i.get("where", ""))
            if m and ev:                      # not quotable (usually "missing"): place it by the event's share of the text
                spots.append(int(len(text) * (int(m.group(1)) - 1) / len(ev)))
    return min(spots) if spots else None


def cut_point(text, judged):
    """Return (prefix, reason) or (None, reason) when the draft needs no revision."""
    paras = paragraphs(text)
    truncated = not END.search(text)
    fault = first_fault(text, judged)
    if fault is None and not truncated:
        return None, "no fault"
    if fault is None:                         # cut off only: keep every whole paragraph
        keep = [p for _, p in paras[:-1]]
        return "\n\n".join(keep), "truncated"
    keep = [p for start, p in paras if start + len(p) <= fault]
    return "\n\n".join(keep), "fault"


def length_words(card):
    for line in card.splitlines():
        if line.startswith("Length: about "):
            return int(line.split()[2])
    return 1000


def plan(rd, judged_p, cards_p, n):
    rd = Path(rd)
    cards = {c["id"]: c["input"] for c in load(cards_p)}
    key = json.loads((rd / "drafts_KEY.json").read_text())
    judged = {(key[j["id"]]["id"], key[j["id"]]["draft"]): j for j in load(judged_p)}
    out, stats = [], {}
    for p in load(rd / "write_picked.jsonl"):
        j = judged[(p["id"], p["draft"])]
        prefix, why = cut_point(p["text"], j)
        stats[why] = stats.get(why, 0) + 1
        if prefix is None:
            continue
        out.append({"id": p["id"], "draft": p["draft"], "why": why, "card": cards[p["id"]], "prefix": prefix,
                    "n": n, "length": length_words(cards[p["id"]]),
                    "kept_share": round(len(prefix) / max(1, len(p["text"])), 2)})
    with open(rd / "revise_in.jsonl", "w", encoding="utf-8") as f:
        for x in out:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    print(f"{len(out)} drafts to revise {stats}; kept share of the text:",
          [x["kept_share"] for x in out])


def candidates(rd):
    """card id -> list of (version, text); version 'orig' is the picked draft, 'c0'.. the revisions."""
    rd = Path(rd)
    plans = {x["id"]: x for x in load(rd / "revise_in.jsonl")}
    out = {}
    for p in load(rd / "write_picked.jsonl"):
        if p["id"] in plans:
            out[p["id"]] = [("orig", p["text"])]
    for r in load(rd / "revise_out.jsonl"):
        pre = plans[r["id"]]["prefix"]
        cont = clean(r["text"]).strip()
        out[r["id"]].append((f"c{r['k']}", (pre + "\n\n" + cont).strip() if pre else cont))
    return out


def pack(rd, out_p, cards_p, seed=17):
    rd = Path(rd)
    cards = {c["id"]: c["input"] for c in load(cards_p)}
    items = [(cid, v, t) for cid, vs in candidates(rd).items() for v, t in vs]
    random.Random(seed).shuffle(items)
    key = {}
    with open(out_p, "w", encoding="utf-8") as f:
        for i, (cid, v, t) in enumerate(items, 1):
            nid = f"v{i:03d}"
            key[nid] = {"id": cid, "version": v}
            f.write(json.dumps({"id": nid, "kind": "?", "card": cards[cid], "text": t}, ensure_ascii=False) + "\n")
    (rd / "revise_KEY.json").write_text(json.dumps(key, indent=1))
    print(f"{len(items)} texts for the judge; key in {rd / 'revise_KEY.json'}")


def pick(rd, judged_p, cards_p):
    rd = Path(rd)
    want = card_narration(cards_p)
    key = json.loads((rd / "revise_KEY.json").read_text())
    texts = {(cid, v): t for cid, vs in candidates(rd).items() for v, t in vs}
    best = {}
    for j in load(judged_p):
        k = key[j["id"]]
        ev = j.get("events", [])
        bad = sum(i["type"] in BAD for i in j.get("issues", []))
        got, exp = j.get("narration"), want.get(k["id"])
        narr_ok = not (exp in ("first", "third") and got in ("first", "third", "mixed") and got != exp)
        score = (narr_ok, sum(e == "done" for e in ev) / max(1, len(ev)), -bad, k["version"] == "orig")
        if k["id"] not in best or score > best[k["id"]][0]:
            best[k["id"]] = (score, k["version"])
    picked = {p["id"]: p for p in load(rd / "write_picked.jsonl")}
    with open(rd / "write_revised.jsonl", "w", encoding="utf-8") as f:
        for cid, p in sorted(picked.items()):
            if cid in best:
                score, v = best[cid]
                row = {"id": cid, "kind": "revised", "version": v, "done_share": round(score[1], 3),
                       "text": texts[(cid, v)]}
            else:
                row = {"id": cid, "kind": "revised", "version": "orig (no fault)", "text": p["text"]}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    changed = sum(1 for s, v in best.values() if v != "orig")
    print(f"{len(best)} cards judged; a revision won on {changed}")


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda name, d=None: a[a.index(name) + 1] if name in a else d
    if a[:1] == ["plan"] and len(a) >= 3:
        plan(a[1], a[2], opt("--cards", "data/rehearsal-morris/heldout_cards.jsonl"), int(opt("--n", 4)))
    elif a[:1] == ["pack"] and "--out" in a:
        pack(a[1], opt("--out"), opt("--cards", "data/rehearsal-morris/heldout_cards.jsonl"))
    elif a[:1] == ["pick"] and len(a) >= 3:
        pick(a[1], a[2], opt("--cards", "data/rehearsal-morris/heldout_cards.jsonl"))
    else:
        print(__doc__)
