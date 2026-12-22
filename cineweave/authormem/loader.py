"""Load a world from its small files and name its parts.

A world folder holds:
  world/*.json        the canon, one file per part (places, factions, power, items, ...)
  characters/*.json   one file per character
  journey/journey.json and journey/stage-NN.json, one file per stage
"""
import json
from pathlib import Path

from . import authors
from .genre import call, labels, pack_of


def _read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_world(path):
    p = Path(path)
    canon = {}
    for f in sorted((p / "world").glob("*.json")):
        for key, value in _read(f).items():
            if key in canon:
                raise ValueError(f"{f.name}: mục '{key}' đã có ở file khác")
            canon[key] = value
    journey = _read(p / "journey" / "journey.json")
    for extra in ("chapters", "threads", "twists"):
        f = p / "journey" / f"{extra}.json"
        journey[extra] = _read(f)[extra] if f.exists() else []
    journey["stages"] = sorted((_read(f) for f in (p / "journey").glob("stage-*.json")),
                               key=lambda s: s["n"])
    visual = {"style": {}, "shots": [], "keyframes": []}
    vdir = p / "visual"
    if (vdir / "style.json").exists():
        visual["style"] = _read(vdir / "style.json").get("style", {})
    for kind in ("shots", "keyframes"):
        for f in sorted(vdir.glob(f"{kind}-*.json")):
            visual[kind] += _read(f).get(kind, [])
    # cinematic layer (plan 02): scene design, per-shot lens/transition/sound/performance, per-keyframe expressions
    visual["cine"] = {"scenes": {}, "shots": {}, "keyframes": {}}
    for f in sorted(vdir.glob("cine-*.json")):
        c = _read(f)
        visual["cine"]["scenes"].update({x["scene"]: x for x in c.get("scenes", [])})
        visual["cine"]["shots"].update({x["shot"]: x for x in c.get("shots", [])})
        visual["cine"]["keyframes"].update({x["keyframe"]: x for x in c.get("keyframes", [])})
    return {"path": str(p), "canon": canon, "journey": journey, "visual": visual,
            "characters": [_read(f) for f in sorted((p / "characters").glob("*.json"))]}


def index(world):
    c = world["canon"]
    by_id = lambda rows: {r["id"]: r for r in rows}
    return {
        "regions": by_id(c.get("regions", [])),
        "places": by_id(c.get("places", [])),
        "factions": by_id(c.get("factions", [])),
        "skills": by_id(c.get("power", {}).get("skills", [])),
        "items": by_id(c.get("items", [])),
        "meters": by_id(c.get("power", {}).get("meters", [])),
        "spots": {s["id"]: {**s, "place": p["id"]} for p in c.get("places", []) for s in p.get("spots", [])},
        "secrets": by_id(c.get("secrets", [])),
        "themes": by_id(c.get("themes", [])),
        "threads": by_id(world["journey"].get("threads", [])),
        "chars": by_id(world["characters"]),
        **call(pack_of(world), "index", world, default={}),
    }


def scenes(world):
    return [(st, sc) for st in world["journey"]["stages"] for sc in st["scenes"]]


def telling_order(world):
    """Scenes in the order the reader meets them: the chapters' order when chapters exist,
    otherwise the story order. The stages always hold the story order."""
    by_id = {sc["id"]: (st, sc) for st, sc in scenes(world)}
    chapters = world["journey"].get("chapters", [])
    if not chapters:
        return scenes(world)
    return [by_id[s] for c in chapters for s in c.get("scenes", []) if s in by_id]


def status(entry):
    return entry.get("status", "draft")


def all_names(world):
    """Every proper name the world defines: (name, kind, id)."""
    c = world["canon"]
    out = []
    for kind, rows in (("region", c.get("regions", [])), ("place", c.get("places", [])),
                       ("faction", c.get("factions", [])),
                       ("skill", c.get("power", {}).get("skills", [])),
                       ("item", c.get("items", [])), ("character", world["characters"])):
        out += [(r["name"], kind, r["id"]) for r in rows]
    for f in c.get("factions", []):
        if f.get("leader_name"):
            out.append((f["leader_name"], "leader", f["id"]))
    for ch in world["characters"]:             # names a character goes by (hidden identity)
        if ch.get("initial", {}).get("known_as"):
            out.append((ch["initial"]["known_as"], "alias", ch["id"]))
    out += [(c2["to"], "alias", c2["who"]) for _, sc in scenes(world) for e in sc.get("events", [])
            for c2 in e.get("changes", []) if c2.get("type") == "known_as" and c2.get("to")]
    return out


