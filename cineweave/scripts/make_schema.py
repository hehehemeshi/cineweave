"""Build schema/memory.schema.json (JSON Schema 2020-12) for the story memory.

Two sources, kept apart on purpose:
  1. INFERRED: the shape of the parts that exist today, read from every world in worlds/.
     Types are merged across all instances; a key is required only if every instance has it.
     Unknown keys stay allowed, so the schema never rejects a world that loads today.
  2. ADDED: the parts approved on 2026-12-15 (CineWeave plan, S1-S11) that no world has yet,
     and the typed `changes` (one shape per change type, from authormem/state.py).

Run:  python3 scripts/make_schema.py          (writes schema/memory.schema.json)
"""
import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORLDS = sorted(p for p in (ROOT / "worlds").iterdir() if (p / "journey").is_dir())

JTYPE = {dict: "object", list: "array", str: "string", bool: "boolean", int: "integer",
         float: "number", type(None): "null"}


def infer(values):
    """Merge the shapes of many JSON values into one schema."""
    types = sorted({JTYPE[type(v)] for v in values})
    if "integer" in types and "number" in types:
        types.remove("integer")
    out = {"type": types[0] if len(types) == 1 else types}
    objs = [v for v in values if isinstance(v, dict)]
    if objs:
        keys = sorted({k for o in objs for k in o})
        out["properties"] = {k: infer([o[k] for o in objs if k in o]) for k in keys}
        req = [k for k in keys if all(k in o for o in objs)]
        if req:
            out["required"] = req
    arrs = [x for v in values if isinstance(v, list) for x in v]
    if arrs:
        out["items"] = infer(arrs)
    return out


def read(pattern):
    return [json.load(open(f, encoding="utf-8")) for w in WORLDS for f in sorted(glob.glob(str(w / pattern)))]


def ref(name):
    return {"$ref": f"#/$defs/{name}"}


S, A, O, B, I = ({"type": "string"}, {"type": "array"}, {"type": "object"}, {"type": "boolean"},
                 {"type": "integer"})
NS = {"type": ["string", "null"]}


def obj(req, props, extra=True):
    d = {"type": "object", "required": req, "properties": props}
    if not extra:
        d["additionalProperties"] = False
    return d


# One shape per change type: the keys authormem/state.py reads. Optional keys are listed, not required.
CHANGES = {
    "relation": (["from", "to"], {"from": S, "to": S, "set": O, "add_debt": S, "settle_debt": S,
                                  "add_grudge": obj(["text", "for"], {"text": S, "for": S}), "settle_grudge": S}),
    "knowledge": (["who", "secret", "to"], {"who": S, "secret": S, "to": {"enum": ["knows", "suspects", "unaware"]},
                                            "how": S, "from": S}),
    "reveal": (["secret", "to"], {"secret": S, "to": S}),
    "false_belief": (["who", "id"], {"who": S, "id": S, "about": S, "holds": S, "how": S, "drop": B}),
    "power": (["who", "skill"], {"who": S, "skill": S, "level": {}}),
    "injury": (["who"], {"who": S, "add": S, "heal": S, "by": S, "release": S, "met": S}),
    "item": (["item", "to"], {"item": S, "to": NS, "taken": B}),
    "item_lost": (["item", "how"], {"item": S, "how": {"enum": ["destroyed", "lost", "given_up"]},
                                    "where": S, "text": S}),                     # S5, new
    "faction": (["a", "b", "relation"], {"a": S, "b": S, "relation": S}),
    "plant": (["id", "text"], {"id": S, "text": S}),
    "development": (["id", "status"], {"id": S, "status": S}),
    "clock": (["faction", "goal", "advance"], {"faction": S, "goal": S, "advance": I}),
    "reputation": (["who", "to"], {"who": S, "to": {}}),
    "payoff": (["plant"], {"plant": S}),
    "memory": (["who", "id", "text"], {"who": S, "id": S, "text": S}),
    "time": (["days"], {"days": I}),
    "status": (["who", "to"], {"who": S, "to": S}),
    "look": (["who", "key", "value"], {"who": S, "key": S, "value": S}),
    "belief": (["who", "to"], {"who": S, "to": S}),
    "question": (["id", "text"], {"id": S, "text": S}),
    "answer": (["question"], {"question": S}),
    "oath": (["who", "to"], {"who": S, "to": S, "act": {"enum": ["swear", "release", "break"]}, "kind": S,
                             "text": S, "service": S, "fief": S, "token": S,
                             # 2026-12-17: checked by DEADLINE (authormem/checks.py)
                             "deadline": {"type": "object", "properties": {"from": S, "day": {"type": "integer"},
                                          "days": {"type": "integer"}, "time": {"$ref": "#/$defs/scene_time"}}},
                             "unless": {"type": "object", "required": ["skill"], "properties": {"skill": S, "who": S}}}),
    "hold": (["place", "to"], {"place": S, "to": NS}),
    "cost_paid": (["who", "skill"], {"who": S, "skill": S, "text": S}),
    "known_as": (["who", "to"], {"who": S, "to": NS}),
    "rumour": (["skill", "text"], {"skill": S, "text": S}),
    "title": (["who", "to"], {"who": S, "to": NS}),
    # the faery pack
    "leave": (["id", "who", "what", "for", "realm"], {"id": S, "who": S, "what": S, "for": S, "realm": S}),
    "leave_end": (["left", "by"], {"left": S, "by": S, "text": S}),
    "spill": (["id", "item", "text"], {"id": S, "item": S, "text": S}),
    "spill_end": (["spill"], {"spill": S}),
    "wonder": (["who", "realm", "at"], {"who": S, "realm": S, "at": S}),
    "wish_granted": (["wish", "text"], {"wish": S, "text": S}),
    "wish_turned": (["wish", "text"], {"wish": S, "text": S}),
}


