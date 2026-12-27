"""Read-back: check written scenes against the memory, so drafts that break facts held elsewhere in
the story are caught before they are picked. Added 2026-12-14, after a reader of the whole tale found
an old man who should be young, an aunt who should be a grandmother and a hero contradicting his own
story: each scene was written alone, and nothing compared the text with what the memory knew.

  python3 scripts/readback.py sheet WORLD SCENE_ID...            # print the fact sheets (to look at)
  python3 scripts/readback.py pack WORLD IN_JSONL OUT_JSONL [--key KEY.json]
        IN_JSONL lines: {"id": "<draft id>", "scene": "<scene id>", "text": "..."}; writes judge input
        lines {"id", "facts", "text"} for prompts/doc-nguoc.md
  python3 scripts/readback.py tally OUT1.jsonl [OUT2.jsonl ...]  # majors per id

The fact sheet is the memory's state at the start of the scene (tier 2 and tier 3), in plain
English, plus what the scene's own events change. The writer never sees it; only the judge does.
"""
import json
import sys
from collections import Counter
from pathlib import Path

from cineweave.core import paths  # noqa: E402

ROOT = paths.DATA_ROOT
from cineweave.writing.card import cut_card  # noqa: E402
from cineweave.memory.loader import load_world, scenes  # noqa: E402
from cineweave.writing.train_card import KNOW_TEXT, _know_status  # noqa: E402

KNOW_EN = {**KNOW_TEXT["en"], "none": "does not know", "knows": "knows", "suspects": "suspects"}


def fact_sheet(world, scene_id):
    full = cut_card(world, scene_id, allow_draft=True)
    sc = next(s for _, s in scenes(world) if s["id"] == scene_id)
    t = full.get("time") or {}
    out = [f"Scene {scene_id}. Day {t.get('day')} of the tale, {t.get('season', '')}"
           + "".join(f"; {n['name']}" for n in t.get("named", []))]
    cont = full.get("continuity") or {}
    if cont.get("previous"):
        out.append(f"Just before this scene: {cont['previous']}")
    out.append("Back-story (true, whether or not anyone says it):")
    out += [f"- {p.get('when', '')}: {p['text']}" for p in full.get("prehistory", [])]
    out.append("People on stage (as they are when the scene opens):")
    hurts = {x["name"]: x.get("injuries") or [] for x in full.get("power", [])}
    for x in full["present"]:
        look = x.get("look") or {}
        bits = [f"{x.get('gender', '')}, {x.get('age')} years old", x.get("role")]
        if x.get("known_as"):
            bits.append(f"goes by the name {x['known_as']}")
            blind = [n for n in (x.get("known_as_blind") or [])]
            if blind:
                bits.append(f"{', '.join(blind)} do not know the true name yet")
        bits += [f"{k}: {v}" for k, v in look.items() if k in ("build", "face", "dress", "marks")]
        if x.get("wound"):
            bits.append(f"past: {x['wound']}")
        bits.append("hurt: " + (", ".join(hurts.get(x["name"])) or "nothing"))
        out.append(f"- {x['name']}: " + "; ".join(b for b in bits if b))
    if full.get("relations"):
        out.append("How they stand to each other:")
        out += [f"- {r['from']} to {r['to']}: {r.get('type', '')}, {r.get('feeling', '')}" for r in full["relations"]]
    if full.get("items"):
        out.append("Things and who holds them:")
        out += [f"- {i['name']} ({i.get('detail', '')}): held by {i.get('holder')}" for i in full["items"]]
    if full.get("secrets"):
        out.append("Who knows what (\"comes to ...\" means only from this scene on):")
        for s in full["secrets"]:
            for n, v in s["status"].items():
                if n in ("người đọc", "the reader"):
                    continue
                out.append(f"- {n} {KNOW_EN.get(_know_status(v), v)}: {s['text']}")
    if full.get("oaths"):
        out.append("Oaths in force: " + "; ".join(full["oaths"]))
    if full.get("hard_rules"):
        out.append("Rules of the world: " + " ".join(full["hard_rules"]))
    out.append("What this scene is meant to do (events, in order):")
    out += [f"{n}. {e['text']}" for n, e in enumerate(sc.get("events", []), 1)]
    nxt = cont.get("next")
    if nxt:
        out.append(f"What comes after (must stay possible): {nxt}")
    return "\n".join(out)


def pack(world_dir, in_file, out_file):
    world = load_world(world_dir)
    cache = {}
    n = 0
    with open(out_file, "w", encoding="utf-8") as f:
        for line in open(in_file, encoding="utf-8"):
            if not line.strip():
                continue
            r = json.loads(line)
            if r["scene"] not in cache:
                cache[r["scene"]] = fact_sheet(world, r["scene"])
            f.write(json.dumps({"id": r["id"], "facts": cache[r["scene"]], "text": r["text"]}, ensure_ascii=False) + "\n")
            n += 1
    print(f"{n} bản → {out_file}")


def tally(files):
    major, minor = Counter(), Counter()
    for fn in files:
        for line in open(fn, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                for i in r.get("issues", []):
                    (major if i.get("severity") == "major" else minor)[r["id"]] += 1
    return major, minor


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "sheet":
        w = load_world(args[0])
        for sid in args[1:]:
            print(fact_sheet(w, sid), end="\n\n")
    elif cmd == "pack":
        pack(args[0], args[1], args[2])
    elif cmd == "tally":
        ma, mi = tally(args)
        for i in sorted(set(ma) | set(mi)):
            print(i, ma[i], mi[i])
    else:
        sys.exit(__doc__)