def calendar(world, day):
    cal = world["canon"].get("meta", {}).get("calendar", {})
    dpy = cal.get("days_per_year", 360)
    seasons = cal.get("seasons", ["thu", "đông", "xuân", "hạ"])
    out = {"day": day, "year": 1 + day // dpy,
           "season": seasons[(day % dpy) * len(seasons) // dpy]}
    named = [d for d in cal.get("named_days", []) if d.get("day") == day % dpy]   # feasts, death days
    if named:
        out["named"] = named
    return out


# ---------------------------------------------------------------- the parts of a memory

# (label, file, how to get the rows, how it is checked)
PARTS = [
    ("Lịch", "world/meta.json", lambda w: [w["canon"].get("meta", {})], "code"),
    ("Bản đồ và địa điểm", "world/places.json", lambda w: w["canon"].get("places", []), "code"),
    ("Thế lực", "world/factions.json", lambda w: w["canon"].get("factions", []), "code"),
    ("{power_part}", "world/power.json", lambda w: w["canon"].get("power", {}).get("skills", []), "code"),
    ("Vật phẩm", "world/items.json", lambda w: w["canon"].get("items", []), "code"),
    ("Bí mật", "world/secrets.json", lambda w: w["canon"].get("secrets", []), "code"),
    ("Luật cứng, tên cấm, lối kể", "world/rules.json", lambda w: w["canon"].get("hard_rules", []),
     "tên cấm: code; còn lại: câu chữ"),
    ("Khuôn dựng cảnh (nối tới authors/)", "world/rules.json (scene_patterns)", authors.linked,
     "code (mã khuôn phải có trong authors/<mã>/patterns.json)"),
    ("Chủ đề", "world/themes.json", lambda w: w["canon"].get("themes", []), "câu chữ"),
    ("Xã hội và phong tục", "world/society.json", lambda w: [w["canon"]["society"]] if w["canon"].get("society") else [], "câu chữ"),
    ("Tiền sử", "world/prehistory.json", lambda w: w["canon"].get("prehistory", []), "câu chữ"),
    ("Nhân vật", "characters/<mã>.json", lambda w: w["characters"], "code và câu chữ"),
    ("Hành trình", "journey/journey.json", lambda w: [w["journey"]], "câu chữ"),
    ("Chặng", "journey/stage-NN.json", lambda w: w["journey"]["stages"], "code"),
    ("Cảnh", "journey/stage-NN.json", lambda w: [sc for _, sc in scenes(w)], "code"),
    ("Chương", "journey/chapters.json", lambda w: w["journey"].get("chapters", []), "code"),
    ("Tuyến truyện", "journey/threads.json", lambda w: w["journey"].get("threads", []), "code"),
    ("Ngoại hình và thói quen", "characters/<mã>.json (look)", lambda w: [c for c in w["characters"] if c.get("look")],
     "câu chữ; đổi qua sự kiện"),
    ("Cung phát triển nhân vật", "characters/<mã>.json (arc)", lambda w: [c for c in w["characters"] if c.get("arc")],
     "câu chữ; đổi qua sự kiện"),
    ("Cảm xúc theo cảnh", "journey/stage-NN.json (mood)", lambda w: [sc for _, sc in scenes(w) if sc.get("mood")],
     "câu chữ"),
    ("Nhân vật phụ vô danh", "journey/stage-NN.json (extras)",
     lambda w: [x for _, sc in scenes(w) for x in sc.get("extras", [])], "code (phe)"),
    ("Giá trị xoay theo cảnh", "journey/stage-NN.json (value)",
     lambda w: [sc for _, sc in scenes(w) if sc.get("value")], "code (dấu, cảnh báo cảnh không xoay)"),
    ("Niềm tin sai", "journey/stage-NN.json (false_belief)",
     lambda w: [c for _, sc in scenes(w) for e in sc.get("events", []) for c in e.get("changes", [])
                if c.get("type") == "false_belief" and not c.get("drop")], "code"),
    ("Người đọc biết gì", "journey/stage-NN.json (reveal + điểm nhìn)",
     lambda w: [c for _, sc in scenes(w) for e in sc.get("events", []) for c in e.get("changes", [])
                if c.get("type") == "reveal"], "code"),
    ("Ân oán", "journey/stage-NN.json (add_debt, add_grudge)",
     lambda w: [c for _, sc in scenes(w) for e in sc.get("events", []) for c in e.get("changes", [])
                if c.get("add_debt") or c.get("add_grudge")], "code"),
    ("Thứ tự kể (hồi tưởng)", "journey/chapters.json + told_as của cảnh",
     lambda w: [sc for _, sc in scenes(w) if sc.get("told_as")], "code (cảnh kể lệch phải ghi told_as)"),
    ("Cú lật và manh mối", "journey/twists.json", lambda w: w["journey"].get("twists", []), "code (đủ manh mối trước cú lật, người đọc chưa biết sớm)"),
    ("Sổ mạch dở", "threads.json + plant/question + development",
     lambda w: w["journey"].get("threads", []) + [c for _, sc in scenes(w) for e in sc.get("events", [])
                                                  for c in e.get("changes", []) if c.get("type") in ("plant", "question")],
     "code (mở, đã tiến, bị chặn, đã giải quyết)"),
    ("Mục tiêu của thế lực", "world/factions.json (goals) + clock",
     lambda w: [g for f in w["canon"].get("factions", []) for g in f.get("goals", [])], "code (số bước)"),
    ("Danh tiếng và bản chất", "standing của thế lực, nhân vật + reputation",
     lambda w: [x for x in w["canon"].get("factions", []) + w["characters"] if x.get("standing")], "câu chữ"),
    ("Lời thề", "characters (initial.oaths) + thay đổi oath",
     lambda w: [o for c in w["characters"] for o in c.get("initial", {}).get("oaths", [])] + _changes(w, "oath"),
     "code (giải hay bội phải có lời thề; làm hại người mình thề mà không ghi bội thề thì cảnh báo)"),
    ("Nơi chốn đổi người giữ", "places (controlled_by) + thay đổi hold", lambda w: _changes(w, "hold"), "code"),
    ("Giới hạn dùng và giá đã trả", "world/power.json (uses, pay_each_use, meters, cost_meter) + thay đổi cost_paid",
     lambda w: [s for s in w["canon"].get("power", {}).get("skills", []) if s.get("uses") or s.get("pay_each_use")]
     + _changes(w, "cost_paid"),
     "code (quá số lần thì lỗi; trả giá mỗi lần mà không ghi thì lỗi; thước đo giá xuống dưới 0 thì lỗi)"),
    ("Vật phải giữ", "world/power.json (weapon, needs_items, transmission.manuals)",
     lambda w: [s for s in w["canon"].get("power", {}).get("skills", [])
                if s.get("weapon") or s.get("needs_items") or s.get("transmission", {}).get("manuals")],
     "code (dùng hay lên bậc mà không giữ vật thì lỗi)"),
    ("Ngày có tên (lễ, giỗ)", "world/meta.json (calendar.named_days)",
     lambda w: w["canon"].get("meta", {}).get("calendar", {}).get("named_days", []), "code (in lên thẻ)"),
    ("Danh tính đang dùng", "characters (initial.known_as, identity_secret) + thay đổi known_as",
     lambda w: [c for c in w["characters"] if c.get("initial", {}).get("known_as")] + _changes(w, "known_as"),
     "code (in lên thẻ; ai biết tên thật đi qua bí mật)"),
    ("Truy nguồn về tác phẩm", "trường source của bất kỳ mục nào",
     lambda w: _with_source([w["canon"], w["characters"], w["journey"]], []), "chờ kho văn"),
]
NOT_DEFINED = ["Nhánh giả định (bằng chứng yếu, không làm)"]


def _changes(world, kind):
    return [c for _, sc in scenes(world) for e in sc.get("events", []) for c in e.get("changes", [])
            if c.get("type") == kind]


def _with_source(node, out):
    """Entries carrying a source span: {"source": {"work": ..., "where": ..., "quote": ...}}."""
    if isinstance(node, dict):
        if isinstance(node.get("source"), dict):
            out.append(node)
        for v in node.values():
            _with_source(v, out)
    elif isinstance(node, list):
        for v in node:
            _with_source(v, out)
    return out

def _inside_reviewed(world):
    """ids of every object nested in a reviewed scene or stage: a review covers what the scene holds."""
    seen = set()

    def walk(node):
        seen.add(id(node))
        for v in (node.values() if isinstance(node, dict) else node if isinstance(node, list) else []):
            walk(v)
    for stage in world["journey"]["stages"]:
        if status(stage) == "reviewed":
            walk(stage)
        for sc in stage["scenes"]:
            if status(sc) == "reviewed":
                walk(sc)
    return seen


def render_parts(world):
    out = ["| Phần | File | Số mục | Đã duyệt | Kiểm bằng |", "|---|---|---|---|---|"]
    covered = _inside_reviewed(world)
    pack, words = pack_of(world), labels(pack_of(world))
    for label, fname, rows, how in PARTS + getattr(pack, "PARTS", []):
        rows = rows(world)
        reviewed = sum(1 for r in rows if isinstance(r, dict) and (status(r) == "reviewed" or id(r) in covered))
        out.append(f"| {label.format(**words)} | {fname} | {len(rows)} | {reviewed} | {how} |")
    out += [f"| {label} | chưa có | 0 | 0 | chưa định nghĩa |"
            for label in NOT_DEFINED + getattr(pack, "NOT_DEFINED", [])]
    return "\n".join(out)
