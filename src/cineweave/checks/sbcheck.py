"""Storyboard checker: mechanical continuity rules over shots, keyframes and the state cut from replay.
No model. Each rule targets a kind of slip that a reviewer or cold reader found in a real storyboard
(The Elder Cup, 2026-12-16). Rules are English-only for now (world meta.lang "en").

Every finding is (level, code, where, msg); level is "error" (a picture cannot be drawn as written)
or "warn" (likely wrong, a person should look).
"""
import re

from cineweave.memory.loader import index, scenes
from cineweave.memory import visual

OPP = {"left": "right", "right": "left"}
LEFT_REG = {"left", "top_left", "bottom_left", "center_left"}
RIGHT_REG = {"right", "top_right", "bottom_right", "center_right"}
PARTS = r"(eyebrow|brow|ear|eye|cheek|side|flank|palm|hand|wrist|arm|forearm|shoulder|leg|thigh|knee|foot|breast|chest)"
SAME_PART = {"palm": "hand", "brow": "eyebrow", "flank": "side", "forearm": "arm", "chest": "breast"}
MARK = r"(scar|scarred|wound|wounded|cut|gash|thrust|spear-thrust|tear|torn|bandage|bandaged|bleeding|blood|bloodied)"
SENT = re.compile(r"(?<=[.;!?])\s+")
NUM = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}

# a mark tied to a side: "scar through his left eyebrow", "torn left ear", "palm of her right hand"
MARK_SIDE = [re.compile(MARK + r"\W+(?:\w+\W+){0,5}?(left|right)\W+" + PARTS, re.I),
             re.compile(r"(left|right)\W+" + PARTS + r"\W+(?:\w+\W+){0,2}?" + MARK, re.I)]
THUMB = re.compile(r"\b(?:her|his)\s+(left|right)\s+(thumb|fingers?|fingertips?)\b", re.I)
HAND_SIDE = re.compile(r"\b(left|right)\s+(palm|hand|wrist)\b", re.I)
OTS = re.compile(r"over\s+([A-Z][\w-]+)'s\s+(left|right)\s+shoulder", re.I)
AWAY = re.compile(r"\baway\b|back to (?:the )?camera|from behind|her back to us|his back to us", re.I)
TOWARD = re.compile(r"toward(?:s)? (?:the )?(?:camera|lens)|to camera|facing (?:the )?camera|full face|frontal|"
                    r"from the front|face to (?:the )?camera", re.I)
SPEECH = re.compile(r"\b(says|said|asks|asked|greets|greeted|tells|told|answers|answered|calls|called|bids|bade|"
                    r"speaks|spake|shouts|shouted|names|named|cries(?! out)|cried(?! out))\b", re.I)
COUNT = re.compile(r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\d+)\s+(?:[a-z-]+\s+){0,2}?"
                   r"(men|spearmen|men-at-arms|riders|guards|soldiers|bearers)\b", re.I)
TRANSIT = re.compile(r"\b(almost|nearly|falling|failing|fading|growing|deepening|going|yet|soon)\b", re.I)
TIMECUT = re.compile(r"time cut|time jump|time passes|dissolve|hours later|later that|\blater\b|next morning|at sunset|at dawn|ellipsis", re.I)
UTTER = re.compile(r"\b(speaks|says|said|spake|names|calls|cries|whispers)\s+(?:[\w']+\s+){0,3}?(name|word|words|charm|prayer|oath)\b", re.I)
ALIVE_VERBS = re.compile(r"\b(speaks|says|walks|rises|stands up|staggers|runs|turns|looks up|reaches)\b", re.I)
# time-of-day classes, most specific first; index is the order through a day
TIME_CLASSES = [("deep night", re.compile(r"deep (?:in the )?night|deep dark|small hours|midnight|dead of night", re.I), 5),
                ("dawn", re.compile(r"\bdawn\b|first light|daybreak|sunrise|before the (?:first )?sun|grey of dawn", re.I), 0),
                ("evening", re.compile(r"\bevening\b|sunset|sundown|last (?:red )?light|\bdusk\b|twilight|"
                                       r"daylight (?:almost|nearly) gone|failing light|light is going|last (?:grey |red )?(?:day)?light|daylight[^;,.]*fail", re.I), 3),
                ("night", re.compile(r"\bnight\b|\bdark(?:ness)?\b.*\b(?:fire|rush-?light|torch)|starlight|moonlight", re.I), 4),
                ("morning", re.compile(r"\bmorning\b|early sun", re.I), 1),
                ("day", re.compile(r"\bnoon\b|midday|full day|daylight|even and grey|grey day|afternoon", re.I), 2)]


