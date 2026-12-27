"""The training card ("thẻ train"): one short card shape used both to train the writer and to drive it.

Pipeline step 2 pairs each passage of the author (300–800 words) with a card that says what the
passage contains; step 5 gives the writer a card of the same shape, cut from memory. If the two
shapes differ, the writer learns one format and is driven with another. So there is one schema,
one checker and one renderer here, and both sides go through them.

Rule of the shape: a field may hold only what a reader could get from the passage itself.
That is why the card has no wants, wounds, beliefs or world rules: a passage rarely shows them,
and a card that holds them in training would teach the writer to expect facts it never sees.
The full scene card (card.py) stays the checker's view of the world; this is the writer's input.

Fields (only "place", "present" and "events" are required; "length" is required in a training pair
and is filled from the passage itself):
  place     {"name", "spot"?, "detail"?}        where; spot and detail only if the passage shows them
  time      text                                season, time of day, named day ("mùa thu, đêm")
  pov       name                                whose eyes the narration follows; must be present
  present   [{"name", "pronoun"?, "role"?}]     named people on stage; pronoun = how the narrator refers
  extras    [text]                              unnamed people ("ba tên lính")
  mood      {name: {"in", "out"}}               feeling on entering and on leaving
  events    [text]                              what happens, in order, one short sentence each
  value     {"name", "in", "out"}               the value that turns, "+" or "-"
  uses      [text]                              skills and items used ("Thính Tuyết Kiếm", "quyển hạ")
  known     [text]                              who knows what, when it matters to the passage
  length    int                                 length in words (Vietnamese: syllables)
"""
import json
import re

from cineweave.memory.loader import index, scenes, calendar
from cineweave.writing.card import cut_card, _nm

NARRATION = ("first", "third", "frame")    # narrative person; set from the text in training, from the user at writing time
FIELDS = ["before", "narration", "place", "time", "pov", "present", "extras", "mood", "events", "value", "uses", "known", "length"]
BEFORE_WORDS = 80          # "before": the last words of the text just before the passage, filled by code
REQUIRED = ["place", "present", "events"]
LIMITS = {"events": 12, "present": 8, "known": 6, "uses": 8, "extras": 6}   # a card stays short
LENGTH_STEP = 50                                                            # lengths are rounded to this


def word_count(text):
    """Words as written units between spaces: in Vietnamese that is syllables."""
    return len(re.findall(r"[^\W_]+(?:[-'’][^\W_]+)*", text))


def round_length(n):
    return max(LENGTH_STEP, int(round(n / LENGTH_STEP)) * LENGTH_STEP)


# ---------------------------------------------------------------- check

def check(card, need_length=False):
    """Return a list of problems (strings). Empty means the card has the training shape."""
    out = []
    if not isinstance(card, dict):
        return ["thẻ phải là một object JSON"]
    for k in card:
        if k not in FIELDS:
            out.append(f"trường lạ: {k} (chỉ được: {', '.join(FIELDS)})")
    for k in REQUIRED + (["length"] if need_length else []):
        if not card.get(k):
            out.append(f"thiếu trường bắt buộc: {k}")
    p = card.get("place")
    if p is not None and not (isinstance(p, dict) and isinstance(p.get("name"), str) and p["name"].strip()):
        out.append("place phải có name")
    names = []
    for i, x in enumerate(card.get("present") or []):
        if not (isinstance(x, dict) and isinstance(x.get("name"), str) and x["name"].strip()):
            out.append(f"present[{i}] phải có name")
            continue
        names.append(x["name"])
        for k in x:
            if k not in ("name", "pronoun", "role"):
                out.append(f"present[{i}] có trường lạ: {k}")
    if len(set(names)) != len(names):
        out.append("present có tên trùng")
    if card.get("narration") is not None and card["narration"] not in NARRATION:
        out.append(f"narration phải là một trong: {', '.join(NARRATION)}")
    if card.get("pov") and card["pov"] not in names:
        out.append(f"pov '{card['pov']}' không có trong present")
    for k in ("events", "extras", "uses", "known"):
        v = card.get(k)
        if v is None:
            continue
        if not isinstance(v, list) or not all(isinstance(s, str) and s.strip() for s in v):
            out.append(f"{k} phải là danh sách câu không rỗng")
        elif len(v) > LIMITS[k]:
            out.append(f"{k} có {len(v)} mục, tối đa {LIMITS[k]}")
    if len(card.get("present") or []) > LIMITS["present"]:
        out.append(f"present có quá {LIMITS['present']} người")
    for name, m in (card.get("mood") or {}).items():
        if name not in names:
            out.append(f"mood của '{name}' mà người này không có trong present")
        if not isinstance(m, dict) or set(m) - {"in", "out"}:
            out.append(f"mood của '{name}' chỉ có in, out")
    v = card.get("value")
    if v is not None and not (isinstance(v, dict) and v.get("name") and v.get("in") in ("+", "-")
                              and v.get("out") in ("+", "-")):
        out.append("value phải có name, in, out (in, out là + hoặc -)")
    n = card.get("length")
    if n is not None and not (isinstance(n, int) and n > 0):
        out.append("length phải là số nguyên dương")
    if card.get("before") is not None and not isinstance(card["before"], str):
        out.append("before phải là một đoạn văn")
    if card.get("time") is not None and not isinstance(card["time"], str):
        out.append("time phải là một câu")
    return out


