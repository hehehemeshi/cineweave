"""Faery pack: an ordinary country beside a land with another law, the way Lord Dunsany's early
fantasy is built. It stands on the medieval pack (feasts, oaths, titles, limited magic with a price)
and adds what that kind of tale turns on: two realms, the way between them, a wish, the thing left
behind as a price, the far law leaking into the near land, and wonder that goes both ways.

World fields this pack reads (all optional):
  world/realms.json   "realms": [{"id", "name", "home": true for the ordinary country, "regions": [region id],
                                  "law": how things are there, "marvels_at": what of the other side amazes it,
                                  "time": how time goes, "manner", "price": true when nothing leaves unpaid}]
                      "crossings": [{"id", "name", "a", "b": realm ids, "open": {"from_day", "to_day"} of the
                                  year or null for always, "days": the walk, "note"}]
                      "wishes": [{"id", "who": character or faction, "text", "why", "unseen": what nobody asked}]
                      "left": [{"id", "who", "what", "for": item id, "realm"}] prices paid before the tale
                      "motifs": [{"id", "text", "scenes": [scene id]}] images that come back
  world/items.json    "realm": the far realm an item was made in
Change types:
  leave {"id", "who", "what", "for": item, "realm"}   the price left behind for a thing carried out
  leave_end {"left", "by", "text"}                    someone else ends it: the thing it bought is lost
  spill {"id", "item", "text"}  spill_end {"spill"}   the far law at work in the near land, and its stopping
  wonder {"who", "realm", "at"}                       someone marvels at a common thing of another realm
  wish_granted {"wish", "text"}  wish_turned {"wish", "text"}   it comes in full; what else it did is seen
"""
from . import medieval as base

NAME = "faery"
LABELS = {**base.LABELS, "power": "phép và luật xứ lạ", "power_part": "Phép và luật xứ lạ"}
FOR_VI, HOW_VI, BINDING_HOW, OATH_KINDS = base.FOR_VI, base.HOW_VI, base.BINDING_HOW, base.OATH_KINDS
TRANSMIT_VI, TRANSMIT_FACTION = {**base.TRANSMIT_VI, "told": "kể miệng"}, base.TRANSMIT_FACTION
NO_FIGHT_KINDS, TITLES, SKILL_FIELDS = base.NO_FIGHT_KINDS, base.TITLES, base.SKILL_FIELDS
CHANGE_REFS = {**base.CHANGE_REFS, "leave": [("who", "chars"), ("for", "items"), ("realm", "realms")],
               "leave_end": [("by", "chars")], "spill": [("item", "items")],
               "wonder": [("who", "chars"), ("realm", "realms")],
               "wish_granted": [("wish", "wishes")], "wish_turned": [("wish", "wishes")]}
ACTOR_FIELD = {"leave": "who", "leave_end": "by", "wonder": "who"}
_rows = lambda key: (lambda w: w["canon"].get(key, []))
_used = lambda *types: (lambda w: [c for sc in base._scene_list(w) for c in base._changes(sc) if c.get("type") in types])
PARTS = base.PARTS + [
    ("Các xứ và luật của từng xứ", "world/realms.json (realms)", _rows("realms"),
     "code (mỗi vùng thuộc một xứ; xứ nào cũng có luật và điều nó thấy lạ)"),
    ("Đường qua biên giới", "world/realms.json (crossings)", _rows("crossings"),
     "code (sang xứ khác phải có đường, đúng ngày mở, đủ ngày đi)"),
    ("Điều ước", "world/realms.json (wishes) + wish_granted, wish_turned", _rows("wishes"),
     "code (điều ước thành thì phải cho thấy nó còn làm gì khác)"),
    ("Món để lại làm giá", "world/realms.json (left) + leave, leave_end",
     lambda w: _rows("left")(w) + _used("leave")(w), "code (vật xứ lạ mang ra phải có món để lại; món ấy khép thì vật mất)"),
    ("Luật xứ lạ rò sang", "thay đổi spill, spill_end", _used("spill"), "code (vật mất rồi mới hết; hết truyện phải khép)"),
    ("Kinh ngạc hai chiều", "thay đổi wonder", _used("wonder"), "code (có người qua lại thì hai bên đều phải thấy lạ)"),
    ("Hình ảnh trở lại", "world/realms.json (motifs)", _rows("motifs"), "code (cảnh phải có thật, ít nhất hai cảnh)"),
]
NOT_DEFINED = ["Thời gian hai xứ trôi lệch nhau: chỉ ghi bằng chữ (realms.time), code chưa tính tuổi",
               "Biên giới tự dời chỗ", "Các thần và số phận kiểu Pegana", "Xứ trong mơ"]


