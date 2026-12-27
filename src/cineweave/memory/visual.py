"""Text-only visual layer: checks for time, light, script, shots and keyframes; keyframe state;
storyboard. Everything here reads memory; nothing writes it (writing goes through canon.apply).
"""
import re

from cineweave.memory.loader import index, scenes
from cineweave.memory.state import apply_change, replay

TIMES = ["dawn", "morning", "noon", "afternoon", "dusk", "evening", "night", "midnight", "small_hours"]
WORDS_PER_S = 2.5   # slow, period speech; leaves no time for action
DARK = {"dusk", "evening", "night", "midnight", "small_hours"}
# light words per language of the world (canon meta.lang; default "en")
LIGHT_WORDS = {
    "en": (re.compile(r"\bmoon(light|lit|beam|beams)?\b", re.I),
           re.compile(r"\b(sun|sunlight|sunlit|sunshine|noonday)\b", re.I)),
    "vi": (re.compile(r"(ánh trăng|vầng trăng|trăng sáng|trăng lên|trăng tròn|mặt trăng)", re.I),
           re.compile(r"(mặt trời|nắng|ánh dương)", re.I)),
}


def lang_of(world):
    return world["canon"].get("meta", {}).get("lang", "en")


def speaks(ix, cid):
    """A character speaks unless its file says "speaks": false."""
    return ix["chars"].get(cid, {}).get("speaks", True)


def _by_scene(world):
    return {sc["id"]: (st, sc) for st, sc in scenes(world)}


def _keyframe_text(kf):
    return " ".join([kf.get("light", ""), kf.get("colour", ""), kf.get("mood", ""), kf.get("description", "")]
                    + [c.get("doing", "") for c in kf.get("composition", [])])


def check(world, err, warn):
    """err/warn(code, where, msg). Called from checks.validate."""
    ix = index(world)
    sc_of = _by_scene(world)
    _time_checks(world, warn)
    words = LIGHT_WORDS.get(lang_of(world), LIGHT_WORDS["en"])
    for _, sc in scenes(world):
        _script_checks(sc, ix, err, warn, words)
    vis = world.get("visual", {})
    shots = {s["id"]: s for s in vis.get("shots", [])}
    by_scene = {}
    for s in vis.get("shots", []):
        if s["scene"] not in sc_of:
            err("SHOT_SCENE", s["id"], f"cảnh {s['scene']} không có")
            continue
        by_scene.setdefault(s["scene"], []).append(s)
        sc = sc_of[s["scene"]][1]
        same_place = {sid for sid, s in ix["spots"].items() if s["place"] == sc.get("place")}
        allowed = set(sc.get("present", [])) | set(ix["items"]) | same_place | _landmarks(ix, sc)
        for e in s.get("entities", []):
            if e not in allowed:
                err("SHOT_ENTITY", s["id"], f"thực thể {e} không có mặt trong cảnh {sc['id']}")
            elif e in ix["chars"] and e not in sc.get("present", []):
                err("SHOT_ENTITY", s["id"], f"{e} không có mặt trong cảnh {sc['id']}")
        beats = {b["beat"] for b in sc.get("script", [])}
        for b in s.get("beats", []):
            if beats and b not in beats:
                err("SHOT_BEAT", s["id"], f"beat {b} không có trong script của {sc['id']}")
    for s in vis.get("shots", []):
        nw = sum(len(d.get("text", "").split()) for d in s.get("dialogue", []))
        if nw and s.get("duration_s", 0) and nw / s["duration_s"] > WORDS_PER_S:
            warn("SHOT_PACE", s["id"], f"{nw} chữ thoại trong {s['duration_s']} giây (> {WORDS_PER_S} chữ/giây): "
                 f"cần khoảng {round(nw / WORDS_PER_S)} giây trở lên, hoặc tách shot")
    for sid, lst in by_scene.items():
        sc = sc_of[sid][1]
        covered = {b for s in lst for b in s.get("beats", [])}
        for b in sc.get("script", []):
            if b["beat"] not in covered:
                warn("BEAT_NO_SHOT", sid, f"beat {b['beat']} chưa có shot nào")
        for s in lst[1:]:
            if not s.get("continuity_from_prev"):
                warn("SHOT_CONTINUITY", s["id"], "shot thứ hai trở đi phải ghi nối tiếp với shot trước")
    for kf in vis.get("keyframes", []):
        shot = shots.get(kf["shot"])
        if not shot:
            err("KF_SHOT", kf["id"], f"shot {kf['shot']} không có")
            continue
        for c in kf.get("composition", []):
            if c["entity"] not in shot.get("entities", []):
                err("KF_ENTITY", kf["id"], f"{c['entity']} có trong khung mà không có trong shot {shot['id']}")
        sc = sc_of.get(shot["scene"], (None, {}))[1]
        _light_against(kf["id"], _keyframe_text(kf), sc, err, words)


