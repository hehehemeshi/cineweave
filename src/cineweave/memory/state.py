"""Replay the journey's changes into state tables."""
import argparse
import heapq
import json
import re
import sys
from pathlib import Path

from cineweave.core.base import *
from cineweave.memory.loader import *
from cineweave.memory.genre import NEUTRAL, call, for_vi, how_vi, oath_kinds, pack_of

def blank_cell():
    return {"type": None, "feeling": None, "debts": [], "grudges": [], "hiding": None, "obstacle": None}


def new_state(world, ix):
    st = {"day": world["journey"].get("start_day", 0), "relations": {}, "factions": {},
          "knowledge": {}, "skills": {}, "injuries": {}, "items": {}, "alive": {},
          "plants": {}, "memories": {}, "questions": {}, "last_seen": {},
          "look": {}, "belief": {}, "done": [], "how": {}, "false": {}, "reader": {}, "devs": {}, "clocks": {}, "reputation": {},
          "oaths": [], "holders": {}, "uses": {}, "paid": {}, "bound": {}, "conditions": {}, "known_as": {},
          "meters": {}}
    for p in world["canon"].get("places", []):
        st["holders"][p["id"]] = p.get("controlled_by")
    for f in world["canon"].get("factions", []):
        if f.get("standing", {}).get("reputation"):
            st["reputation"][f["id"]] = f["standing"]["reputation"]
        for g in f.get("goals", []):
            st["clocks"][f"{f['id']}|{g['id']}"] = g.get("start", 0)
    for th in world["journey"].get("threads", []):
        st["devs"][th["id"]] = "open"
    for r in world["canon"].get("faction_relations", []):
        st["factions"]["|".join(sorted([r["a"], r["b"]]))] = r["relation"]
    for it in ix["items"].values():
        st["items"][it["id"]] = it.get("holder")
    for ch in world["characters"]:
        cid, init = ch["id"], ch.get("initial", {})
        st["alive"][cid] = True
        st["look"][cid] = dict(ch.get("look", {}))
        st["belief"][cid] = ch.get("arc", {}).get("start")
        st["skills"][cid] = dict(init.get("skills", {}))
        st["injuries"][cid] = list(init.get("injuries", []))
        st["knowledge"][cid] = dict(init.get("knows", {}))
        st["memories"][cid] = {m["id"]: {"text": m["text"], "scene": None}
                               for m in init.get("memories", [])}
        st["relations"][cid] = {}
        for other, cell in init.get("relations", {}).items():
            st["relations"][cid][other] = {**blank_cell(), **cell,
                                           "debts": list(cell.get("debts", [])),
                                           "grudges": [dict(g) for g in cell.get("grudges", [])]}
        st["last_seen"][cid] = {"place": init.get("place"), "day": st["day"]}
        if ch.get("standing", {}).get("reputation"):
            st["reputation"][cid] = ch["standing"]["reputation"]
        if init.get("meters"):
            st["meters"][cid] = dict(init["meters"])
        if init.get("known_as"):
            st["known_as"][cid] = init["known_as"]
        for o in init.get("oaths", []):
            st["oaths"].append(_oath_row(cid, o, None))
    call(pack_of(world), "init_state", world, ix, st)
    return st


