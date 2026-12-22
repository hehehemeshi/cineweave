"""Hard checks (block card cutting) and soft checks (warn)."""
import argparse
import heapq
import json
import re
import sys
from pathlib import Path

from .base import *
from .loader import *
from .state import *
from . import authors, hard_rules
from .genre import PACKS, banned_names, call, genre_of, house_of, labels, name_hit, oath_kinds, pack_of

CHANGE_REFS = {  # change type -> [(field, index kind)]
    "relation": [("from", "chars"), ("to", "chars")],
    "knowledge": [("who", "chars"), ("secret", "secrets")],
    "power": [("who", "chars"), ("skill", "skills")],
    "injury": [("who", "chars")],
    "item": [("item", "items")],
    "faction": [("a", "factions"), ("b", "factions")],
    "memory": [("who", "chars")],
    "status": [("who", "chars")],
    "look": [("who", "chars")],
    "belief": [("who", "chars")],
    "false_belief": [("who", "chars")],
    "reveal": [("secret", "secrets")],
    "clock": [("faction", "factions")],
    "oath": [("who", "chars")],
    "hold": [("place", "places")],
    "cost_paid": [("who", "chars"), ("skill", "skills")],
    "rumour": [("skill", "skills")],
    "known_as": [("who", "chars")],
}
OPTIONAL_REFS = {  # change type -> [(field, index kind)] that may be left out
    "item": [("to", "chars")],                    # to: null = laid down, held by no one
    "knowledge": [("from", "chars")], "false_belief": [("about", "secrets")], "injury": [("by", "chars")],
    "status": [("by", "chars")], "oath": [("token", "items")], "plant": [("skill", "skills")],
}
ACTOR_FIELD = {"relation": "from", "knowledge": "who", "power": "who", "injury": "who",
               "memory": "who", "item": "to", "look": "who", "belief": "who", "false_belief": "who",
               "oath": "who", "cost_paid": "who"}


def _check_refs(world, ix, errs):
    def need(kind, value, where, optional=False):
        if value is None and optional:
            return
        if kind == "holders":            # a place or an oath may belong to a faction or a character
            if value not in ix["factions"] and value not in ix["chars"]:
                errs.append({"code": "REF", "where": where, "msg": f"không tìm thấy thế lực hay nhân vật: {value}"})
        elif value not in ix[kind]:
            errs.append({"code": "REF", "where": where, "msg": f"không tìm thấy {kind}: {value}"})

    pack = pack_of(world)
    refs = {**CHANGE_REFS, **getattr(pack, "CHANGE_REFS", {})}
    c = world["canon"]
    for p in c.get("places", []):
        need("regions", p.get("region"), p["id"])
        need("holders", p.get("controlled_by"), p["id"], optional=True)
    for r in c.get("routes", []):
        need("places", r["from"], "routes")
        need("places", r["to"], "routes")
    for f in c.get("factions", []):
        need("places", f.get("base"), f["id"], optional=True)
    for r in c.get("faction_relations", []):
        need("factions", r["a"], "faction_relations")
        need("factions", r["b"], "faction_relations")
    for s in ix["skills"].values():
        need("factions", s.get("owner_faction"), s["id"], optional=True)
        for k in s.get("counters", []):
            need("skills", k, s["id"])
        for i in s.get("needs_items", []):
            need("items", i, s["id"])
        for items in s.get("transmission", {}).get("manuals", {}).values():
            for i in items:
                need("items", i, s["id"])
        if s.get("cost_meter"):
            need("meters", s["cost_meter"].get("meter"), s["id"])
    for it in ix["items"].values():
        need("chars", it.get("holder"), it["id"], optional=True)
    for ch in world["characters"]:
        init = ch.get("initial", {})
        need("factions", ch.get("faction"), ch["id"], optional=True)
        need("places", init.get("place"), ch["id"])
        for k in init.get("skills", {}):
            need("skills", k, ch["id"])
        for k in init.get("knows", {}):
            need("secrets", k, ch["id"])
        for k in init.get("relations", {}):
            need("chars", k, ch["id"])
        for k in ch.get("voice", {}).get("address", {}):
            need("chars", k, ch["id"])
        for o in init.get("oaths", []):
            need("holders", o.get("to"), ch["id"])
        for k in init.get("meters", {}):
            need("meters", k, ch["id"])
        need("secrets", ch.get("identity_secret"), ch["id"], optional=True)
    for p in c.get("prehistory", []):
        for cid in p.get("involves", []):
            need("chars", cid, p["id"])
        need("secrets", p.get("secret"), p["id"], optional=True)
    j = world["journey"]
    need("themes", j.get("theme"), "journey", optional=True)
    seen = set()
    for stage, sc in scenes(world):
        w = sc["id"]
        if w in seen:
            errs.append({"code": "REF", "where": w, "msg": "trùng mã cảnh"})
        seen.add(w)
        need("places", stage.get("place"), f"chặng {stage['n']}")
        need("places", sc.get("place"), w)
        need("spots", sc.get("spot"), w, optional=True)
        need("threads", sc.get("thread"), w, optional=True)
        for cid in sc.get("mood", {}):
            need("chars", cid, w)
        for x in sc.get("extras", []):
            need("factions", x.get("faction"), w, optional=True)
        for cid in sc.get("present", []):
            need("chars", cid, w)
        need("chars", sc.get("pov"), w)
        for u in sc.get("uses_skills", []):
            need("chars", u["who"], w)
            need("skills", u["skill"], w)
        for u in sc.get("uses_items", []):
            need("chars", u["who"], w)
            need("items", u["item"], w)
        for u in sc.get("acts_on_secrets", []):
            need("chars", u["who"], w)
            need("secrets", u["secret"], w)
        for s in sc.get("secrets_in_play", []):
            need("secrets", s, w)
        for ev in sc.get("events", []):
            for chg in ev.get("changes", []):
                for field, kind in refs.get(chg.get("type"), []):
                    need(kind, chg.get(field), w)
                for field, kind in OPTIONAL_REFS.get(chg.get("type"), []):
                    need(kind, chg.get(field), w, optional=True)
                if chg.get("type") == "oath":
                    need("holders", chg.get("to"), w)
                    for cid in chg.get("confidants", []):
                        need("chars", cid, w)
                if chg.get("type") == "hold":
                    need("holders", chg.get("to"), w)
    call(pack, "check_refs", world, ix, need)


