"""Choose among a few good drafts per scene by reading each in place, between the chosen neighbours.

Why (2026-12-15): the per-scene judges (pick_tale.py) see one draft alone. In round 3 they chose a new
bridge scene (s1-2) that two readers of the whole tale later found worse than the old one: it invented
meetings and put the cloak in the wrong hands. Each round fixed some scenes and broke others. So the
per-scene rank now only makes a shortlist, and a judge reading the candidates in place makes the choice.

  python3 scripts/pick_context.py pack RUN_DIR WORLD TALE.json SHORTLIST.json OUT.jsonl
      TALE.json: {scene: draft id} for the whole tale now; SHORTLIST.json: {scene: [draft ids]}.
      Writes OUT.jsonl (one item per scene: before, candidates A.., after, facts) and OUT_KEY.json.
  python3 scripts/pick_context.py tally OUT_KEY.json JUDGE_OUT.jsonl... [--tale TALE.json --out NEW.json]
      Picks per scene the candidate with fewest in-place majors summed over judges; ties go to the
      most "best" votes, then to the shortlist order (the per-scene rank).
  python3 scripts/pick_context.py tale RUN_DIR TALE.json OUT.md "note" [WORLD]
      Writes the tale as markdown from the chosen drafts.

Draft ids come from every RUN_DIR/tale*_KEY.json (neutral id -> {"id": "<scene>|...", "k": n}) with
its tale*_out.jsonl. Neighbours are taken from TALE.json as it is when packing: when a choice changes a
scene, pack again for the scenes next to it.
"""
import glob
import json
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
CHAPTERS = {"weaver-wending": ["The Pilgrim at the Loom", "Mirkhollow", "The Day-cloth", "Ravenhold"],
            "drowned-mere": ["Fire for the Fen-witch", "What the Beast is Made of", "Torches in the Fen", "The Drowned Mere"]}


def _jsonl(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def _json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def drafts(run_dir):
    """{draft id: {"scene", "text"}} for every round in RUN_DIR."""
    out = {}
    for kf in sorted(glob.glob(f"{run_dir}/tale*_KEY.json")):
        m = re.match(r".*/(tale\d+)_KEY\.json$", kf)
        of = f"{run_dir}/{m.group(1)}_out.jsonl" if m else None
        if not of or not Path(of).exists():
            continue
        text = {(x["id"], x["k"]): x["text"] for x in _jsonl(of)}
        for did, v in _json(kf).items():
            if did in out:
                sys.exit(f"draft id {did} appears in two rounds")
            out[did] = {"scene": v["id"].split("|")[0], "text": text[(v["id"], v["k"])]}
    return out


def order(tale):
    return sorted(tale, key=lambda s: [int(n) for n in re.findall(r"\d+", s)])


def pack(run_dir, world_dir, tale, shortlist, out_file, seed=0, sheet=None):
    d = drafts(run_dir)
    if sheet is None:
        from readback import fact_sheet, load_world
        w = load_world(world_dir)
        sheet = lambda sc: fact_sheet(w, sc)  # noqa: E731
    seq = order(tale)
    rnd = random.Random(seed)
    items, key = [], {}
    for sc in order(shortlist):
        cands = list(dict.fromkeys(shortlist[sc]))
        if len(cands) < 2:
            continue
        for c in cands:
            if d[c]["scene"] != sc:
                sys.exit(f"{c} is a draft of {d[c]['scene']}, not {sc}")
        n = seq.index(sc)
        before = d[tale[seq[n - 1]]]["text"] if n > 0 else ""
        after = d[tale[seq[n + 1]]]["text"] if n + 1 < len(seq) else ""
        shown = cands[:]
        rnd.shuffle(shown)
        labels = [chr(65 + i) for i in range(len(shown))]
        key[sc] = {"cid": dict(zip(labels, shown)), "rank": cands}
        items.append({"id": sc, "facts": sheet(sc), "before": before,
                      "candidates": [{"cid": l, "text": d[c]["text"]} for l, c in zip(labels, shown)],
                      "after": after})
    with open(out_file, "w", encoding="utf-8") as f:
        for x in items:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    kf = re.sub(r"\.jsonl$", "", out_file) + "_KEY.json"
    json.dump(key, open(kf, "w"), indent=1)
    return items, key


def tally(key, outs):
    """outs: list of judge outputs (each a list of items). Returns {scene: (draft id, table rows)}."""
    res = {}
    for sc, k in key.items():
        maj, votes = defaultdict(float), defaultdict(int)
        seen = 0
        for out in outs:
            it = next((x for x in out if x["id"] == sc), None)
            if not it:
                continue
            seen += 1
            for c in it["candidates"]:
                maj[k["cid"][c["cid"]]] += sum(i.get("severity") == "major" for i in c.get("issues", []))
            if it.get("best") in k["cid"]:
                votes[k["cid"][it["best"]]] += 1
        if not seen:
            continue
        rows = sorted(k["rank"], key=lambda c: (maj[c], -votes[c], k["rank"].index(c)))
        res[sc] = (rows[0], [(c, maj[c] / seen, votes[c]) for c in rows])
    return res


def write_tale(run_dir, tale, out_md, note, world="weaver-wending"):
    d = drafts(run_dir)
    by_ch = defaultdict(list)
    for sc in order(tale):
        by_ch[int(re.findall(r"\d+", sc)[0])].append(d[tale[sc]]["text"].strip())
    names = CHAPTERS.get(world, [])
    titles = {"weaver-wending": "The Weaver of Wending", "drowned-mere": "The Knight of the Drowned Mere"}
    lines = [f"# {titles.get(world, world)}", f"*{note}*", ""]
    for n in sorted(by_ch):
        title = names[n - 1] if n - 1 < len(names) else ""
        lines.append(f"## Chapter {n}. {title}".rstrip(". ") if title else f"## Chapter {n}")
        lines.append("\n\n* * *\n\n".join(by_ch[n]))
        lines.append("")
    Path(out_md).write_text("\n".join(lines), encoding="utf-8")
    return len(" ".join(lines).split())


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "pack":
        items, _ = pack(a[1], a[2], json.load(open(a[3])), json.load(open(a[4])), a[5])
        print(f"{len(items)} vị trí, {sum(len(x['candidates']) for x in items)} ứng viên -> {a[5]}")
    elif a and a[0] == "tally":
        opt = {a[i]: a[i + 1] for i in range(len(a)) if a[i] in ("--tale", "--out")}
        files = [x for i, x in enumerate(a[2:], 2) if not x.startswith("--") and a[i - 1] not in ("--tale", "--out")]
        res = tally(json.load(open(a[1])), [_jsonl(f) for f in files])
        for sc, (best, rows) in res.items():
            print(sc, "  ".join(f"{c}: {m:.1f} nặng, {v} phiếu" for c, m, v in rows), "->", best)
        if "--tale" in opt:
            tale = json.load(open(opt["--tale"]))
            tale.update({sc: best for sc, (best, _) in res.items()})
            json.dump(tale, open(opt.get("--out", opt["--tale"]), "w"), indent=1)
    elif a and a[0] == "tale":
        print(write_tale(a[1], json.load(open(a[2])), a[3], a[4], *a[5:6]), "chữ")
    else:
        sys.exit(__doc__)