_list = lambda req, props: {"type": "array", "items": obj(req, props)}
FAERY = {   # world/realms.json, read by the faery pack
    "realms": _list(["id", "name", "regions", "law", "marvels_at"], {
        "id": S, "name": S, "home": B, "regions": {"type": "array", "items": S}, "law": S, "marvels_at": S,
        "time": S, "manner": S, "price": B, "status": S}),
    "crossings": _list(["id", "name", "a", "b", "open"], {
        "id": S, "name": S, "a": S, "b": S, "days": I, "note": S, "status": S,
        "open": {"type": ["object", "null"], "required": ["from_day", "to_day"],
                 "properties": {"from_day": I, "to_day": I}}}),
    "wishes": _list(["id", "who", "text", "why", "unseen"], {"id": S, "who": S, "text": S, "why": S, "unseen": S, "status": S}),
    "left": _list(["id", "who", "what", "for", "realm"], {"id": S, "who": S, "what": S, "for": S, "realm": S, "status": S}),
    "motifs": _list(["id", "text", "scenes"], {"id": S, "text": S, "scenes": {"type": "array", "items": S}, "status": S}),
}


def change_def():
    variants = []
    for t, (req, props) in CHANGES.items():
        variants.append(obj(["type"] + req, {"type": {"const": t}, **props}))
    return {"oneOf": variants, "discriminator": "type"}


