"""Pick one draft per scene of a tale from the judges' marks.

  python3 scripts/pick_tale.py RUN_DIR PREFIX [--world WORLD_DIR] [--out PICK.json] [--shortlist N]
      reads RUN_DIR/PREFIX_KEY.json ({neutral id: {"id": "<scene>|<temp>", "k": n}}),
            PREFIX_fid_out*.jsonl (prompts/cham-bam-the.md),
            PREFIX_cohA_out*.jsonl, PREFIX_cohB_out*.jsonl (prompts/cham-mach-lac.md, two judges),
            PREFIX_rb_out*.jsonl (prompts/doc-nguoc.md, read-back against memory; optional)

Key events (2026-12-15): with --world, each key event of the scene (marked "key": true in memory)
that the fidelity judge did not mark done counts as KEY_MISS serious faults. A hard gate (all key
events or nothing) was tried first and traded a clean draft for one with four majors over a
half-done key event. Then only drafts with at least half the events done stay, when there are any.
Both exist because the plain rank picked a draft whose Day-cloth showed the wrong picture, and
another that did 1 event in 6.

Rank, in order: narration person right; fewest serious faults (fidelity contradicts + invented,
the mean of the two coherence judges' majors, read-back majors); most events done; fewest minor
coherence issues. With --shortlist N it also writes the top N per scene to PREFIX_shortlist.json: since
2026-12-15 this rank only makes the shortlist, and scripts/pick_context.py chooses by reading the
candidates in place between their neighbours. Read-back majors count as serious because a scene that breaks a fact held
elsewhere breaks the tale, however good it is alone (2026-12-14).
"""
import glob
import json
import sys
from collections import defaultdict


def load(p):
    return [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]


def merged(rd, pat):
    return {x["id"]: x for f in sorted(glob.glob(f"{rd}/{pat}")) for x in load(f)}


def stats(i, fid, cA, cB, rb):
    f = fid[i]
    ev = f.get("events", [])
    maj = [sum(j.get("severity") == "major" for j in c[i].get("issues", [])) for c in (cA, cB)]
    mi = [sum(j.get("severity") != "major" for j in c[i].get("issues", [])) for c in (cA, cB)]
    r = rb.get(i, {}).get("issues", []) if rb else []
    return {"narr": f.get("narration") in (None, "third", "?"),
            "done": sum(e == "done" for e in ev) / max(1, len(ev)),
            "fbad": sum(j.get("type") in ("contradicts", "invented") for j in f.get("issues", [])),
            "majA": maj[0], "majB": maj[1], "maj": sum(maj) / 2, "minor": sum(mi) / 2,
            "rb": sum(j.get("severity") == "major" for j in r)}


KEY_MISS = 1.5


def rank_key(s):
    return (s["narr"], -(s["fbad"] + s["maj"] + s["rb"] + KEY_MISS * s.get("key_miss", 0)), s["done"], -s["minor"])


def key_events(world_dir):
    """{scene id: [0-based indexes of key events]} from the world's journey."""
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
    from authormem.loader import load_world, scenes
    w = load_world(world_dir)
    return {sc["id"]: [n for n, e in enumerate(sc.get("events", [])) if e.get("key")] for _, sc in scenes(w)}


def gate(rows, fid, keys):
    """rows: [(stats, id, key)]. Count missed key events into stats; keep drafts at least half done."""
    for s, i, _ in rows:
        ev = fid[i]["events"]
        s["key_miss"] = sum(n >= len(ev) or ev[n] != "done" for n in (keys or []))
    half = [r for r in rows if r[0]["done"] >= 0.5]
    return half or rows


def main(rd, prefix, out=None, world=None, shortlist=0):
    key = json.load(open(f"{rd}/{prefix}_KEY.json"))
    fid = merged(rd, f"{prefix}_fid_out*.jsonl")
    cA = merged(rd, f"{prefix}_cohA_out*.jsonl")
    cB = merged(rd, f"{prefix}_cohB_out*.jsonl")
    rb = merged(rd, f"{prefix}_rb_out*.jsonl")
    miss = [i for i in key if i not in fid or i not in cA or i not in cB or (rb and i not in rb)]
    if miss:
        sys.exit(f"thiếu kết quả chấm cho {len(miss)} bản: {miss[:8]}")
    by = defaultdict(list)
    for i, k in key.items():
        by[k["id"].split("|")[0]].append((stats(i, fid, cA, cB, rb), i, k))
    keys = key_events(world) if world else {}
    pick, short = {}, {}
    print(f"{'cảnh':6} {'bản':4} {'nặng A/B':>9} {'trái thẻ':>8} {'đọc ngược':>9} {'thiếu then chốt':>15} {'đúng':>5}")
    for sc in sorted(by):
        rows = sorted(gate(by[sc], fid, keys.get(sc)), key=lambda r: rank_key(r[0]), reverse=True)
        for n, (s, i, k) in enumerate(rows[:3]):
            print(f"{sc if n == 0 else '':6} {i:4} {s['majA']:4}/{s['majB']:<4} {s['fbad']:8} {s['rb']:9} {s.get('key_miss', 0):15} {s['done']:5.0%}")
        pick[sc] = rows[0][1]
        # the shortlist keeps only drafts with every key event done, when at least two have them:
        # in round 4 the in-place judges chose a climax where Osbert is never struck down
        whole = [r for r in rows if r[0].get("key_miss", 0) == 0]
        short[sc] = [i for _, i, _ in (whole if len(whole) >= 2 else rows)[:shortlist]]
    json.dump(pick, open(out or f"{rd}/{prefix}_pick.json", "w"), indent=1)
    if shortlist:
        json.dump(short, open(f"{rd}/{prefix}_shortlist.json", "w"), indent=1)
    return pick


if __name__ == "__main__":
    a = sys.argv[1:]
    out = a[a.index("--out") + 1] if "--out" in a else None
    world = a[a.index("--world") + 1] if "--world" in a else None
    n = int(a[a.index("--shortlist") + 1]) if "--shortlist" in a else 0
    main(a[0], a[1], out, world, n)
