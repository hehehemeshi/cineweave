"""Production pack for AI video platforms, platform-neutral first, then one rendering per platform.

  generations: the film cut into generation units (<= MAX_GEN s, <= MAX_SHOTS shots, never across a scene),
               each with its shots, dialogue, sound, the elements on screen, a start frame and a continuity card.
  elements:    every character in every look/injury state that appears, plus props and locations, with a fixed
               description to reuse verbatim and the reference pictures to make.
  renderers:   Kling 3.0 (Custom Multi-Shot, "Shot 1 (4s), ...") and Seedance 2.0 (timed segments, Image N refs).
Code only; the content comes from memory and the built video script."""
import csv
import io
import json
import re
from pathlib import Path

from cineweave.memory import visual
from cineweave.memory.loader import load_world, scenes

MAX_GEN = 15        # Kling 3.0: 3-15 s per generation (official user guide, 2026-02)
MIN_GEN = 3
MAX_SHOTS = 5
MAX_IMAGES = 9      # Seedance 2.0 on Dreamina: up to 9 images, 3 videos, 3 audio
KLING_CREDITS = {"1080p_audio": 12, "720p_audio": 9, "1080p": 8, "720p": 6}   # per second, official pricing table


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


def _unid(t, names):
    return re.sub(r"\b[a-z]{1,3}_[a-z0-9_]+\b", lambda m: names.get(m.group(0), m.group(0)), str(t or ""))


def _slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


# ---------- elements ----------
def _variant_key(st):
    return (st.get("look", {}).get("dress", ""), tuple(sorted(str(i) for i in st.get("injuries", []))))


def elements(w, kfs):
    names = _names(w)
    chars = {c["id"]: c for c in w["characters"]}
    style = w["visual"].get("style", {})
    style = style.get("style", style)
    els, by_state = {}, {}
    for kf in kfs:
        for e, st in kf.get("state", {}).items():
            if e not in chars:
                continue
            key = (e,) + _variant_key(st)
            if key in by_state:
                continue
            n = sum(1 for k in by_state if k[0] == e) + 1
            eid = f"{_slug(chars[e]['name'])}-{n}"
            by_state[key] = eid
            lk = st.get("look", {})
            hurt = "; ".join(str(i) for i in st.get("injuries", []))
            base = chars[e].get("look", {}).get("dress", "")
            label = "; ".join(x for x in [hurt, f"dress: {lk.get('dress')}" if lk.get("dress") and lk.get("dress") != base else ""] if x)
            fixed = ", ".join(x for x in [chars[e]["name"], lk.get("build"), lk.get("face"), lk.get("marks"), lk.get("dress"),
                                          f"visibly hurt: {hurt}" if hurt else ""] if x)
            v = chars[e].get("voice") or {}
            animal = bool(re.search(r"hound|dog|wolf|horse", lk.get("build", ""), re.I))
            els[eid] = {"id": eid, "kind": "animal" if animal else "character", "of": chars[e]["name"],
                        "state": label or "as first seen", "fixed_description": fixed,
                        "reference_images": [f"{v_}: {fixed}. Plain neutral background, soft daylight, {style.get('tone', '')}"
                                             for v_ in (["side view standing", "lying down", "head close-up"] if animal else
                                                        ["front view, full body", "three-quarter view, waist up",
                                                         "profile, head and shoulders", "neutral face close-up"])],
                        "voice": None if animal else {
                            "gender": chars[e].get("gender", ""), "age": chars[e].get("age_at_start", ""),
                            "register": v.get("register", "") if isinstance(v, dict) else str(v),
                            "accent": "British English (suggested; change if wanted)"},
                        "sound": (v.get("register", "") if animal and isinstance(v, dict) else "")}
    for it in w["canon"].get("items", []):
        eid = _slug(it["name"].replace("the ", ""))
        els[eid] = {"id": eid, "kind": "prop", "of": it["name"], "state": "", "fixed_description": f"{it['name']}: {it.get('detail', '')}",
                    "reference_images": [f"{it['name']}, {it.get('detail', '')}, studio still life on dark cloth, soft light",
                                         f"{it['name']} held in two hands, close-up"], "voice": None, "sound": ""}
    places = {p["id"]: p for p in w["canon"].get("places", [])}
    spots = {s["id"]: (p, s) for p in places.values() for s in p.get("spots", [])}
    for _, sc in scenes(w):
        p, s = spots.get(sc.get("spot"), (places.get(sc.get("place"), {}), {}))
        nm = s.get("name") or p.get("name", sc.get("place", ""))
        eid = f"{_slug(nm)}-{_slug(str(sc.get('time', '')))}"
        if eid in els:
            continue
        light = (sc.get("light") or {}).get("note", "")
        els[eid] = {"id": eid, "kind": "location", "of": nm, "state": str(sc.get("time", "")),
                    "fixed_description": f"{nm}: {s.get('detail') or p.get('terrain', '')}",
                    "reference_images": [f"Empty establishing view of {nm}: {s.get('detail') or p.get('terrain', '')}. {light}. "
                                         f"{style.get('tone', '')}; {style.get('lens_feel', '')}"],
                    "voice": None, "sound": p.get("signature", "")}
    return els, by_state


