"""Mixed medieval pack: knights and lords, fealty and fiefs, titles and dubbing, the Church and
confession, feast days, courtly love, and rare magic that is limited, costs something every time,
and is lawful or witchcraft in the Church's eyes.

The core already holds the oath record (kinds come from here), places changing hands, use limits
and the cost paid each time, named days, hidden identity, and enchantments with a release condition.

World fields this pack reads:
  characters/<id>.json  "title": rank at the start (cận vệ, hiệp sĩ, lãnh chúa)
  world/places.json     "fief": {"lord", "vassal", "service"} for a place granted as a fief at the start
  world/factions.json   "church": true for the Church; its people make witchcraft dangerous
  world/power.json      a skill with "magic": {"standing": "lawful" | "witchcraft",
                                               "needs": {"rite": rite id}};
                        magic must also have the core's "uses", "cost" and "pay_each_use": true.
                        A relic that must be in hand is the core's "needs_items": [item id].
                        "rites": [{"id", "name", "at": place type}]
  world/meta.json       calendar.named_days with "kind": "feast": no fighting that day (warning)
Scene fields:            "rites": [{"who", "rite"}] performed in the scene; "fight": true
Change types:            title {"who", "to", "by"?}       dubbing, or a title taken away (to: null)
Oath fields:             kind "fealty" with "fief": place id and "service": text
"""

NAME = "medieval"
LABELS = {"power": "tài nghệ và phép", "power_part": "Tài nghệ và phép",
          "no_power": "không có tài nghệ hay phép đáng kể",
          "reputation_in": "trong xứ", "reputation_head": "Danh tiếng trong xứ",
          "pronoun_hint": "chàng, nàng, ngài, lão..."}
FOR_VI = {"lord": "chúa công", "house": "dòng họ", "church": "Giáo hội"}     # báo thù cho ai
HOW_VI = {"confession": "nghe xưng tội"}
BINDING_HOW = ["confession"]                  # the seal of confession: knows, must not tell
OATH_KINDS = {"fealty": "trung thành chư hầu", "vow": "lời nguyện", "love_service": "phục vụ quý bà"}
TRANSMIT_VI = {"master": "thầy dạy", "squire": "làm cận vệ", "family": "dòng máu", "church": "Giáo hội truyền"}
TRANSMIT_FACTION = ["church"]
STANDING_VI = {"lawful": "hợp đạo", "witchcraft": "tà thuật"}
NO_FIGHT_KINDS = ["feast"]
TITLES = ["Ser", "Cha", "Sơ", "Lãnh chúa", "Phu nhân", "Ngài", "Thánh"]
SKILL_FIELDS = [("transmission", "cách truyền")]
CHANGE_REFS = {"title": [("who", "chars")]}
ACTOR_FIELD = {}
PARTS = [
    ("Thái ấp và tước vị", "places (fief), characters (title) + thay đổi oath (fief), title",
     lambda w: [p for p in w["canon"].get("places", []) if p.get("fief")]
     + [c for c in w["characters"] if c.get("title")],
     "code (mỗi lúc thề trung thành với một chúa; giải hay bội thề thì thái ấp về lại chúa)"),
    ("Phép: hợp đạo hay tà thuật, nghi thức", "world/power.json (magic, rites)",
     lambda w: [s for s in w["canon"].get("power", {}).get("skills", []) if s.get("magic")]
     + w["canon"].get("power", {}).get("rites", []),
     "code (phép phải có giới hạn và giá; thiếu nghi thức thì lỗi; tà thuật trước người "
     "Giáo hội thì cảnh báo)"),
]
NOT_DEFINED = ["Chiến tranh, vây thành, chuộc tù binh (chờ kho văn)", "Toà án Giáo hội (chờ kho văn)"]


def _n(ix, kind, rid):
    return ix[kind][rid]["name"] if rid in ix[kind] else rid


def _scene_list(world):
    return [sc for stage in world["journey"]["stages"] for sc in stage["scenes"]]


def _changes(sc):
    return [c for ev in sc.get("events", []) for c in ev.get("changes", [])]


