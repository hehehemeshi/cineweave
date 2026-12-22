"""Cut and render the scene card: the slice of memory the writer receives."""
import argparse
import heapq
import json
import re
import sys
from pathlib import Path

from .base import *
from .loader import *
from .state import *
from . import authors
from .checks import validate
from .genre import LABELS, NEUTRAL, call, for_vi, how_vi, labels, oath_kinds, pack_of

def _nm(ix, kind, rid):
    return ix[kind][rid]["name"] if rid in ix[kind] else rid


def describe_change(ch, ix, st, pack=NEUTRAL):
    """One Vietnamese line for a change, as the writer should read it."""
    c = lambda rid: _nm(ix, "chars", rid)
    words, fors = labels(pack), for_vi(pack)
    t = ch["type"]
    if t == "relation":
        parts = []
        names = {"type": "quan hệ", "feeling": "tình cảm", "hiding": "giấu", "obstacle": "vật cản"}
        parts += [f"{names.get(k, k)}: {v}" for k, v in ch.get("set", {}).items()]
        if ch.get("add_debt"):
            parts.append(f"thêm món nợ: {ch['add_debt']}")
        if ch.get("settle_debt"):
            parts.append(f"trả xong món nợ: {ch['settle_debt']}")
        if ch.get("add_grudge"):
            g = ch["add_grudge"]
            parts.append(f"thêm mối thù: {g['text']} (báo cho {fors.get(g.get('for'), g.get('for'))})")
        if ch.get("settle_grudge"):
            parts.append(f"trả xong mối thù: {ch['settle_grudge']}")
        return f"{c(ch['from'])} đối với {c(ch['to'])}: " + "; ".join(parts)
    if t == "knowledge":
        how = how_vi(pack).get(ch.get("how"), "")
        how += f" từ {c(ch['from'])}" if ch.get("from") else ""
        bound = " (bị buộc giữ kín)" if ch.get("bound") or ch.get("how") in getattr(pack, "BINDING_HOW", []) else ""
        return (f"{c(ch['who'])} từ đây {KNOW_VI[ch['to']]}" + (f" ({how})" if how else "")
                + f"{bound}: {ix['secrets'][ch['secret']]['text']}")
    if t == "reveal":
        return f"Người đọc từ đây {KNOW_VI[ch['to']]}: {ix['secrets'][ch['secret']]['text']}"
    if t == "false_belief":
        if ch.get("drop"):
            return f"{c(ch['who'])} thôi tin sai: {st['false'].get(ch['who'], {}).get(ch['id'], {}).get('holds', ch['id'])}"
        return f"{c(ch['who'])} bắt đầu tin (sai): {ch['holds']}"
    if t == "power":
        if not ix["skills"][ch["skill"]].get("levels"):
            return f"{c(ch['who'])} học được {_nm(ix, 'skills', ch['skill'])}"
        return f"{c(ch['who'])} đạt {words['level']} {ch.get('level', 1)} {_nm(ix, 'skills', ch['skill'])}"
    if t == "injury":
        if ch.get("add"):
            by = f" (do {c(ch['by'])})" if ch.get("by") else ""
            return f"{c(ch['who'])} bị: {ch['add']}{by}" + (f"; chỉ giải được khi: {ch['release']}" if ch.get("release") else "")
        return f"{c(ch['who'])} lành: {ch['heal']}" + (f" (vì đã thoả: {ch['met']})" if ch.get("met") else "")
    if t == "item":
        return f"{_nm(ix, 'items', ch['item'])} về tay {c(ch['to'])}"
    if t == "faction":
        return f"{_nm(ix, 'factions', ch['a'])} và {_nm(ix, 'factions', ch['b'])}: {ch['relation']}"
    if t == "plant":
        return f"Gieo chi tiết (sẽ dùng về sau): {ch['text']}"
    if t == "payoff":
        return f"Trả chi tiết đã gieo: {st['plants'].get(ch['plant'], {}).get('text', ch['plant'])}"
    if t == "memory":
        return f"{c(ch['who'])} mang theo ký ức: {ch['text']}"
    if t == "time":
        return f"Trôi qua {ch['days']} ngày"
    if t == "status":
        return f"{c(ch['who'])} " + ("qua đời" if ch["to"] == "dead" else ch["to"])
    if t == "look":
        return f"{c(ch['who'])} đổi {LOOK_VI.get(ch['key'], ch['key'])}: {ch['value']}"
    if t == "belief":
        return f"{c(ch['who'])} từ đây tin: {ch['to']}"
    if t == "development":
        what = (st["plants"].get(ch["id"], {}).get("text") or st["questions"].get(ch["id"], {}).get("text")
                or ix["threads"].get(ch["id"], {}).get("name") or ch["id"])
        return f"Mạch dở \"{what}\" từ đây {DEV_VI.get(ch['status'], ch['status'])}"
    if t == "clock":
        goal = next((g["text"] for g in ix["factions"][ch["faction"]].get("goals", []) if g["id"] == ch["goal"]), ch["goal"])
        return (f"{_nm(ix, 'factions', ch['faction'])} {'tiến' if ch.get('advance', 1) > 0 else 'lùi'} "
                f"{abs(ch.get('advance', 1))} bước tới mục tiêu: {goal}")
    if t == "reputation":
        who = _nm(ix, "chars", ch["who"]) if ch["who"] in ix["chars"] else _nm(ix, "factions", ch["who"])
        scope = f" {words['reputation_in']}" if words["reputation_in"] else ""
        return f"Tiếng của {who}{scope} từ đây: {ch['to']}"
    if t == "question":
        return f"Mở câu hỏi: {ch['text']}"
    if t == "answer":
        return f"Trả lời câu hỏi: {st['questions'].get(ch['question'], {}).get('text', ch['question'])}"
    if t == "oath":
        to = c(ch["to"]) if ch["to"] in ix["chars"] else _nm(ix, "factions", ch["to"])
        kind = oath_kinds(pack).get(ch.get("kind"), ch.get("kind"))
        line = f"{c(ch['who'])} {OATH_ACT_VI.get(ch.get('act', 'swear'), ch.get('act'))} với {to}" + (f" ({kind})" if kind else "")
        line += f": {ch['text']}" if ch.get("text") else ""
        line += f"; được ban thái ấp {_nm(ix, 'places', ch['fief'])}" if ch.get("fief") else ""
        line += f"; vật tin: {_nm(ix, 'items', ch['token'])}" if ch.get("token") else ""
        return line + ("; giữ kín" if ch.get("secret") else "")
    if t == "hold":
        to = ch.get("to")
        who = c(to) if to in ix["chars"] else _nm(ix, "factions", to) if to else "không ai"
        return f"{_nm(ix, 'places', ch['place'])} từ đây trong tay: {who}"
    if t == "cost_paid":
        s, amount = ix["skills"][ch["skill"]], None
        if s.get("cost_meter"):
            amount = cost_amount(ch, s)
            m = ix["meters"].get(s["cost_meter"].get("meter"), {})
            amount = f" (−{amount} {m.get('unit') or m.get('name', '')})".rstrip() if amount is not None else None
        return f"{c(ch['who'])} trả giá cho {_nm(ix, 'skills', ch['skill'])} lần này: {ch['text']}" + (amount or "")
    if t == "rumour":
        return f"Lời đồn về {_nm(ix, 'skills', ch['skill'])}: {ch['text']}"
    if t == "known_as":
        return (f"{c(ch['who'])} từ đây được gọi là \"{ch['to']}\"" if ch.get("to")
                else f"{c(ch['who'])} lại được gọi bằng tên thật")
    return call(pack, "describe", ch, ix, st) or str(ch)


