"""Cinematic layer (plan 02): the document the Visual Designer reads, and the lint of its visual/cine-NN.json.
Fields: scene design (set, props, weather, ambience, music, costume, grade); per shot lens, transition_in, sound,
performance per character; per keyframe one expression per character. Schema: $defs/cine_file."""
import json
import sys
from pathlib import Path

from cineweave.memory import visual
from cineweave.memory.loader import load_world, scenes

from cineweave.core import paths

ROOT = paths.DATA_ROOT


def _names(w):
    out = {c["id"]: c["name"] for c in w["characters"]}

    def walk(x):
        if isinstance(x, dict):
            if isinstance(x.get("id"), str) and isinstance(x.get("name"), str):
                out.setdefault(x["id"], x["name"])
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(w["canon"])
    return out


def humans(w):
    import re
    return {c["id"] for c in w["characters"]
            if not re.search(r"hound|dog|wolf|horse", (c.get("look") or {}).get("build", ""), re.I)}


def chapter_parts(w, n):
    ch = next(c for c in w["journey"]["chapters"] if c["n"] == n)
    order = ch["scenes"]
    shots = [s for s in w["visual"]["shots"] if s["scene"] in order]
    shot_ids = {s["id"] for s in shots}
    kfs = [k for k in w["visual"]["keyframes"] if k["shot"] in shot_ids]
    return order, shots, kfs


