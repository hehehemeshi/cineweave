"""Author libraries: how an author builds scenes, shared by every world.

authors/<code>/patterns.json   scene patterns, each with quotes from the author's own text
authors/<code>/profile.json    measured voice and the author's own names

A world connects to a library in world/rules.json:
  "scene_patterns": [{"author": "dunsany", "pattern": "far_sound"}, ...]
Each author's memory is that author's alone: every pattern is taken from their own text, and a new world is
shown only the library of the author whose adapter will write it. A world that links two authors is warned.
"""
import json
import random
from pathlib import Path

AUTHORS = Path(__file__).resolve().parent.parent / "authors"


def library(code):
    """{pattern id: pattern} of one author; {} when the author has no library."""
    f = AUTHORS / str(code) / "patterns.json"
    if not f.exists():
        return {}
    return {p["id"]: p for p in json.loads(f.read_text(encoding="utf-8"))["patterns"]}


def chains(code):
    """Which pattern prepares which, as found in the author's own passages."""
    f = AUTHORS / str(code) / "patterns.json"
    return json.loads(f.read_text(encoding="utf-8")).get("chains", []) if f.exists() else []


def _scenes(w):
    return [sc for st in w["journey"].get("stages", []) for sc in st.get("scenes", [])]


def _months(w):
    days = [sc.get("days_before") or 0 for sc in _scenes(w)]
    days += [c.get("days") or 0 for sc in _scenes(w) for e in sc.get("events", []) for c in e.get("changes", []) if c["type"] == "time"]
    return max(days, default=0) >= 60


NEEDS = {   # what memory must hold before a pattern can work: (for the brief, for the warning, test)
    "beast": ("a beast in characters (speaks: false)", "một con vật trong characters (speaks: false)",
              lambda w: any(c.get("speaks") is False for c in w["characters"])),
    "item": ("an item in items.json", "một vật trong items.json", lambda w: bool(w["canon"].get("items"))),
    "secret": ("a secret in memory", "một bí mật (secrets)", lambda w: bool(w["canon"].get("secrets"))),
    "skill": ("a skill in power.json", "một phép hoặc nghề trong power.json",
              lambda w: bool(w["canon"].get("power", {}).get("skills"))),
    "faction": ("a group of folk in factions", "một nhóm người trong factions", lambda w: bool(w["canon"].get("factions"))),
    "two_realms": ("two realms in realms.json", "hai xứ trong realms.json", lambda w: len(w["canon"].get("realms", [])) > 1),
    "scene_time": ("time set in the scenes", "cảnh có ghi giờ (time)", lambda w: any(sc.get("time") for sc in _scenes(w))),
    "scene_light": ("light sources in a scene", "cảnh có nguồn sáng (light.sources)",
                    lambda w: any((sc.get("light") or {}).get("sources") for sc in _scenes(w))),
    "months_pass": ("a jump of two months or more between scenes", "một quãng nhảy từ hai tháng trở lên", _months),
}


def unmet(world):
    """[(linked pattern, need)] for what the world's memory does not hold yet."""
    return [(p, n) for p in linked(world) for n in p.get("needs", []) if not NEEDS[n][2](world)]


def world_menu(code):
    """How this author develops a world, for a new world written for the author's own adapter ("" when none)."""
    f = AUTHORS / str(code) / "patterns.json"
    rows = json.loads(f.read_text(encoding="utf-8")).get("world_patterns", []) if f.exists() else []
    return "".join(f"\n  - {p['name']}: {p['text']}" for p in rows)


def elements(code):
    """Loose elements for making new tales in this author's manner ({} when none)."""
    f = AUTHORS / str(code) / "elements.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def draw(code, seed, groups=None):
    """One option from each group, the same for the same seed: [(group name, option)]."""
    rng = random.Random(seed)
    picks = [(g["id"], g["name"], rng.choice(g["options"])) for g in elements(code).get("groups", [])]
    return [(n, o) for i, n, o in picks if not groups or i in groups]


def elements_menu(code):
    e = elements(code)
    if not e:
        return ""
    return ("".join(f"\n  - {g['id']}: {g['how']} (e.g. {'; '.join(g['options'][:3])})" for g in e["groups"])
            + "\nThe examples only show the kind of thing: invent your own.\nNever retell these plots of the author's:"
            + "".join(f"\n  - {a}" for a in e["avoid"]))


def own_names(code):
    f = AUTHORS / str(code) / "profile.json"
    return json.loads(f.read_text(encoding="utf-8"))["naming"]["banned_names"] if f.exists() else []


def linked(world):
    """The patterns a world connects to, in its order; links that lead nowhere are left out (see broken)."""
    out = []
    for x in world["canon"].get("scene_patterns", []):
        p = library(x.get("author")).get(x.get("pattern"))
        if p:
            out.append({**p, "author": x["author"]})
    return out


def broken(world):
    return [x for x in world["canon"].get("scene_patterns", [])
            if x.get("pattern") not in library(x.get("author"))]


def line(p):
    return f"{p['name']}: {p['text']} (Limit: {p['limit']})"


def menu(code):
    """One author's patterns, as lines for the Story Architect's brief."""
    lib = library(code)
    if not lib:
        return "  (none: leave scene_patterns empty)"
    out = []
    for p in lib.values():
        needs = "; ".join(NEEDS[n][0] for n in p.get("needs", []))
        out.append(f"  - {code} / {p['id']}: {p['text']} Use for: {p['use_when']}. Limit: {p['limit']}"
                   + (f" Needs: {needs}." if needs else ""))
    if chains(code):
        out.append("  One prepares another, in this order (in the same scene or the next):")
        out += [f"  - {c['from']} -> {c['to']}: {c['why']}" for c in chains(code)]
    return "\n".join(out)