def validate(world):
    """Return (errors, warnings). Errors block card cutting; warnings do not."""
    errs, warns = [], []
    ix = index(world)
    pack, words = pack_of(world), labels(pack_of(world))
    actor_field = {**ACTOR_FIELD, **getattr(pack, "ACTOR_FIELD", {})}

    def warn(code, where, msg):
        warns.append({"code": code, "where": where, "msg": msg})

    genre = genre_of(world)
    if genre is None:
        warn("GENRE", "world/meta.json", f"chưa chọn thể loại (meta.genre: {', '.join(PACKS)}); chỉ chạy phần lõi")
    elif genre not in PACKS:
        errs.append({"code": "GENRE", "where": "world/meta.json",
                     "msg": f"không có gói thể loại '{genre}' ({', '.join(PACKS)})"})

    # names
    banned = banned_names(world)
    seen = {}
    for name, kind, rid in all_names(world):
        for b in banned:
            if name_hit(b, name):
                errs.append({"code": "NAME_BANNED", "where": rid,
                             "msg": f"tên '{name}' trùng tên cấm '{b}'"})
        if kind == "leader":        # a faction leader may also be a character
            continue
        if (kind, name) in seen and seen[(kind, name)] != rid:
            errs.append({"code": "NAME_DUP", "where": rid, "msg": f"trùng tên: {name}"})
        seen[(kind, name)] = rid

    for ch in world["characters"]:
        if not ch.get("gender"):
            errs.append({"code": "GENDER", "where": ch["id"], "msg": "thiếu giới tính"})
        if not ch.get("pronoun"):
            warns.append({"code": "PRONOUN", "where": ch["id"], "msg": f"chưa có đại từ người kể dùng ({words['pronoun_hint']})"})

    for x in authors.broken(world):
        errs.append({"code": "PATTERN", "where": "world/rules.json",
                     "msg": f"scene_patterns: không có khuôn '{x.get('pattern')}' trong authors/{x.get('author')}/patterns.json"})
    sources = sorted({p["author"] for p in authors.linked(world)})
    if len(sources) > 1:
        warn("AUTHOR_MIX", "world/rules.json", f"scene_patterns trộn khuôn của nhiều tác giả: {', '.join(sources)}")
    if world["journey"].get("complete"):
        for p, need in authors.unmet(world):
            warn("PATTERN_NEEDS", "world/rules.json", f"khuôn '{p['id']}' cần {authors.NEEDS[need][1]} mà memory chưa có")
    for code in sources:
        for name, kind, rid in all_names(world):
            if any(name_hit(b, name) for b in authors.own_names(code)):
                warn("AUTHOR_NAME", rid, f"tên '{name}' trùng tên trong sách của tác giả '{code}' mà thế giới đang nối tới")

    _check_refs(world, ix, errs)
    kinds = oath_kinds(pack)
    for ch in world["characters"]:
        for o in ch.get("initial", {}).get("oaths", []):
            if kinds and o.get("kind") not in kinds:
                errs.append({"code": "OATH", "where": ch["id"], "msg": f"kiểu lời thề không có: {o.get('kind')} ({', '.join(kinds)})"})
    for s in ix["skills"].values():
        u = s.get("uses")
        if u is not None and not (isinstance(u.get("times"), int) and u["times"] > 0
                                  and isinstance(u.get("per_days"), (int, float)) and u["per_days"] > 0):
            errs.append({"code": "USE_LIMIT", "where": s["id"], "msg": "uses phải có times (số lần) và per_days (số ngày) lớn hơn 0"})
    scene_ids = {sc["id"] for _, sc in scenes(world)}
    for s in ix["secrets"].values():
        if s.get("from_scene") and s["from_scene"] not in scene_ids:
            errs.append({"code": "REF", "where": s["id"], "msg": f"không có cảnh {s['from_scene']}"})
    for ch in world["characters"]:
        for s in ch.get("initial", {}).get("knows", {}):
            if s in ix["secrets"] and ix["secrets"][s].get("from_scene"):
                errs.append({"code": "SECRET_EARLY", "where": ch["id"],
                             "msg": f"biết từ đầu một bí mật chỉ có từ cảnh {ix['secrets'][s]['from_scene']}"})
    if any(e["code"] == "REF" for e in errs):
        return errs, warns          # replay would crash on broken references
    rule_err = lambda code, where, msg: errs.append({"code": code, "where": where, "msg": msg})
    hard_rules.static_checks(world, ix, rule_err, warn)
    rule_hook = hard_rules.replay_checker(world, ix, lambda where, msg: rule_err("HARD_RULE", where, msg))

    def hook(stage, sc, st):
        w = sc["id"]
        err = lambda code, msg: errs.append({"code": code, "where": w, "msg": msg})
        present = sc.get("present", [])
        if len(present) > MAX_PRESENT:
            err("PRESENT_MAX", f"{len(present)} nhân vật có mặt, tối đa {MAX_PRESENT}")
        pov = sc.get("pov")
        if pov not in present:
            err("POV", f"điểm nhìn {pov} không có mặt trong cảnh")
        elif not ix["chars"][pov].get("can_be_pov", False):
            err("POV", f"{pov} không được dùng làm điểm nhìn")
        for cid in present:
            if not st["alive"][cid]:
                err("DEAD", f"{cid} đã chết nhưng vẫn có mặt")
            last = st["last_seen"][cid]
            need = travel_days(world, last["place"], sc["place"])
            if need is None:
                err("TRAVEL", f"{cid}: không có đường từ {last['place']} đến {sc['place']}")
            elif st["day"] - last["day"] < need:
                err("TRAVEL", f"{cid}: cần {need} ngày từ {last['place']} đến {sc['place']}, "
                              f"mới trôi qua {st['day'] - last['day']} ngày")
        for u in sc.get("uses_skills", []):
            if st["skills"].get(u["who"], {}).get(u["skill"], 0) < 1:
                err("SKILL", f"{u['who']} chưa học {u['skill']} ở thời điểm này")
        if sc.get("spot") and ix["spots"][sc["spot"]]["place"] != sc["place"]:
            err("SPOT", f"{sc['spot']} không nằm trong {sc['place']}")
        for u in sc.get("uses_items", []):
            if st["items"].get(u["item"]) != u["who"]:
                err("ITEM", f"{u['who']} không giữ {u['item']} ở thời điểm này")
        named = set(sc.get("secrets_in_play", [])) | {u["secret"] for u in sc.get("acts_on_secrets", [])}
        named |= {c2["secret"] for ev in sc.get("events", []) for c2 in ev.get("changes", [])
                  if c2.get("type") in ("knowledge", "reveal")}
        for s in named:
            begin = ix["secrets"][s].get("from_scene")
            if begin and begin not in st["done"] and begin != w:
                err("SECRET_EARLY", f"bí mật {s} chỉ có từ cảnh {begin}")
        for u in sc.get("acts_on_secrets", []):
            if KNOW[st["knowledge"].get(u["who"], {}).get(u["secret"], "none")] < 1:
                err("SECRET", f"{u['who']} hành động theo bí mật chưa biết: {u['secret']}")
        rule_hook(sc, st)
        _use_checks(ix, sc, st, err)
        _hold_checks(ix, sc, st, err)
        _oath_checks(ix, sc, st, warn)
        _protector_checks(sc, st, warn)
        _bound_checks(sc, st, warn, getattr(pack, "BINDING_HOW", []))
        for chg in [c for ev in sc.get("events", []) for c in ev.get("changes", []) if c.get("type") == "power"]:
            _transmission(ix, pack, chg["who"], chg["skill"], w, warn)
        call(pack, "scene_checks", world, ix, sc, st, err, warn)
        val = sc.get("value")
        if val and (val.get("in") not in CHARGE_VI or val.get("out") not in CHARGE_VI):
            err("VALUE", f"dấu của giá trị phải là + hoặc -: {val}")
        for mid in sc.get("recalls", []):
            if not any(mid in st["memories"].get(cid, {}) for cid in present):
                err("RECALL", f"ký ức {mid} chưa có ở nhân vật nào có mặt")
        for ev in sc.get("events", []):
            for chg in ev.get("changes", []):
                actor = chg.get(actor_field.get(chg.get("type"), ""))
                if actor and actor not in present:
                    warn("ABSENT_ACTOR", w, f"{actor} thay đổi ({chg['type']}) nhưng không có mặt")

    final = replay(world, ix, errs=errs, hook=hook)

    # chapters and threads; chapters give the telling order, stages the story order
    order = [sc["id"] for _, sc in scenes(world)]
    chapters = world["journey"].get("chapters", [])
    if chapters:
        told = [sid for c in chapters for sid in c.get("scenes", [])]
        marked = {sc["id"] for _, sc in scenes(world) if sc.get("told_as") in TOLD_AS}
        if sorted(told) != sorted(order):
            errs.append({"code": "CHAPTER", "where": "chapters",
                         "msg": "các chương phải chứa mọi cảnh, mỗi cảnh một lần"})
        elif [s for s in told if s not in marked] != [s for s in order if s not in marked]:
            errs.append({"code": "CHAPTER", "where": "chapters",
                         "msg": "cảnh kể khác thứ tự xảy ra phải ghi told_as: flashback hoặc flashforward"})
        else:
            for sid in marked:
                i = told.index(sid)
                before_in_story = order.index(sid)
                if not any(order.index(t) > before_in_story for t in told[:i]) and \
                        not any(order.index(t) < before_in_story for t in told[i + 1:]):
                    errs.append({"code": "CHAPTER", "where": sid,
                                 "msg": "ghi là kể khác thứ tự mà thực ra kể đúng thứ tự"})
        if [c["n"] for c in chapters] != list(range(1, len(chapters) + 1)):
            errs.append({"code": "CHAPTER", "where": "chapters", "msg": "số chương phải liên tục từ 1"})
    if world["journey"].get("threads"):
        for _, sc in scenes(world):
            if not sc.get("thread"):
                errs.append({"code": "THREAD", "where": sc["id"], "msg": "cảnh chưa thuộc tuyến truyện nào"})

    for ch in world["characters"]:
        for k in ch.get("initial", {}).get("skills", {}):
            _transmission(ix, pack, ch["id"], k, ch["id"], warn)
    call(pack, "world_checks", world, ix, final,
         lambda code, where, msg: errs.append({"code": code, "where": where, "msg": msg}), warn)

    # soft checks
    for _, sc in scenes(world):
        val = sc.get("value")
        if not val:
            warn("VALUE", sc["id"], "chưa ghi giá trị xoay trong cảnh (tên, dấu lúc vào, dấu lúc ra)")
        elif val.get("in") == val.get("out"):
            warn("VALUE_FLAT", sc["id"], f"giá trị '{val.get('name')}' không đổi dấu: cảnh có thể không có gì xảy ra")
    for s in ix["skills"].values():
        need = [("limits", "giới hạn"), ("weakness", "điểm yếu")] + getattr(pack, "SKILL_FIELDS", [])
        miss = [k for k, label in need if not s.get(k)]
        if miss:
            warn("SKILL_SHAPE", s["id"], f"{words['power']} chưa có: " + ", ".join(miss))
    seen_used = set()        # a skill is foreshadowed by a use, a rumour, or a plant naming it
    for _, sc in telling_order(world):
        for u in sc.get("uses_skills", []):
            if u.get("decisive") and u["skill"] not in seen_used:
                warn("FORESHADOW", sc["id"], f"{u['skill']} quyết định cảnh này mà người đọc chưa thấy nó dùng "
                                             "hay nghe đồn về nó ở cảnh nào trước")
        seen_used |= {u["skill"] for u in sc.get("uses_skills", [])}
        seen_used |= {c["skill"] for ev in sc.get("events", []) for c in ev.get("changes", [])
                      if c.get("type") in ("rumour", "plant") and c.get("skill")}
    for f in ix["factions"].values():
        for g in f.get("goals", []):
            if not g.get("steps") or not g.get("text"):
                errs.append({"code": "CLOCK", "where": f["id"], "msg": f"mục tiêu thiếu text hoặc steps: {g}"})
    if world["journey"].get("complete"):
        for th, stt in final["devs"].items():
            if th in ix["threads"] and stt != "resolved":
                warn("THREAD_OPEN", th, f"hết truyện mà tuyến chưa khép (thread_resolves): {ix['threads'][th]['name']}")
        for q in final["questions"].values():
            if not q["answered"]:
                warn("QUESTION_OPEN", q["scene"], f"hết truyện mà câu hỏi chưa trả lời: {q['text']}")
        for sid, sec in ix["secrets"].items():
            if KNOW[final["reader"].get(sid, "none")] < 2 and any(
                    final["knowledge"].get(c2, {}).get(sid) == "knows" for c2 in ix["chars"]):
                warn("READER_BEHIND", sid, f"hết truyện mà người đọc chưa được biết: {sec['text']}")
        for c2, fb in final["false"].items():
            for k, v in fb.items():
                warn("FALSE_LEFT", c2, f"hết truyện vẫn tin sai: {v['holds']} (cố ý thì bỏ qua)")
    for ch in world["characters"]:
        if not ch.get("look"):
            warn("LOOK", ch["id"], "chưa có ngoại hình và thói quen")
        if ch.get("can_be_pov") and not ch.get("arc", {}).get("start"):
            warn("ARC", ch["id"], "nhân vật làm điểm nhìn mà chưa có niềm tin lúc đầu (arc.start)")
        end = ch.get("arc", {}).get("end")
        if world["journey"].get("complete") and end and final["belief"].get(ch["id"]) != end:
            warn("ARC_END", ch["id"], f"hết truyện mà niềm tin chưa tới: {end}")
    for stage, sc in scenes(world):
        if sc.get("pov") and sc["pov"] not in sc.get("mood", {}):
            warn("MOOD", sc["id"], "chưa ghi tâm trạng của nhân vật điểm nhìn")
    _writer_load_checks(world, warn)
    _logic_checks(world, ix, warn)
    _twist_checks(world, ix, errs, warn)
    _deadline_checks(world, warn)
    _setup_checks(world, ix, warn)
    from . import visual
    visual.check(world, lambda c, w, m: errs.append({"code": c, "where": w, "msg": m}), warn)
    last_touch = {}
    for stage, sc in scenes(world):
        if sc.get("thread"):
            last_touch[sc["thread"]] = stage["n"]
    for tid, n in last_touch.items():
        last_n = world["journey"]["stages"][-1]["n"]
        if last_n - n >= PLANT_OPEN_STAGES:
            warn("THREAD_IDLE", tid, f"tuyến truyện bỏ ngỏ từ chặng {n}")
    for s in [s for s in ix["skills"].values() if s.get("levels")]:     # levels are optional
        missing = [str(n) for n in range(1, s.get("levels", 1) + 1) if str(n) not in s.get("level_notes", {})]
        if missing:
            warn("LEVEL_NOTES", s["id"], f"chưa mô tả tầng {', '.join(missing)} làm được gì")
    for ch in world["characters"]:
        if not ch.get("want"):
            warn("WANT", ch["id"], "nhân vật chưa có trường 'muốn gì'")
        if len(json.dumps(ch, ensure_ascii=False)) > SHEET_MAX_CHARS * 2:
            warn("SHEET_LONG", ch["id"], "thẻ nhân vật dài hơn một màn hình")
    prev = None
    for stage in world["journey"]["stages"]:
        lvl = stage.get("stakes_level")
        if prev is not None and lvl is not None and lvl < prev:
            warn("STAKES", f"chặng {stage['n']}", f"mức thử thách {lvl} nhẹ hơn chặng trước ({prev})")
        prev = lvl if lvl is not None else prev
    last_stage = world["journey"]["stages"][-1]["n"]
    for pid, p in final["plants"].items():
        if not p["paid"] and last_stage - p["stage"] >= PLANT_OPEN_STAGES:
            warn("PLANT_OPEN", pid, f"gieo ở chặng {p['stage']}, sau {last_stage - p['stage']} chặng chưa trả")
    blocks = {
        "nhân vật (muốn gì)": all(c.get("want") for c in world["characters"]),
        "lời thoại (giọng nói)": all(c.get("voice") for c in world["characters"]),
        "điểm nhìn": all(sc.get("pov") for _, sc in scenes(world)),
        "lối kể": bool(world["canon"].get("narrative_style")),
        "bối cảnh": bool(world["canon"].get("places")),
        "cốt truyện": bool(scenes(world)),
    }
    for name, ok in blocks.items():
        if not ok:
            warn("BLOCKS", "memory", f"thiếu khối nền: {name}")
    return errs, warns


