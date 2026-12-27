"""How far the pipeline's Qwen judge agrees with the Claude judges of 2026-12-14 on the 96 old drafts.
  python3 -I scripts/judge_agree.py RUN_DIR      # RUN_DIR holds judge_val_out.jsonl from the write notebook
Standard library only.
"""
import json
import sys
from pathlib import Path

from cineweave.core import paths  # noqa: E402

ROOT = paths.DATA_ROOT
V4 = ROOT / "runs" / "morris-qwen3-14b-v4"


def judgeval(out_dir):
    out = {json.loads(l)["id"]: json.loads(l) for l in open(Path(out_dir) / "judge_val_out.jsonl")}
    key = json.load(open(V4 / "w8_KEY.json"))
    fid, coh = {}, {}
    for i in range(1, 5):
        for l in open(V4 / f"w8_fid_out{i}.jsonl"):
            x = json.loads(l)
            fid[x["id"]] = x
        for l in open(V4 / f"w8_coh_out{i}.jsonl"):
            x = json.loads(l)
            coh[x["id"]] = x
    rows = []
    for wid, o in out.items():
        if wid in fid and wid in coh:
            serious = sum(1 for i in fid[wid].get("issues", []) if i["type"] in ("contradicts", "invented")) + \
                sum(1 for i in coh[wid].get("issues", []) if i.get("severity") == "major")
            missing = sum(1 for e in fid[wid]["events"] if e != "done")
            q = len(o.get("major", [])) + len(o.get("missing_events", []))
            rows.append((key[wid]["id"], q, serious + missing, serious))

    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i])
        r = [0] * len(v)
        for p, i in enumerate(o):
            r[i] = p
        return r

    def spear(a, b):
        ra, rb = rank(a), rank(b)
        n = len(a)
        ma, mb = sum(ra) / n, sum(rb) / n
        num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
        den = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** 0.5
        return num / den if den else 0
    print(f"{len(rows)} drafts. Spearman, Qwen judge problems vs Claude judges' (faults + missing events): "
          f"{spear([r[1] for r in rows], [r[2] for r in rows]):.2f}; vs serious faults only: {spear([r[1] for r in rows], [r[3] for r in rows]):.2f}")
    by = {}
    for r in rows:
        by.setdefault(r[0], []).append(r)
    got = [min(rs, key=lambda r: r[1])[2] for rs in by.values()]
    avg = [sum(r[2] for r in rs) / len(rs) for rs in by.values()]
    best = [min(r[2] for r in rs) for rs in by.values()]
    f = lambda v: sum(v) / len(v)
    print(f"per card, Claude-counted problems of the draft the Qwen judge picks: {f(got):.2f}; average draft {f(avg):.2f}; best {f(best):.2f}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    judgeval(sys.argv[1])