ADDED = {
    # S1: time of day and light, per scene
    "scene_time": {"enum": ["dawn", "morning", "noon", "afternoon", "dusk", "evening", "night", "midnight",
                            "small_hours"]},
    "scene_light": obj(["sources"], {
        "sources": {"type": "array", "items": obj(["what"], {"what": S, "held_by": S, "placed_at": S,
                                                             "lit": B})},
        "sky": {"enum": ["clear", "overcast", "fog", "rain", "snow", "storm", "indoors"]},
        "moon": {"enum": ["none", "new", "crescent", "half", "full", "hidden"]},
        "note": S}),
    # S2: layout of a spot (landmarks, directions), for staging and the 180-degree rule
    "spot_layout": obj(["landmarks"], {
        "landmarks": {"type": "array", "items": obj(["id", "what", "where"], {
            "id": S, "what": S, "where": S})},
        "axis": S, "note": S}),
    # S4: script beats of a scene
    "script_line": obj(["beat", "kind"], {
        "beat": S, "kind": {"enum": ["action", "dialogue", "voice_over", "transition"]},
        "speaker": S, "text": S, "events": {"type": "array", "items": S}}),
    # S8: category on meta
    "category": {"enum": ["FANTASY"]},
    # S9: reference sheet fields that extend look / items / spots (text only, no images)
    "reference": obj([], {"silhouette": S, "palette": {"type": "array", "items": S}, "materials": S,
                          "fixed_details": {"type": "array", "items": S}, "never": {"type": "array", "items": S}}),
    # S3: visual style and shot list
    "visual_style": obj(["palette", "tone"], {"palette": {"type": "array", "items": S}, "tone": S,
                                              "materials": S, "lens_feel": S, "references": S, "avoid": S}),
    "shot": obj(["id", "scene", "beats", "entities", "size", "angle", "movement", "duration_s", "action"], {
        "id": S, "scene": S, "beats": {"type": "array", "items": S},
        "split_reason": S,
        "entities": {"type": "array", "items": S},
        "size": {"enum": ["extreme_wide", "wide", "full", "medium_wide", "medium", "medium_close",
                          "close", "extreme_close", "insert"]},
        "angle": {"enum": ["eye", "high", "low", "overhead", "dutch", "pov", "over_shoulder"]},
        "movement": {"enum": ["static", "pan", "tilt", "dolly", "track", "crane", "handheld", "zoom"]},
        "duration_s": {"type": "number"}, "action": S,
        "dialogue": {"type": "array", "items": obj(["speaker", "text"], {"speaker": S, "text": S})},
        "continuity_from_prev": S}),
    # S10: keyframe (text only); the state part is cut from state replay, not written by the model
    "keyframe": obj(["id", "shot", "composition", "light", "state"], {
        "id": S, "shot": S,
        "composition": {"type": "array", "items": obj(["entity", "region", "depth"], {
            "entity": S,
            "region": {"enum": ["left", "centre", "right", "top", "bottom", "top_left", "top_right",
                                "bottom_left", "bottom_right", "full"]},
            "depth": {"enum": ["foreground", "midground", "background"]},
            "share": {"type": "number"}, "facing": S, "doing": S})},
        "light": S, "colour": S, "mood": S, "description": S,
        "state": O}),
    # S11: storyboard: ordered panels, built by code from shots + keyframes + script
    "storyboard": obj(["chapter", "panels"], {
        "chapter": I,
        "panels": {"type": "array", "items": obj(["n", "shot", "keyframe"], {
            "n": I, "shot": S, "keyframe": S, "dialogue": S, "camera": S, "duration_s": {"type": "number"},
            "transition": S})}}),
    # S7: proposal envelope from a role (CineWeave 5.2, with memory changes as content)
    "proposal": obj(["project_id", "task_id", "role", "artifact_type", "schema_version", "content"], {
        "project_id": S, "task_id": S,
        "role": {"enum": ["story_architect", "writer", "visual_designer", "creative_director"]},
        "artifact_type": S, "schema_version": S, "base_version": I,
        "content": obj(["ops"], {"ops": {"type": "array", "items": ref("op")}}),
        "rationale": S, "warnings": {"type": "array", "items": S}, "revision": I}),
    # one edit inside one memory file; path steps are keys, list indexes, or "id=<id>" selectors
    "op": obj(["op", "file"], {
        "op": {"enum": ["set", "append", "remove", "create"]},
        "file": S, "path": {"type": "array", "items": {"type": ["string", "integer"]}}, "value": {}}),
    "visual_style_file": obj(["style"], {"style": ref("visual_style")}),
    "shots_file": obj(["shots"], {"shots": {"type": "array", "items": ref("shot")}}),
    "keyframes_file": obj(["keyframes"], {"keyframes": {"type": "array", "items": ref("keyframe")}}),
    "review": obj(["task_id", "decision"], {
        "task_id": S, "decision": {"enum": ["approve", "revise", "reject"]},
        "requests": {"type": "array", "items": obj(["target_role", "artifact_id", "issue", "required_change"], {
            "target_role": S, "artifact_id": S, "issue": S, "required_change": S, "constraints": S})},
        "checks": O}),
}