def grounding(card, text):
    """Soft checks for a training pair: does the card plausibly come from this passage?
    A name counts as found when its last word (the given name) occurs in the text."""
    warns = []
    low = text.lower()
    for x in card.get("present") or []:
        last = x["name"].split()[-1].lower()
        if not re.search(r"(?<!\w)" + re.escape(last) + r"(?!\w)", low):
            warns.append(f"không thấy tên '{x['name']}' (chữ '{last}') trong đoạn văn")
    # a capitalised word inside a sentence of the card (a name) that the passage never uses:
    # often knowledge of the book from outside the passage ("Benwick", "Christians")
    blob = " ".join(card.get("events", []) + card.get("known", [])
                    + [x.get("role", "") for x in card.get("present", [])])
    outside = sorted({m.group(1) for m in re.finditer(r"(?<=[a-z,;] )([A-Z][a-z]{2,})", blob)
                      if not re.search(r"(?<!\w)" + re.escape(m.group(1).lower()), low)})
    if outside:
        warns.append("thẻ có tên không thấy trong đoạn văn (kiến thức ngoài đoạn?): " + ", ".join(outside))
    pn = card.get("place", {}).get("name", "")
    if pn and not re.search(r"(?<!\w)" + re.escape(pn.lower()) + r"(?!\w)", low):
        warns.append(f"không thấy tên nơi '{pn}' trong đoạn văn (có thể đoạn văn không gọi tên nơi; người duyệt xem)")
    return warns


# ---------------------------------------------------------------- render

LABELS = {
    "vi": {"place": "Nơi", "time": "Lúc", "pov": "Điểm nhìn", "present": "Có mặt", "extras": "Người không tên",
           "mood": "Tâm trạng", "events": "Diễn biến", "value": "Giá trị xoay", "uses": "Dùng",
           "known": "Ai biết gì", "length": "Độ dài: khoảng {n} chữ", "before": "Đoạn trước kết thúc",
           "narration": "Ngôi kể", "first": "ngôi thứ nhất (người kể xưng tôi)", "third": "ngôi thứ ba",
           "frame": "khung ngôi thứ ba, một nhân vật kể dài ở ngôi thứ nhất"},
    "en": {"place": "Place", "time": "Time", "pov": "Point of view", "present": "Present", "extras": "Unnamed",
           "mood": "Mood", "events": "Events", "value": "Value turn", "uses": "Uses",
           "known": "Who knows what", "length": "Length: about {n} words", "before": "Previous text ends",
           "narration": "Narration", "first": "first person (the narrator says I)", "third": "third person (he/she, never I)",
           "frame": "third-person frame; a character tells a long tale in the first person"},
}


def render(card, lang="vi"):
    """The one text form, used for training input and for writing. Fixed order, fixed labels;
    a field that is absent prints nothing. lang picks the labels: train and write with the same one."""
    L = LABELS[lang]
    lines = []
    if card.get("before"):
        lines.append(f"{L['before']}: …{card['before']}")
    if card.get("narration"):
        lines.append(f"{L['narration']}: {L[card['narration']]}")
    p = card["place"]
    where = p["name"] + (f", {p['spot']}" if p.get("spot") else "") + (f" ({p['detail']})" if p.get("detail") else "")
    lines.append(f"{L['place']}: {where}")
    if card.get("time"):
        lines.append(f"{L['time']}: {card['time']}")
    if card.get("pov"):
        lines.append(f"{L['pov']}: {card['pov']}")
    people = []
    for x in card["present"]:
        bits = [b for b in (x.get("pronoun"), x.get("role")) if b]
        people.append(x["name"] + (f" ({'; '.join(bits)})" if bits else ""))
    lines.append(f"{L['present']}: " + " | ".join(people))
    if card.get("extras"):
        lines.append(f"{L['extras']}: " + ", ".join(card["extras"]))
    if card.get("mood"):
        lines.append(f"{L['mood']}: " + " | ".join(
            f"{n}: {m.get('in', '?')} → {m.get('out', '?')}" for n, m in card["mood"].items()))
    lines.append(f"{L['events']}:")
    lines += [f"{i}. {e}" for i, e in enumerate(card["events"], 1)]
    if card.get("value"):
        v = card["value"]
        lines.append(f"{L['value']}: {v['name']} {v['in']} → {v['out']}")
    if card.get("uses"):
        lines.append(f"{L['uses']}: " + ", ".join(card["uses"]))
    if card.get("known"):
        lines.append(f"{L['known']}:")
        lines += [f"- {k}" for k in card["known"]]
    if card.get("length"):
        lines.append(L["length"].format(n=card["length"]))
    return "\n".join(lines)