def cut_card(world, scene_id, allow_draft=False):
    """The slice of memory the writer receives for one scene, as a dict."""
    errs, _ = validate(world)
    if errs:
        raise CardError("Memory chưa qua bộ kiểm, không cắt thẻ: "
                        + "; ".join(f"[{e['code']}] {e['where']}: {e['msg']}" for e in errs[:5]))
    ix = index(world)
    allsc = scenes(world)
    pos = next((i for i, (_, sc) in enumerate(allsc) if sc["id"] == scene_id), None)
    if pos is None:
        raise CardError(f"không có cảnh {scene_id}")
    stage, sc = allsc[pos]
    st = replay(world, ix, stop_before=scene_id)
    st["reader"] = reader_before(world, ix, scene_id)     # the reader follows the telling order
    present = sc["present"]
    place = ix["places"][sc["place"]]
    pack, words = pack_of(world), labels(pack_of(world))

    in_play = list(sc.get("secrets_in_play", []))
    for ev in sc.get("events", []):
        for ch in ev.get("changes", []):
            if ch.get("type") == "knowledge" and ch["secret"] not in in_play:
                in_play.append(ch["secret"])
    for u in sc.get("acts_on_secrets", []):
        if u["secret"] not in in_play:
            in_play.append(u["secret"])

    used = [("cảnh", sc), ("địa điểm", place)] + [("nhân vật", ix["chars"][c]) for c in present]
    used += [("bí mật", ix["secrets"][s]) for s in in_play]
    for c in present:
        used += [(words["power"], ix["skills"][k]) for k, lv in st["skills"].get(c, {}).items() if lv]
    drafts = sorted({f"{kind} {e.get('name') or e['id']}" for kind, e in used if status(e) != "reviewed"})
    if drafts and not allow_draft:
        raise CardError("Thẻ chỉ lấy mục đã duyệt. Chưa duyệt: " + ", ".join(drafts))

    cal = calendar(world, st["day"])
    dpy = world["canon"].get("meta", {}).get("calendar", {}).get("days_per_year", 360)
    theme = ix["themes"].get(world["journey"].get("theme"), {})

    card = {
        "scene": scene_id,
        "genre": pack.NAME,
        "labels": {"no_power": words["no_power"], "reputation_in": words["reputation_in"], "for": for_vi(pack),
                   "level": words["level"]},
        "stage": {"n": stage["n"], "trial": stage.get("trial"), "stakes": stage.get("stakes")},
        "time": cal,
        "place": {"name": place["name"], "type": place.get("type"), "terrain": place.get("terrain"),
                  "signature": place.get("signature"),
                  "controlled_by": _holder_name(ix, st["holders"].get(sc["place"])),
                  "spot": {k: v for k, v in ix["spots"][sc["spot"]].items() if k in ("name", "detail")}
                  if sc.get("spot") else None},
        "present": [{"name": ix["chars"][c]["name"], "gender": ix["chars"][c].get("gender"),
                     "pronoun": ix["chars"][c].get("pronoun"),
                     "age": ix["chars"][c].get("age_at_start", 0) + st["day"] // dpy,
                     "role": ix["chars"][c].get("role"), "want": ix["chars"][c].get("want"),
                     "wound": ix["chars"][c].get("wound"),
                     "look": {k: v for k, v in st["look"].get(c, {}).items() if v},
                     "belief": st["belief"].get(c),
                     "false_beliefs": [v["holds"] for v in st["false"].get(c, {}).values()],
                     "mood": sc.get("mood", {}).get(c), "is_pov": c == sc["pov"],
                     **_identity(ix, st, c, present)} for c in present],
        "extras": [{**x, "faction": _nm(ix, "factions", x["faction"]) if x.get("faction") else None}
                   for x in sc.get("extras", [])],
        "pov": _nm(ix, "chars", sc["pov"]),
        "summary": sc.get("summary"),
        "value": sc.get("value"),
        "told_as": sc.get("told_as"),
        "standing": [], "clocks": [],
        "open_threads": [],
        "events": [ev["text"] for ev in sc.get("events", [])],
        "changes": [describe_change(ch, ix, st, pack) for ev in sc.get("events", [])
                    for ch in ev.get("changes", []) if ch.get("type") != "time"],
        "power": [], "items": [], "relations": [], "secrets": [], "voice": [],
        "recalls": [], "theme": {"question": theme.get("question"), "note": sc.get("theme_note")},
        "narrative_style": world["canon"].get("narrative_style"),
        "scene_patterns": [authors.line(p) for p in authors.linked(world)],
        "hard_rules": [r["text"] for r in world["canon"].get("hard_rules", [])],
        "society": {k: v for k, v in world["canon"].get("society", {}).items() if k != "status"},
        "prehistory": [{"when": p.get("when"), "text": p["text"]} for p in world["canon"].get("prehistory", [])
                       if set(p.get("involves", [])) & set(present) or p.get("secret") in in_play],
    }
    for c in present:
        skills = [{"name": _nm(ix, "skills", k), "level": lv, "of": ix["skills"][k].get("levels"),
                   "kind": ix["skills"][k].get("kind"), "cost": ix["skills"][k].get("cost"),
                   "can": ix["skills"][k].get("level_notes", {}).get(str(lv)) or ix["skills"][k].get("does"),
                   **_uses_left(st, c, k, ix["skills"][k]),
                   **_meter_left(ix, st, c, ix["skills"][k]),
                   "must_hold": _must_hold(ix, ix["skills"][k]),
                   "limits": ix["skills"][k].get("limits", []),
                   "weakness": ix["skills"][k].get("weakness", []),
                   "source": ix["skills"][k].get("source"), "duration": ix["skills"][k].get("duration")}
                  for k, lv in st["skills"].get(c, {}).items() if lv]
        card["power"].append({"name": _nm(ix, "chars", c), "skills": skills,
                              "injuries": [i + (f" (chỉ giải được khi: {st['conditions'][c][i]})"
                                                if i in st["conditions"].get(c, {}) else "")
                                           for i in st["injuries"].get(c, [])]})
        for other in present:
            cell = st["relations"].get(c, {}).get(other)
            if other != c and cell:
                card["relations"].append({"from": _nm(ix, "chars", c), "to": _nm(ix, "chars", other),
                                          **{k: v for k, v in cell.items() if v}})
        v = ix["chars"][c].get("voice", {})
        card["voice"].append({"name": _nm(ix, "chars", c), "register": v.get("register"),
                              "catchphrase": v.get("catchphrase"),
                              "address": {_nm(ix, "chars", o): term
                                          for o, term in v.get("address", {}).items() if o in present}})
    card["items"] = [{"name": _nm(ix, "items", i), "holder": _nm(ix, "chars", h),
                      "detail": ix["items"][i].get("detail")}
                     for i, h in st["items"].items() if h in present]
    card["items"].sort(key=lambda x: x["holder"])
    learned = {(ch["who"], ch["secret"]): ch["to"] for ev in sc.get("events", [])
               for ch in ev.get("changes", []) if ch.get("type") == "knowledge"}
    for ev in sc.get("events", []):
        for ch in ev.get("changes", []):
            if ch.get("type") == "reveal":
                learned[(READER, ch["secret"])] = ch["to"]
            elif ch.get("type") == "knowledge" and ch["who"] == sc.get("pov"):
                if KNOW[ch["to"]] > KNOW[learned.get((READER, ch["secret"]), "none")]:
                    learned[(READER, ch["secret"])] = ch["to"]
            if ch.get("type") == "reveal" and ch["secret"] not in in_play:
                in_play.append(ch["secret"])
    card["irony"] = []
    for s in in_play:
        stat = {}
        for c in present + [READER]:
            cur = st["reader"].get(s, "none") if c == READER else st["knowledge"].get(c, {}).get(s, "none")
            now = KNOW_VI[cur] + (" (bị buộc giữ kín)" if c != READER and s in st["bound"].get(c, {}) else "")
            if (c, s) in learned and KNOW[learned[(c, s)]] > KNOW[cur]:
                now = f"{now} → {KNOW_VI[learned[(c, s)]]} trong cảnh này"
            stat["người đọc" if c == READER else _nm(ix, "chars", c)] = now
        card["secrets"].append({"text": ix["secrets"][s]["text"], "status": stat})
        r_in = st["reader"].get(s, "none")
        r_out = learned.get((READER, s), r_in)
        text = ix["secrets"][s]["text"]
        if KNOW[r_out] < 2:
            card["irony"].append(f"Người đọc {'mới nghi' if r_out == 'suspects' else 'chưa biết'}: {text}. "
                                 "Lời kể không được nói thẳng điều này.")
        else:
            blind = [_nm(ix, "chars", c) for c in present
                     if KNOW[learned.get((c, s), st["knowledge"].get(c, {}).get(s, "none"))] < 2]
            if blind and KNOW[r_in] == 2:
                card["irony"].append(f"Người đọc đã biết mà {', '.join(blind)} chưa biết: {text}. "
                                     "Giữ khoảng cách này; đừng để nhân vật đoán ra quá sớm.")
    holder = st["holders"].get(sc["place"])
    facs = {ix["chars"][c].get("faction") for c in present} | ({holder} if holder in ix["factions"] else set())
    for who in present + sorted(f for f in facs if f):
        row = ix["chars"].get(who) or ix["factions"].get(who)
        rep = st["reputation"].get(who)
        if rep or row.get("standing", {}).get("truth"):
            card["standing"].append({"name": row["name"], "reputation": rep,
                                     "truth": row.get("standing", {}).get("truth")})
    card["creeds"] = [{"faction": ix["factions"][f]["name"], "creed": ix["factions"][f]["creed"]}
                      for f in sorted(x for x in facs if x) if ix["factions"][f].get("creed")]
    card["oaths"] = _oath_lines(ix, st, present, pack)
    for f in sorted(x for x in facs if x):
        for g in ix["factions"][f].get("goals", []):
            card["clocks"].append({"faction": ix["factions"][f]["name"], "goal": g["text"],
                                   "at": st["clocks"].get(f"{f}|{g['id']}", 0), "of": g["steps"]})
    for did, stt in st["devs"].items():
        if stt == "resolved":
            continue
        if did in st["plants"]:
            text = "chi tiết đã gieo: " + st["plants"][did]["text"]
        elif did in st["questions"]:
            text = "câu hỏi: " + st["questions"][did]["text"]
        else:
            text = "tuyến: " + ix["threads"][did]["name"]
        card["open_threads"].append({"text": text, "status": DEV_VI[stt]})
    card["genre_blocks"] = [{"title": t, "lines": lines}
                            for t, lines in call(pack, "card_blocks", world, ix, sc, st, present, default=[])
                            if lines]
    for mid in sc.get("recalls", []):
        for c in present:
            if mid in st["memories"].get(c, {}):
                card["recalls"].append({"who": _nm(ix, "chars", c), "text": st["memories"][c][mid]["text"]})

    # continuity, as DOC and Re3 assemble it: far summary, near summary, previous and next item,
    # and the preceding passage verbatim when a draft of the previous scene exists
    far = [f"Chặng {s['n']} ({_nm(ix, 'places', s['place'])}): {s.get('trial')}. Nhận ra: {s.get('realised')}"
           for s in world["journey"]["stages"] if s["n"] < stage["n"]]
    near = [x.get("summary") for s, x in allsc[:pos] if s["n"] == stage["n"]]
    told = telling_order(world)        # the writer writes in telling order
    tpos = next(i for i, (_, x) in enumerate(told) if x["id"] == scene_id)
    prev_sc = told[tpos - 1][1] if tpos > 0 else None
    next_sc = told[tpos + 1][1] if tpos + 1 < len(told) else None
    passage = None
    if prev_sc:
        f = Path(world["path"]) / "drafts" / f"{prev_sc['id']}.txt"
        if f.exists():
            passage = f.read_text(encoding="utf-8").strip()[-1500:]
    chap = next((c for c in world["journey"].get("chapters", []) if scene_id in c.get("scenes", [])), None)
    if chap:
        i = chap["scenes"].index(scene_id)
        card["chapter"] = {"n": chap["n"], "title": chap.get("title"), "pos": i + 1, "of": len(chap["scenes"]),
                           "ends_on": chap.get("ends_on") if i + 1 == len(chap["scenes"]) else None}
    th = ix["threads"].get(sc.get("thread"))
    if th:
        prev_in = [x for _, x in allsc[:pos] if x.get("thread") == th["id"]]
        card["thread"] = {"name": th["name"], "question": th.get("question"),
                          "previous": prev_in[-1].get("summary")
                          if prev_in and (pos == 0 or prev_in[-1] is not allsc[pos - 1][1]) else None}
    card["continuity"] = {"far": far, "near": near,
                          "previous": prev_sc.get("summary") if prev_sc else None,
                          "next": next_sc.get("summary") if next_sc else None,
                          "preceding_passage": passage}
    text = json.dumps(card, ensure_ascii=False)
    card["allowed_names"] = sorted({n for n, _, _ in all_names(world) if n in text})
    return card


