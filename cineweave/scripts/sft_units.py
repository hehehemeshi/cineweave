"""SFT data for plan 04 / S1: teach the Morris writer the pipeline's UNIT contract
(a card of 2-4 events, "Length: about N", "Just before", optional prefix -> exactly those events, then stop).

Targets are William Morris's own text only. Claude writes only the card side (events + one-line summary per unit).

  prep      split passages into units (paragraph boundaries, 80-250 words) -> runs/sft-unit/work_NN.md + units.json
  assemble  read the agents' events files -> upload-g4/sft-unit/{train,val}_pairs.jsonl + report
  check     sanity checks on the events files (coverage, count, ids; for Dunsany also words copied from the text)
  eval      Dunsany only: unit cards to test on (new scenes and the held-out book) -> OUT/eval_cards.jsonl
Default is Morris. AUTHOR=dunsany python3 scripts/sft_units.py prep  does the same for Lord Dunsany: his val passages
are those of the first training run, his held-out book stays out, and events must be in plain words of our own
(v5-unit learned to copy card wording into the prose; a card that says less makes the writer supply the detail).
Stdlib only."""
import json
import os
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "morris-books" / "cards_with_text.jsonl"
RUN = ROOT / "runs" / "sft-unit"
OUT = ROOT / "upload-g4" / "sft-unit"
PER_BOOK, VAL_PER_BOOK, GROUPS = 15, 2, 3
LO, HI, TARGET = 70, 200, 110
PREFIX_SHARE, PREFIX_WORDS = 0.5, 300
SEED = 13
DUNSANY = os.environ.get("AUTHOR") == "dunsany"
if DUNSANY:
    SRC = ROOT / "data" / "dunsany-books" / "cards_house_fit.jsonl"
    RUN = ROOT / "runs" / "sft-unit-dunsany"
    OUT = ROOT / "data" / "sft-unit-dunsany"
    PER_BOOK, GROUPS, HELD_OUT = 34, 4, "The Book of Wonder"
    SKIP = {"p060.u1"}


def _w(t):
    return len(t.split())


def _sentences(p):
    out = re.findall(r".+?[.!?:;][\"'’”)]*(?=\s|$)|.+$", p, re.S)
    return [x.strip() for x in out if x.strip()]


def split_units(text):
    """Group paragraphs into units of LO..HI words; a paragraph over HI is cut at sentence ends."""
    paras = []
    for p in [p.strip() for p in text.split("\n\n") if p.strip()]:
        if _w(p) <= HI:
            paras.append(p)
            continue
        cur = []
        for s in _sentences(p):
            if cur and _w(" ".join(cur + [s])) > TARGET:
                paras.append(" ".join(cur))
                cur = []
            cur.append(s)
        if cur:
            paras.append(" ".join(cur))
    units, cur = [], []
    for p in paras:
        if cur and _w("\n\n".join(cur + [p])) > HI:
            units.append("\n\n".join(cur))
            cur = []
        cur.append(p)
        if _w("\n\n".join(cur)) >= TARGET:
            units.append("\n\n".join(cur))
            cur = []
    if cur:
        if units and _w(units[-1] + " " + " ".join(cur)) <= HI + 60:
            units[-1] = units[-1] + "\n\n" + "\n\n".join(cur)
        else:
            units.append("\n\n".join(cur))
    return [u for u in units if _w(u) >= 40]


HEADING = re.compile(r"^(here (ends|begins)\b.*|[A-Z][^.!?\"“]{0,90})$", re.I)


def _clean(unit):
    """Drop chapter-title and part-end lines (short lines without a sentence end) from a unit."""
    keep = [p for p in unit.split("\n\n") if not (len(p.split()) <= 15 and HEADING.match(p.strip()) and p.strip()[-1:].isalnum())
            and not re.match(r"(?i)^here (ends|begins)\b", p.strip())]
    return "\n\n".join(keep)


def _book(src):
    return src.split("--")[-1].strip()