def _changes(sc):
    return [c for ev in sc.get("events", []) for c in ev.get("changes", [])]


def _use_checks(ix, sc, st, err):
    """USE_LIMIT: K uses in N days. COST_UNPAID: a skill paid for on every use needs a cost_paid."""
    paid = {(c["who"], c["skill"]) for c in _changes(sc) if c.get("type") == "cost_paid"}
    count = {}
    for u in sc.get("uses_skills", []):
        who, k = u["who"], u["skill"]
        s = ix["skills"][k]
        lim = s.get("uses")
        count[(who, k)] = count.get((who, k), 0) + 1
        if lim and len(recent_uses(st, who, k, s)) + count[(who, k)] > lim["times"]:
            err("USE_LIMIT", f"{who} dùng {k} quá {lim['times']} lần trong {lim['per_days']} ngày")
        if s.get("pay_each_use") and (who, k) not in paid:
            err("COST_UNPAID", f"{who} dùng {k} mà cảnh không ghi cái giá đã trả lần này (thay đổi cost_paid)")


def _hold_checks(ix, sc, st, err):
    """One rule, "you must hold it": a skill used needs its weapon type (WEAPON) and its named
    items, a relic for instance (NEEDS_ITEM), in the user's hands on entering the scene.
    Reaching a level with its manuals in hand (MANUAL) is the same rule, checked in state.py."""
    for u in sc.get("uses_skills", []):
        who, s = u["who"], ix["skills"][u["skill"]]
        wt = s.get("weapon")
        if wt and not any(h == who and ix["items"][i].get("weapon_type") == wt for i, h in st["items"].items()):
            err("WEAPON", f"{who} dùng {u['skill']} nhưng không giữ {wt} nào")
        for i in s.get("needs_items", []):
            if st["items"].get(i) != who:
                err("NEEDS_ITEM", f"{who} dùng {u['skill']} mà không giữ {i}")