def _holder_name(ix, rid):
    if rid in ix["chars"]:
        return _nm(ix, "chars", rid)
    return _nm(ix, "factions", rid) if rid else None


def _identity(ix, st, cid, present):
    """A character going by another name: the name in use, and who present does not know the truth."""
    alias = st["known_as"].get(cid)
    if not alias:
        return {}
    sec = ix["chars"][cid].get("identity_secret")
    blind = [_nm(ix, "chars", o) for o in present if o != cid and sec
             and KNOW[st["knowledge"].get(o, {}).get(sec, "none")] < 2]
    return {"known_as": alias, "known_as_blind": blind}


def _meter_left(ix, st, cid, skill):
    """What is left of the meter this skill's cost is paid from, for this holder."""
    mid = (skill.get("cost_meter") or {}).get("meter")
    if mid not in st["meters"].get(cid, {}):
        return {}
    m = ix["meters"][mid]
    return {"meter_left": f"{m['name']} còn {st['meters'][cid][mid]}" + (f" {m['unit']}" if m.get("unit") else "")
            + (f", mỗi lần mất {skill['cost_meter']['per_use']}" if skill["cost_meter"].get("per_use") is not None else "")}


def _must_hold(ix, skill):
    out = [skill['weapon']] if skill.get('weapon') else []
    return out + [_nm(ix, "items", i) for i in skill.get("needs_items", [])]