def index(world):
    c = world["canon"]
    rows = {k: {r["id"]: r for r in c.get(k, [])} for k in ("realms", "crossings", "wishes")}
    return {**base.index(world), **rows,
            "realm_of": {g: r["id"] for r in c.get("realms", []) for g in r.get("regions", [])}}


def _realm(ix, place):
    return ix["realm_of"].get(ix["places"].get(place, {}).get("region"))


def init_state(world, ix, st):
    base.init_state(world, ix, st)
    st["left"] = {x["id"]: {**x, "ended_by": None} for x in world["canon"].get("left", [])}
    st["spills"], st["wishes"], st["wonders"], st["visits"] = {}, {}, [], []


def check_refs(world, ix, need):
    base.check_refs(world, ix, need)
    c, known = world["canon"], {sc["id"]: 1 for sc in base._scene_list(world)}
    ix["scene_ids"] = known
    for r in c.get("realms", []):
        for g in r.get("regions", []):
            need("regions", g, r["id"])
    for x in c.get("crossings", []):
        need("realms", x["a"], x["id"])
        need("realms", x["b"], x["id"])
    for x in c.get("left", []):
        need("chars", x["who"], x["id"])
        need("items", x["for"], x["id"])
        need("realms", x["realm"], x["id"])
    for x in c.get("wishes", []):
        need("chars" if x["who"] in ix["chars"] else "factions", x["who"], x["id"])
    for x in c.get("items", []):
        need("realms", x.get("realm"), x["id"], optional=True)
    for m in c.get("motifs", []):
        for s in m.get("scenes", []):
            need("scene_ids", s, m["id"])


def check_change(st, ch, ctx, ix, err):
    base.check_change(st, ch, ctx, ix, err)
    t = ch.get("type")
    if t == "leave" and ch["id"] in st["left"]:
        err("LEFT", f"món để lại {ch['id']} đã có")
    if t == "leave_end":
        x = st["left"].get(ch["left"])
        if not x or x["ended_by"]:
            err("LEFT", f"không có món {ch['left']} đang bỏ dở để khép")
        elif x["who"] == ch["by"]:
            err("LEFT", f"{ch['by']} không tự khép được món mình đã để lại; phải là người khác")
    if t == "spill" and st["items"].get(ch["item"]) is None:
        err("SPILL", f"{ch['item']} không còn trong tay ai mà luật xứ lạ vẫn rò")
    if t == "spill_end":
        s = st["spills"].get(ch["spill"])
        if not s:
            err("SPILL", f"không có chỗ rò {ch['spill']} đang mở")
        elif st["items"].get(s["item"]) is not None:
            err("SPILL", f"{ch['spill']} hết khi {s['item']} vẫn còn đó")
    if t == "wish_turned" and ch["wish"] not in st["wishes"]:
        err("WISH", f"{ch['wish']} chưa thành mà đã lộ mặt kia")


def after_change(st, ch, ctx, ix, err):
    base.after_change(st, ch, ctx, ix, err)


def apply(st, ch, ctx, ix, err):
    t = ch.get("type")
    if t == "leave":
        st["left"][ch["id"]] = {**{k: ch[k] for k in ("id", "who", "what", "for", "realm")}, "ended_by": None}
    elif t == "leave_end":
        if ch["left"] in st["left"]:
            st["left"][ch["left"]]["ended_by"] = ch["by"]
    elif t == "spill":
        st["spills"][ch["id"]] = {"item": ch["item"], "text": ch["text"]}
    elif t == "spill_end":
        st["spills"].pop(ch["spill"], None)
    elif t == "wonder":
        st["wonders"].append({"who": ch["who"], "realm": ch["realm"], "at": ch["at"], "scene": ctx["scene"]})
    elif t in ("wish_granted", "wish_turned"):
        st["wishes"][ch["wish"]] = {"state": t[5:], "text": ch["text"]}
    else:
        return base.apply(st, ch, ctx, ix, err)
    return True


