"""Final video script: shots (camera, seconds, action) + voice-over cut verbatim from the final prose + dialogue
+ one image prompt per keyframe, built from memory state. Only the voice-over choice is a model's (an excerpt
picker that may copy, never write); everything else is code."""
import json
import re
from pathlib import Path

from cineweave.memory import visual
from cineweave.memory.loader import load_world, scenes

WPS = 2.4          # spoken words per second for the budget
from cineweave.core import paths

ROOT = paths.DATA_ROOT


def _norm(t):
    return re.sub(r"\s+", " ", t.replace("“", '"').replace("”", '"').replace("’", "'")).strip()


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


def ordered_shots(w):
    order = [sid for ch in w["journey"]["chapters"] for sid in ch["scenes"]]
    shots = w["visual"]["shots"]
    return sorted(shots, key=lambda s: (order.index(s["scene"]), shots.index(s)))


def _talk(s, script, names):
    lines = s.get("dialogue") or [{"speaker": script[b].get("speaker"), "text": script[b]["text"]}
                                  for b in s.get("beats", []) if b in script and script[b]["kind"] == "dialogue"]
    return [{"speaker": names.get(d["speaker"], d["speaker"]), "text": d["text"]} for d in lines]


def budget(s, talk):
    spoken = sum(len(d["text"].split()) for d in talk)
    return max(0, int(s["duration_s"] * WPS) - spoken)


def voiceover_doc(world_dir, R):
    """The document the excerpt picker reads: per scene the final prose, then its shots with word budgets."""
    w = load_world(world_dir)
    names = _names(w)
    sc_of = {sc["id"]: sc for _, sc in scenes(w)}
    parts, by_scene = [], {}
    for s in ordered_shots(w):
        by_scene.setdefault(s["scene"], []).append(s)
    for sid, shots in by_scene.items():
        script = {b["beat"]: b for b in sc_of[sid].get("script", [])}
        prose = (R / "prose" / f"{sid}.txt").read_text(encoding="utf-8")
        parts.append(f"\n# Scene {sid}\n\n## Final prose (copy from here only)\n\n{prose}\n\n## Shots")
        for s in shots:
            talk = _talk(s, script, names)
            beats = "; ".join(visual_text(script[b]["text"], names) for b in s.get("beats", []) if b in script)
            parts.append(f"\n### {s['id']} ({s['duration_s']} s, voice-over budget {budget(s, talk)} words)\n"
                         f"- on screen: {s['action']}\n- beats: {beats}\n"
                         f"- spoken on screen: " + (" | ".join(f"{d['speaker']}: \"{d['text']}\"" for d in talk) or "nothing"))
    doc = R / "video" / "voiceover_doc.md"
    doc.parent.mkdir(parents=True, exist_ok=True)
    doc.write_text("\n".join(parts), encoding="utf-8")
    return doc


def check_voiceover(world_dir, R):
    """Problems in R/video/voiceover.json: missing shots, text not verbatim in the final prose, over budget, reuse."""
    w = load_world(world_dir)
    names = _names(w)
    sc_of = {sc["id"]: sc for _, sc in scenes(w)}
    vo = json.load(open(R / "video" / "voiceover.json"))
    prose = {sid: _norm((R / "prose" / f"{sid}.txt").read_text(encoding="utf-8")) for sid in sc_of
             if (R / "prose" / f"{sid}.txt").exists()}
    probs, used = [], {}
    for s in ordered_shots(w):
        if s["id"] not in vo:
            probs.append(f"{s['id']}: missing")
            continue
        spans = vo[s["id"]].get("spans", [])
        script = {b["beat"]: b for b in sc_of[s["scene"]].get("script", [])}
        b = budget(s, _talk(s, script, names))
        n = sum(len(x.split()) for x in spans)
        if n > b * 1.15 + 3:
            probs.append(f"{s['id']}: {n} words over budget {b}")
        for x in spans:
            if _norm(x) not in prose.get(s["scene"], ""):
                probs.append(f"{s['id']}: not verbatim in the prose: {x[:60]}")
            if _norm(x) in used:
                probs.append(f"{s['id']}: span already used in {used[_norm(x)]}")
            used[_norm(x)] = s["id"]
    return probs


def _look(e, st, names):
    lk = st.get("look", {})
    bits = [lk.get(k) for k in ("build", "face", "marks", "dress") if lk.get(k)]
    if st.get("injuries"):
        bits.append("hurt: " + "; ".join(i if isinstance(i, str) else i.get("what", str(i)) for i in st["injuries"]))
    if st.get("holds"):
        bits.append("holding " + ", ".join(names.get(i, i) for i in st["holds"]))
    if st.get("alive") is False:
        bits.append("dead")
    return f"{names.get(e, e)} ({'; '.join(bits)})" if bits else names.get(e, e)