def _time_class(text):
    """Class of the first clause that names a time of day without negating it ("no daylight yet" names none)."""
    for clause in re.split(r"[;,.]", text or ""):
        for name, rx, k in TIME_CLASSES:
            if visual._said(rx, clause):
                return name, k
    return None, None


def _marks(state):
    """{(side, part): char} for every mark or wound with a side, from look and injuries."""
    out = {}
    for cid, v in state.items():
        if "look" not in v:
            continue
        texts = [v["look"].get("face", ""), v["look"].get("marks", "")] + list(v.get("injuries", []))
        for t in texts:
            for rx in MARK_SIDE:
                for m in rx.finditer(t):
                    g = [x.lower() for x in m.groups()]
                    side, part = (g[1], g[2]) if g[0] not in OPP else (g[0], g[1])
                    out[(side, SAME_PART.get(part, part))] = cid
    return out


def _kf_text(kf):
    return " ".join([kf.get("description", "")] + [c.get("doing", "") for c in kf.get("composition", [])])


def check(world, chapter=None):
    ix = index(world)
    names = {c["id"]: c["name"] for c in world["characters"]}
    by_name = {n.lower(): cid for cid, n in names.items()}
    sc_of = {sc["id"]: sc for _, sc in scenes(world)}
    chap_scenes = None
    if chapter is not None:
        ch = next(c for c in world["journey"]["chapters"] if c.get("n") == chapter)
        chap_scenes = set(ch["scenes"])
    shots = [s for s in world["visual"]["shots"] if chap_scenes is None or s["scene"] in chap_scenes]
    kfs = {}
    for kf in visual.fill_states(world):
        kfs.setdefault(kf["shot"], []).append(kf)
    out = []
    add = lambda lvl, code, where, msg: out.append((lvl, code, where, msg))

    counts = {}           # scene -> {noun: {n: [where]}}
    prev_time = {}        # scene -> (class, k, where)
    last_kf = {}          # scene -> id of the last keyframe seen
    for s in shots:
        sc = sc_of[s["scene"]]
        script = {b["beat"]: b for b in sc.get("script", [])}
        lines = [b for b in s.get("beats", []) if b in script and script[b]["kind"] in ("dialogue", "voice_over")]
        speakers = {d.get("speaker") for d in s.get("dialogue", [])} | {script[b].get("speaker") for b in lines}
        # R5 speech in the action with no line for it in this shot
        for m in SPEECH.finditer(s.get("action", "")):
            # the speaker is the name right before the verb ("Gerwin asks", "Ermyn, weeping, answers")
            near = re.findall(r"[A-Za-z]+", re.split(r"[.;:!?]", s["action"][:m.start()])[-1])[-3:]
            near = [w for w in near if not w.lower().endswith("ly")]
            who = by_name.get(near[-1].lower()) if near else None
            if re.match(r"\s+(nothing|nought|naught|not|no word)", s["action"][m.end():], re.I):
                continue
            if not speakers - {None}:
                add("warn", "SPEECH_NO_LINE", s["id"], f"hành động có '{m.group(0)}' mà shot không có câu thoại nào")
                break
            if who and who not in speakers and visual.speaks(ix, who):
                add("warn", "SPEECH_NO_LINE", s["id"], f"{names[who]} '{m.group(0)}' trong hành động mà không có câu thoại của {names[who]}")
        for m in UTTER.finditer(s.get("action", "")):
            add("warn", "SPEECH_NO_LINE", s["id"], f"hành động có '{m.group(0)}': lời đó cần một câu thoại hoặc ghi chú là không nghe thấy")
        for m in COUNT.finditer(s.get("action", "")):
            if re.match(r"\w+\s+of\b", m.group(0)):
                continue
            n = NUM.get(m.group(1).lower(), m.group(1))
            counts.setdefault(s["scene"], {}).setdefault(m.group(2).lower().rstrip("s"), {}).setdefault(str(n), []).append(s["id"])
        shot_kfs = kfs.get(s["id"], [])
        ots_text = " ".join([s.get("action", ""), s.get("continuity_from_prev", "")] + [k.get("description", "") for k in shot_kfs])
        # R3 over-the-shoulder: over A's right shoulder puts A at frame left (camera is on A's right)
        for m in OTS.finditer(ots_text):
            cid = by_name.get(m.group(1).lower())
            if not cid:
                continue
            want = LEFT_REG if m.group(2).lower() == "right" else RIGHT_REG
            for kf in shot_kfs:
                for c in kf.get("composition", []):
                    if c["entity"] == cid and c.get("depth") == "foreground" and c.get("region") in (LEFT_REG | RIGHT_REG) - want:
                        add("warn", "OTS_SIDE", kf["id"], f"qua vai {m.group(2)} của {names[cid]} thì {names[cid]} thường ở nửa "
                            f"{'trái' if want is LEFT_REG else 'phải'} khung, ở đây ghi region={c['region']}")
        # R10 in a static shot nobody changes side of the frame unless the action says they cross
        if s.get("movement") == "static" and len(shot_kfs) > 1:
            side = {}
            for kf in shot_kfs:
                for c in kf.get("composition", []):
                    r = c.get("region")
                    lr = "L" if r in LEFT_REG else "R" if r in RIGHT_REG else None
                    if lr and c["entity"] in names:
                        side.setdefault(c["entity"], {}).setdefault(lr, kf["id"])
            for e, v in side.items():
                if len(v) == 2 and not re.search(r"\b(cross(es|ing)?|moves?|walks?|goes|go|rides?|runs?|comes?|climbs?|steps?|turns? (?:away|round)|exits?|enters?)\b", s.get("action", ""), re.I):
                    add("error", "REGION_FLIP", s["id"], f"shot static mà {names[e]} ở trái khung ({v['L']}) rồi ở phải khung ({v['R']}), hành động không nói đi ngang qua")
        # R4 a static camera cannot see the same person from behind and from the front
        if s.get("movement") == "static" and len(shot_kfs) > 1:
            seen = {}
            for kf in shot_kfs:
                for c in kf.get("composition", []):
                    f = (c.get("facing", "") + " " + c.get("doing", ""))
                    for tag, rx in (("away", AWAY), ("toward", TOWARD)):
                        if rx.search(f):
                            seen.setdefault(c["entity"], {})[tag] = kf["id"]
                d = kf.get("description", "")
                for cid, nm in names.items():
                    if re.search(rf"(?i:past|over|behind) {nm}'s\b[^.]{{0,40}}shoulder|{nm}'s back\b", d):
                        seen.setdefault(cid, {})["away"] = kf["id"]
                    if re.search(rf"(?i:close on) {nm}\b|{nm}'s face\b", d):
                        seen.setdefault(cid, {})["toward"] = kf["id"]
                if re.search(r"from behind", d, re.I):
                    seen.setdefault("_camera", {})["away"] = kf["id"]
                if re.search(r"from the front|full face|frontal", d, re.I):
                    seen.setdefault("_camera", {})["toward"] = kf["id"]
            for e, v in seen.items():
                if len(v) == 2:
                    who = "máy" if e == "_camera" else names.get(e, e)
                    add("error", "STATIC_FLIP", s["id"], f"shot static mà {who} vừa quay lưng ({v['away']}) vừa quay mặt về máy ({v['toward']})")
        # R6 time of day: no change inside one shot; between adjacent keyframes no going back, and a
        # change from one shot to the next needs a sign that time passed
        classes = []
        for kf in shot_kfs:
            name, k = _time_class(kf.get("light", ""))
            p = prev_time.get(s["scene"])
            if name and p and p[2] == last_kf.get(s["scene"]):
                if k < p[1] and not (p[1] >= 4 and k <= 1):
                    add("warn", "TIME_BACK", kf["id"], f"ánh sáng lùi giờ: {p[2]} là {p[0]}, khung này là {name}")
                elif k != p[1] and not p[2].startswith(s["id"] + "-") and not TRANSIT.search(p[3]) \
                        and not TIMECUT.search(s.get("continuity_from_prev", "") + " " + s.get("split_reason", "")):
                    add("warn", "TIME_JUMP", kf["id"], f"giờ đổi giữa hai shot liền nhau ({p[2]} {p[0]} → {name}): cần dấu hiệu thời gian trôi")
            if name:
                classes.append((name, k, kf["id"]))
                prev_time[s["scene"]] = (name, k, kf["id"], kf.get("light", ""))
            last_kf[s["scene"]] = kf["id"]
        if len({c[0] for c in classes}) > 1:
            add("warn", "TIME_IN_SHOT", s["id"], "giờ trong ngày đổi trong một shot: " +
                ", ".join(f"{w}={n}" for n, _, w in classes) + " (cần cắt hoặc chồng hình)")
        for kf in shot_kfs:
            st = kf.get("state", {})
            text = _kf_text(kf)
            marks = _marks(st)
            for sent in SENT.split(text):
                # R1 a thumb cannot rub the palm of its own hand
                t = THUMB.search(sent)
                if t:
                    side = t.group(1).lower()
                    hs = [h.group(1).lower() for h in HAND_SIDE.finditer(sent[t.end():])]
                    scar_hand = [sd for (sd, part), c in marks.items() if part == "hand"]
                    if (hs and hs[0] == side) or (not hs and re.search(r"\bscar\b|\bpalm\b", sent, re.I) and side in scar_hand):
                        add("error", "SAME_HAND", kf["id"], f"ngón cái tay {side} chạm vào lòng/sẹo của chính tay {side}: \"{sent[:120]}\"")
                # R2 a known mark or wound on the wrong side
                for rx in MARK_SIDE:
                    for m in rx.finditer(sent):
                        g = [x.lower() for x in m.groups()]
                        side, part = (g[1], g[2]) if g[0] not in OPP else (g[0], g[1])
                        part = SAME_PART.get(part, part)
                        if (side, part) not in marks and (OPP[side], part) in marks:
                            cid = marks[(OPP[side], part)]
                            add("error", "MARK_SIDE", kf["id"], f"{names.get(cid, cid)}: memory ghi bên {OPP[side]} {part}, "
                                f"khung ghi bên {side}: \"{m.group(0)}\"")
            for c in kf.get("composition", []):
                v = st.get(c["entity"], {})
                # R9 the dead do not act
                if v.get("alive") is False and ALIVE_VERBS.search(c.get("doing", "")):
                    add("error", "DEAD_ACTS", kf["id"], f"{names.get(c['entity'])} đã chết mà khung ghi '{c['doing'][:60]}'")
            for m in COUNT.finditer(kf.get("description", "")):
                if re.match(r"\w+\s+of\b", m.group(0)):
                    continue
                n = NUM.get(m.group(1).lower(), m.group(1))
                counts.setdefault(s["scene"], {}).setdefault(m.group(2).lower().rstrip("s"), {}).setdefault(str(n), []).append(kf["id"])
    # R8 head counts that disagree inside one scene
    for scene, nouns in counts.items():
        for noun, by_n in nouns.items():
            if len(by_n) > 1:
                add("warn", "COUNT", scene, f"số {noun} khác nhau trong cảnh: " + "; ".join(f"{n} ({', '.join(w[:3])})" for n, w in sorted(by_n.items())))
    return out


def report(findings):
    if not findings:
        return "0 lỗi, 0 cảnh báo"
    lines = [f"{'LỖI' if l == 'error' else 'CẢNH BÁO'} [{c}] {w}: {m}" for l, c, w, m in findings]
    e = sum(1 for f in findings if f[0] == "error")
    return "\n".join(lines + [f"{e} lỗi, {len(findings) - e} cảnh báo"])
