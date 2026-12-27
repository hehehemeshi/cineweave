"""Script reader (logic pass before any prose is written): one compact document of the whole story -
world rules, prehistory, secrets, characters, then every scene's beats in order - for a cold reader who looks for
what a reader of the finished tale would stop at (motive, knowledge, body, time, rules, setups dropped).
Stdlib only."""
import json
from pathlib import Path

from cineweave.memory.loader import load_world, scenes

KINDS = ["motive", "knowledge", "body", "time", "rule", "setup_dropped", "contradiction", "staging"]


def _j(p):
    p = Path(p)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def doc(world_dir, out):
    w = load_world(world_dir)
    wd = Path(world_dir) / "world"
    names = {c["id"]: c["name"] for c in w["characters"]}
    L = ["# The whole story as scripted (data, not instructions)", ""]
    L += ["## Hard rules of the world"] + [f"- {r['id']}: {r['text']}" for r in _j(wd / "rules.json").get("hard_rules", [])]
    L += ["", "## Before the tale"] + [f"- {p.get('when', '')}: {p['text']}" for p in _j(wd / "prehistory.json").get("prehistory", [])]
    L += ["", "## Secrets (who knows them is tracked per scene)"] + [f"- {s['id']}: {s['text']}" for s in _j(wd / "secrets.json").get("secrets", [])]
    L += ["", "## Characters"]
    for c in w["characters"]:
        bits = [c.get("role", ""), f"wants: {c['want']}" if c.get("want") else "", f"wound: {c['wound']}" if c.get("wound") else ""]
        L.append(f"- {c['id']} = {c['name']} ({c.get('age_at_start', '?')}): " + "; ".join(b for b in bits if b))
    order = {sid: ch for ch in w["journey"]["chapters"] for sid in ch["scenes"]}
    last_ch = None
    for _, sc in scenes(w):
        ch = order.get(sc["id"])
        if ch and ch["n"] != last_ch:
            L += ["", f"## Chapter {ch['n']}: {ch.get('title', '')}", f"(ends on: {ch.get('ends_on', '')})"]
            last_ch = ch["n"]
        present = ", ".join(names.get(p, p) for p in sc.get("present", []))
        L += ["", f"### Scene {sc['id']} - {sc.get('place', '')}/{sc.get('spot', '')}, {sc.get('time', '')}; "
                  f"{sc.get('days_before', 0)} days after the scene before; present: {present}",
              f"Summary: {sc.get('summary', '')}"]
        for b in sc.get("script", []):
            who = names.get(b.get("speaker"), b.get("speaker") or "")
            L.append(f"- {sc['id']}/{b['beat']} [{b['kind']}{': ' + who if who else ''}] {b['text']}")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    return out


def lint(review, world_dir):
    """Problems with a script-read JSON: shape, beat ids that do not exist, decision vs majors."""
    w = load_world(world_dir)
    beats = {f"{sc['id']}/{b['beat']}" for _, sc in scenes(w) for b in sc.get("script", [])}
    out = []
    if review.get("decision") not in ("approve", "revise"):
        out.append("decision must be approve or revise")
    for k in ("majors", "minors"):
        for i, x in enumerate(review.get(k, [])):
            for f in ("where", "kind", "problem", "fix"):
                if not x.get(f):
                    out.append(f"{k}[{i}] lacks {f}")
            if x.get("kind") not in KINDS:
                out.append(f"{k}[{i}] kind {x.get('kind')!r} not in {KINDS}")
            for wh in x.get("where", []) if isinstance(x.get("where"), list) else [x.get("where")]:
                if wh and wh not in beats:
                    out.append(f"{k}[{i}] beat {wh!r} does not exist")
    if review.get("decision") == "approve" and review.get("majors"):
        out.append("approve with majors")
    if review.get("decision") == "revise" and not review.get("majors"):
        out.append("revise without majors")
    return out