def _against(c, st):
    """(actor, target) when a change acts against someone: hurts, hates, robs or kills them."""
    t = c.get("type")
    if t == "injury" and c.get("by") and c.get("add"):
        return c["by"], c["who"]
    if t == "status" and c.get("by") and c.get("to") == "dead":
        return c["by"], c["who"]
    if t == "relation" and c.get("add_grudge"):
        return c["from"], c["to"]
    if t == "item" and c.get("taken"):
        return c["to"], st["items"].get(c["item"])
    return None


def _oath_checks(ix, sc, st, warn):
    """OATH_AGAINST: acting against the one you are sworn to, with no "break" in the scene.
    OATH_SEEN: an oath kept secret is sworn in front of others."""
    changes = _changes(sc)
    broke = {(c["who"], c["to"]) for c in changes if c.get("type") == "oath" and c.get("act") == "break"}
    sworn = {(o["who"], o["to"]) for o in active_oaths(st)}
    for c in changes:
        pair = _against(c, st)
        if pair and pair in sworn and pair not in broke:
            warn("OATH_AGAINST", sc["id"], f"{pair[0]} làm hại {pair[1]} ({c['type']}) mà đang có lời thề với người ấy "
                                           "và cảnh không ghi bội thề (oath act: break)")
        if c.get("type") == "oath" and c.get("secret") and c.get("act", "swear") == "swear":
            others = [p for p in sc.get("present", []) if p not in (c["who"], c["to"], *c.get("confidants", []))]
            if others or sc.get("extras"):
                warn("OATH_SEEN", sc["id"], f"lời thề giữ kín của {c['who']} với {c['to']} được thề trước mặt người khác: "
                                            + ", ".join(others + [x["label"] for x in sc.get("extras", [])]))


