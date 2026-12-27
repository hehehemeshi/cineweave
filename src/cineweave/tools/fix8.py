"""Fix at the fault, keeping the voice (2026-12-14). For each card, start from the draft that reads most
like the author (style score) among those told in the right person and doing nearly as many card
events as the best; cut it before its first serious fault (coherence major, fidelity contradicts or
invented) and let the writer continue from there n times. Standard library only.

  python3 -I scripts/fix8.py plan RUN_DIR CARDS --style STYLE.json [--n 6]
      -> RUN_DIR/fix8_in.jsonl (upload; colab/fix8_writer.ipynb writes fix8_out.jsonl)
  python3 -I scripts/fix8.py pack RUN_DIR CARDS
      -> RUN_DIR/fix8_judge_in{1,2}.jsonl (masked, neutral ids, original + every continuation);
         key in RUN_DIR/fix8_KEY.json
  python3 -I scripts/fix8.py pick RUN_DIR CARDS --style-out STYLE2.json
      -> RUN_DIR/write_fix8.jsonl, same rule as pick8 --style

Judgements of the 96 drafts were made on masked text (scripts/mask_names.py). Masking changes words,
not paragraph breaks, so the fault is located by paragraph index in the masked text and the cut is
made at the same paragraph of the original.
"""
import json
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

from cineweave.tools.judge import card_narration, clean, load  # noqa: E402
from cineweave.tools.mask_names import mask  # noqa: E402
from cineweave.tools.pick8 import choose, draft_stats, rank_key  # noqa: E402
from cineweave.tools.revise import length_words, paragraphs, quotes  # noqa: E402

SERIOUS_FID = ("contradicts", "invented")


def serious_notes(fid, coh):
    notes = [i.get("note", "") for i in coh.get("issues", []) if i.get("severity") == "major"]
    notes += [i.get("note", "") for i in fid.get("issues", []) if i.get("type") in SERIOUS_FID]
    return notes


def note_quotes(note):
    """Quoted snippets in a judge note. A single quote only opens or closes a quote when it is not
    inside a word, so possessives such as "Osric's" do not break the quote. Longest first."""
    qs = re.findall(r"(?<![A-Za-z])'(.{12,}?)'(?![A-Za-z])|\"([^\"]{12,})\"|“([^”]{12,})”", note)
    parts = []
    for q in qs:
        s = next(x for x in q if x)
        parts += [x.strip(" ,.") for x in re.split(r"\.\.\.|…", s) if len(x.strip()) >= 12]
    return sorted(parts, key=len, reverse=True) or quotes(note)


def locate(text, q):
    """Offset of quote q in text: exact, else the same words with any punctuation or spacing between,
    else its first or last five words. -1 when not found."""
    pos = text.find(q)
    if pos >= 0:
        return pos
    words = re.findall(r"[A-Za-z]+", q)
    for part in (words, words[:5], words[-5:]):
        if len(part) >= 4:
            m = re.search(r"\W+".join(map(re.escape, part)), text, re.I)
            if m:
                return m.start()
    return -1


def fault_paragraph(masked_text, notes):
    """Index of the earliest paragraph holding a quoted serious fault; None when none can be found."""
    paras = paragraphs(masked_text)
    best = None
    for note in notes:
        for q in note_quotes(note):
            pos = locate(masked_text, q)
            if pos >= 0:
                idx = max(i for i, (start, _) in enumerate(paras) if start <= pos)
                best = idx if best is None else min(best, idx)
                break
    return best


def base_drafts(rd, cards_p, style_p):
    """card id -> (neutral id, key info, stats, fid, coh) of the draft to fix."""
    rd = Path(rd)
    key = json.loads((rd / "w8_KEY.json").read_text())
    fid = {x["id"]: x for f in sorted(rd.glob("w8_fid_out*.jsonl")) for x in load(f)}
    coh = {x["id"]: x for f in sorted(rd.glob("w8_coh_out*.jsonl")) for x in load(f)}
    raw = json.loads(Path(style_p).read_text())
    want = card_narration(cards_p)
    by = defaultdict(list)
    for i, k in key.items():
        s = draft_stats(fid[i], coh[i], want.get(k["id"]))
        s["style"] = raw[f"{k['id']}|{k['temp']}#{k['k']}"]
        by[k["id"]].append((i, k, s))
    out = {}
    for cid, rows in by.items():
        ok = [r for r in rows if r[2]["narr_ok"]] or rows
        top = max(r[2]["done"] for r in ok)
        ok = [r for r in ok if r[2]["done"] >= top - 0.25]
        i, k, s = max(ok, key=lambda r: r[2]["style"])
        out[cid] = (i, k, s, fid[i], coh[i])
    return out


