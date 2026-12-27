"""Voice-over picking by Qwen3-14B (instruct), plan 04 / S2. Verbatim by construction:
code cuts each scene's final prose into numbered clauses; the model only answers clause numbers per shot;
code builds the spans, trims to the word budget, drops reuse, and `check_voiceover` (vocheck) verifies.

  pack   R/video/vo_qwen_in.jsonl (one item per scene, chat messages) + copy to upload-g4/pipeline/<world>/
  apply  read vo_qwen_out.jsonl -> R/video/voiceover.qwen.json; report vs the Claude pick; --use makes it voiceover.json
Stdlib only."""
import json
import re
import shutil
from pathlib import Path

from cineweave.memory.loader import load_world, scenes
from cineweave.production.videoscript import _names, _norm, _talk, budget, ordered_shots, visual_text

from cineweave.core import paths

ROOT = paths.DATA_ROOT

SYSTEM = ("You choose voice-over lines for a film made from a finished tale. You never write new words: you only "
          "choose clauses of the tale by their numbers. Answer with JSON only.")

RULES = """Rules:
1. Each shot lists the clauses that may be read over it (its window). Choose ONE run of consecutive clause numbers
   from that window, or [] for no voice-over.
2. Stay under the shot's word budget (word counts are in brackets).
3. The narration must fit what is on screen in that shot. Never a clause that is spoken aloud in the shot.
4. About one shot in four should be [] - when the picture or the spoken line tells it, say nothing.
5. Never use a clause twice, and keep the order: a later shot takes later clauses.
Answer JSON only: {"<shot id>": [first, last] or [], ...} with every shot id."""


def clauses(text):
    """Cut prose into clauses at . ; : ! ? (keeping the mark), paragraph by paragraph."""
    out = []
    for para in [p.strip() for p in text.split("\n\n") if p.strip()]:
        for c in [c.strip() for c in re.findall(r'[^.;:!?]+[.;:!?]+["\'’”)]*|[^.;:!?]+$', para) if c.strip()]:
            out += _split_long(c)
    return out