LOVE_FEEL = re.compile(r"love|fond|tender|devot|dear|adore", re.I)
KIN_TYPE = re.compile(r"^\s*(his |her |their )?(father|mother|son|daughter|brother|sister|wife|husband|plighted|betrothed|"
                      r"foster|nurse|guardian|kin)", re.I)
HOSTILE = re.compile(r"hat(e|red)|scorn|anger|contempt|loath", re.I)


def _protector_checks(sc, st, warn):
    """PROTECTOR_IDLE: someone who loves the victim is present while another person harms them (an injury or a
    death with `by`), and does nothing: no skill used, not hurt himself, and the scene gives no reason in
    holds_back {who: why}. Found in elder-thirty (2026-12-17) by both cold readers: Ragnald watched from the
    hangings while Odric poisoned his son. The check asks for the reason; whether the reason holds is for the
    readers and the Creative Director."""
    changes = _changes(sc)
    acted = {u["who"] for u in sc.get("uses_skills", [])}
    hurt = {c["who"] for c in changes if c.get("type") == "injury" and c.get("add")}
    chose = {c["who"] for c in changes if c.get("type") == "cost_paid"}
    why = sc.get("holds_back", {}) if isinstance(sc.get("holds_back"), dict) else {}
    for c in changes:
        harmed = (c.get("type") == "injury" and c.get("add")) or (c.get("type") == "status" and c.get("to") == "dead")
        by, victim = c.get("by"), c.get("who")
        if not harmed or not by or victim in chose:
            continue
        for p in sc.get("present", []):
            if p in (victim, by) or p in acted or p in hurt or why.get(p):
                continue
            cell = st["relations"].get(p, {}).get(victim, {})
            tie = f"{cell.get('type', '')} {cell.get('feeling', '')}"
            if not HOSTILE.search(cell.get("feeling", "")) and (LOVE_FEEL.search(cell.get("feeling", ""))
                                                                or KIN_TYPE.search(cell.get("type", ""))):
                warn("PROTECTOR_IDLE", sc["id"], f"{p} ({tie.strip()}) có mặt khi {by} làm hại {victim} "
                                                 f"({c.get('add') or 'chết'}) mà không làm gì; ghi lý do vào holds_back {{{p}: ...}} "
                                                 "hoặc cho nhân vật hành động")


