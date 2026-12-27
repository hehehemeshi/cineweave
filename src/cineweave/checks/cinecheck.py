"""Coverage of the cinematic checklist (.claude/skills/cinematic-checklist) in a built video script.
Keyword matching only: a low number means "look at it", not "wrong"."""
import re

EMO = re.compile(r"\b(fear\w*|afraid|ang(er|ry)|grie\w*|joy\w*|glad|sorrow\w*|pain\w*|horrif\w*|wonder\w*|smil\w*|tears?|weep\w*|"
                 r"frown\w*|stern\w*|tender\w*|sham\w*|proud|pride|resolv\w*|calm\w*|bitter\w*|worr\w*|hop\w*|dread\w*|"
                 r"despair\w*|relie\w*|shock\w*|love\w*|weary|tired|fierce\w*|wary|doubt\w*|tense|trembl\w*|shak\w*|"
                 r"laugh\w*|fright\w*|cold-eyed|grim\w*|bewilder\w*|puzzl\w*|curio\w*|longing|eager\w*|sullen\w*)\b", re.I)
FACE = re.compile(r"\b(face|eyes?|brow|mouth|lips?|jaw|cheeks?|gaze|stare\w*|glanc\w*|look\w* (at|down|up|away))\b", re.I)
BODY = re.compile(r"\b(hands?|fingers?|shoulders?|kneel\w*|stoop\w*|lean\w*|clutch\w*|grip\w*|press\w*|bow\w*|sinks?|"
                  r"stands?|sits?|lies|turns?|reach\w*|holds?|lifts?|draws?)\b", re.I)
COSTUME = re.compile(r"\b(kirtle|surcoat|cloak|gown|mail|coif|apron|hood|plait|brogues|boots?|belt|girdle|sleeves?|"
                     r"barefoot|bare feet|linen|wool\w*|fur|collar|scabbard|tunic|shirt|cap)\b", re.I)
SET = re.compile(r"\b(stone|turf|hearth|niche|bench|basin|door|stair\w*|tower|wall|gate|bed|table|litter|thatch|beams?|"
                 r"floor|window|torch\w*|rush-light|byre|spindle|pail|cushions?|hangings?|elder|trees?|grass|road)\b", re.I)
WEATHER = re.compile(r"\b(mist\w*|dew|wind\w*|rain\w*|cloud\w*|sky|dust\w*|haze|fog|frost|chill|cold|warm|heat|breath|"
                     r"still air|clear)\b", re.I)
LENS = re.compile(r"\b(lens|focus|depth of field|shallow|deep focus|telephoto|wide-angle|\d{2,3}\s?mm|rack)\b", re.I)
SOUND = re.compile(r"\b(sound|silence|silent|music|ambien\w*|hear\w*|noise|creak\w*|crackl\w*|growl\w*|cr(y|ies)|"
                   r"footsteps?|bells?|birdsong|spring talks)\b", re.I)
TRANS = re.compile(r"\b(cut|dissolve|fade|match|wipe|j-cut|l-cut|smash)\b", re.I)


def _pct(a, b):
    return round(100 * a / b) if b else 0


def coverage(d, human=None):
    """d: video-script dict (videoscript.build). human: names of characters with faces (default: cast minus animals)."""
    animals = {c["name"] for c in d["cast"] if re.search(r"hound|dog|horse|wolf", c.get("look", ""), re.I)}
    human = human or {c["name"] for c in d["cast"]} - animals
    frames = [(s, f) for s in d["shots"] for f in s["frames"]]
    n_sh, n_kf = len(d["shots"]), len(frames)
    per_char = per_emo = per_face = 0
    for s, f in frames:
        for nm in human:
            # the "In frame:" part lists "Name (look...): doing, region depth"
            m = re.search(re.escape(nm) + r"(?: \([^)]*\))?: ([^|]*)", f["prompt"].split("In frame:", 1)[-1])
            if m:
                per_char += 1
                per_emo += bool(EMO.search(m.group(1)))
                per_face += bool(FACE.search(m.group(1)))
    perf = [(s, x) for s in d["shots"] for x in (s.get("cine") or {}).get("performance", [])]
    if perf:   # cinematic layer present: count the fields, not keywords
        per_char = sum(1 for s in d["shots"] for _ in [0])
        per_emo = sum(1 for _, x in perf if x.get("emotion_to"))
        per_face = sum(1 for _, x in perf if x.get("face"))
        per_char = len(perf) or 1
    body = sum(1 for s in d["shots"] if BODY.search(s["action"]) or any(x.get("body") for x in (s.get("cine") or {}).get("performance", [])))
    costume = sum(1 for _, f in frames if COSTUME.search(f["prompt"].split("In frame:", 1)[0]))
    first = {}
    for s in d["shots"]:
        first.setdefault(s["scene"], s)
    sets = sum(1 for s in first.values() if s["frames"] and len(set(SET.findall(s["frames"][0]["prompt"].split("In frame:", 1)[0]))) >= 3)
    weather = sum(1 for _, f in frames if WEATHER.search(f["prompt"].split("Style:", 1)[0].split("Mood:", 1)[0]))
    light = sum(1 for _, f in frames if "Light:" in f["prompt"] and "Colour:" in f["prompt"])
    cn = lambda s: s.get("cine") or {}
    lens = sum(1 for s in d["shots"] if cn(s).get("lens") or LENS.search(s["action"]))
    sound = sum(1 for s in d["shots"] if (cn(s).get("sound") and any(cn(s)["sound"].values())) or SOUND.search(s["action"]))
    trans = sum(1 for s in d["shots"] if cn(s).get("transition_in") or TRANS.search(s.get("continuity", "")))
    design = d.get("scenes", {})
    if any((v or {}).get("design") for v in design.values()):
        costume = sum(1 for s, f in frames if (design.get(s["scene"], {}).get("design") or {}).get("costume"))
        weather = sum(1 for s, f in frames if (design.get(s["scene"], {}).get("design") or {}).get("weather"))
        sets = sum(1 for sid in first if (design.get(sid, {}).get("design") or {}).get("set"))
    rows = [
        ("1 Cảm xúc (từ chỉ cảm xúc, mỗi lần nhân vật xuất hiện)", per_emo, per_char),
        ("1 Khuôn mặt (mắt, miệng, ánh nhìn)", per_face, per_char),
        ("2 Diễn xuất (cử chỉ, tư thế trong hành động của shot)", body, n_sh),
        ("3 Trang phục (nêu trong mô tả khung)", costume, n_kf),
        ("4 Bối cảnh / đạo cụ (khung đầu mỗi cảnh, từ 3 chi tiết set)", sets, len(first)),
        ("5 Thời tiết / không khí", weather, n_kf),
        ("6 Ánh sáng + màu", light, n_kf),
        ("7 Ống kính / độ sâu trường ảnh", lens, n_sh),
        ("9 Âm thanh", sound, n_sh),
        ("10 Chuyển cảnh", trans, n_sh),
    ]
    return [{"aspect": a, "have": h, "of": n, "pct": _pct(h, n)} for a, h, n in rows]


def to_md(rows, title=""):
    L = [f"# Độ phủ cinematic{': ' + title if title else ''}", "",
         "Đo bằng từ khoá theo checklist `.claude/skills/cinematic-checklist`. Thấp nghĩa là cần xem lại, không chắc là sai.", "",
         "| Mảng | Có | Trên | % |", "|---|---|---|---|"]
    L += [f"| {r['aspect']} | {r['have']} | {r['of']} | {r['pct']}%{' ⚠' if r['pct'] < 70 else ''} |" for r in rows]
    return "\n".join(L) + "\n"