def _uses_left(st, cid, k, skill):
    lim = skill.get("uses")
    if not lim:
        return {}
    return {"uses_left": lim["times"] - len(recent_uses(st, cid, k, skill)), "uses": lim}


def _oath_lines(ix, st, present, pack):
    """Oaths in force (and broken ones) that bind someone present."""
    kinds, out = oath_kinds(pack), []
    for o in st["oaths"]:
        if o["status"] == "released" or not ({o["who"], o["to"]} & set(present)):
            continue
        kind = f" ({kinds.get(o['kind'], o['kind'])})" if o.get("kind") else ""
        verb = "đã thề với" if o["status"] == "active" else "đã bội thề với"
        line = f"{_holder_name(ix, o['who'])} {verb} {_holder_name(ix, o['to'])}{kind}"
        line += f": {o['text']}" if o.get("text") else ""
        line += f" (từ cảnh {o['since']})" if o.get("since") else ""
        if o.get("secret"):
            line += "; giữ kín, chỉ " + ", ".join(_holder_name(ix, x) for x in [o["who"], o["to"]] + o["confidants"]) + " biết"
        if o.get("token"):
            line += f"; vật tin: {_nm(ix, 'items', o['token'])}"
        out.append(line)
    return out


SOCIETY_VI = {"titles": "Tước vị và xưng hô", "etiquette": "Lễ nghi", "money": "Tiền",
              "law": "Luật", "belief": "Tín ngưỡng", "food": "Món ăn", "work": "Nghề và nếp làm",
              "sayings": "Câu cửa miệng", "naravel_ways": "Nếp sống ở Naravel"}