def _bound_checks(sc, st, warn, binding_how):
    """BOUND: someone bound to keep a secret (confession, an oath of secrecy) tells it."""
    bound = {w: set(v) for w, v in st["bound"].items()}
    for c in _changes(sc):
        if c.get("type") != "knowledge":
            continue
        if c.get("from") and c["secret"] in bound.get(c["from"], set()):
            warn("BOUND", sc["id"], f"{c['from']} bị buộc giữ kín {c['secret']} mà nói cho {c['who']}")
        if c.get("bound") or (c.get("bound") is None and c.get("how") in binding_how):
            bound.setdefault(c["who"], set()).add(c["secret"])


def _transmission(ix, pack, cid, skill_id, where, warn):
    """Soft: does the learner fit how the skill is passed on? Stolen learning is a plot, so only warn."""
    s, ch = ix["skills"][skill_id], ix["chars"][cid]
    tr = s.get("transmission", {})
    by, ways = tr.get("by"), getattr(pack, "TRANSMIT_VI", {})
    if by and ways and by not in ways:
        warn("TRANSMISSION", where, f"{s['name']}: cách truyền '{by}' không có ({', '.join(ways)})")
    if by in getattr(pack, "TRANSMIT_FACTION", []) and s.get("owner_faction") and ch.get("faction") != s["owner_faction"]:
        warn("TRANSMISSION", where, f"{ch['name']} học {s['name']} ({ways.get(by, by)}) mà không thuộc phái giữ nó")
    if by == "family" and tr.get("family") and house_of(ch, pack) != tr["family"]:
        warn("TRANSMISSION", where, f"{ch['name']} học {s['name']} ({ways.get(by, by)} họ {tr['family']}) mà không mang họ ấy")


# Limits for what one scene card can ask of the writer (2026-12-15). Measured on the 14B Morris
# writer: in "The Knight of the Drowned Mere" s1-3 (7 events, 4 key, about 900 words) 12 of 16
# drafts never reached the last event and 1 of 16 had every key event; in "The Weaver of Wending"
# scenes of 6 events reached 60-75% of events. Guesses from two tales, not tuned.
EVENTS_MAX, KEY_EVENTS_MAX = 6, 3
LOOK_WORD_MIN = 5  # words this long or longer from look.face are the distinctive ones


def _writer_load_checks(world, warn):
    """Soft checks for what the writer needs on the card and cannot get anywhere else.
    EVENT_LOAD: too many events or key events for one scene; split the scene.
    LOOK_INTRO: the card shows dress but not face or hair, so the first scene a person is on stage
    must say how they look in an event, or each draft invents a face (2026-12-15: drafts gave Hild
    loose hair and grey eyes against black plaits and green eyes)."""
    seen = set()
    chars = {c["id"]: c for c in world["characters"]}
    for _, sc in scenes(world):
        evs = sc.get("events", [])
        keys = sum(1 for e in evs if e.get("key"))
        if len(evs) > EVENTS_MAX or keys > KEY_EVENTS_MAX:
            warn("EVENT_LOAD", sc["id"], f"{len(evs)} sự kiện, {keys} then chốt (tối đa {EVENTS_MAX} và "
                 f"{KEY_EVENTS_MAX}): writer hay bỏ sót sự kiện cuối; nên tách cảnh")
        text = " ".join(e.get("text", "") for e in evs).lower()
        for cid in sc.get("present", []):
            if cid in seen:
                continue
            seen.add(cid)
            face = ((chars.get(cid) or {}).get("look") or {}).get("face") or ""
            # one phrase of the face ("black hair in two plaits") counts when all its long words are
            # in the events; single words would match by chance ("black" in "black armour")
            phrases = [[w for w in re.findall(r"[a-zA-ZÀ-ỹ]+", ph) if len(w) >= LOOK_WORD_MIN]
                       for ph in re.split(r"[,;]| and ", face.lower())]
            phrases = [ph for ph in phrases if ph]
            if phrases and not any(all(w in text for w in ph) for ph in phrases):
                warn("LOOK_INTRO", sc["id"], f"{chars[cid]['name']} xuất hiện lần đầu mà sự kiện không tả mặt, tóc "
                     f"({face}); thẻ chỉ in quần áo nên writer sẽ tự bịa")


# words in an extras 'fate' that already say why they do not act (they flee, sleep, fear, are bribed...)
RESTRAINT = re.compile(r"\b(flee|flees|fled|run|runs|ran|sleep|sleeps|asleep|doze|dozes|afraid|fear|fears|feared|refuse|refuses|"
                       r"forbid|forbidden|bribed|ordered|order|surrender|surrenders|yield|yields|drunk|bound|kneel|kneels)\b|"
                       r"ngủ|bỏ chạy|sợ|không dám|đầu hàng|bị mua chuộc|được lệnh|bị trói|quỳ", re.I)