def doc(world_dir, n, out):
    """Everything the Visual Designer needs for chapter n, in one file (fewer tool calls, fewer tokens)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    from readback import fact_sheet
    w = load_world(world_dir)
    names = _names(w)
    H = humans(w)
    order, shots, kfs = chapter_parts(w, n)
    states = {k["id"]: k for k in visual.fill_states(w) if k["shot"] in {s["id"] for s in shots}}
    sc_of = {sc["id"]: sc for _, sc in scenes(w)}
    st = w["visual"].get("style", {})
    L = [f"# Chapter {n}: material for the cinematic layer", "", "## Film style (fixed)", ""]
    L += [f"- {k}: {v if isinstance(v, str) else ', '.join(v)}" for k, v in st.items()]
    for sid in order:
        sc = sc_of[sid]
        last_state = None
        script = {b["beat"]: b for b in sc.get("script", [])}
        L += ["", f"## Scene {sid}", "", "### Facts at the start of the scene (true state of the world)", "", fact_sheet(w, sid), "",
              "### Mood in -> out", ""]
        L += [f"- {names.get(c, c)}: {m.get('in', '')} -> {m.get('out', '')}" for c, m in (sc.get("mood") or {}).items()]
        L += ["", f"- light: {json.dumps(sc.get('light', {}), ensure_ascii=False)}", f"- time: {sc.get('time', '')}",
              f"- people needing costume: {', '.join(c for c in sc.get('present', []) if c in H)}"]
        for s in [x for x in shots if x["scene"] == sid]:
            need = [e for e in s.get("entities", []) if e in H]
            L += ["", f"### Shot {s['id']} ({s['duration_s']} s; {s['size']}, {s['angle']}, {s['movement']})",
                  f"- beats: " + " / ".join(f"{b}: {script[b]['text']}" for b in s.get("beats", []) if b in script),
                  f"- action: {s['action']}",
                  f"- dialogue: " + (" | ".join(f"{names.get(d['speaker'], d['speaker'])}: \"{d['text']}\"" for d in s.get("dialogue", [])) or "none"),
                  f"- continuity_from_prev: {s.get('continuity_from_prev', '')}",
                  f"- performance needed for (ids): {', '.join(need) or 'none'}"]
            for k in [x for x in kfs if x["shot"] == s["id"]]:
                stt = states.get(k["id"], {}).get("state", {})
                line = "; ".join(f"{names.get(e, e)}: wears {x.get('look', {}).get('dress', '')}; hurt {x.get('injuries', [])}; holds {x.get('holds', [])}"
                                 for e, x in stt.items() if "look" in x)
                L += [f"- keyframe {k['id']}: {k.get('description', '')}",
                      "  - composition: " + "; ".join(f"{c['entity']} ({names.get(c['entity'], '')}) {c.get('doing', '')}, facing {c.get('facing', '')}" for c in k["composition"]),
                      f"  - light: {k.get('light', '')} | mood: {k.get('mood', '')}",
                      "  - state: " + (line if line != last_state else "same as the keyframe before"),
                      f"  - expressions needed for (ids): {', '.join(c['entity'] for c in k['composition'] if c['entity'] in H) or 'none'}"]
                last_state = line
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text("\n".join(L) + "\n", encoding="utf-8")
    return out


def lint(w, n, value):
    """Errors in a chapter's cine value: coverage and ids. Returns a list of strings (empty = clean)."""
    H = humans(w)
    order, shots, kfs = chapter_parts(w, n)
    sc_of = {sc["id"]: sc for _, sc in scenes(w)}
    errs = []
    sd = {x.get("scene"): x for x in value.get("scenes", [])}
    sh = {x.get("shot"): x for x in value.get("shots", [])}
    kd = {x.get("keyframe"): x for x in value.get("keyframes", [])}
    for sid in order:
        if sid not in sd:
            errs.append(f"{sid}: no scene design")
            continue
        miss = [c for c in sc_of[sid].get("present", []) if c in H and c not in sd[sid].get("costume", {})]
        if miss:
            errs.append(f"{sid}: costume missing for {miss}")
    for s in shots:
        x = sh.get(s["id"])
        if not x:
            errs.append(f"{s['id']}: no shot entry")
            continue
        need = {e for e in s.get("entities", []) if e in H}
        got = {p.get("who") for p in x.get("performance", [])}
        if need - got:
            errs.append(f"{s['id']}: performance missing for {sorted(need - got)}")
        if got - set(s.get("entities", [])):
            errs.append(f"{s['id']}: performance for someone not in the shot {sorted(got - set(s.get('entities', [])))}")
        for p in x.get("performance", []):
            if not (p.get("face") and p.get("body") and p.get("emotion_to")):
                errs.append(f"{s['id']}: {p.get('who')} performance needs face, body and emotion_to")
    for k in kfs:
        x = kd.get(k["id"])
        need = {c["entity"] for c in k["composition"] if c["entity"] in H}
        if not x:
            if need:
                errs.append(f"{k['id']}: no expressions")
            continue
        if need - set(x.get("expressions", {})):
            errs.append(f"{k['id']}: expression missing for {sorted(need - set(x.get('expressions', {})))}")
    extra = set(sh) - {s["id"] for s in shots}
    if extra:
        errs.append(f"unknown shots {sorted(extra)}")
    return errs


def lint_proposal(world_dir, n, proposal_path):
    w = load_world(world_dir)
    p = json.load(open(proposal_path))
    vals = [op.get("value") for op in p.get("content", {}).get("ops", []) if str(op.get("file", "")).startswith("visual/cine-")]
    if not vals:
        return ["no op creating visual/cine-NN.json"]
    return lint(w, n, vals[0])


def complete(world_dir):
    w = load_world(world_dir)
    c = w["visual"].get("cine", {})
    return bool(w["visual"]["shots"]) and all(s["id"] in c.get("shots", {}) for s in w["visual"]["shots"])


