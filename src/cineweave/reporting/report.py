"""Render the state tables for a human reader."""
import argparse
import heapq
import json
import re
import sys
from pathlib import Path

from cineweave.core.base import *
from cineweave.memory.loader import *
from cineweave.writing.card import _holder_name, _nm, _oath_lines
from cineweave.memory.genre import call, for_vi, labels, pack_of

def render_state(world, st):
    ix = index(world)
    pack = pack_of(world)
    fors = for_vi(pack)
    c = lambda rid: _nm(ix, "chars", rid)
    ids = [ch["id"] for ch in world["characters"]]
    cal = calendar(world, st["day"])
    out = [f"# Trạng thái: ngày {cal['day']}, mùa {cal['season']}, năm thứ {cal['year']}", "",
           "## Ma trận quan hệ (hàng nghĩ gì về cột)", "",
           "| | " + " | ".join(c(i) for i in ids) + " |", "|---" * (len(ids) + 1) + "|"]
    for a in ids:
        row = []
        for b in ids:
            cell = st["relations"].get(a, {}).get(b)
            if a == b or not cell:
                row.append("")
                continue
            bits = [cell.get("type"), cell.get("feeling")]
            bits += ["nợ ân: " + ", ".join(cell["debts"])] if cell["debts"] else []
            bits += ["mang thù: " + ", ".join(f"{g['text']} ({fors.get(g.get('for'), '')})" for g in cell["grudges"])
                     ] if cell.get("grudges") else []
            bits += ["giấu: " + cell["hiding"]] if cell.get("hiding") else []
            bits += ["vật cản: " + cell["obstacle"]] if cell.get("obstacle") else []
            row.append("; ".join(b for b in bits if b))
        out.append(f"| **{c(a)}** | " + " | ".join(row) + " |")
    out += ["", "## Ma trận hiểu biết (cột cuối là người đọc)", "",
            "| Bí mật | " + " | ".join(c(i) for i in ids) + " | Người đọc |", "|---" * (len(ids) + 2) + "|"]
    for s in [s for s in ix["secrets"].values() if not s.get("from_scene") or s["from_scene"] in st["done"]]:
        out.append(f"| {s['text']} | " + " | ".join(
            KNOW_VI[st["knowledge"].get(i, {}).get(s["id"], "none")] for i in ids)
            + f" | {KNOW_VI[st['reader'].get(s['id'], 'none')]} |")
    out += ["", "## Niềm tin sai đang giữ"] + [f"- {c(i)}: {v['holds']} (từ cảnh {v['scene']})"
                                               for i in ids for v in st["false"].get(i, {}).values()]
    out += ["", "## Ngoại hình"] + [f"- {c(i)}: " + "; ".join(f"{LOOK_VI.get(k, k)}: {v}" for k, v in st["look"][i].items() if v)
                                    for i in ids if st["look"].get(i)]
    out += ["", "## Niềm tin hiện tại"] + [f"- {c(i)}: {st['belief'][i]}" for i in ids if st["belief"].get(i)]
    out += ["", "## Sức mạnh và thương tích"]
    for i in ids:
        sk = "; ".join(_nm(ix, "skills", k) + (f" {labels(pack)['level']} {lv}" if ix["skills"][k].get("levels") else "")
                       for k, lv in st["skills"].get(i, {}).items() if lv)
        inj = ", ".join(st["injuries"].get(i, []))
        alive = "" if st["alive"][i] else " (đã mất)"
        out.append(f"- {c(i)}{alive}: {sk or 'không'}" + (f". Thương tích: {inj}" if inj else ""))
    out += ["", "## Vật phẩm"] + [f"- {_nm(ix, 'items', i)}: {c(h) if h else 'không ai giữ'}"
                                   for i, h in st["items"].items()]
    out += ["", "## Thế lực"] + [f"- {' và '.join(_nm(ix, 'factions', x) for x in k.split('|'))}: {v}"
                                  for k, v in st["factions"].items()]
    out += ["", "## Sổ cài cắm"] + [f"- {p['text']} (gieo ở {p['scene']}; "
                                     + (f"trả ở {p['paid']})" if p["paid"] else "chưa trả)")
                                     for p in st["plants"].values()]
    out += ["", "## Ký ức mang theo"] + [f"- {c(i)}: {m['text']}" for i in ids
                                          for m in st["memories"].get(i, {}).values()]
    out += ["", "## Câu hỏi còn mở"] + [f"- {q['text']}" for q in st["questions"].values() if not q["answered"]]
    names = {**{t["id"]: "tuyến: " + t["name"] for t in world["journey"].get("threads", [])},
             **{k: "chi tiết: " + v["text"] for k, v in st["plants"].items()},
             **{k: "câu hỏi: " + v["text"] for k, v in st["questions"].items()}}
    out += ["", "## Sổ mạch dở (tuyến, chi tiết đã gieo, câu hỏi)"] + [
        f"- {names.get(k, k)}: {DEV_VI.get(v, v)}" for k, v in st["devs"].items()]
    out += ["", "## Mục tiêu của thế lực"] + [
        f"- {_nm(ix, 'factions', k.split('|')[0])}: " + next(g["text"] for g in ix["factions"][k.split("|")[0]]["goals"]
                                                          if g["id"] == k.split("|")[1]) + f" ({v} bước)"
        for k, v in st["clocks"].items()]
    out += ["", f"## {labels(pack)['reputation_head']}"] + [
        f"- {_nm(ix, 'chars', k) if k in ix['chars'] else _nm(ix, 'factions', k)}: {v}" for k, v in st["reputation"].items()]
    extra = [("Lời thề", _oath_lines(ix, st, ids, pack)),
             ("Nơi chốn đổi người giữ", [f"{_nm(ix, 'places', p['id'])}: {_holder_name(ix, st['holders'].get(p['id'])) or 'không ai'}"
                                         for p in world["canon"].get("places", [])
                                         if st["holders"].get(p["id"]) != p.get("controlled_by")]),
             ("Giá đã trả", [f"{c(i)}: {x['text']} ({_nm(ix, 'skills', x['skill'])}, cảnh {x['scene']})"
                             for i in ids for x in st["paid"].get(i, [])]),
             ("Thước đo giá còn lại", [f"{c(i)}: {_nm(ix, 'meters', m)} còn {v}"
                                       + (f" {ix['meters'][m]['unit']}" if ix["meters"][m].get("unit") else "")
                                       for i in ids for m, v in st["meters"].get(i, {}).items()]),
             ("Biết mà bị buộc giữ kín", [f"{c(i)}: {ix['secrets'][s]['text']} ({how})"
                                          for i in ids for s, how in st["bound"].get(i, {}).items()]),
             ("Tên đang được gọi", [f"{c(i)}: {n}" for i, n in st["known_as"].items()])]
    for title, lines in extra:            # only when the world uses them
        if lines:
            out += ["", f"## {title}"] + [f"- {l}" for l in lines]
    out += call(pack, "report", world, ix, st, default=[])
    return "\n".join(out)