TIME_RANK = {"small_hours": 0, "dawn": 1, "morning": 2, "noon": 3, "afternoon": 4, "dusk": 5, "evening": 6,
             "night": 7, "midnight": 8}


def _deadline_checks(world, warn):
    """DEADLINE: an oath with a deadline must be settled by then.
    The oath change carries deadline {from: scene id | day: n, days: n, time: scene time} and, optionally,
    unless {skill, who?}: what settles it besides a release or break of the same oath. Found in elder-thirty
    (2026-12-17) by both cold readers, not by code: a vow to hang at sunrise on the thirtieth morning, healed
    only that afternoon."""
    day, when = world["journey"].get("start_day", 0), {}
    order = []
    for _, sc in scenes(world):
        day += sc.get("days_before", 0)
        when[sc["id"]] = (day, TIME_RANK.get(sc.get("time")))
        order.append(sc)

    def fmt(pt):
        name = next((k for k, v in TIME_RANK.items() if v == pt[1]), "?")
        return f"ngày {pt[0]} lúc {name}"

    def after(a, b):              # a later than b? None when the time of day is unknown on the same day
        if a[0] != b[0]:
            return a[0] > b[0]
        if a[1] is None or b[1] is None:
            return None
        return a[1] > b[1]

    for i, sc in enumerate(order):
        for c in _changes(sc):
            dl = c.get("deadline")
            if c.get("type") != "oath" or c.get("act", "swear") != "swear" or not dl:
                continue
            base = when[dl["from"]][0] if dl.get("from") in when else dl.get("day", when[sc["id"]][0])
            due = (base + dl.get("days", 0), TIME_RANK.get(dl.get("time"), TIME_RANK["dawn"]))
            un = c.get("unless") or {}
            settled = None
            for later in order[i + 1:]:
                hit = any(x.get("type") == "oath" and x.get("act") in ("release", "break") and x.get("who") == c["who"]
                          and x.get("to") == c["to"] and x.get("text", c.get("text")) == c.get("text") for x in _changes(later))
                hit = hit or any(u["skill"] == un.get("skill") and un.get("who") in (None, u["who"])
                                 for u in later.get("uses_skills", []))
                if hit:
                    settled = later
                    break
            what = f"lời thề của {c['who']} hạn {fmt(due)}"
            if settled:
                late = after(when[settled["id"]], due)
                if late:
                    warn("DEADLINE", settled["id"], f"{what}, nhưng đến cảnh {settled['id']} ({fmt(when[settled['id']])}) "
                                                    "mới được giải; hạn đã qua mà cảnh không nói lời thề ra sao")
            elif any(after(when[x["id"]], due) for x in order[i + 1:]):
                warn("DEADLINE", sc["id"], f"{what} đã qua trong truyện mà không cảnh nào giải hay thi hành nó")


def _twist_checks(world, ix, errs, warn):
    """journey/twists.json: what the reader is let believe, the clues that were fair, and the scene that turns it.
    A turn is fair when at least three clues in two scenes stand before it, each with a harmless first reading, and a
    surprise when the reader has not been told its secret earlier. Whether it surprises is for a cold reader."""
    order = [sc["id"] for _, sc in telling_order(world)]
    for t in world["journey"].get("twists", []):
        where = t["id"]
        bad = [x for x in [t["revealed_in"]] + [c["scene"] for c in t["clues"]] if x not in order]
        if bad or t["secret"] not in ix["secrets"]:
            errs.append({"code": "TWIST_REF", "where": where, "msg": f"mã không tồn tại: {bad or t['secret']}"})
            continue
        at = order.index(t["revealed_in"])
        before = [c["scene"] for c in t["clues"] if order.index(c["scene"]) < at]
        if len(before) < 3 or len(set(before)) < 2:
            warn("TWIST_CLUES", where, f"mới có {len(before)} manh mối ở {len(set(before))} cảnh trước cú lật (cần 3, ở ít nhất 2 cảnh)")
        reader = "none"
        for _, sc in telling_order(world):
            for c in (c for ev in sc.get("events", []) for c in ev.get("changes", [])):
                if c.get("secret") == t["secret"] and (c.get("type") == "reveal"
                                                       or (c.get("type") == "knowledge" and c["who"] == sc.get("pov"))):
                    if order.index(sc["id"]) < at and KNOW[c["to"]] == 2:
                        warn("TWIST_EARLY", where, f"người đọc đã biết {t['secret']} từ {sc['id']}, trước cú lật ở {t['revealed_in']}")
                    if sc["id"] == t["revealed_in"]:
                        reader = c["to"]
        if KNOW[reader] < 2:
            warn("TWIST_REVEAL", where, f"cảnh {t['revealed_in']} không có thay đổi nào cho người đọc biết {t['secret']}")