def build():
    d = {
        "world_part": infer(read("world/*.json")),
        "character": infer(read("characters/*.json")),
        "journey": infer(read("journey/journey.json")),
        "chapters": infer(read("journey/chapters.json")),
        "threads": infer(read("journey/threads.json")),
        "stage": infer(read("journey/stage-*.json")),
    }
    d["character"]["properties"]["speaks"] = B                       # false = no dialogue lines
    d["world_part"]["properties"].setdefault("meta", {"type": "object", "properties": {}})
    d["world_part"]["properties"]["meta"].setdefault("properties", {})["lang"] = {"enum": ["en", "vi"]}
    # typed changes replace the inferred ones
    ev = d["stage"]["properties"]["scenes"]["items"]["properties"]["events"]["items"]
    ev["properties"]["changes"] = {"type": "array", "items": ref("change")}
    sc = d["stage"]["properties"]["scenes"]["items"]["properties"]
    sc["time"] = ref("scene_time")                                   # S1
    sc["light"] = ref("scene_light")                                 # S1
    sc["script"] = {"type": "array", "items": ref("script_line")}    # S4
    # approved 2026-12-16: why people of a side who are present do not act (checked by THREAT_IDLE)
    sc["extras"]["items"]["properties"]["holds_back"] = {"type": "string"}
    # 2026-12-17: why a named person who loves the victim does not act (checked by PROTECTOR_IDLE)
    sc["holds_back"] = {"type": "object", "additionalProperties": {"type": "string"}}
    # 2026-12-17: hard rules checked by code (authormem/hard_rules.py)
    d["world_part"]["properties"]["scene_patterns"] = {"type": "array", "items": {   # links to authors/<code>/patterns.json
        "type": "object", "properties": {"author": {"type": "string"}, "pattern": {"type": "string"}},
        "required": ["author", "pattern"], "additionalProperties": False}}
    d["world_part"]["properties"].update(FAERY)
    d["world_part"]["properties"]["items"]["items"]["properties"]["realm"] = {"type": "string"}
    hr = d["world_part"]["properties"]["hard_rules"]["items"]["properties"]
    hr["check"] = {"type": "array", "items": ref("rule_check")}
    hr["note"] = {"type": "string"}
    d["rule_check"] = {
        "type": "object", "required": ["kind"],
        "properties": {
            "kind": {"enum": ["skill_users", "skill_limit", "use_brings", "no_revival", "no_skill_with", "forbid_change"]},
            "skill": {"type": "string"}, "who": {"type": "array", "items": {"type": "string"}},
            "faction": {"type": "string"}, "house": {"type": "string"}, "gender": {"type": "string"},
            "max_age": {"type": "number"}, "max_users": {"type": "integer"},
            "times": {"type": "integer"}, "per_days": {"type": "number"}, "per": {"enum": ["world", "user"]},
            "change": {"type": "string"}, "on": {"enum": ["user", "any"]},
            "field": {"type": "string"}, "match": {"type": "object"},
        },
    }
    d["change"] = change_def()
    d.update(ADDED)
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "author-memory/memory.schema.json",
        "title": "Story memory (author-memory / CineWeave)",
        "description": "Inferred from worlds/ plus parts approved 2026-12-15 (S1-S11) extras.holds_back (2026-12-16) and hard_rules[].check (2026-12-17). Built by scripts/make_schema.py.",
        "$defs": d,
    }


if __name__ == "__main__":
    out = ROOT / "schema" / "memory.schema.json"
    out.parent.mkdir(exist_ok=True)
    doc = build()
    if out.exists():    # keep $defs added outside this script (cine_file, storyboard files...)
        old = json.loads(out.read_text(encoding="utf-8"))
        for k, v in old.get("$defs", {}).items():
            doc["$defs"].setdefault(k, v)
    out.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{out.relative_to(ROOT)}: {len(build()['$defs'])} định nghĩa, từ {len(WORLDS)} thế giới", file=sys.stderr)