def image_prompt(kf, sh, w, names):
    style = w["visual"].get("style", {})
    style = style.get("style", style)
    who = []
    for c in kf.get("composition", []):
        e = c["entity"]
        st = kf.get("state", {}).get(e)
        label = _look(e, st, names) if st and "look" in st else names.get(e, e)
        expr = ((w["visual"].get("cine") or {}).get("keyframes", {}).get(kf["id"], {}).get("expressions", {}) or {}).get(e, "")
        who.append(f"{label}: {c.get('doing', '')}{'; ' + expr if expr else ''}, {c.get('region', '')} {c.get('depth', '')}".strip(", "))
    return {
        "prompt": " ".join(x for x in [
            f"{sh['size'].replace('_', ' ')} shot, {sh['angle'].replace('_', ' ')} angle.",
            kf.get("description", ""),
            "In frame: " + " | ".join(who) + "." if who else "",
            f"Light: {kf.get('light', '')}." if kf.get("light") else "",
            f"Colour: {kf.get('colour', '')}." if kf.get("colour") else "",
            f"Mood: {kf.get('mood', '')}." if kf.get("mood") else "",
            f"Style: {style.get('tone', '')}; {style.get('lens_feel', '')}; materials {style.get('materials', '')}." if style else "",
        ] if x),
        "negative": style.get("avoid", "") if style else "",
    }


def build(world_dir, R):
    w = load_world(world_dir)
    names = _names(w)
    sc_of = {sc["id"]: sc for _, sc in scenes(w)}
    chap = {sid: ch for ch in w["journey"]["chapters"] for sid in ch["scenes"]}
    kfs = {}
    for kf in visual.fill_states(w):
        kfs.setdefault(kf["shot"], []).append(kf)
    vo = json.load(open(R / "video" / "voiceover.json"))
    cine = w["visual"].get("cine") or {}
    t, out = 0.0, []
    for s in ordered_shots(w):
        script = {b["beat"]: b for b in sc_of[s["scene"]].get("script", [])}
        talk = _talk(s, script, names)
        out.append({"shot": s["id"], "chapter": chap[s["scene"]]["n"], "scene": s["scene"],
                    "start_s": round(t, 1), "end_s": round(t + s["duration_s"], 1), "duration_s": s["duration_s"],
                    "camera": {"size": s["size"], "angle": s["angle"], "movement": s["movement"]},
                    "action": visual_text(s["action"], names), "continuity": s.get("continuity_from_prev", ""),
                    "voice_over": " ".join(vo.get(s["id"], {}).get("spans", [])), "dialogue": talk,
                    "cine": _shot_cine(cine.get("shots", {}).get(s["id"]), names),
                    "frames": [{"keyframe": k["id"], **image_prompt(k, s, w, names)} for k in kfs.get(s["id"], [])]})
        t += s["duration_s"]
    cast = []
    for c in w["characters"]:
        lk = c.get("look", {})
        cast.append({"id": c["id"], "name": c["name"], "voice": ", ".join(x for x in [c.get("gender", ""), f"{c['age_at_start']} years" if c.get("age_at_start") else "",
                                                         (c.get("voice") or {}).get("register", "") if isinstance(c.get("voice"), dict) else ""] if x),
                     "look": "; ".join(f"{k}: {v}" for k, v in lk.items() if v)})
    places = []
    for p in w["canon"].get("places", []):
        places.append({"name": p["name"], "look": p.get("terrain", ""),
                       "spots": [{"name": x["name"], "look": x.get("detail", "")} for x in p.get("spots", [])]})
    sc_info = {}
    for _, sc in scenes(w):
        sc_info[sc["id"]] = {"place": visual_text(" / ".join(x for x in [sc.get("place", ""), sc.get("spot", "")] if x), names),
                             "time": sc.get("time", ""),
                             "light": visual_text((sc.get("light") or {}).get("note", ""), names),
                             "arc": {names.get(c, c): f"{m.get('in', '')} -> {m.get('out', '')}" for c, m in (sc.get("mood") or {}).items()},
                             "design": _scene_design((w["visual"].get("cine") or {}).get("scenes", {}).get(sc["id"]), names)}
    style = w["visual"].get("style", {})
    data = {"scenes": sc_info, "title": re.sub(r"\s*\(.*\)$", "", str(w["canon"].get("meta", {}).get("name", Path(world_dir).name))),
            "total_s": round(t, 1), "style": style.get("style", style), "cast": cast, "places": places, "shots": out}
    return data


def _scene_design(d, names):
    if not d:
        return {}
    return {"set": d.get("set", ""), "props": d.get("props", []), "weather": d.get("weather", ""), "ambience": d.get("ambience", ""),
            "music": d.get("music", ""), "grade": d.get("grade", ""),
            "costume": {names.get(k, k): v for k, v in (d.get("costume") or {}).items()}}