def apply_change(st, ch, ctx, ix, errs):
    """Apply one typed change. ctx = {"scene": id, "stage": n, "pov": id, "pack": genre pack}."""
    def err(code, msg):
        errs.append({"code": code, "where": ctx["scene"], "msg": msg})

    pack = ctx.get("pack", NEUTRAL)
    call(pack, "check_change", st, ch, ctx, ix, err)
    t = ch.get("type")
    if t == "power":
        _manuals_held(st, ch, ix, err)
    if t == "relation":
        cell = st["relations"].setdefault(ch["from"], {}).setdefault(ch["to"], blank_cell())
        cell.update(ch.get("set", {}))
        if ch.get("add_debt"):
            cell["debts"].append(ch["add_debt"])
        if ch.get("settle_debt"):
            if ch["settle_debt"] in cell["debts"]:
                cell["debts"].remove(ch["settle_debt"])
            else:
                err("DEBT", f"trả món nợ không có trong sổ: {ch['settle_debt']}")
        if ch.get("add_grudge"):
            g = ch["add_grudge"]
            if g.get("for") not in for_vi(pack):
                err("GRUDGE", f"mối thù phải ghi báo cho ai ({', '.join(for_vi(pack))}): {g}")
            cell["grudges"].append(dict(g))
        if ch.get("settle_grudge"):
            hit = [g for g in cell["grudges"] if g["text"] == ch["settle_grudge"]]
            if hit:
                cell["grudges"].remove(hit[0])
            else:
                err("GRUDGE", f"trả mối thù không có trong sổ: {ch['settle_grudge']}")
    elif t == "knowledge":
        hows = how_vi(pack)
        cur = st["knowledge"].setdefault(ch["who"], {}).get(ch["secret"], "none")
        if KNOW[ch["to"]] < KNOW[cur]:
            err("KNOW_DOWN", f"{ch['who']} đang '{KNOW_VI[cur]}' không thể lùi về '{KNOW_VI[ch['to']]}'")
        else:
            st["knowledge"][ch["who"]][ch["secret"]] = ch["to"]
            if ch.get("how") and ch["how"] not in hows:
                err("CHANGE", f"cách biết không hợp lệ: {ch['how']} ({', '.join(hows)})")
            bound = ch.get("bound", ch.get("how") in getattr(pack, "BINDING_HOW", []) or None)
            if bound:            # knows, but must keep it (confession, an oath of secrecy)
                st["bound"].setdefault(ch["who"], {})[ch["secret"]] = bound if isinstance(bound, str) else hows.get(ch.get("how"), "")
            elif bound is False:
                st["bound"].get(ch["who"], {}).pop(ch["secret"], None)
            st["how"].setdefault(ch["who"], {})[ch["secret"]] = {
                "how": ch.get("how"), "from": ch.get("from"), "scene": ctx["scene"]}
            if ch["to"] == "knows":     # the truth replaces any false belief about it
                fb = st["false"].get(ch["who"], {})
                for k in [k for k, v in fb.items() if v.get("about") == ch["secret"]]:
                    del fb[k]
            if ch["who"] == ctx.get("pov"):   # narration follows the pov: the reader learns too
                _reader_learns(st, ch["secret"], ch["to"])
    elif t == "reveal":
        if KNOW[ch["to"]] < KNOW[st["reader"].get(ch["secret"], "none")]:
            err("KNOW_DOWN", f"người đọc đã '{KNOW_VI[st['reader'][ch['secret']]]}', không thể lùi")
        else:
            _reader_learns(st, ch["secret"], ch["to"])
    elif t == "false_belief":
        fb = st["false"].setdefault(ch["who"], {})
        if ch.get("drop"):
            if ch["id"] in fb:
                del fb[ch["id"]]
            else:
                err("FALSE", f"bỏ một niềm tin sai không có: {ch['id']}")
        elif ch["id"] in fb:
            err("FALSE", f"trùng mã niềm tin sai: {ch['id']}")
        else:
            if ch.get("how") and ch["how"] not in how_vi(pack):
                err("CHANGE", f"cách biết không hợp lệ: {ch['how']} ({', '.join(how_vi(pack))})")
            fb[ch["id"]] = {"holds": ch["holds"], "about": ch.get("about"), "how": ch.get("how"),
                            "scene": ctx["scene"]}
    elif t == "power":
        top, lv = ix["skills"][ch["skill"]].get("levels", 1), ch.get("level", 1)   # no levels: 1 = has it
        if lv > top:
            err("LEVEL", f"{ch['skill']} chỉ có {top} tầng, không có tầng {lv}")
        else:
            st["skills"].setdefault(ch["who"], {})[ch["skill"]] = lv
    elif t == "injury":
        lst = st["injuries"].setdefault(ch["who"], [])
        conds = st["conditions"].setdefault(ch["who"], {})
        if ch.get("add"):
            lst.append(ch["add"])
            if ch.get("release"):            # an enchantment states how it is lifted
                conds[ch["add"]] = ch["release"]
        if ch.get("heal"):
            if ch["heal"] in conds and ch.get("met") != conds[ch["heal"]]:
                err("RELEASE", f"giải '{ch['heal']}' phải ghi điều kiện đã thoả (met): {conds[ch['heal']]}")
            elif ch["heal"] in lst:
                lst.remove(ch["heal"])
                conds.pop(ch["heal"], None)
            else:
                err("INJURY", f"chữa vết thương không có: {ch['heal']}")
    elif t == "item":
        st["items"][ch["item"]] = ch["to"]
    elif t == "faction":
        st["factions"]["|".join(sorted([ch["a"], ch["b"]]))] = ch["relation"]
    elif t == "plant":
        st["plants"][ch["id"]] = {"text": ch["text"], "scene": ctx["scene"],
                                  "stage": ctx["stage"], "paid": None}
        st["devs"][ch["id"]] = "open"
    elif t == "development":
        if ch["id"] not in st["devs"] or ch.get("status") not in ("open", "advanced", "blocked"):
            err("DEV", f"mạch dở không có hoặc trạng thái sai (open, advanced, blocked): {ch}")
        elif st["devs"][ch["id"]] == "resolved":
            err("DEV", f"mạch đã giải quyết, không đổi được nữa: {ch['id']}")
        else:
            st["devs"][ch["id"]] = ch["status"]
    elif t == "clock":
        key = f"{ch['faction']}|{ch['goal']}"
        goal = next((g for g in ix["factions"].get(ch["faction"], {}).get("goals", []) if g["id"] == ch["goal"]), None)
        if goal is None:
            err("CLOCK", f"thế lực không có mục tiêu này: {key}")
        elif not 0 <= st["clocks"][key] + ch.get("advance", 1) <= goal["steps"]:
            err("CLOCK", f"mục tiêu {key} chỉ đi từ 0 đến {goal['steps']} bước")
        else:
            st["clocks"][key] += ch.get("advance", 1)
    elif t == "reputation":
        if ch["who"] not in ix["chars"] and ch["who"] not in ix["factions"]:
            err("REF", f"không có nhân vật hay thế lực: {ch['who']}")
        else:
            st["reputation"][ch["who"]] = ch["to"]
    elif t == "payoff":
        p = st["plants"].get(ch["plant"])
        if p is None or p["paid"]:
            err("PAYOFF", f"trả chi tiết chưa gieo hoặc đã trả rồi: {ch['plant']}")
        else:
            p["paid"] = ctx["scene"]
            st["devs"][ch["plant"]] = "resolved"
    elif t == "memory":
        st["memories"].setdefault(ch["who"], {})[ch["id"]] = {"text": ch["text"],
                                                             "scene": ctx["scene"]}
    elif t == "time":
        st["day"] += ch["days"]
    elif t == "status":
        st["alive"][ch["who"]] = ch["to"] != "dead"
    elif t == "look":
        st["look"].setdefault(ch["who"], {})[ch["key"]] = ch["value"]
    elif t == "belief":
        st["belief"][ch["who"]] = ch["to"]
    elif t == "question":
        st["questions"][ch["id"]] = {"text": ch["text"], "scene": ctx["scene"], "answered": None}
        st["devs"][ch["id"]] = "open"
    elif t == "answer":
        q = st["questions"].get(ch["question"])
        if q is None or q["answered"]:
            err("ANSWER", f"trả lời câu hỏi chưa mở hoặc đã trả lời: {ch['question']}")
        else:
            q["answered"] = ctx["scene"]
            st["devs"][ch["question"]] = "resolved"
    elif t == "oath":
        _oath(st, ch, ctx, pack, err)
    elif t == "hold":                    # a place changes hands, to a faction or a character
        st["holders"][ch["place"]] = ch.get("to")
    elif t == "cost_paid":               # the price of one use, paid in this scene
        st["paid"].setdefault(ch["who"], []).append({"skill": ch["skill"], "text": ch["text"], "scene": ctx["scene"]})
        _pay_meter(st, ch, ix, err)
    elif t == "known_as":                # the name a character goes by now; None = the true name again
        if ch.get("to"):
            st["known_as"][ch["who"]] = ch["to"]
        else:
            st["known_as"].pop(ch["who"], None)
    elif t == "rumour":                  # a skill heard of before it is seen: counts as foreshadowing
        pass
    elif not call(pack, "apply", st, ch, ctx, ix, err):
        err("CHANGE", f"loại thay đổi không hợp lệ: {t}")
        return
    call(pack, "after_change", st, ch, ctx, ix, err)