def prep():
    rows = [json.loads(l) for l in open(SRC, encoding="utf-8")]
    rnd = random.Random(SEED)
    by, chosen = {}, []
    if DUNSANY:
        first = lambda t: " ".join(t.split())[:200]
        val = {first(json.loads(l)["output"]) for l in open(ROOT / "data/rehearsal-dunsany/val_pairs.jsonl", encoding="utf-8")}
        chosen = [(i, "val") for i, r in enumerate(rows) if first(r["text"]) in val]
    for i, r in enumerate(rows):
        if DUNSANY and (_book(r["source"]) == HELD_OUT or (i, "val") in chosen):
            continue
        by.setdefault(_book(r["source"]), []).append(i)
    for b, ix in sorted(by.items()):
        rnd.shuffle(ix)
        for k, i in enumerate(sorted(ix[:PER_BOOK])):
            chosen.append((i, "val" if k < VAL_PER_BOOK and not DUNSANY else "train"))
    RUN.mkdir(parents=True, exist_ok=True)
    passages = []
    for n, (i, split) in enumerate(chosen):
        r = rows[i]
        passages.append({"pid": f"p{n:03d}", "book": _book(r["source"]), "split": split, "card": r["card"],
                         "units": split_units(r["text"])})
    json.dump(passages, open(RUN / "units.json", "w"), ensure_ascii=False, indent=1)
    groups = [passages[g::GROUPS] for g in range(GROUPS)]
    for g, ps in enumerate(groups, 1):
        L = [f"# Work file {g}: {'Dunsany' if DUNSANY else 'Morris'} passages cut into units", ""]
        for p in ps:
            c = p["card"]
            who = "; ".join(f"{x['name']} ({x.get('role', '')})" for x in c.get("present", []))
            L += [f"## {p['pid']}  ({p['book']})", f"Place: {c.get('place', {}).get('name', '')}. Present: {who}", ""]
            for k, u in enumerate(p["units"], 1):
                L += [f"### {p['pid']}.u{k}  ({_w(u)} words)", "", u, ""]
        (RUN / f"work_{g:02d}.md").write_text("\n".join(L), encoding="utf-8")
    n = sum(len(p["units"]) for p in passages)
    ws = sorted(_w(u) for p in passages for u in p["units"])
    print(f"{len(passages)} passages, {n} units; words median {ws[len(ws) // 2]}, min {ws[0]}, max {ws[-1]}; "
          f"total {sum(ws)} words in {GROUPS} work files")


def _events_files():
    out = {}
    for f in sorted(RUN.glob("events_*.json")):
        out.update(json.load(open(f, encoding="utf-8")))
    return out


STOP = set("the and of to a in that he she it his her was for on with as but they them him not be all had is at by this so were from their or have ye thee thou".split())


def _content(t):
    return {w for w in re.findall(r"[a-z]{4,}", t.lower()) if w not in STOP}


def check():
    P = json.load(open(RUN / "units.json"))
    E = _events_files()
    probs, n = [], 0
    for p in P:
        for k, u in enumerate(p["units"], 1):
            uid = f"{p['pid']}.u{k}"
            n += 1
            e = E.get(uid)
            if not e:
                probs.append(f"{uid}: missing")
                continue
            ev = e.get("events", [])
            if not 1 <= len(ev) <= 4:
                probs.append(f"{uid}: {len(ev)} events (want 2-4)")
            words = _content(u)
            for j, x in enumerate(ev, 1):
                if not _content(x) & words:
                    probs.append(f"{uid}: event {j} shares no content word with the unit")
            if DUNSANY:
                grams = lambda t: {tuple(x) for x in zip(*[re.findall(r"[a-z']+", t.lower())[i:] for i in range(5)])}
                for j, x in enumerate(ev, 1):
                    if grams(x) & grams(u):
                        probs.append(f"{uid}: event {j} copies five words running from the text")
            if not e.get("summary"):
                probs.append(f"{uid}: no summary")
    print(f"{n} units, {len(E)} with events, {len(probs)} problems")
    for x in probs[:40]:
        print(" ", x)
    return probs


def _card(p, u, events, just_before):
    c = p["card"]
    nm = {"third": "third person (he/she, never I)", "first": "first person (the narrator says I)"}
    narr = nm.get(c.get("narration"), c.get("narration")) or ("first person (the narrator says I)" if any(x.get("pronoun") == "I" for x in c.get("present", []))
                                  else "third person (he/she, never I)")
    pl = c.get("place", {})
    place = pl.get("name", "") + (f" ({pl['detail']})" if pl.get("detail") else "")
    pres = " | ".join(f"{x['name']} ({x.get('pronoun', '')}; {x.get('role', '')})" for x in c.get("present", []))
    mood = " | ".join(f"{k}: {v.get('in', '')} → {v.get('out', '')}" for k, v in (c.get("mood") or {}).items())
    L = [f"Narration: {narr}", f"Place: {place}"]
    if c.get("time"):
        L.append(f"Time: {c['time']}")
    if c.get("pov"):
        L.append(f"Point of view: {c['pov']}")
    L += [f"Present: {pres}"]
    if mood:
        L.append(f"Mood: {mood}")
    L += [f"Just before: {just_before}", "Events:"] + [f"{i}. {x}" for i, x in enumerate(events, 1)]
    L.append(f"Length: about {max(5, round(_w(u) / 5) * 5)} words")
    return "\n".join(L)