def _logic_checks(world, ix, warn):
    """Two plot-logic rules a reader stops on, found in The Elder Cup (2026-12-16) by two cold readers:
    SKILL_SOURCE: a character uses a special skill (magic, restricted transmission or paid on each use;
      ordinary crafts such as sword-play are left alone) and memory never says who taught it. The skill counts as
      sourced when a 'power' change gives it to them in an earlier scene, or a prehistory entry that
      involves them names the skill (by id or name), or their own record names it in a learned_from note.
    THREAT_IDLE: a faction suffers a setback in a scene (its goal clock goes back, or one of its people
      dies or loses an item) while its armed people stand by (extras of that faction), the scene is no
      fight, and nothing says why they hold back: a holds_back note on the extras entry, or a fate that
      already says it (they flee, sleep, fear, are bribed...)."""
    pre = world.get("canon", {}).get("prehistory", [])
    learned = set()                      # (who, skill) given on the page so far
    for _, sc in scenes(world):
        for u in sc.get("uses_skills", []):
            who, k = u["who"], u["skill"]
            s = ix["skills"].get(k, {})
            taught = s.get("transmission", {}).get("by") or s.get("acquired_by")
            special = s.get("magic") or s.get("transmission", {}).get("restricted") or s.get("pay_each_use")
            if not taught or not special or (who, k) in learned:
                continue
            learned.add((who, k))            # one warning per person and skill
            # a prehistory entry about them that names the skill, or shares two telling words with
            # its name and how it is acquired ("black armour", "crawled", "drowned"...)
            telling = {x for x in re.findall(r"[a-z]{5,}", (s.get("name", "") + " " + str(s.get("acquired_by", ""))).lower())
                       if x not in {"which", "their", "there", "these", "those", "where", "after", "about", "other"}}
            nm = s.get("name", "").lower()
            in_pre = any(who in p.get("involves", []) and (p.get("skill") == k or k in p.get("text", "") or
                         (nm and nm in p.get("text", "").lower()) or
                         len(telling & set(re.findall(r"[a-z]{5,}", p.get("text", "").lower()))) >= 2) for p in pre)
            own = ix["chars"].get(who, {}).get("learned_from", {}).get(k)
            if not (in_pre or own):
                how = s.get("acquired_by") or s.get("transmission", {}).get("by")
                warn("SKILL_SOURCE", sc["id"], f"{who} dùng {k}{' (quyết định)' if u.get('decisive') else ''} mà memory không ghi "
                     f"{who} học nó từ ai, ở đâu (cách truyền: {how}); thêm một mục prehistory có {who} và tên phép, "
                     "hoặc một cảnh học (thay đổi power)")
        for ev in sc.get("events", []):
            for c in ev.get("changes", []):
                if c.get("type") == "power":
                    learned.add((c["who"], c["skill"]))
        if sc.get("fight"):
            continue
        lost = {}
        for ev in sc.get("events", []):
            for c in ev.get("changes", []):
                t = c.get("type")
                if t == "clock" and c.get("advance", 0) < 0:
                    lost.setdefault(c["faction"], []).append(f"{ev['id']}: mục tiêu {c.get('goal')} lùi {c['advance']}")
                elif t == "status" and c.get("to") == "dead":
                    f = ix["chars"].get(c["who"], {}).get("faction")
                    if f:
                        lost.setdefault(f, []).append(f"{ev['id']}: {c['who']} chết")
                elif t == "item" and c.get("taken") is None and c.get("to") is None:
                    pass
        for x in sc.get("extras", []):
            f = x.get("faction")
            if f in lost and x.get("count", 0) > 0 and not x.get("holds_back") and not RESTRAINT.search(x.get("fate", "")):
                warn("THREAT_IDLE", sc["id"], f"{x['count']} người '{x['label']}' có mặt khi phe {f} thua "
                     f"({'; '.join(lost[f])}) mà cảnh không có đánh nhau và không ghi vì sao họ đứng yên (holds_back)")


STOP5 = {"which", "their", "there", "these", "those", "where", "after", "about", "other", "every", "until",
         "within", "shall", "would", "could", "never", "before", "again", "being", "under", "more", "with",
         "will", "take", "takes", "left", "become", "anyone", "cannot", "only", "from", "that", "this", "then",
         "when", "what", "they", "upon", "into", "them", "have", "hath", "once", "also", "some", "such", "than",
         "must", "made", "make", "makes", "over", "even", "most", "much", "very", "just"}


def _stem(w):
    for suf in ("eth", "ing", "ed", "es", "en", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[: -len(suf)]
    return w


def _telling(text):
    return {_stem(w) for w in re.findall(r"[a-z]{4,}", text.lower()) if w not in STOP5}


def _setup_checks(world, ix, warn):
    """RULE_SETUP: a limit or weakness of a skill that a turning scene leans on (a decisive use, or the
    reason extras hold back) must have been shown to the reader in an earlier scene, in an event or a
    script line. Two cold readers of The Elder Cup (2026-12-16) called a rule first stated at the climax
    'the author's hand'. A limit counts as leaned on, or shown, when two of its distinctive words occur (words it does not share
    with the skill's other limits, crudely stemmed)."""
    rules = []                       # (skill, limit, its distinctive words: not shared with the skill's other limits)
    for sk in ix["skills"].values():
        lims = sk.get("limits", []) + sk.get("weakness", [])
        for i, r in enumerate(lims):
            others = set().union(*[_telling(x) for j, x in enumerate(lims) if j != i]) if len(lims) > 1 else set()
            rules.append((sk["id"], r, _telling(r) - others))
    shown = []
    for _, sc in scenes(world):
        text = " ".join([e.get("text", "") for e in sc.get("events", [])] +
                        [b.get("text", "") for b in sc.get("script", [])])
        turning = any(u.get("decisive") for u in sc.get("uses_skills", []))
        lean = " ".join(x.get("holds_back", "") for x in sc.get("extras", []))
        if turning:
            lean += " " + text
        lw = _telling(lean)
        for k, r, rw in rules:
            if len(rw) >= 2 and len(rw & lw) >= 2 and not any(len(rw & sw) >= 2 for sw in shown):
                warn("RULE_SETUP", sc["id"], f"cảnh dựa vào giới hạn của {k} mà người đọc chưa được báo ở cảnh nào trước: "
                     f"\"{r[:90]}\"; cho nhân vật nói hoặc cho thấy nó ở một cảnh sớm hơn")
        shown.append(_telling(text))