def index(world):
    return {"rites": {r["id"]: r for r in world["canon"].get("power", {}).get("rites", [])}}


def init_state(world, ix, st):
    st["fiefs"] = {p["id"]: dict(p["fief"]) for p in world["canon"].get("places", []) if p.get("fief")}
    st["titles"] = {c["id"]: c["title"] for c in world["characters"] if c.get("title")}


def check_refs(world, ix, need):
    for p in world["canon"].get("places", []):
        f = p.get("fief") or {}
        need("chars", f.get("lord"), p["id"], optional=True)
        need("chars", f.get("vassal"), p["id"], optional=True)
    for s in ix["skills"].values():
        needs = s.get("magic", {}).get("needs", {})
        need("rites", needs.get("rite"), s["id"], optional=True)
    for sc in _scene_list(world):
        for r in sc.get("rites", []):
            need("chars", r["who"], sc["id"])
            need("rites", r["rite"], sc["id"])
        for ch in _changes(sc):
            if ch.get("type") == "oath":
                need("places", ch.get("fief"), sc["id"], optional=True)
            if ch.get("type") == "title":
                need("chars", ch.get("by"), sc["id"], optional=True)


def _fealty(st, who):
    return [o for o in st["oaths"] if o["status"] == "active" and o["who"] == who and o["kind"] == "fealty"]


def check_change(st, ch, ctx, ix, err):
    t = ch.get("type")
    g = ch.get("add_grudge") if t == "relation" else None
    if g and g.get("for") == "lord" and not _fealty(st, ch["from"]):
        err("GRUDGE", f"{ch['from']} mang thù cho chúa công mà chưa thề trung thành với ai")
    if t == "oath" and ch.get("kind") == "fealty" and ch.get("act", "swear") == "swear":
        other = [o["to"] for o in _fealty(st, ch["who"]) if o["to"] != ch["to"]]
        if other:
            err("OATH", f"{ch['who']} đang thề trung thành với {other[0]}; phải được giải lời thề hoặc bội thề "
                        f"trước khi thề với {ch['to']}")
    if ch.get("fief") and not (t == "oath" and ch.get("kind") == "fealty"):
        err("OATH", f"chỉ lời thề trung thành chư hầu (kind: fealty) mới kèm thái ấp: {ch}")


def after_change(st, ch, ctx, ix, err):
    """A fief is granted with an oath of fealty, and goes back to the lord when the oath ends.
    Who actually holds the place is the core's `holders`, changed by `hold`."""
    if ch.get("type") != "oath" or ch.get("kind", "fealty") != "fealty":
        return
    who, lord, act = ch["who"], ch["to"], ch.get("act", "swear")
    if act == "swear" and ch.get("fief") and any(o["since"] == ctx["scene"] for o in _fealty(st, who)):
        st["fiefs"][ch["fief"]] = {"lord": lord, "vassal": who, "service": ch.get("service")}
    elif act in ("release", "break") and not any(o["to"] == lord for o in _fealty(st, who)):
        for p, f in st["fiefs"].items():
            if f.get("vassal") == who and f.get("lord") == lord:
                f["vassal"] = None
                if st["holders"].get(p) == who:
                    st["holders"][p] = lord


def apply(st, ch, ctx, ix, err):
    if ch.get("type") == "title":
        if ch.get("to"):
            st["titles"][ch["who"]] = ch["to"]
        else:
            st["titles"].pop(ch["who"], None)
        return True
    return False


def _church_people(ix):
    return {c for c, row in ix["chars"].items() if ix["factions"].get(row.get("faction"), {}).get("church")}