# ---------------------------------------------------------------- from memory (step 5)

KNOW_TEXT = {"vi": {"knows": "biết", "suspects": "nghi", "none": "không biết",
                    "none>knows": "biết ra trong cảnh này", "none>suspects": "bắt đầu nghi trong cảnh này",
                    "suspects>knows": "từ nghi thành biết trong cảnh này",
                    "knows+bound": "biết (bị buộc giữ kín)", "suspects+bound": "nghi (bị buộc giữ kín)"},
             "en": {"knows": "knows", "suspects": "suspects", "none": "does not know",
                    "none>knows": "comes to know in this scene", "none>suspects": "comes to suspect in this scene",
                    "suspects>knows": "comes to know for sure in this scene",
                    "knows+bound": "knows but is bound to keep it secret", "suspects+bound": "suspects but is bound to keep it secret"}}
_KNOW_FROM_VI = {"biết": "knows", "nghi": "suspects", "không biết": "none"}
_LEARNS = " trong cảnh này"


def _know_status(v):
    """Status text from card.py ("nghi", or "không biết → biết trong cảnh này" when it changes in the
    scene) as a key: "suspects", or "none>knows". The arrow form is rendered as "comes to know".
    "biết (bị buộc giữ kín)" (bound, as by confession) becomes "knows+bound"."""
    if "(bị buộc giữ kín" in v:
        return _know_status(v.split("(")[0].strip()) + "+bound"
    if "→" in v:
        a, b = [x.strip() for x in v.replace(_LEARNS, "").split("→")]
        return f"{_KNOW_FROM_VI.get(a, a)}>{_KNOW_FROM_VI.get(b, b)}"
    return _KNOW_FROM_VI.get(v, v)


def _short_role(role, keep=()):
    """Memory roles are long; passage cards have a few words. Keep the first clause, and any later
    clause that names someone in `keep` (others on stage), so a relation such as "Elfled's
    grandmother" is not lost: dropping it let the writer make her an aunt (2026-12-14)."""
    if not role:
        return role
    parts = [x.strip() for x in re.split(r"[,;(]", role) if x.strip(" )")]
    out = parts[:1] + [x.strip(" )") for x in parts[1:] if any(n and n in x for n in keep)]
    return ", ".join(out)


def _age_word(age, lang="en", pronoun="he"):
    """A plain age word for someone shown under another name with no role; without it the writer
    guessed (a young heir became a man "of some sixty winters", 2026-12-14)."""
    if not age:
        return None
    words = {"en": ("a young man", "a man in his middle years", "an old man"),
             "vi": ("một người trẻ", "một người trung niên", "một người già")}[lang if lang in ("en", "vi") else "en"]
    w = words[0] if age < 32 else words[1] if age < 55 else words[2]
    return w.replace("man", "woman") if lang == "en" and pronoun == "she" else w


def density(card):
    """Events per 1,000 words. Training cards have about 7 (median); a writer given 2 events for
    900 words will invent the rest."""
    n = card.get("length")
    return round(len(card.get("events", [])) * 1000 / n, 1) if n else None


MIN_DENSITY = 4


def _state_bits(x, injuries, lang="en"):
    """Tier 1 of the memory: the few facts about a person that must hold in every scene and that a
    writer seeing one scene cannot know (what they wear, a wound from an earlier scene). They go into
    the role slot the writer already reads, not into a new field. Added 2026-12-14 after scenes
    written apart disagreed on dress and wounds."""
    bits = list(injuries or [])                     # wounds first: they matter more than dress
    dress = (x.get("look") or {}).get("dress")
    if dress:
        d = re.split(r"[,;(]| with ", dress, 1)[0].strip()
        d = re.sub(r" \w+ed$", "", d)                   # "a red cloak lined (with fur)" -> "a red cloak"
        bits.append(("in " if lang == "en" else "mặc ") + d)
    return bits


# Roles in the training cards: median 4 words, 99th percentile 11, longest 15; at most 2 commas
# (measured on 640 roles, 2026-12-14). A longer role is a shape the writer never saw.
ROLE_MAX_WORDS, ROLE_MAX_COMMAS = 14, 2


def _fit_role(parts):
    """Join role parts, dropping from the end until the role fits the training shape. The first
    part (who the person is) always stays."""
    parts = [p for p in parts if p]
    while len(parts) > 1 and (len(" ".join(parts).split()) > ROLE_MAX_WORDS or len(parts) - 1 > ROLE_MAX_COMMAS):
        parts.pop()
    return ", ".join(parts)


