"""Where a world is thin as a story. Advice, not a check: nothing here blocks anything.

  python3 memory.py craft worlds/<name>

Reads authors/craft/choices.json (choices on which human and machine stories differ, with the study's
figures) and shows, for those the memory can answer, what this world has. The rest are questions for a reader.
"""
import json
from collections import Counter

from . import authors
from .loader import scenes, telling_order

CHOICES = authors.AUTHORS / "craft" / "choices.json"


def choices():
    return json.loads(CHOICES.read_text(encoding="utf-8"))["choices"]


def brief():
    """The choices as lines for the Story Architect."""
    return "\n".join(f"  - {c['do']} (human stories: {c['human']}; machine stories: {c['machine']})" for c in choices())


def _changes(sc):
    return [c for e in sc.get("events", []) for c in e.get("changes", [])]


def measures(world):
    """{measure: (thin?, what was found)}"""
    scs = [sc for _, sc in scenes(world)]
    if not scs:
        return {}
    j = world["journey"]
    used = Counter(sc.get("thread") for sc in scs if sc.get("thread"))
    places = {sc["place"] for sc in scs}
    order = [sc["id"] for _, sc in telling_order(world)]
    jump = [sc["id"] for sc in scs if sc.get("told_as") or sc.get("days_before", 0) >= 90
            or any(c["type"] == "time" and c.get("days", 0) >= 90 for c in _changes(sc))]
    told_late = order != [sc["id"] for sc in scs]
    turned = [sc["id"] for sc in scs for c in _changes(sc)
              if c["type"] == "payoff" or (c["type"] == "false_belief" and c.get("drop"))
              or (c["type"] == "reveal" and c.get("to") == "knows")]
    levels = [s.get("stakes_level") for s in j["stages"]]
    rising = None not in levels and all(b > a for a, b in zip(levels, levels[1:]))
    outer = {"injury", "status", "item", "item_lost", "hold", "oath", "title", "power"}
    last = [c["type"] for c in _changes(scs[-1]) if c["type"] in outer]
    lines = [b for sc in scs for b in sc.get("script", [])]
    talk = sum(b.get("kind") == "dialogue" for b in lines)
    return {
        "threads": (len(used) < 2, ", ".join(f"{k}: {n} cảnh" for k, n in used.items()) or "không có tuyến"),
        "places": (len(places) < 3, f"{len(places)} nơi trong {len(scs)} cảnh"),
        "time_jump": (not jump and not told_late, "có" if jump or told_late else "kể thẳng một mạch, không nhảy thời gian"),
        "second_reading": (not turned, f"{len(set(turned))} cảnh có điều lật lại chuyện trước"),
        "rising": (len(levels) > 1 and not rising, f"mức thử thách từng chặng: {levels}"),
        "last_scene_events": (not last, "cảnh cuối đổi: " + (", ".join(sorted(set(last))) or "chỉ đổi trong lòng người")),
        "talk": (bool(lines) and talk / len(lines) < 0.25,
                 f"{talk}/{len(lines)} nhịp là lời thoại" if lines else "chưa có kịch bản để đếm"),
    }


def report(world):
    found, thin, ask = measures(world), [], []
    out = [f"# Soi độ giàu: {world['canon'].get('meta', {}).get('name', world['path'])}", "", "## Đo được trong memory"]
    for c in choices():
        if c["measure"] in found:
            bad, says = found[c["measure"]]
            out.append(f"- {'MỎNG' if bad else 'được '} | {says}")
            if bad:
                thin.append(f"- {c['do']}")
        else:
            ask.append(f"- {c['do']}")
    n = len(authors.linked(world))
    out.append(f"- {'MỎNG' if not n else 'được '} | nối tới {n} khuôn của các nhà văn")
    out += (["", "## Nên làm giàu"] + thin) if thin else []
    return "\n".join(out + ["", "## Máy không đo được, cần người đọc tự hỏi"] + ask)