def scene_checks(world, ix, sc, st, err, warn):
    rites = {(r["who"], r["rite"]) for r in sc.get("rites", [])}
    place_type = ix["places"][sc["place"]].get("type")
    church = _church_people(ix)
    for u in sc.get("uses_skills", []):
        who, k = u["who"], u["skill"]
        m = ix["skills"][k].get("magic")
        if not m:
            continue
        rite = m.get("needs", {}).get("rite")
        if rite and (who, rite) not in rites:
            err("RITE", f"{who} dùng {k} mà chưa làm nghi thức {rite} trong cảnh")
        seen = [c for c in sc.get("present", []) if c in church and c != who]
        if m.get("standing") == "witchcraft" and seen:
            warn("WITCHCRAFT_SEEN", sc["id"], f"{who} dùng tà thuật {k} trước mặt người của Giáo hội: {', '.join(seen)}")
    for r in sc.get("rites", []):
        at = ix["rites"][r["rite"]].get("at")
        if at and place_type != at:
            err("RITE", f"nghi thức {r['rite']} phải làm ở {at}, cảnh này ở {place_type}")
    from ..loader import calendar
    feasts = [d["name"] for d in calendar(world, st["day"]).get("named", []) if d.get("kind") in NO_FIGHT_KINDS]
    fight = sc.get("fight") or any(c.get("type") == "injury" and c.get("by") for c in _changes(sc))
    if feasts and fight:
        warn("FEAST_FIGHT", sc["id"], f"đánh nhau trong ngày lễ ({', '.join(feasts)}), mà luật kiêng việc ấy")


def world_checks(world, ix, final, err, warn):
    for s in ix["skills"].values():
        m = s.get("magic")
        if m is None:
            continue
        if not s.get("uses"):
            err("MAGIC_LIMIT", s["id"], "phép phải có giới hạn: uses {times, per_days}")
        if not s.get("cost") or not s.get("pay_each_use"):
            err("MAGIC_COST", s["id"], "phép phải có cái giá (cost) và trả mỗi lần dùng (pay_each_use: true)")
        if m.get("standing") not in STANDING_VI:
            err("MAGIC", s["id"], f"phép phải ghi Giáo hội coi nó là gì (standing: {', '.join(STANDING_VI)})")


def describe(ch, ix, st):
    if ch.get("type") == "title":
        by = f" (do {_n(ix, 'chars', ch['by'])} phong)" if ch.get("by") else ""
        return (f"{_n(ix, 'chars', ch['who'])} từ đây là {ch['to']}{by}" if ch.get("to")
                else f"{_n(ix, 'chars', ch['who'])} bị tước tước vị")
    return None


def _fief_lines(ix, st, who):
    out = [f"{_n(ix, 'chars', c)}: {st['titles'][c]}" for c in who if st["titles"].get(c)]
    for p, f in st["fiefs"].items():
        if who is not None and not {f.get("lord"), f.get("vassal"), st["holders"].get(p)} & set(who):
            continue
        holder = st["holders"].get(p)
        held = _n(ix, "chars", holder) if holder in ix["chars"] else _n(ix, "factions", holder) if holder else "không ai"
        to = f"ban cho {_n(ix, 'chars', f['vassal'])}" if f.get("vassal") else "chưa ban cho ai"
        out.append(f"Thái ấp {_n(ix, 'places', p)}: của {_n(ix, 'chars', f.get('lord'))}, {to}"
                   + (f", đổi lại: {f['service']}" if f.get("service") else "") + f"; đang trong tay: {held}")
    return out


def _magic_lines(ix, st, who):
    out = []
    for c in who:
        for k, lv in st["skills"].get(c, {}).items():
            m = ix["skills"][k].get("magic")
            if not (lv and m):
                continue
            needs = m.get("needs", {})
            rite = f"; cần nghi thức {_n(ix, 'rites', needs['rite'])}" if needs.get("rite") else ""
            out.append(f"{_n(ix, 'chars', c)}: {_n(ix, 'skills', k)} là {STANDING_VI.get(m.get('standing'), '?')} "
                       "trong mắt Giáo hội" + rite)
    return out


def card_blocks(world, ix, sc, st, present):
    return [("Thái ấp và tước vị", _fief_lines(ix, st, present)),
            ("Phép trong mắt Giáo hội, điều kiện", _magic_lines(ix, st, present))]


def report(world, ix, st):
    ids = [c["id"] for c in world["characters"]]
    return (["", "## Thái ấp và tước vị"] + [f"- {l}" for l in _fief_lines(ix, st, ids)]
            + ["", "## Phép trong mắt Giáo hội"] + [f"- {l}" for l in _magic_lines(ix, st, ids)])