def _manuals_held(st, ch, ix, err):
    """MANUAL: reaching a level needs that level's manuals in hand, at that moment."""
    s = ix["skills"][ch["skill"]]
    if ch.get("level", 1) > s.get("levels", 1):
        return                                   # LEVEL is reported on its own
    for item in s.get("transmission", {}).get("manuals", {}).get(str(ch.get("level", 1)), []):
        if st["items"].get(item) != ch["who"]:
            err("MANUAL", f"{ch['who']} lên bậc {ch.get('level', 1)} {ch['skill']} mà không giữ {item}")


def cost_amount(ch, skill):
    """How much of the skill's meter one cost_paid takes: its own amount, else the skill's per_use."""
    return ch.get("amount", (skill.get("cost_meter") or {}).get("per_use"))


def _pay_meter(st, ch, ix, err):
    """METER: a skill whose cost is counted (cost_meter) takes it from the payer's meter;
    the payer must have that meter, a number must be given, and it may not go below zero."""
    s = ix["skills"][ch["skill"]]
    cm = s.get("cost_meter")
    if not cm:
        if "amount" in ch:
            err("METER", f"{ch['skill']} không có thước đo giá (cost_meter) mà cost_paid ghi amount")
        return
    mid, amount = cm.get("meter"), cost_amount(ch, s)
    have = st["meters"].get(ch["who"], {})
    if not isinstance(amount, (int, float)) or amount < 0:
        err("METER", f"cost_paid của {ch['who']} cho {ch['skill']} cần amount là số không âm (hoặc per_use ở kỹ năng)")
    elif mid not in have:
        err("METER", f"{ch['who']} trả giá bằng {mid} mà chưa ghi mức ban đầu (initial.meters)")
    elif have[mid] - amount < 0:
        err("METER", f"{ch['who']} không đủ {mid} để trả: còn {have[mid]}, cần {amount}")
    else:
        have[mid] -= amount