def _look_line(x):
    return f"{x['name']}: " + "; ".join(f"{LOOK_VI.get(k, k)}: {v}" for k, v in x["look"].items())


def _inner_line(x):
    bits = [] if x.get("is_pov", True) else ["không phải điểm nhìn: lời kể không đọc được ý nghĩ, chỉ để lộ qua lời nói và hành động"]
    bits += [f"đang tin: {x['belief']}" if x.get("belief") else None]
    bits += [f"tin sai: {b}" for b in x.get("false_beliefs", [])]
    if x.get("mood"):
        bits.append(f"vào cảnh: {x['mood'].get('in')}; ra cảnh: {x['mood'].get('out')}")
    bits = [b for b in bits if b]
    return f"{x['name']}: " + "; ".join(bits) if bits else None


def _extra_line(x):
    side = f", người của {x['faction']}" if x.get("faction") else ""
    return f"{x['label']} ({x.get('count', '?')} người{side}): {x.get('fate')}"


def _person(x):
    pr = f", người kể gọi là \"{x['pronoun']}\"" if x.get("pronoun") else ""
    return f"{x['name']} ({x.get('gender')}{pr})"


# Lower number = kept first when a length budget forces a cut.
BLOCK_PRIORITY = {"Có mặt": 1, "Việc xảy ra": 1, "Thay đổi sau cảnh này": 1, "Giá trị xoay trong cảnh": 1,
                  "Người đọc biết gì": 1, "Bí mật liên quan (ai chưa biết thì không được hành động theo)": 1,
                  "Niềm tin và tâm trạng": 1, "Cách kể cảnh này": 1, "Tên riêng được dùng": 1,
                  "Sức mạnh lúc vào cảnh": 2, "Quan hệ lúc vào cảnh": 2, "Giọng nói": 2, "Nơi và lúc": 2,
                  "Chương và tuyến truyện": 2, "Ngoại hình lúc vào cảnh": 3, "Ký ức gợi lại": 3, "Chủ đề": 3,
                  "Mạch đang dở": 3, "Danh tiếng và bản chất": 3, "Lời thề lúc vào cảnh": 2,
                  "Tín điều của thế lực": 4, "Mục tiêu của thế lực": 4, "Mạch truyện": 4,
                  "Lối kể": 4, "Khuôn dựng cảnh (chọn nhiều nhất một, khi hợp cảnh)": 4, "Người không tên trong cảnh": 4, "Luật cứng của thế giới": 5,
                  "Xã hội và phong tục": 5,
                  "Tiền sử liên quan (người viết biết; nhân vật chỉ biết theo mục Bí mật)": 5,
                  "Đoạn văn ngay trước (nguyên văn)": 3}