def assemble():
    P = json.load(open(RUN / "units.json"))
    E = _events_files()
    rnd = random.Random(SEED)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = {"train": [], "val": []}
    dropped = []
    for p in P:
        prev_sum = "(this opens the scene)"
        for k, u in enumerate(p["units"], 1):
            uid = f"{p['pid']}.u{k}"
            e = E.get(uid)
            if not e or not e.get("events"):
                continue
            u = _clean(u).replace("√©", "é")          # one mis-encoded letter in a source text
            if DUNSANY and (re.match(r"[a-z]", u) or uid in SKIP):
                dropped.append(uid)                    # starts inside a sentence, or holds the end of a preface
                prev_sum = e.get("summary") or prev_sum
                continue
            if not re.search(r"[.!?][\"'’”)]*\s*$", u):
                # a unit ending on "said:" or ";" would teach the writer to stop mid-sentence
                dropped.append(uid)
                prev_sum = e.get("summary") or prev_sum
                continue
            prefix = ""
            if k > 1 and rnd.random() < PREFIX_SHARE:
                prefix = " ".join(p["units"][k - 2].split()[-PREFIX_WORDS:])
            rows[p["split"]].append({"id": uid, "book": p["book"], "input": _card(p, u, e["events"], prev_sum),
                                     "prefix": prefix, "output": u})
            prev_sum = e.get("summary") or prev_sum
    for s, r in rows.items():
        with open(OUT / f"{s}_unit_pairs.jsonl", "w", encoding="utf-8") as f:
            for x in r:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")
    ws = sorted(_w(x["output"]) for x in rows["train"])
    rep = {"train": len(rows["train"]), "val": len(rows["val"]), "train_words": sum(ws),
           "unit_words_median": ws[len(ws) // 2] if ws else 0, "with_prefix": sum(1 for x in rows["train"] if x["prefix"]),
           "dropped_mid_sentence_end": len(dropped),
           "source": f"{'Dunsany' if DUNSANY else 'Morris'} text only (targets); cards: events + summaries written by Claude, header fields from the scene cards",
           "held_out_book_untouched": HELD_OUT if DUNSANY else "Wood_Beyond (not in cards_with_text)"}
    json.dump(rep, open(OUT / "report.json", "w"), indent=1)
    print(json.dumps(rep, indent=1))


def eval_cards():
    """Whole scene cards cut into unit cards of 2-3 events: three scenes from new worlds and the held-out book."""
    read = lambda f: [json.loads(l) for l in open(ROOT / f, encoding="utf-8") if l.strip()]
    ref = {r["id"]: _w(r["text"]) for r in read("data/rehearsal-dunsany/heldout_reference.jsonl")}
    out = []
    for c in read("runs/dunsany-new-cards/cards.jsonl") + read("data/rehearsal-dunsany/heldout_cards.jsonl"):
        lines = c["input"].split("\n")
        head = [x for x in lines if x.startswith(("Narration:", "Place:", "Time:", "Point of view:", "Present:", "Mood:"))]
        ev = [re.sub(r"^\d+\. ", "", x) for x in lines if re.match(r"\d+\. ", x)]
        total = ref.get(c["id"]) or int(re.search(r"Length: about (\d+)", c["input"])[1])
        n = max(1, round(len(ev) / 2.6))
        cuts = [round(k * len(ev) / n) for k in range(n + 1)]
        before = "(this opens the scene)"
        for k, (a, b) in enumerate(zip(cuts, cuts[1:]), 1):
            length = max(60, min(220, round(total * (b - a) / len(ev) / 5) * 5))
            out.append({"id": f"{c['id']}.u{k}", "length": length, "card": "\n".join(
                head + [f"Just before: {before}", "Events:"] + [f"{i}. {x}" for i, x in enumerate(ev[a:b], 1)]
                + [f"Length: about {length} words"])})
            before = ev[b - 1]
        if c["id"].startswith("new-"):       # the whole card too, to compare with the first run's drafts
            out.append({"id": c["id"], "length": total, "card": c["input"]})
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "eval_cards.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in out)
    print(len(out), "eval cards")


def _stats(rows, cards):
    ln = {c["id"]: c["length"] for c in cards}
    r = [len(x["text"].split()) / ln[x["id"]] for x in rows if x["id"] in ln]
    r.sort()
    ids = sum(1 for x in rows if re.search(r"\b(c|sp|i|p)_[a-z]+", x["text"]))
    inband = sum(1 for v in r if 0.8 <= v <= 1.3)
    out = {"drafts": len(r), "ratio_median": round(r[len(r) // 2], 2), "ratio_p90": round(r[int(len(r) * 0.9)], 2),
           "in_0.8_1.3": f"{inband}/{len(r)} ({100 * inband // max(1, len(r))}%)", "raw_ids": ids}
    if rows and "eos" in rows[0]:
        out["stopped_by_eos"] = f"{sum(1 for x in rows if x['eos'])}/{len(rows)}"
    return out


def measure(new_path, base_path=ROOT / "runs" / "pipe-tale-e2e" / "write1_out.jsonl"):
    """Code-only comparison of v5-unit drafts with v4 round-1 drafts on the same 48 cards."""
    cards = [json.loads(l) for l in open(OUT / "eval_cards.jsonl") if l.strip()]
    new = [json.loads(l) for l in open(new_path) if l.strip()]
    base = [json.loads(l) for l in open(base_path) if l.strip()]
    rep = {"v4 (tale-e2e round 1)": _stats(base, cards), "v5-unit": _stats(new, cards)}
    print(json.dumps(rep, indent=1))
    return rep


if __name__ == "__main__":
    if sys.argv[1] == "measure":
        measure(sys.argv[2])
    else:
        {"prep": prep, "check": check, "assemble": assemble, "eval": eval_cards}[sys.argv[1]]()
