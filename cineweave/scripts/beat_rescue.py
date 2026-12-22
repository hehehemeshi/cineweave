"""Round 3 for units still missing a story beat: one short card per beat, Qwen writes, Claude picks.

  python3 scripts/beat_rescue.py WORLD pack   -> RUN/rescue/write3_in.jsonl (+ upload folder copy)
  python3 scripts/beat_rescue.py WORLD pick   -> RUN/rescue/pick/pick3_ch*.md + briefs (needs write3_out.jsonl)
  python3 scripts/beat_rescue.py WORLD apply  -> RUN/pick/rescue.json (unit text = its beats' picks joined), then
                                                 delete collect.json so `pipeline run` re-collects.
The prose stays Qwen's; the picker may only choose and cut.
"""
import json, re, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "authormem"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from authormem import pipeline as P

N, TEMP, LEN = 12, 0.9, 70


def main(world, cmd):
    R = P.run_dir(world)
    R3 = R / "rescue"
    if cmd == "pack":
        U = P._j(R / "units.json")
        flagged = P._j(R / "collect.json")["flagged"]
        chosen, _ = P._chosen(R)
        order = [u["id"] for u in U["units"]]
        subs = []
        for u in U["units"]:
            if u["id"] not in flagged:
                continue
            head, _, rest = u["card"].partition("\nJust before: ")
            tail = rest.split("\nEvents:\n", 1)[1]
            tail = re.sub(r"^\d+\. .*\n?", "", tail, flags=re.M)
            tail = re.sub(r"Length: about \d+ words", f"Length: about {LEN} words", tail)
            prev = chosen.get(order[order.index(u["id"]) - 1], "") if order.index(u["id"]) else ""
            for j, m in enumerate(u["must"]):
                n = max(LEN, len(m.split()) + 40)
                before = u["before"] if j == 0 else u["must"][j - 1]
                subs.append({**{k: u[k] for k in ("scene", "facts")}, "id": f"{u['id']}.b{j + 1}", "parent": u["id"],
                             "beats": [u["beats"][j]], "must": [m], "before": before, "length": n,
                             "prefix": " ".join(prev.split()[-300:]) if j == 0 else "",
                             "card": re.sub(r"Length: about \d+ words", f"Length: about {n} words",
                                                  f"{head}\nJust before: {before}\nEvents:\n1. {m}\n{tail}".strip())})
        P._put(R3 / "units.json", {"known": U["known"], "units": subs})
        P._put(R3 / "config.json", {"keep": 5})
        with open(R3 / "write3_in.jsonl", "w") as f:
            for s in subs:
                f.write(json.dumps(P._job(P.cfg(R), {"id": s["id"], "card": s["card"], "prefix": s["prefix"], "length": s["length"], "n": N,
                                    "temperature": TEMP}), ensure_ascii=False) + "\n")
        up = P.ROOT / "upload-g4" / "pipeline" / Path(world).name
        shutil.copy(R3 / "write3_in.jsonl", up / "write3_in.jsonl")
        print(f"{len(subs)} beat cards from {len(flagged)} units -> {P._rel(up / 'write3_in.jsonl')}")
    elif cmd == "pick":
        subs = P._j(R3 / "units.json")["units"]
        pre = {s["id"]: s["prefix"] for s in subs if s["prefix"]}
        short = P._shortlist(R3, "write3", pre)
        P._put(R3 / "pick" / "short3.json", short)
        (R3 / "pick").mkdir(exist_ok=True)
        print(P._pick_doc(world, R3, 3, short, context=pre))
    elif cmd == "apply":
        subs = P._j(R3 / "units.json")["units"]
        short = P._j(R3 / "pick" / "short3.json")
        picks = {}
        for f in sorted((R3 / "pick").glob("pick3_ch*.json")):
            picks.update(P._j(f))
        res, report = {}, []
        for s in subs:
            p = picks.get(s["id"], {})
            cand = {c["letter"]: c["text"] for c in short.get(s["id"], [])}
            t = P._cut(cand[p["pick"]], p.get("end")) if p.get("pick") in cand else ""
            res.setdefault(s["parent"], []).append(t)
            report.append(f"{s['id']}: {p.get('pick')} redo={p.get('redo')} {'; '.join(p.get('problems', []))}")
        P._put(R / "pick" / "rescue.json", {u: "\n\n".join(x for x in ts if x) for u, ts in res.items()})
        (R / "collect.json").unlink(missing_ok=True)
        print("\n".join(report))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