def _oath_row(who, o, scene):
    return {"who": who, "to": o["to"], "kind": o.get("kind"), "text": o.get("text"), "since": scene,
            "status": "active", "secret": bool(o.get("secret")), "confidants": list(o.get("confidants", [])),
            "token": o.get("token")}


def active_oaths(st, who=None, to=None, kind=None):
    return [o for o in st["oaths"] if o["status"] == "active" and (who is None or o["who"] == who)
            and (to is None or o["to"] == to) and (kind is None or o["kind"] == kind)]


def _oath(st, ch, ctx, pack, err):
    """swear / release / break. Kinds of oath are the pack's data (fealty, sworn brotherhood...)."""
    who, to, act, kind = ch["who"], ch["to"], ch.get("act", "swear"), ch.get("kind")
    kinds = oath_kinds(pack)
    if act not in OATH_ACT_VI or who == to:
        err("OATH", f"lời thề sai (act: swear, release, break; không tự thề với mình): {ch}")
    elif act == "swear":
        if kinds and kind not in kinds:
            err("OATH", f"kiểu lời thề không có: {kind} ({', '.join(kinds)})")
        elif active_oaths(st, who, to, kind):
            err("OATH", f"{who} đã có lời thề {kind} với {to} còn hiệu lực")
        else:
            st["oaths"].append(_oath_row(who, ch, ctx["scene"]))
            if ch.get("token"):              # a token given with the oath goes to the one who swore
                st["items"][ch["token"]] = who
    else:
        found = active_oaths(st, who, to, kind)
        if not found:
            err("OATH", f"{who} không có lời thề còn hiệu lực với {to} để {OATH_ACT_VI[act]}")
        for o in found[:1]:
            o["status"], o["ended"] = ("released" if act == "release" else "broken"), ctx["scene"]