# ---------- generations ----------
def _parts(shot):
    """Split a shot longer than MAX_GEN into near-equal parts (each <= MAX_GEN)."""
    d = float(shot["duration_s"])
    k = max(1, -(-int(d) // MAX_GEN))
    return [round(d / k, 1)] * k


def generations(d, w, kfs, els, by_state):
    names = _names(w)
    sc_of = {sc["id"]: sc for _, sc in scenes(w)}
    kf_of = {}
    for kf in kfs:
        kf_of.setdefault(kf["shot"], []).append(kf)
    chars = {c["id"] for c in w["characters"]}
    style = d.get("style", {})
    loc_of = {}
    for eid, e in els.items():
        if e["kind"] == "location":
            loc_of[(e["of"], e["state"])] = eid
    # 1) shot parts, in film order
    units = []
    for s in d["shots"]:
        ps = _parts(s)
        for i, dur in enumerate(ps):
            units.append({"shot": s, "part": i + 1, "of": len(ps), "dur": dur})
    # 2) pack into generations within a scene
    gens, cur = [], []

    def flush():
        if cur:
            gens.append(list(cur))
            cur.clear()
    for u in units:
        if cur and (cur[0]["shot"]["scene"] != u["shot"]["scene"] or sum(x["dur"] for x in cur) + u["dur"] > MAX_GEN
                    or len(cur) >= MAX_SHOTS):
            flush()
        cur.append(u)
    flush()
    out, t = [], 0.0
    for gi, g in enumerate(gens, 1):
        sc = sc_of[g[0]["shot"]["scene"]]
        sinfo = d.get("scenes", {}).get(sc["id"], {})
        shots, el_ids, cont = [], [], {}
        for u in g:
            s = u["shot"]
            kfl = kf_of.get(s["shot"], [])
            kf = kfl[min(u["part"] - 1, len(kfl) - 1)] if kfl else {}
            for e, st in kf.get("state", {}).items():
                if e in chars:
                    eid = by_state.get((e,) + _variant_key(st))
                    if eid and eid not in el_ids:
                        el_ids.append(eid)
                    cont[names.get(e, e)] = {"wearing": st.get("look", {}).get("dress", ""),
                                             "hurt": "; ".join(str(i) for i in st.get("injuries", [])),
                                             "holds": ", ".join(names.get(i, i) for i in st.get("holds", [])),
                                             "alive": st.get("alive", True)}
            for c in kf.get("composition", []):
                if c["entity"].startswith("i_"):
                    pid = _slug(names.get(c["entity"], c["entity"]).replace("the ", ""))
                    if pid in els and pid not in el_ids:
                        el_ids.append(pid)
            first_part = u["part"] == 1
            shots.append({"shot": s["shot"], "part": f"{u['part']}/{u['of']}", "seconds": u["dur"],
                          "size": s["camera"]["size"], "angle": s["camera"]["angle"], "movement": s["camera"]["movement"],
                          "action": s["action"] if first_part else f"(continues) {s['action']}",
                          "picture": _unid(kf.get("description", ""), names),
                          "placement": [f"{names.get(c['entity'], c['entity'])}: {c.get('doing', '')}, {c.get('region', '')} {c.get('depth', '')}, facing {c.get('facing', '')}"
                                        for c in kf.get("composition", [])],
                          "light": kf.get("light", ""), "colour": kf.get("colour", ""), "mood": kf.get("mood", ""),
                          "performance": (s.get("cine") or {}).get("performance", []),
                          "lens": (s.get("cine") or {}).get("lens", {}),
                          "transition_in": (s.get("cine") or {}).get("transition_in", {}) if first_part else {"type": "continuous"},
                          "sound": (s.get("cine") or {}).get("sound", {}),
                          "dialogue": s["dialogue"] if first_part else [],
                          "voice_over": s["voice_over"] if first_part else ""})
        loc = loc_of.get((names.get(sc.get("spot"), ""), str(sc.get("time", "")))) or next(
            (eid for eid, e in els.items() if e["kind"] == "location" and e["state"] == str(sc.get("time", "")) and eid.startswith(_slug(names.get(sc.get("spot"), "") or "x"))), None)
        dur = round(sum(x["seconds"] for x in shots), 1)
        place = next((p for p in w["canon"].get("places", []) if p["id"] == sc.get("place")), {})
        out.append({"id": f"G{gi:03d}", "scene": sc["id"], "start_s": round(t, 1), "seconds": max(MIN_GEN, dur),
                    "location": loc, "elements": el_ids, "setting": f"{sinfo.get('place', '')}, {sinfo.get('time', '')}",
                    "scene_light": sinfo.get("light", ""), "mood_arc": sinfo.get("arc", {}),
                    "ambience": (sinfo.get("design") or {}).get("ambience") or _ambience(place.get("signature", "")),
                    "music": (sinfo.get("design") or {}).get("music", ""),
                    "set": (sinfo.get("design") or {}).get("set", ""), "weather": (sinfo.get("design") or {}).get("weather", ""),
                    "costume": (sinfo.get("design") or {}).get("costume", {}), "grade": (sinfo.get("design") or {}).get("grade", ""),
                    "start_frame": shots[0]["picture"],
                    "continues_from_previous": bool(out and out[-1]["scene"] == sc["id"] and g[0]["part"] > 1),
                    "continuity": cont, "shots": shots, "style": style})
        t += dur
    return out


# ---------- renderers ----------
SOUNDISH = re.compile(r"\b(sound|talks?|sings?|wind|birds?|silence|silent|crackl\w*|bells?|hum\w*|murmur\w*|rustl\w*|water|spring)\b", re.I)


def _ambience(sig):
    keep = [c.strip() for c in re.split(r";|, and |\band\b", sig or "") if SOUNDISH.search(c)]
    return "; ".join(keep)


def _keep_free(style):
    av = style.get("avoid", "")
    return f"Keep it free of {av}." if av else ""


def _style_line(style):
    return "; ".join(x for x in [style.get("tone", ""), style.get("lens_feel", ""),
                                  ("palette " + ", ".join(style["palette"])) if isinstance(style.get("palette"), list) else ""] if x)


def _line(dl, mood):
    tone = mood.get(dl["speaker"], "").split("->")[0].strip()
    return f'{dl["speaker"]}{f" ({tone})" if tone else ""}: "{dl["text"]}"'


def _first(t):
    m = re.match(r"(.+?[.!?])(\s|$)", t or "")
    return m.group(1) if m else (t or "")


def _perf(s, short=False):
    if short:   # Kling: the face only, first clause; the action line already carries the body
        return " ".join(f"{p['who'].split()[0]}: {re.split(r'[;:]', p.get('face', ''))[0].strip()}." for p in s.get("performance", []) if p.get("face"))
    return " ".join(f"{p['who']}: {p.get('face', '')}; {p.get('body', '')}" + (f"; looks at {p['eyeline']}" if p.get("eyeline") else "") + "."
                    for p in s.get("performance", []))


def _lens(s):
    ln = s.get("lens") or {}
    return f"{ln.get('feel', '')} lens, {ln.get('dof', '')} depth of field" + (f", focus on {ln['focus']}" if ln.get("focus") else "") if ln else ""


def _sfx(g):
    fx = [x for s in g["shots"] for x in (s.get("sound") or {}).get("sfx", [])]
    return "; ".join(x for x in [g.get("ambience", ""), ", ".join(dict.fromkeys(fx))] if x)


def _music(g):
    """Music for this generation from the shots' own cue (in / under / out / none); the scene note is the fallback."""
    cues = [str((s.get("sound") or {}).get("music", "")).strip() for s in g["shots"]]
    if any(cues):
        if all(c.lower().startswith("none") for c in cues if c):
            return "none"
        bare = lambda c: c.lower().strip(" .") in ("in", "under", "out")
        what = _first(g.get("music", "")) if any(bare(c) for c in cues) else ""
        return "; ".join(f"shot {i}: {c}" for i, c in enumerate(cues, 1) if c and not c.lower().startswith("none")) \
            + (f" ({what})" if what else "")
    return g.get("music", "")


def kling(gens, els):
    L = ["# Kling 3.0: prompt theo từng lần sinh", "",
         "Bật Multi-Shot → Custom Multi-Shot; đặt số shot và số giây như dưới. Gắn các Element ghi ở mỗi lần sinh "
         "(Bind Subject). Âm thanh: Native Audio. Lời dẫn (VO) không đưa vào đây: thu riêng và ghép khi dựng (dung-phim.csv).", ""]
    for g in gens:
        mood = {k: v for k, v in g["mood_arc"].items()}
        L += [f"## {g['id']}  ({g['scene']}, {g['seconds']} s, {len(g['shots'])} shot)", "",
              f"- **Elements**: {', '.join(g['elements']) or '-'}" + (f"; bối cảnh: {g['location']}" if g["location"] else ""),
              f"- **Khung đầu**: {'dùng khung cuối của ' + 'lần sinh trước' if g['continues_from_previous'] else g['start_frame']}", "",
              "```text",
              f"{g['setting']}. Light: {g['shots'][0]['light']}".strip(),
              f"Style: {g['style'].get('tone', '')}. {_keep_free(g['style'])}"]
        start = len(L) - 2
        for i, s in enumerate(g["shots"], 1):
            talk = " ".join(_line(dl, mood) for dl in s["dialogue"])
            # the start frame (an image) already carries shot 1's picture; later shots get its first sentence only
            pic = "" if i == 1 else _first(s["picture"])
            L.append(f"Shot {i} ({s['seconds']:g}s), {s['size'].replace('_', ' ')}, {s['angle'].replace('_', ' ')}, "
                     f"{s['movement']}{', ' + _lens(s) if _lens(s) else ''}: {s['action']} {pic} {_perf(s, short=True)} "
                     f"{talk}".strip())
        if g.get("set") or g.get("weather"):
            L.insert(start + 1, f"Set: {_first(g.get('set', ''))} Weather: {_first(g.get('weather', ''))}".strip())
        if _sfx(g):
            L.append(f"Sound: {_sfx(g)}.")
        if _music(g):
            L.append(f"Music: {_music(g)}.")
        n = sum(len(x) for x in L[start:])
        L += ["```", f"_{n} ký tự{' - dài, có thể vượt giới hạn ô prompt: rút phần Style hoặc mô tả khung' if n > 2500 else ''}_", ""]
    return "\n".join(L)


def seedance(gens, els):
    L = ["# Seedance 2.0: prompt theo từng lần sinh", "",
         "Chế độ Multiframes; tải ảnh tham chiếu theo đúng thứ tự Image 1, 2… ghi ở mỗi lần sinh (tối đa 9 ảnh). "
         "Thời lượng, tỷ lệ khung hình và ngôn ngữ của Seedance 2.0 chưa đọc được trong tài liệu kỹ thuật: kiểm lại trên Dreamina. "
         "Lời dẫn (VO) thu riêng, ghép khi dựng.", ""]
    for g in gens:
        refs = (g["elements"] + ([g["location"]] if g["location"] else []))[:MAX_IMAGES]
        mood = g["mood_arc"]
        L += [f"## {g['id']}  ({g['scene']}, {g['seconds']} s)", ""]
        L += [f"- Image {i}: {r} — {els[r]['fixed_description'][:160]}" for i, r in enumerate(refs, 1)]
        tag = {els[r]["of"]: f"Image {i}" for i, r in enumerate(refs, 1)}
        L += ["", "```text"]
        t = 0.0
        for i, s in enumerate(g["shots"]):
            a, b = t, t + s["seconds"]
            cut = "" if i == 0 else "Cut to " + s["size"].replace("_", " ") + ": "
            talk = " ".join(_line(dl, mood) for dl in s["dialogue"])
            who = "; ".join(f"{k.split()[0]} is {v}" for k, v in tag.items() if k.split()[0] in s["action"] + s["picture"])
            L.append(f"{a:g}–{b:g}s: {cut}{s['action']} {s['picture']} {_perf(s)} {('(' + who + ')') if who else ''} {talk}".strip())
            t = b
        L += [f"Camera: " + "; ".join(f"{s['size'].replace('_', ' ')}, {s['angle'].replace('_', ' ')}, {s['movement']}" + (f", {_lens(s)}" if _lens(s) else "") for s in g["shots"]),
              *( [f"Set: {g['set']} Weather: {g.get('weather', '')}"] if g.get("set") else [] ),
              f"Lighting: {g['shots'][0]['light']}",
              f"Audio: {_sfx(g) or 'natural ambience of the place'}; dialogue as written, British English.",
              *( [f"Music: {_music(g)}"] if _music(g) else [] ),
              f"Style: {_style_line(g['style'])}. {_keep_free(g['style'])}", "```", ""]
    return "\n".join(L)


def elements_md(els):
    L = ["# Elements và ảnh tham chiếu", "",
         "Mỗi Element là một nhân vật ở một trạng thái (trang phục, vết thương), một đạo cụ hoặc một bối cảnh theo giờ. "
         "Dùng **nguyên văn** câu mô tả cố định ở mọi lần sinh. Kling: tạo Element từ 2–4 ảnh (hoặc 1 video), giọng gắn theo Element. "
         "Seedance: dùng các ảnh này làm Image 1, 2…", ""]
    for kind, head in (("character", "Nhân vật"), ("animal", "Con vật"), ("prop", "Đạo cụ"), ("location", "Bối cảnh")):
        items = [e for e in els.values() if e["kind"] == kind]
        if not items:
            continue
        L += [f"## {head}", ""]
        for e in items:
            L += [f"### {e['id']}  ({e['of']}{', ' + e['state'] if e['state'] else ''})", "", f"- **Mô tả cố định**: {e['fixed_description']}"]
            if e.get("voice"):
                v = e["voice"]
                L.append(f"- **Giọng**: {v['gender']}, {v['age']} tuổi, {v['register']}; {v['accent']}")
            if e.get("sound"):
                L.append(f"- **Âm thanh**: {e['sound']}")
            L += ["- **Ảnh tham chiếu cần sinh**:"] + [f"  - {r}" for r in e["reference_images"]] + [""]
    return "\n".join(L)


def edit_csv(gens):
    f = io.StringIO()
    wr = csv.writer(f)
    wr.writerow(["generation", "scene", "start_s", "end_s", "shot", "part", "seconds", "voice_over", "dialogue"])
    for g in gens:
        t = g["start_s"]
        for s in g["shots"]:
            wr.writerow([g["id"], g["scene"], round(t, 1), round(t + s["seconds"], 1), s["shot"], s["part"], s["seconds"],
                         s["voice_over"], " | ".join(f"{x['speaker']}: {x['text']}" for x in s["dialogue"])])
            t += s["seconds"]
    return f.getvalue()


def cost_md(gens, takes=(1, 2, 3)):
    sec = sum(g["seconds"] for g in gens)
    L = ["# Chi phí sinh (ước tính)", "", f"{len(gens)} lần sinh, tổng {sec:.0f} giây.", "",
         "## Kling 3.0 (bảng giá chính thức, credit/giây)", "", "| Chất lượng | 1 bản | 2 bản | 3 bản |", "|---|---|---|---|"]
    for k, c in KLING_CREDITS.items():
        L.append(f"| {k} ({c}/s) | " + " | ".join(f"{sec * c * n:,.0f}" for n in takes) + " |")
    L += ["", "## Seedance 2.0", "", "Chưa có bảng giá theo giây trong tài liệu đã đọc; kiểm trên Dreamina.", ""]
    return "\n".join(L)


def build(world_dir, video_script):
    w = load_world(world_dir)
    kfs = visual.fill_states(w)
    els, by_state = elements(w, kfs)
    gens = generations(video_script, w, kfs, els, by_state)
    return {"elements": els, "generations": gens}


def write(world_dir, video_script, out_dir):
    p = build(world_dir, video_script)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "generations.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "elements.md").write_text(elements_md(p["elements"]), encoding="utf-8")
    (out / "kling.md").write_text(kling(p["generations"], p["elements"]), encoding="utf-8")
    (out / "seedance.md").write_text(seedance(p["generations"], p["elements"]), encoding="utf-8")
    (out / "dung-phim.csv").write_text(edit_csv(p["generations"]), encoding="utf-8")
    (out / "chi-phi.md").write_text(cost_md(p["generations"]), encoding="utf-8")
    return p