def _landmarks(ix, sc):
    spot = ix["spots"].get(sc.get("spot"), {})
    return {m["id"] for m in spot.get("layout", {}).get("landmarks", [])}


def _time_checks(world, warn):
    prev = None
    for _, sc in scenes(world):
        t = sc.get("time")
        if prev and t and sc.get("days_before", 0) == 0 and prev in TIMES and t in TIMES:
            # after midnight the next morning follows naturally; only flag going back within one waking day
            if TIMES.index(t) < TIMES.index(prev) and prev not in {"midnight", "small_hours"}:
                warn("TIME_ORDER", sc["id"], f"cùng ngày mà giờ lùi: {prev} → {t} (thêm days_before nếu sang ngày mới)")
        prev = t if t else prev


def _script_checks(sc, ix, err, warn, words):
    lines = sc.get("script", [])
    if not lines:
        return
    keys = {e["id"] for e in sc.get("events", []) if e.get("key")}
    covered = {e for ln in lines for e in ln.get("events", [])}
    for k in sorted(keys - covered):
        err("SCRIPT_KEY", sc["id"], f"sự kiện then chốt {k} không có trong script")
    ev_ids = {e["id"] for e in sc.get("events", [])}
    for ln in lines:
        for e in ln.get("events", []):
            if e not in ev_ids:
                err("SCRIPT_EVENT", sc["id"], f"beat {ln['beat']} trỏ tới sự kiện không có: {e}")
        if ln["kind"] in ("dialogue", "voice_over"):
            sp = ln.get("speaker")
            if sp not in sc.get("present", []):
                err("SCRIPT_SPEAKER", sc["id"], f"beat {ln['beat']}: người nói {sp} không có mặt")
            elif not speaks(ix, sp):
                err("SCRIPT_SPEAKER", sc["id"], f"beat {ln['beat']}: {sp} không biết nói")
    _light_against(sc["id"], " ".join(ln.get("text", "") for ln in lines if ln["kind"] == "action"), sc, err, words)


NEG = re.compile(r"(\bno|\bnot|\bnor|\bwithout|\bnever|không|chẳng|chưa)\W+(\w+\W+){0,2}$", re.I)


def _said(rx, text):
    """True if a word of rx occurs in text and is not negated just before it ("no moon", "không trăng")."""
    return any(not NEG.search(text[max(0, m.start() - 30):m.start()]) for m in rx.finditer(text))


def _light_against(where, text, sc, err, words):
    moon_words, sun_words = words
    light = sc.get("light", {})
    if light.get("moon") == "none" or light.get("sky") in ("fog", "overcast", "indoors"):
        if _said(moon_words, text):
            err("LIGHT_MOON", where, f"có trăng trong mô tả mà cảnh {sc.get('id')} ghi moon={light.get('moon')}, sky={light.get('sky')}")
    if sc.get("time") in DARK and _said(sun_words, text):
        err("LIGHT_SUN", where, f"có mặt trời trong mô tả mà cảnh {sc.get('id')} là {sc.get('time')}")


def _upto_beat(world, ix, st, scene_id, beats):
    """Apply the scene's events carried by script beats up to the last of `beats` (script order)."""
    sc = next(sc for _, sc in scenes(world) if sc["id"] == scene_id)
    order = [b["beat"] for b in sc.get("script", [])]
    if not beats or not order:
        return
    last = max(order.index(b) for b in beats if b in order) if any(b in order for b in beats) else -1
    # an event's changes land at the LAST beat that carries it (an event spread over b8..b12 is
    # finished only at b12), so a shot inside the event still shows the state before it
    end = {}
    for k, ln in enumerate(sc["script"]):
        for e in ln.get("events", []):
            end[e] = k
    done = {e for e, k in end.items() if k <= last}
    from cineweave.memory.genre import pack_of
    ctx = {"scene": scene_id, "stage": 0, "pov": sc.get("pov"), "pack": pack_of(world)}
    for ev in sc.get("events", []):
        if ev["id"] in done:
            for ch in ev.get("changes", []):
                apply_change(st, ch, ctx, ix, [])


def keyframe_state(world, scene_id, entities, ix=None, beats=None):
    """The state of each entity at this point of the scene, cut from replay: the scene's start plus
    the events carried by the script beats up to the shot's last beat. The model never writes this."""
    ix = ix or index(world)
    st = replay(world, ix, stop_before=scene_id)
    _upto_beat(world, ix, st, scene_id, beats or [])
    out = {}
    for e in entities:
        if e in ix["chars"]:
            out[e] = {"look": st["look"].get(e, {}), "injuries": st["injuries"].get(e, []),
                      "holds": sorted(i for i, h in st["items"].items() if h == e),
                      "alive": st["alive"].get(e, True)}
        elif e in ix["items"]:
            out[e] = {"held_by": st["items"].get(e), "detail": ix["items"][e].get("detail", "")}
    return out