def from_world(world, scene_id, allow_draft=False, length=None, lang="vi", narration="third", state=True):
    """Cut the training-shaped card for a scene from memory. Goes through cut_card, so the same
    checks block it (a world with errors, unreviewed entries). state=True adds tier-1 facts (dress,
    wounds carried in from earlier scenes) to each person's role."""
    full = cut_card(world, scene_id, allow_draft=allow_draft)
    ix = index(world)
    sc = next(s for _, s in scenes(world) if s["id"] == scene_id)
    p = full["place"]
    place = {"name": p["name"]}
    if p.get("spot"):
        place["spot"] = p["spot"]["name"]
        if p["spot"].get("detail"):
            place["detail"] = p["spot"]["detail"]
    t = full.get("time") or {}
    time = ", ".join(x for x in [(f"mùa {t['season']}" if lang == "vi" else t['season']) if t.get("season") else None]
                     + [n["name"] for n in t.get("named", [])] if x) or None
    hurts = {x["name"]: x.get("injuries") for x in full.get("power", [])}
    present = []
    for x in full["present"]:
        # a character going by another name: when the point-of-view person does not know the true
        # name, the narration can only use the name in use, so the card shows that and no role that
        # would give the truth away
        hidden = x.get("known_as") and full.get("pov") in (x.get("known_as_blind") or [])
        row = {"name": x["known_as"] if hidden else x["name"]}
        if x.get("pronoun"):
            row["pronoun"] = x["pronoun"]
        if x.get("role") and not hidden:
            row["role"] = _short_role(x["role"], keep=[y["name"] for y in full["present"] if y is not x])
        elif hidden and _age_word(x.get("age"), lang, x.get("pronoun")):
            row["role"] = _age_word(x.get("age"), lang, x.get("pronoun"))
        if state:
            extra = _state_bits(x, hurts.get(x["name"]), lang)
            if extra:
                base = [b.strip() for b in row.get("role", "").split(", ") if b.strip()]
                # order of what survives trimming: who they are, wounds, relations, dress
                row["role"] = _fit_role(base[:1] + [e for e in extra if not e.startswith(("in ", "mặc "))]
                                        + base[1:] + [e for e in extra if e.startswith(("in ", "mặc "))])
        present.append(row)
    mood = {x["name"]: dict(x["mood"]) for x in full["present"] if x.get("mood")}
    uses = [_nm(ix, "skills", u["skill"]) for u in sc.get("uses_skills", [])]
    uses += [_nm(ix, "items", u["item"]) for u in sc.get("uses_items", [])]
    names = {x["name"] for x in full["present"]}
    known = []
    kt = KNOW_TEXT[lang]
    for s in full.get("secrets", []):
        st = {n: _know_status(v) for n, v in s["status"].items() if n in names}
        if any(v != "none" for v in st.values()):          # a secret matters when someone on stage holds it
            known += [f"{n} {kt.get(v, v)}: {s['text']}" for n, v in st.items()]
    cont = full.get("continuity") or {}
    before = " ".join((cont.get("preceding_passage") or "").split()[-BEFORE_WORDS:]) or None
    card = {"before": before, "narration": narration, "place": place, "time": time, "pov": full.get("pov"), "present": present,
            "extras": [x.get("label") for x in full.get("extras", []) if x.get("label")] or None,
            "mood": mood or None, "events": [e["text"] for e in sc.get("events", [])],
            "value": full.get("value"), "uses": list(dict.fromkeys(uses)) or None,
            "known": known[:LIMITS["known"]] or None, "length": length}
    return {k: v for k, v in card.items() if v}


# ---------------------------------------------------------------- pairs (step 2)

def make_pair(card, text, lang="vi"):
    """One training pair from a card extracted from a passage. The length comes from the passage,
    never from the extractor. Returns (pair or None, problems, warnings)."""
    card = {**card, "length": round_length(word_count(text))}
    probs = check(card, need_length=True)
    if probs:
        return None, probs, []
    return {"input": render(card, lang), "output": text}, [], grounding(card, text)


def pairs_from_jsonl(lines, lang="vi"):
    """lines: JSON objects {"card": {...}, "text": "..."} (plus any "id", "source" kept as they are).
    Yields (line number, pair or None, problems, warnings)."""
    for n, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as e:
            yield n, None, [f"dòng không phải JSON: {e}"], []
            continue
        if not isinstance(row, dict) or "card" not in row or not isinstance(row.get("text"), str):
            yield n, None, ["mỗi dòng cần \"card\" và \"text\""], []
            continue
        pair, probs, warns = make_pair(row["card"], row["text"], lang)
        if pair:
            pair.update({k: v for k, v in row.items() if k not in ("card", "text")})
        yield n, pair, probs, warns