def _shot_cine(c, names):
    if not c:
        return {}
    return {"lens": c.get("lens", {}), "transition_in": c.get("transition_in", {}), "sound": c.get("sound", {}),
            "performance": [{**p, "who": names.get(p.get("who"), p.get("who"))} for p in c.get("performance", [])]}


def visual_text(t, names):
    return re.sub(r"\b[a-z]{1,3}_[a-z0-9_]+\b", lambda m: names.get(m.group(0), m.group(0)), t)


def _tc(s):
    return f"{int(s // 60):02d}:{int(s % 60):02d}"


def to_md(d):
    L = [f"# {d['title']} - kịch bản video", "",
         f"Tổng thời lượng: {_tc(d['total_s'])} ({len(d['shots'])} shot, "
         f"{sum(len(s['frames']) for s in d['shots'])} khung hình). Lời dẫn (VO) chép nguyên văn từ truyện; thoại theo kịch bản.",
         "", "## Phong cách", ""]
    for k, v in d["style"].items():
        L.append(f"- **{k}**: {v if isinstance(v, str) else ', '.join(v)}")
    L += ["", "## Nhân vật (giữ đồng nhất giữa các khung)", ""]
    L += [f"- **{c['name']}** ({c['voice']}): {c['look']}" for c in d["cast"]]
    L += ["", "## Bối cảnh", ""]
    for p in d["places"]:
        L.append(f"- **{p['name']}**: {p['look']}")
        L += [f"  - {x['name']}: {x['look']}" for x in p["spots"]]
    ch, seen_sc = None, set()
    for s in d["shots"]:
        if s["chapter"] != ch:
            ch = s["chapter"]
            L += ["", f"## Chương {ch}", ""]
        if s["scene"] not in seen_sc:
            seen_sc.add(s["scene"])
            si = d.get("scenes", {}).get(s["scene"], {})
            L += ["", f"#### Cảnh {s['scene']}: {si.get('place', '')}, {si.get('time', '')}"]
            if si.get("light"):
                L.append(f"- **Ánh sáng / không khí của cảnh**: {si['light']}")
            if si.get("arc"):
                L.append("- **Mạch cảm xúc (vào -> ra)**: " + "; ".join(f"{k}: {v}" for k, v in si["arc"].items()))
            dz = si.get("design") or {}
            if dz:
                L += [f"- **Bối cảnh / set**: {dz['set']}", f"- **Đạo cụ**: {', '.join(dz['props'])}",
                      f"- **Thời tiết**: {dz['weather']}", f"- **Âm thanh nền**: {dz['ambience']}", f"- **Nhạc**: {dz['music']}",
                      f"- **Color grade**: {dz['grade']}"] + [f"- **Trang phục, {k}**: {v}" for k, v in dz["costume"].items()]
        cam = s["camera"]
        L += ["", f"### {s['shot']}  [{_tc(s['start_s'])}-{_tc(s['end_s'])}, {s['duration_s']} s]",
              f"- **Máy**: {cam['size']}, {cam['angle']}, {cam['movement']}",
              f"- **Hành động**: {s['action']}"]
        cn = s.get("cine") or {}
        if cn:
            ln, tr, so = cn.get("lens", {}), cn.get("transition_in", {}), cn.get("sound", {})
            L.append(f"- **Ống kính**: {ln.get('feel', '')}, độ sâu {ln.get('dof', '')}" + (f", nét: {ln['focus']}" if ln.get("focus") else ""))
            L.append(f"- **Vào shot**: {tr.get('type', '')}" + (f" ({tr['why']})" if tr.get("why") else ""))
            L.append("- **Âm thanh**: " + "; ".join(x for x in [", ".join(so.get("sfx", [])), f"nhạc: {so['music']}" if so.get("music") else "",
                                                               "im lặng có chủ ý" if so.get("silence") else ""] if x))
            for pf in cn.get("performance", []):
                L.append(f"- **Diễn, {pf['who']}**: {pf.get('emotion_from', '')} -> {pf.get('emotion_to', '')}. Mặt: {pf.get('face', '')}. "
                         f"Thân: {pf.get('body', '')}." + (f" Nhìn: {pf['eyeline']}." if pf.get("eyeline") else "")
                         + (f" Giọng: {pf['tone']}." if pf.get("tone") else ""))
        if s["voice_over"]:
            L.append(f"- **VO**: {s['voice_over']}")
        for dl in s["dialogue"]:
            L.append(f"- **{dl['speaker']}**: \"{dl['text']}\"")
        for f in s["frames"]:
            L.append(f"- **Prompt {f['keyframe']}**: {f['prompt']}")
        if s["frames"] and s["frames"][0]["negative"]:
            L.append(f"- **Tránh**: {s['frames'][0]['negative']}")
    return "\n".join(L) + "\n"