def on_scene(sc, st, ix):
    r = _realm(ix, sc["place"])
    for c in sc.get("present", []):
        if r and [c, r] not in st["visits"]:
            st["visits"].append([c, r])


def _open_days(x, start, end, year):
    """How many days of start..end the crossing is open."""
    o = x.get("open")
    if not o:
        return end - start + 1
    a, b = o["from_day"], o["to_day"]
    inside = (lambda d: a <= d <= b) if a <= b else (lambda d: d >= a or d <= b)
    return sum(inside(d % year) for d in range(start, end + 1))


def _unpaid(ix, st):
    """Things carried out of a realm that asks a price: [(item, holder, why)] for those not paid for."""
    out = []
    for i, row in ix["items"].items():
        holder, r = st["items"].get(i), row.get("realm")
        if holder not in ix["chars"] or not ix["realms"].get(r, {}).get("price"):
            continue
        at = _realm(ix, (st["last_seen"].get(holder) or {}).get("place"))
        if at in (None, r):
            continue
        mine = [x for x in st["left"].values() if x["for"] == i]
        if not mine:
            out.append((i, holder, "mang ra mà không để lại gì"))
        elif all(x["ended_by"] for x in mine):
            out.append((i, holder, "món để lại đã khép mà vật vẫn còn"))
    return out


def scene_checks(world, ix, sc, st, err, warn):
    base.scene_checks(world, ix, sc, st, err, warn)
    year = world["canon"].get("meta", {}).get("calendar", {}).get("days_per_year", 360)
    here = _realm(ix, sc["place"])
    for c in sc.get("present", []):
        last = st["last_seen"].get(c) or {}
        was = _realm(ix, last.get("place"))
        if not here or not was or was == here:
            continue
        ways = [x for x in ix["crossings"].values() if {x["a"], x["b"]} == {was, here}]
        if not ways:
            err("CROSSING", f"{c}: không có đường nào từ xứ {was} sang {here}")
        elif not any(_open_days(x, last["day"], st["day"], year) > x.get("days", 0) for x in ways):
            err("CROSSING", f"{c}: đường từ {was} sang {here} không mở đủ ngày để đi "
                            f"(từ ngày {last['day'] % year} đến {st['day'] % year})")
    for i, who, why in _unpaid(ix, st):
        err("UNPAID", f"{who} giữ {i}: {why}")


def world_checks(world, ix, final, err, warn):
    base.world_checks(world, ix, final, err, warn)
    c = world["canon"]
    if not c.get("realms"):
        warn("REALMS", "world/realms.json", "thể loại này cần ít nhất hai xứ (realms), một xứ thường và một xứ lạ")
        return
    for g in ix["regions"]:
        if g not in ix["realm_of"]:
            warn("REALMS", g, "vùng chưa thuộc xứ nào")
    for r in c["realms"]:
        for k, name in (("law", "luật của xứ"), ("marvels_at", "điều xứ này thấy lạ ở xứ kia")):
            if not r.get(k):
                warn("REALMS", r["id"], f"thiếu {name} ({k})")
    # both sides must marvel once anyone has crossed. A person's own realm is where they stood at the start.
    own = {x["id"]: _realm(ix, x.get("initial", {}).get("place")) for x in world["characters"]}
    for a, b in sorted({(own[who], r) for who, r in final["visits"] if own.get(who) and own[who] != r}):
        for x, y in ((a, b), (b, a)):
            if not any(own.get(w["who"]) == x and w["realm"] == y for w in final["wonders"]):
                warn("WONDER_ONE_WAY", x, f"có người qua lại mà không ai của {x} kinh ngạc trước điều thường ngày của {y}")
    for x in c.get("wishes", []):
        if final["wishes"].get(x["id"], {}).get("state") == "granted":
            warn("WISH_FLAT", x["id"], "điều ước thành mà chưa cho thấy nó còn làm gì khác (wish_turned)")
        elif x["id"] not in final["wishes"] and world["journey"].get("complete"):
            warn("WISH_OPEN", x["id"], "hết truyện mà điều ước chưa thành")
    if world["journey"].get("complete"):
        for k, s in final["spills"].items():
            warn("SPILL_OPEN", k, f"hết truyện mà luật xứ lạ vẫn rò: {s['text']}")
    for i, who, why in _unpaid(ix, final):
        err("UNPAID", i, f"{who}: {why}")
    for m in c.get("motifs", []):
        if len(m.get("scenes", [])) < 2:
            warn("MOTIF", m["id"], "hình ảnh phải trở lại ít nhất hai cảnh")