def render_card(card, fmt="lines", budget=None):
    if fmt == "json":       # wording labels are for rendering, not for the writer
        return json.dumps({k: v for k, v in card.items()
                           if k != "labels" and not (k in ("genre_blocks", "oaths") and not v)},
                          ensure_ascii=False, indent=1)
    t, p, cont = card["time"], card["place"], card["continuity"]
    who = ", ".join(_person(x) for x in card["present"])
    words = {**LABELS, **card.get("labels", {})}
    fors = words.get("for", {})
    rep_in = f"tiếng {words['reputation_in']}".strip()

    shown = set()      # limits and weaknesses are written once per skill, not once per holder

    def power_line(x, full=False):
        def one(s):
            line = s["name"] + (f" {words['level']} {s['level']}/{s['of']}" if s.get("of") else "") \
                + (f" ({s['can']})" if s.get("can") else "")
            if full and s["name"] not in shown:
                shown.add(s["name"])
                extra = [f"không làm được: {', '.join(s['limits'])}" if s.get("limits") else None,
                         f"điểm yếu: {', '.join(s['weakness'])}" if s.get("weakness") else None,
                         f"cái giá: {s['cost']}" if s.get("cost") else None,
                         s.get("meter_left"),
                         f"phải giữ: {', '.join(s['must_hold'])}" if s.get("must_hold") else None,
                         f"dùng được: {s['duration']}" if s.get("duration") else None,
                         f"còn dùng được {s['uses_left']}/{s['uses']['times']} lần trong {s['uses']['per_days']} ngày"
                         if s.get("uses") else None]
                line += "".join(f"; {e}" for e in extra if e)
            return line
        sk = " | ".join(one(s) for s in x["skills"]) or words["no_power"]
        inj = f". Đang bị: {', '.join(x['injuries'])}" if x["injuries"] else ""
        return f"{x['name']}: {sk}{inj}"

    def rel_line(r):
        bits = [r.get("type"), r.get("feeling")]
        if r.get("debts"):
            bits.append("nợ ân: " + ", ".join(r["debts"]))
        if r.get("grudges"):
            bits.append("mang thù: " + ", ".join(f"{g['text']} (báo cho {fors.get(g.get('for'), g.get('for'))})"
                                                 for g in r["grudges"]))
        if r.get("hiding"):
            bits.append("giấu: " + r["hiding"])
        if r.get("obstacle"):
            bits.append("vật cản: " + r["obstacle"])
        return f"{r['from']} đối với {r['to']}: " + "; ".join(b for b in bits if b)

    def voice_line(v):
        addr = ", ".join(f"gọi {o} là \"{term}\"" for o, term in v["address"].items())
        return f"{v['name']}: " + "; ".join(b for b in (v.get("register"), addr,
                                                           f"hay nói: {v['catchphrase']}" if v.get("catchphrase") else None) if b)

    def secret_line(s):
        return s["text"] + " (" + ", ".join(f"{k} {v}" for k, v in s["status"].items()) + ")"

    if fmt == "brief":
        out = [f"Cảnh ở {p['name']}" + (f", {p['spot']['name']}" if p.get("spot") else "") + f" ({p.get('terrain')}; {p.get('signature')}), mùa {t['season']} năm thứ {t['year']}. "
               f"Có mặt: {who}. Kể qua mắt {card['pov']}.",
               "Việc xảy ra: " + " ".join(card["events"]),
               "Thay đổi sau cảnh: " + " | ".join(card["changes"]),
               "Sức mạnh: " + " | ".join(power_line(x) for x in card["power"])]
        if card.get("value"):
            v = card["value"]
            out.insert(1, f"Giá trị xoay: {v['name']}, từ {CHARGE_VI[v['in']]} sang {CHARGE_VI[v['out']]}")
        if card["irony"]:
            out.append("Người đọc: " + " | ".join(card["irony"]))
        inner = [l for l in (_inner_line(x) for x in card["present"]) if l]
        if inner:
            out.append("Bên trong: " + " | ".join(inner))
        if card["extras"]:
            out.append("Người không tên: " + " | ".join(_extra_line(x) for x in card["extras"]))
        if card["relations"]:
            out.append("Quan hệ: " + " | ".join(rel_line(r) for r in card["relations"]))
        if card["secrets"]:
            out.append("Bí mật: " + " | ".join(secret_line(s) for s in card["secrets"]))
        out.append("Giọng nói: " + " | ".join(voice_line(v) for v in card["voice"]))
        if card.get("oaths"):
            out.append("Lời thề: " + " | ".join(card["oaths"]))
        for b in card.get("genre_blocks", []):
            out.append(f"{b['title']}: " + " | ".join(b["lines"]))
        if card["recalls"]:
            out.append("Gợi lại: " + " | ".join(f"{r['who']}: {r['text']}" for r in card["recalls"]))
        out.append(f"Chủ đề: {card['theme']['question']} Trong cảnh này: {card['theme']['note']}")
        if card["prehistory"]:
            out.append("Tiền sử: " + " | ".join(f"{h['when']}: {h['text']}" for h in card["prehistory"]))
        if cont["previous"]:
            out.append("Ngay trước: " + cont["previous"])
        if cont["next"]:
            out.append("Ngay sau: " + cont["next"])
        return "\n".join(out)

    blocks = []

    def block(title, lines):
        lines = [l for l in lines if l]
        if lines:
            blocks.append((title, [f"## {title}"] + [f"- {l}" for l in lines]))
        return []

    out = [f"# Thẻ cảnh {card['scene']} (chặng {card['stage']['n']})"]
    told_vi = {"flashback": "hồi tưởng: chuyện xảy ra trước các cảnh vừa kể",
               "flashforward": "kể trước: chuyện xảy ra sau các cảnh sẽ kể tiếp"}
    out += block("Cách kể cảnh này", [f"Cảnh {told_vi[card['told_as']]}. Trạng thái nhân vật là lúc chuyện xảy ra; "
                                      "người đọc thì đã biết những gì đã được kể trước đó."
                                      if card.get("told_as") else None])
    ch, th = card.get("chapter"), card.get("thread")
    out += block("Chương và tuyến truyện", [
        f"Chương {ch['n']}: {ch['title']} (cảnh {ch['pos']}/{ch['of']})" if ch else None,
        f"Cảnh cuối chương, kết bằng: {ch['ends_on']}" if ch and ch.get("ends_on") else None,
        f"Tuyến: {th['name']}. Câu hỏi của tuyến: {th['question']}" if th else None,
        f"Lần trước của tuyến này: {th['previous']}" if th and th.get("previous") else None])
    out += block("Nơi và lúc", [
        f"{p['name']} ({p.get('type')}): {p.get('terrain')}",
        f"Chỗ cụ thể: {p['spot']['name']}, {p['spot'].get('detail')}" if p.get("spot") else None,
        f"Đặc trưng: {p.get('signature')}",
        f"Thuộc về: {p['controlled_by']}" if p.get("controlled_by") else None,
        f"Mùa {t['season']}, năm thứ {t['year']} của truyện",
        "Hôm nay là: " + ", ".join(d["name"] for d in t["named"]) if t.get("named") else None,
        next((f"Tả cảnh vật qua tâm trạng của {x['name']}: {x['mood'].get('in')}"
              for x in card["present"] if x.get("is_pov") and x.get("mood")), None)])
    out += block("Có mặt", [f"{_person(x)}, {x['age']} tuổi, {x['role']}. Muốn: {x['want']}. Vết thương: {x['wound']}"
                             for x in card["present"]] + [f"Kể qua mắt: {card['pov']}"]
                 + [f"{x['name']} đang được gọi là \"{x['known_as']}\"" + (
                     f"; {', '.join(x['known_as_blind'])} chưa biết tên thật, chỉ gọi tên này" if x.get("known_as_blind") else "")
                    for x in card["present"] if x.get("known_as")])
    out += block("Ngoại hình lúc vào cảnh", [_look_line(x) for x in card["present"] if x.get("look")])
    out += block("Niềm tin và tâm trạng", [_inner_line(x) for x in card["present"]])
    v = card.get("value")
    out += block("Giá trị xoay trong cảnh", [f"{v['name']}: lúc vào {CHARGE_VI[v['in']]}, lúc ra {CHARGE_VI[v['out']]}"
                                              if v else None])
    out += block("Việc xảy ra", [card["summary"]] + card["events"])
    out += block("Người không tên trong cảnh", [_extra_line(x) for x in card["extras"]])
    out += block("Thay đổi sau cảnh này", card["changes"])
    out += block("Sức mạnh lúc vào cảnh", [power_line(x, full=True) for x in card["power"]]
                 + [f"{i['holder']} đang giữ: {i['name']}" + (f" ({i['detail']})" if i.get("detail") else "")
                    for i in card["items"]])
    out += block("Quan hệ lúc vào cảnh", [rel_line(r) for r in card["relations"]])
    out += block("Lời thề lúc vào cảnh", card.get("oaths", []))
    for b in card.get("genre_blocks", []):
        out += block(b["title"], b["lines"])
    out += block("Bí mật liên quan (ai chưa biết thì không được hành động theo)",
                 [secret_line(s) for s in card["secrets"]])
    out += block("Người đọc biết gì", card["irony"])
    out += block("Danh tiếng và bản chất", [f"{s['name']}: {rep_in}: {s['reputation']}"
                                            + (f"; thực ra: {s['truth']}" if s.get("truth") else "")
                                            for s in card["standing"]])
    out += block("Tín điều của thế lực", [f"{c['faction']}: {c['creed']}" for c in card.get("creeds", [])])
    out += block("Mục tiêu của thế lực", [f"{c['faction']}: {c['goal']} ({c['at']}/{c['of']} bước)" for c in card["clocks"]])
    out += block("Mạch đang dở", [f"{d['text']} ({d['status']})" for d in card["open_threads"]])
    out += block("Giọng nói", [voice_line(v) for v in card["voice"]])
    out += block("Ký ức gợi lại", [f"{r['who']}: {r['text']}" for r in card["recalls"]])
    out += block("Chủ đề", [card["theme"]["question"],
                            f"Trong cảnh này: {card['theme']['note']}" if card["theme"]["note"] else None])
    out += block("Mạch truyện", [f"Đã qua: {x}" for x in cont["far"]]
                 + [f"Trong chặng này, trước đó: {x}" for x in cont["near"]]
                 + [f"Cảnh ngay trước: {cont['previous']}" if cont["previous"] else None,
                    f"Cảnh ngay sau: {cont['next']}" if cont["next"] else None,
                    f"Thử thách của chặng: {card['stage']['trial']}",
                    f"Nếu thua: {card['stage']['stakes']}"])
    if cont["preceding_passage"]:
        blocks.append(("Đoạn văn ngay trước (nguyên văn)", ["## Đoạn văn ngay trước (nguyên văn)",
                                                            cont["preceding_passage"]]))
    out += block("Lối kể", [card["narrative_style"]])
    out += block("Khuôn dựng cảnh (chọn nhiều nhất một, khi hợp cảnh)", card.get("scene_patterns", []))
    out += block("Luật cứng của thế giới", card["hard_rules"])
    out += block("Xã hội và phong tục", [f"{SOCIETY_VI.get(k, k)}: {v}" for k, v in card["society"].items()])
    out += block("Tiền sử liên quan (người viết biết; nhân vật chỉ biết theo mục Bí mật)",
                 [f"{h['when']}: {h['text']}" for h in card["prehistory"]])
    out += block("Tên riêng được dùng", [", ".join(card["allowed_names"])])
    dropped = []
    if budget:
        size = lambda: 1 + sum(len(b) for _, b in blocks) + (1 if dropped else 0)
        prio = {**BLOCK_PRIORITY, **{b["title"]: 2 for b in card.get("genre_blocks", [])}}
        for title in sorted((t for t, _ in blocks), key=lambda t: -prio.get(t, 3)):
            if size() <= budget or prio.get(title, 3) == 1:
                break
            blocks[:] = [b for b in blocks if b[0] != title]
            dropped.append(title)
    out += [line for _, b in blocks for line in b]
    if dropped:
        out.append("(Bỏ bớt vì giới hạn độ dài: " + ", ".join(dropped) + ")")
    return "\n".join(out)