def recent_uses(st, who, skill_id, skill):
    """Days of the uses of a limited skill still inside its window."""
    per = skill.get("uses", {}).get("per_days", 0)
    return [d for d in st["uses"].get(f"{who}|{skill_id}", []) if st["day"] - d < per]


def _reader_learns(st, secret, to):
    if KNOW[to] > KNOW[st["reader"].get(secret, "none")]:
        st["reader"][secret] = to


def replay(world, ix, stop_before=None, errs=None, hook=None, after=None):
    """Replay the journey. With stop_before, return the state on entering that scene."""
    errs = [] if errs is None else errs
    st = new_state(world, ix)
    pack = pack_of(world)
    for stage, sc in scenes(world):
        st["day"] += sc.get("days_before", 0)
        if sc["id"] == stop_before:
            return st
        if hook:
            hook(stage, sc, st)
        ctx = {"scene": sc["id"], "stage": stage["n"], "pov": sc.get("pov"), "pack": pack}
        for ev in sc.get("events", []):
            for ch in ev.get("changes", []):
                apply_change(st, ch, ctx, ix, errs)
        if sc.get("thread") in st["devs"] and st["devs"][sc["thread"]] != "resolved":
            st["devs"][sc["thread"]] = "resolved" if sc.get("thread_resolves") else "advanced"
        for u in sc.get("uses_skills", []):
            if ix["skills"][u["skill"]].get("uses"):
                st["uses"].setdefault(f"{u['who']}|{u['skill']}", []).append(st["day"])
        call(pack, "on_scene", sc, st, ix)
        for c in sc.get("present", []):
            st["last_seen"][c] = {"place": sc["place"], "day": st["day"]}
        st["done"].append(sc["id"])
        if after:
            after(sc, st)
    if stop_before is not None:
        raise KeyError(f"không có cảnh {stop_before}")
    return st


def reader_before(world, ix, scene_id):
    """What the reader knows on entering a scene, replayed in telling order (flashbacks included)."""
    reader = {}
    for _, sc in telling_order(world):
        if sc["id"] == scene_id:
            return reader
        for ev in sc.get("events", []):
            for ch in ev.get("changes", []):
                if ch.get("type") == "reveal" or (ch.get("type") == "knowledge" and ch["who"] == sc.get("pov")):
                    if KNOW[ch["to"]] > KNOW[reader.get(ch["secret"], "none")]:
                        reader[ch["secret"]] = ch["to"]
    raise KeyError(f"không có cảnh {scene_id}")


def history(world, ix, path):
    """How one value of the state changed, scene by scene: [(first scene, last scene, value)].
    path is a list of keys into the state, e.g. ["items", "i_kiem_han"]."""
    def get(st):
        cur = st
        for k in path:
            cur = cur.get(k) if isinstance(cur, dict) else None
        return json.loads(json.dumps(cur, ensure_ascii=False))
    spans = [["(đầu truyện)", "(đầu truyện)", get(new_state(world, ix))]]

    def after(sc, st):
        val = get(st)
        if val == spans[-1][2]:
            spans[-1][1] = sc["id"]
        else:
            spans.append([sc["id"], sc["id"], val])
    replay(world, ix, after=after)
    return [tuple(x) for x in spans]


def travel_days(world, a, b):
    """Shortest travel time between two places over the routes; None if unreachable."""
    if a == b:
        return 0
    graph = {}
    for r in world["canon"].get("routes", []):
        graph.setdefault(r["from"], []).append((r["to"], r["days"]))
        graph.setdefault(r["to"], []).append((r["from"], r["days"]))
    best, heap = {a: 0}, [(0, a)]
    while heap:
        d, node = heapq.heappop(heap)
        if node == b:
            return d
        if d > best.get(node, 1e18):
            continue
        for nxt, w in graph.get(node, []):
            if d + w < best.get(nxt, 1e18):
                best[nxt] = d + w
                heapq.heappush(heap, (d + w, nxt))
    return None