def describe(ch, ix, st):
    t, n = ch.get("type"), base._n
    if t == "leave":
        return f"{n(ix, 'chars', ch['who'])} để lại ở {n(ix, 'realms', ch['realm'])}: {ch['what']} (đổi lấy {n(ix, 'items', ch['for'])})"
    if t == "leave_end":
        return f"{n(ix, 'chars', ch['by'])} khép lại món bỏ dở: {ch.get('text') or st['left'].get(ch['left'], {}).get('what', ch['left'])}"
    if t == "spill":
        return f"Luật xứ lạ rò sang vì {n(ix, 'items', ch['item'])}: {ch['text']}"
    if t == "spill_end":
        return f"Hết rò: {st['spills'].get(ch['spill'], {}).get('text', ch['spill'])}"
    if t == "wonder":
        return f"{n(ix, 'chars', ch['who'])} kinh ngạc trước {ch['at']} của {n(ix, 'realms', ch['realm'])}"
    if t in ("wish_granted", "wish_turned"):
        head = "Điều ước thành" if t == "wish_granted" else "Mặt kia của điều ước"
        return f"{head} ({ix['wishes'][ch['wish']]['text']}): {ch['text']}"
    return base.describe(ch, ix, st)


def _left_lines(ix, st, who):
    return [f"{base._n(ix, 'chars', x['who'])} đã để lại ở {base._n(ix, 'realms', x['realm'])}: {x['what']} "
            f"(đổi lấy {base._n(ix, 'items', x['for'])})"
            + (f"; {base._n(ix, 'chars', x['ended_by'])} đã khép" if x["ended_by"] else "; còn bỏ dở")
            for x in st["left"].values() if who is None or x["who"] in who]


def _wish_lines(ix, st):
    says = {"granted": "đã thành", "turned": "đã thành, và đã lộ mặt kia"}
    return [f"{x['text']} ({says.get(st['wishes'].get(k, {}).get('state'), 'chưa thành')}); vì: {x.get('why', '?')}"
            for k, x in ix["wishes"].items()]


def card_blocks(world, ix, sc, st, present):
    r = ix["realms"].get(_realm(ix, sc["place"]))
    realm = [f"{r['name']}: {r.get('law', '')}"] if r else []
    realm += [f"Thời gian: {r['time']}"] if r and r.get("time") else []
    realm += [f"Nếp sống: {r['manner']}"] if r and r.get("manner") else []
    realm += [f"Người xứ này thấy lạ trước: {r['marvels_at']}"] if r and r.get("marvels_at") else []
    return base.card_blocks(world, ix, sc, st, present) + [
        ("Xứ này và luật của nó", realm), ("Điều ước", _wish_lines(ix, st)),
        ("Món để lại làm giá (người viết biết; nhân vật chỉ biết theo mục Bí mật)", _left_lines(ix, st, present)),
        ("Luật xứ lạ đang rò sang (người viết biết)", [s["text"] for s in st["spills"].values()]),
        ("Hình ảnh trở lại ở cảnh này", [m["text"] for m in world["canon"].get("motifs", []) if sc["id"] in m.get("scenes", [])])]


def report(world, ix, st):
    out = base.report(world, ix, st)
    for title, lines in (("Điều ước", _wish_lines(ix, st)), ("Món để lại làm giá", _left_lines(ix, st, None)),
                         ("Luật xứ lạ đang rò", [s["text"] for s in st["spills"].values()]),
                         ("Kinh ngạc hai chiều", [f"{w['scene']}: {base._n(ix, 'chars', w['who'])} trước {w['at']}" for w in st["wonders"]])):
        out += ["", f"## {title}"] + [f"- {l}" for l in lines]
    return out