def plan(rd, cards_p, style_p, n):
    rd = Path(rd)
    cards = {c["id"]: c["input"] for c in load(cards_p)}
    texts = {(x["id"], x["k"]): x["text"] for x in load(rd / "write8_out.jsonl")}
    items, report = [], []
    for cid, (i, k, s, fid, coh) in sorted(base_drafts(rd, cards_p, style_p).items()):
        text = texts[(f"{cid}|{k['temp']}", k["k"])]
        notes = serious_notes(fid, coh)
        idx = fault_paragraph(mask(text), notes) if notes else None
        paras = [p for _, p in paragraphs(text)]
        if not notes:
            report.append((cid, i, "no serious fault, kept as is", 1.0))
            continue
        if idx is None:                         # fault not locatable: keep the first third only
            idx = max(0, len(paras) // 3)
        prefix = "\n\n".join(paras[:idx])
        share = round(len(prefix) / max(1, len(text)), 2)
        report.append((cid, i, f"{len(notes)} serious, cut at paragraph {idx}/{len(paras)}", share))
        items.append({"id": cid, "src": i, "temp_src": k["temp"], "k_src": k["k"], "card": cards[cid],
                      "prefix": prefix, "n": n, "length": length_words(cards[cid]), "temperature": 0.8,
                      "kept_share": share})
    with open(rd / "fix8_in.jsonl", "w", encoding="utf-8") as f:
        for x in items:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    for r in report:
        print(f"  {r[0]:7} {r[1]} style-best draft: {r[2]} (kept {r[3]:.0%})")
    print(f"{len(items)} cards to fix x {n} continuations -> {rd / 'fix8_in.jsonl'}")


def candidates(rd, cards_p, style_p):
    """card id -> list of (version, text). 'orig' is the base draft; 'c0'.. are the fixes."""
    rd = Path(rd)
    texts = {(x["id"], x["k"]): x["text"] for x in load(rd / "write8_out.jsonl")}
    out = {cid: [("orig", texts[(f"{cid}|{k['temp']}", k["k"])])]
           for cid, (i, k, *_rest) in base_drafts(rd, cards_p, style_p).items()}
    plans = {x["id"]: x for x in load(rd / "fix8_in.jsonl")}
    for r in load(rd / "fix8_out.jsonl"):
        pre = plans[r["id"]]["prefix"]
        cont = clean(r["text"]).strip()
        out[r["id"]].append((f"c{r['k']}", (pre + "\n\n" + cont).strip() if pre else cont))
    return out


def pack(rd, cards_p, style_p, seed=23):
    rd = Path(rd)
    cards = {c["id"]: c["input"] for c in load(cards_p)}
    plans = {x["id"] for x in load(rd / "fix8_in.jsonl")}
    items = [(cid, v, t) for cid, vs in candidates(rd, cards_p, style_p).items() if cid in plans for v, t in vs]
    random.Random(seed).shuffle(items)
    key, halves = {}, ([], [])
    for n, (cid, v, t) in enumerate(items, 1):
        nid = f"f{n:03d}"
        key[nid] = {"id": cid, "version": v}
        halves[n % 2].append({"id": nid, "card": mask(cards[cid]), "text": mask(t)})
    (rd / "fix8_KEY.json").write_text(json.dumps(key, indent=1))
    for h, rows in enumerate(halves, 1):
        with open(rd / f"fix8_judge_in{h}.jsonl", "w", encoding="utf-8") as f:
            for x in rows:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")
    print(f"{len(items)} texts in 2 halves; key in {rd / 'fix8_KEY.json'}")


def pick(rd, cards_p, style_p, style_out):
    """Judge outputs: fix8_fid_out*.jsonl, fix8_coh_out*.jsonl. style_out: scores of the candidates,
    keyed 'f001#0' (style_score.py on fix8_style_in.jsonl, written here when missing)."""
    rd = Path(rd)
    key = json.loads((rd / "fix8_KEY.json").read_text())
    cands = candidates(rd, cards_p, style_p)
    text_of = {nid: dict(cands[k["id"]])[k["version"]] for nid, k in key.items()}
    if not Path(style_out).exists():
        with open(rd / "fix8_style_in.jsonl", "w", encoding="utf-8") as f:
            for nid, t in text_of.items():
                f.write(json.dumps({"id": nid, "k": 0, "text": t}, ensure_ascii=False) + "\n")
        sys.exit(f"score style first: style_score.py ... -- {rd / 'fix8_style_in.jsonl'} -> {style_out}")
    style = {k.split("#")[0]: v for k, v in json.loads(Path(style_out).read_text()).items()}
    fid = {x["id"]: x for f in sorted(rd.glob("fix8_fid_out*.jsonl")) for x in load(f)}
    coh = {x["id"]: x for f in sorted(rd.glob("fix8_coh_out*.jsonl")) for x in load(f)}
    want = card_narration(cards_p)
    by = defaultdict(list)
    for nid, k in key.items():
        s = draft_stats(fid[nid], coh[nid], want.get(k["id"]))
        by[k["id"]].append((rank_key(s, 0 if k["version"] == "orig" else 1), s, k, nid))
    base = {x["id"]: x for x in load(rd / "write_p8s.jsonl")}
    with open(rd / "write_fix8.jsonl", "w", encoding="utf-8") as f:
        for cid in sorted(base):
            if cid in by:
                _, s, k, nid = choose(by[cid], style)
                row = {"id": cid, "kind": "fix8", "version": k["version"], **s, "style": round(style[nid], 2),
                       "text": text_of[nid]}
            else:                               # the style-best draft had no serious fault
                row = {"id": cid, "kind": "fix8", "version": "orig (no fault)", "text": cands[cid][0][1]}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"  {cid:7} {row['version']}" + (f": nặng {row['major']}, trái/bịa {row['fid_bad']}, "
                  f"diễn biến {row['done']:.0%}, giọng {row['style']}" if "major" in row else ""))
    print(f"đã ghi {rd / 'write_fix8.jsonl'}")


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda name, d=None: a[a.index(name) + 1] if name in a else d
    style_p = opt("--style", "runs/morris-qwen3-14b-v4/w8_style.json")
    if a[:1] == ["plan"] and len(a) >= 3:
        plan(a[1], a[2], style_p, int(opt("--n", 6)))
    elif a[:1] == ["pack"] and len(a) >= 3:
        pack(a[1], a[2], style_p)
    elif a[:1] == ["pick"] and len(a) >= 3 and "--style-out" in a:
        pick(a[1], a[2], style_p, opt("--style-out"))
    else:
        print(__doc__)