def fill_states(world):
    """Fill every keyframe's state from replay; returns the keyframes (a new list)."""
    ix = index(world)
    shots = {s["id"]: s for s in world.get("visual", {}).get("shots", [])}
    per_shot = {}
    for kf in world.get("visual", {}).get("keyframes", []):
        per_shot.setdefault(kf["shot"], []).append(kf["id"])
    order = {sc["id"]: [b["beat"] for b in sc.get("script", [])] for _, sc in scenes(world)}
    out = []
    for kf in world.get("visual", {}).get("keyframes", []):
        sh = shots[kf["shot"]]
        beats = sh.get("beats")
        st = keyframe_state(world, sh["scene"], sh.get("entities", []), ix, beats)
        # a shot with several keyframes runs from a start frame to an end frame: a wound taken inside
        # the shot is not yet on the first keyframe (wound and torn dress come from before the shot;
        # what is held stays as at the end, since keyframes often show an item already handed over)
        if len(per_shot[kf["shot"]]) > 1 and per_shot[kf["shot"]][0] == kf["id"] and beats:
            o = order.get(sh["scene"], [])
            first = min((o.index(b) for b in beats if b in o), default=0)
            pre = keyframe_state(world, sh["scene"], sh.get("entities", []), ix, [o[first - 1]] if first > 0 else [])
            for e, x in st.items():
                if "injuries" in x and len(pre[e]["injuries"]) < len(x["injuries"]):
                    st[e] = {**x, "injuries": pre[e]["injuries"], "look": pre[e]["look"]}
        out.append({**kf, "state": st})
    return out


def storyboard(world, chapter):
    """Ordered panels for one chapter, built from shots, keyframes and script. No model involved."""
    ch = next(c for c in world["journey"].get("chapters", []) if c.get("n") == chapter)
    order = {sid: i for i, sid in enumerate(ch["scenes"])}
    sc_of = _by_scene(world)
    shots = sorted((s for s in world["visual"]["shots"] if s["scene"] in order),
                   key=lambda s: (order[s["scene"]], world["visual"]["shots"].index(s)))
    kfs = {}
    for kf in world["visual"]["keyframes"]:
        kfs.setdefault(kf["shot"], []).append(kf)
    panels, n = [], 0
    for s in shots:
        script = {b["beat"]: b for b in sc_of[s["scene"]][1].get("script", [])}
        talk = "; ".join(f"{d['speaker']}: {d['text']}" for d in s.get("dialogue", [])) or \
               "; ".join(f"{script[b].get('speaker')}: {script[b].get('text')}" for b in s.get("beats", [])
                         if b in script and script[b]["kind"] == "dialogue")
        for kf in kfs.get(s["id"], [None]):
            n += 1
            panels.append({"n": n, "shot": s["id"], "keyframe": kf["id"] if kf else "",
                           "scene": s["scene"], "size": s["size"], "angle": s["angle"], "movement": s["movement"],
                           "duration_s": s["duration_s"], "action": s["action"], "dialogue": talk,
                           "picture": (kf or {}).get("description", ""), "light": (kf or {}).get("light", "")})
    return {"chapter": chapter, "panels": panels}


def storyboard_md(sb, world):
    names = {c["id"]: c["name"] for c in world["characters"]}
    rows = ["| # | Cảnh | Shot | Máy | Giây | Hình (keyframe) | Hành động | Thoại |", "|---|---|---|---|---|---|---|---|"]
    seen = set()
    for p in sb["panels"]:
        first = p["shot"] not in seen          # a shot's camera, seconds, action and lines go on its first panel only
        seen.add(p["shot"])
        talk = p["dialogue"] if first else ""
        for cid, nm in names.items():
            talk = talk.replace(f"{cid}:", f"{nm}:")
        cell = lambda x: str(x).replace("|", "/").replace("\n", " ")
        cam = f"{p['size']}, {p['angle']}, {p['movement']}" if first else "(cùng shot)"
        secs = p["duration_s"] if first else "↑"
        rows.append(f"| {p['n']} | {p['scene']} | {p['shot']} | {cam} | {secs} | {cell(p['picture'])} | "
                    f"{cell(p['action']) if first else ''} | {cell(talk)} |")
    total = sum({p["shot"]: p["duration_s"] for p in sb["panels"]}.values())
    return (f"# Storyboard, chương {sb['chapter']}\n\n{len(sb['panels'])} khung, {len(seen)} shot, khoảng {round(total)} giây. "
            f"Một shot có thể có nhiều khung; số giây, máy, hành động và thoại ghi ở khung đầu của shot (↑ = cùng shot).\n\n") + "\n".join(rows) + "\n"
