"""Author libraries: how an author builds scenes, shared by every world.

authors/<code>/patterns.json   scene patterns, each with quotes from the author's own text
authors/<code>/profile.json    measured voice and the author's own names

A world connects to a library in world/rules.json:
  "scene_patterns": [{"author": "dunsany", "pattern": "far_sound"}, ...]
A pattern is about what happens and what is shown, so it fits any writer adapter. Voice is not mixed:
the sentences still come from the one adapter the story uses.
"""
import json
from pathlib import Path

AUTHORS = Path(__file__).resolve().parent.parent / "authors"


def library(code):
    """{pattern id: pattern} of one author; {} when the author has no library."""
    f = AUTHORS / str(code) / "patterns.json"
    if not f.exists():
        return {}
    return {p["id"]: p for p in json.loads(f.read_text(encoding="utf-8"))["patterns"]}


def world_menu(code):
    """How this author develops a world, for a new world written for the author's own adapter ("" when none)."""
    f = AUTHORS / str(code) / "patterns.json"
    rows = json.loads(f.read_text(encoding="utf-8")).get("world_patterns", []) if f.exists() else []
    return "".join(f"\n  - {p['name']}: {p['text']}" for p in rows)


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


def menu():
    """Every pattern of every author, as lines for the Story Architect's brief."""
    out = []
    for d in sorted(AUTHORS.glob("*/patterns.json")):
        for p in library(d.parent.name).values():
            out.append(f"  - {d.parent.name} / {p['id']}: {p['text']} Use for: {p['use_when']}. Limit: {p['limit']}")
    return "\n".join(out) or "  (none)"