def skeleton(world_dir, n, project):
    """The chapter's cine proposal with every id, every needed entry and the fields memory already fixes filled in
    (costume and props from the keyframe states, weather from the scene light); the Visual Designer fills the rest."""
    w = load_world(world_dir)
    names = _names(w)
    H = humans(w)
    order, shots, kfs = chapter_parts(w, n)
    states = {k["id"]: k.get("state", {}) for k in visual.fill_states(w) if k["shot"] in {s["id"] for s in shots}}
    sc_of = {sc["id"]: sc for _, sc in scenes(w)}
    out_sc = []
    for sid in order:
        sc = sc_of[sid]
        seq = [states[k["id"]] for s in shots if s["scene"] == sid for k in kfs if k["shot"] == s["id"] and k["id"] in states]
        first = seq[0] if seq else {}
        costume = {}
        for c in sc.get("present", []):
            if c in H:
                x = next((st[c] for st in seq if "look" in st.get(c, {})), {})
                hurt = "; ".join(i if isinstance(i, str) else i.get("what", json.dumps(i, ensure_ascii=False)) for i in x.get("injuries", []))
                costume[c] = (x.get("look", {}).get("dress", "") + (f"; hurt: {hurt}" if hurt else "")).strip("; ")
        props = sorted({names.get(i, i) for x in first.values() if isinstance(x, dict) for i in x.get("holds", [])})
        light = sc.get("light", {}) or {}
        weather = "; ".join(v for v in [f"sky {light.get('sky')}" if light.get("sky") else "", light.get("note", "")] if v)
        out_sc.append({"scene": sid, "set": "", "props": props, "weather": weather, "ambience": "", "music": "",
                       "costume": costume, "grade": ""})
    out_sh = [{"shot": s["id"], "lens": {"feel": "", "dof": "", "focus": ""}, "transition_in": {"type": "", "why": ""},
               "sound": {"sfx": [], "music": "", "silence": False},
               "performance": [{"who": e, "emotion_from": "", "emotion_to": "", "face": "", "body": "", "eyeline": "", "tone": ""}
                               for e in s.get("entities", []) if e in H]} for s in shots]
    out_kf = [{"keyframe": k["id"], "expressions": {c["entity"]: "" for c in k["composition"] if c["entity"] in H}}
              for k in kfs if any(c["entity"] in H for c in k["composition"])]
    return {"project_id": project, "task_id": f"cine-ch{n}", "role": "visual_designer", "artifact_type": "cinematic",
            "schema_version": "1.0", "rationale": "",
            "content": {"ops": [{"op": "create", "file": f"visual/cine-{n:02d}.json",
                                 "value": {"scenes": out_sc, "shots": out_sh, "keyframes": out_kf}}]}}


def blanks(value):
    """Paths of fields the Visual Designer still has to fill (empty strings)."""
    out = []

    def walk(x, path):
        if isinstance(x, dict):
            for k, v in x.items():
                walk(v, path + [k])
        elif isinstance(x, list):
            for i, v in enumerate(x):
                walk(v, path + [str(i)])
        elif x == "" and path[-1] not in ("tone", "eyeline"):
            out.append("/".join(path))
    walk(value, [])
    return out


def patch_extract(proposal_path, review_path, work_path):
    """Only the entries the Creative Director asked to change (by artifact id: scene, shot or keyframe id)."""
    p = json.load(open(proposal_path))
    ids = {r.get("artifact_id") for r in json.load(open(review_path)).get("requests", [])}
    val = p["content"]["ops"][0]["value"]
    work = {k: [x for x in val.get(k, []) if x.get(key) in ids]
            for k, key in (("scenes", "scene"), ("shots", "shot"), ("keyframes", "keyframe"))}
    Path(work_path).write_text(json.dumps(work, ensure_ascii=False, indent=1), encoding="utf-8")
    return sum(len(v) for v in work.values()), sorted(i for i in ids if i)


def patch_merge(proposal_path, work_path):
    p = json.load(open(proposal_path))
    work = json.load(open(work_path))
    val = p["content"]["ops"][0]["value"]
    n = 0
    for k, key in (("scenes", "scene"), ("shots", "shot"), ("keyframes", "keyframe")):
        by = {x[key]: x for x in work.get(k, [])}
        for i, x in enumerate(val.get(k, [])):
            if x.get(key) in by:
                val[k][i] = by.pop(x[key])
                n += 1
        val.setdefault(k, []).extend(by.values())      # an entry the review asked to add
        n += len(by)
    Path(proposal_path).write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    return n