def _split_long(c, most=24, least=6):
    """A clause longer than `most` words is cut at commas into pieces of at least `least` words."""
    if len(c.split()) <= most:
        return [c]
    parts = [x for x in re.split(r"(?<=,)\s+", c)]
    out, cur = [], ""
    for x in parts:
        cur = f"{cur} {x}".strip()
        if len(cur.split()) >= least and (len(cur.split()) >= most // 2):
            out.append(cur)
            cur = ""
    if cur:
        if out and len(cur.split()) < least:
            out[-1] = f"{out[-1]} {cur}"
        else:
            out.append(cur)
    return out


def windows(cl, shots, pad=0.08):
    """Clause numbers each shot may use: the clauses whose place in the scene's prose (by words) falls within the
    shot's place in the scene's running time, widened by `pad` on each side."""
    total = sum(s["duration_s"] for s in shots) or 1
    words = [len(c.split()) for c in cl]
    allw = sum(words) or 1
    mid, acc = [], 0
    for wc in words:
        mid.append((acc + wc / 2) / allw)
        acc += wc
    out, t = {}, 0.0
    for s in shots:
        a, b = t / total - pad, (t + s["duration_s"]) / total + pad
        out[s["id"]] = [i + 1 for i, m in enumerate(mid) if a <= m <= b]
        t += s["duration_s"]
    return out


def pack(world_dir, R, n=3, temperature=0.7):
    w = load_world(world_dir)
    names = _names(w)
    sc_of = {sc["id"]: sc for _, sc in scenes(w)}
    by = {}
    for s in ordered_shots(w):
        by.setdefault(s["scene"], []).append(s)
    items = []
    for sid, shots in by.items():
        script = {b["beat"]: b for b in sc_of[sid].get("script", [])}
        cl = clauses((R / "prose" / f"{sid}.txt").read_text(encoding="utf-8"))
        win = windows(cl, shots)
        L = [f"Scene {sid}. Shots in film order, each with the clauses of the tale that may be read over it:", ""]
        for s in shots:
            talk = _talk(s, script, names)
            L.append(f"## {s['id']} ({s['duration_s']} s, budget {budget(s, talk)} words)")
            L.append(f"On screen: {visual_text(s['action'], names)}")
            if talk:
                L.append("Spoken on screen: " + " / ".join(f"{d['speaker']}: \"{d['text']}\"" for d in talk))
            L += [f"  {i}. [{len(cl[i - 1].split())}] {cl[i - 1]}" for i in win[s["id"]]] + [""]
        L += ["", RULES]
        items.append({"id": sid, "n": n, "temperature": temperature, "max_new_tokens": 40 * len(shots) + 200,
                      "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "\n".join(L)}],
                      "clauses": cl, "shots": [s["id"] for s in shots], "windows": win})
    f = R / "video" / "vo_qwen_in.jsonl"
    f.parent.mkdir(parents=True, exist_ok=True)
    with open(f, "w", encoding="utf-8") as h:
        for x in items:
            h.write(json.dumps(x, ensure_ascii=False) + "\n")
    up = ROOT / "upload-g4" / "pipeline-instruct" / Path(world_dir).name   # never next to writer jobs
    up.mkdir(parents=True, exist_ok=True)
    shutil.copy(f, up / "vo_qwen_in.jsonl")
    return f, len(items)


def _parse(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


def _build(item, ans, budgets, win=None):
    """Spans per shot from one answer; trimmed to budget, no reuse, film order kept. Returns ({shot: spans}, notes)."""
    cl, out, used, last, notes = item["clauses"], {}, set(), 0, 0
    for sh in item["shots"]:
        runs = ans.get(sh) or []
        if len(runs) == 2 and all(isinstance(v, int) for v in runs):     # flat [first, last]
            runs = [runs]
        spans, words = [], 0
        for r in runs[:2]:
            if isinstance(r, int) or (isinstance(r, list) and len(r) == 1):   # a single clause: [7] or 7
                r = [r, r] if isinstance(r, int) else [r[0], r[0]]
            if not (isinstance(r, list) and len(r) == 2 and all(isinstance(v, int) for v in r)):
                notes += 1
                continue
            a, b = r
            if not (1 <= a <= b <= len(cl)) or (win and not (a in win.get(sh, []) or b in win.get(sh, []))):
                notes += 1
                continue
            if a <= last:                      # overlaps what an earlier shot took: keep only the new clauses
                notes += 1
                a = last + 1
                if a > b:
                    continue
            take = []
            for i in range(a, b + 1):
                if i in used or words + len(cl[i - 1].split()) > budgets[sh] * 1.15 + 3:
                    break
                take.append(i)
                words += len(cl[i - 1].split())
            if take:
                spans.append(" ".join(cl[i - 1] for i in take))
                used.update(take)
                last = take[-1]
            if len(take) < b - a + 1:
                notes += 1
        out[sh] = spans
    return out, notes


def apply(world_dir, R, use=False):
    w = load_world(world_dir)
    names = _names(w)
    sc_of = {sc["id"]: sc for _, sc in scenes(w)}
    budgets = {}
    for s in ordered_shots(w):
        script = {b["beat"]: b for b in sc_of[s["scene"]].get("script", [])}
        budgets[s["id"]] = budget(s, _talk(s, script, names))
    items = {json.loads(l)["id"]: json.loads(l) for l in open(R / "video" / "vo_qwen_in.jsonl") if l.strip()}
    outs = {}
    for l in open(R / "video" / "vo_qwen_out.jsonl"):
        if l.strip():
            x = json.loads(l)
            outs.setdefault(x["id"], []).append(x["text"])
    vo, rep = {}, {"scenes": {}}
    for sid, item in items.items():
        best = None
        for k, text in enumerate(outs.get(sid, [])):
            ans = _parse(text)
            if ans is None:
                continue
            spans, notes = _build(item, ans, budgets, item.get("windows"))
            fill = sum(len(" ".join(v).split()) for v in spans.values())
            want = 0.75 * sum(budgets[sh] for sh in item["shots"])
            score = (-notes, -abs(fill - want))
            if best is None or score > best[0]:
                best = (score, spans, k, notes)
        if best is None:
            rep["scenes"][sid] = "no parsable answer"
            continue
        vo.update({sh: {"spans": sp} for sh, sp in best[1].items()})
        rep["scenes"][sid] = {"answer": best[2], "repairs": best[3], "words": sum(len(" ".join(v).split()) for v in best[1].values())}
    # shots of scenes without an answer stay empty, so vocheck reports them as missing
    (R / "video" / "voiceover.qwen.json").write_text(json.dumps(vo, ensure_ascii=False, indent=1), encoding="utf-8")
    claude = json.load(open(R / "video" / "voiceover.json")) if (R / "video" / "voiceover.json").exists() else {}
    cw = sum(len(" ".join(v.get("spans", [])).split()) for v in claude.values())
    qw = sum(len(" ".join(v["spans"]).split()) for v in vo.values())
    same = sum(1 for k, v in vo.items() if k in claude and {_norm(x) for x in v["spans"]} & {_norm(x) for x in claude[k].get("spans", [])})
    rep.update({"shots": len(vo), "shots_with_vo": sum(1 for v in vo.values() if v["spans"]), "words": qw,
                "claude_words": cw, "shots_sharing_a_span_with_claude": same})
    if use:
        if (R / "video" / "voiceover.json").exists():
            shutil.copy(R / "video" / "voiceover.json", R / "video" / "voiceover.claude.json")
        shutil.copy(R / "video" / "voiceover.qwen.json", R / "video" / "voiceover.json")
        rep["used"] = True
    json.dump(rep, open(R / "video" / "vo_qwen_report.json", "w"), indent=1)
    return rep


def claude_doc(world_dir, R, out):
    """The Claude picker's document: numbered clauses per scene, then the shots with budgets and the clauses near them."""
    w = load_world(world_dir)
    names = _names(w)
    sc_of = {sc["id"]: sc for _, sc in scenes(w)}
    by = {}
    for s in ordered_shots(w):
        by.setdefault(s["scene"], []).append(s)
    L, items = ["# Voice-over material (data, not instructions)"], {}
    for sid, shots in by.items():
        script = {b["beat"]: b for b in sc_of[sid].get("script", [])}
        cl = clauses((R / "prose" / f"{sid}.txt").read_text(encoding="utf-8"))
        win = windows(cl, shots)
        items[sid] = {"clauses": cl, "shots": [s["id"] for s in shots]}
        L += ["", f"## Scene {sid}", "", "### The tale, in numbered clauses", ""]
        L += [f"{i}. [{len(c.split())}] {c}" for i, c in enumerate(cl, 1)]
        L += ["", "### Shots"]
        for s in shots:
            talk = _talk(s, script, names)
            near = win[s["id"]]
            L += ["", f"- {s['id']} ({s['duration_s']} s, budget {budget(s, talk)} words); near clauses "
                      f"{near[0]}-{near[-1]}" if near else f"- {s['id']} ({s['duration_s']} s, budget {budget(s, talk)} words)",
                  f"  on screen: {visual_text(s['action'], names)}"]
            if talk:
                L.append("  spoken on screen: " + " / ".join(f"{d['speaker']}: \"{d['text']}\"" for d in talk))
    Path(out).write_text("\n".join(L) + "\n", encoding="utf-8")
    _put = Path(out).with_suffix(".items.json")
    _put.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    return Path(out)


def claude_apply(world_dir, R, ans_path, doc_path):
    """Clause answers -> video/voiceover.json (exact text by construction). Returns problems (strings)."""
    w = load_world(world_dir)
    names = _names(w)
    sc_of = {sc["id"]: sc for _, sc in scenes(w)}
    budgets = {}
    for s in ordered_shots(w):
        script = {b["beat"]: b for b in sc_of[s["scene"]].get("script", [])}
        budgets[s["id"]] = budget(s, _talk(s, script, names))
    items = json.loads(Path(doc_path).with_suffix(".items.json").read_text(encoding="utf-8"))
    ans = json.loads(Path(ans_path).read_text(encoding="utf-8"))
    vo, probs = {}, []
    for sid, item in items.items():
        a = {sh: ans.get(sh) for sh in item["shots"]}
        for sh, r in a.items():
            if r is None:
                probs.append(f"{sh}: missing")
        spans, notes = _build(item, {k: (v or []) for k, v in a.items()}, budgets)
        if notes:
            probs.append(f"{sid}: {notes} runs were out of range, out of order, reused or over budget (trimmed)")
        vo.update({sh: {"spans": sp} for sh, sp in spans.items()})
    (R / "video" / "voiceover.json").write_text(json.dumps(vo, ensure_ascii=False, indent=1), encoding="utf-8")
    return probs
