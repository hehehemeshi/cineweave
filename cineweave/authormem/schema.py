"""A small JSON Schema checker (stdlib only) for schema/memory.schema.json.

Supports what that schema uses: type, enum, const, properties, required, items,
additionalProperties (bool), $ref to #/$defs/..., and oneOf with a "discriminator" key.
"""
import glob
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = ROOT / "schema" / "memory.schema.json"
PY = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def _is(v, t):
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    return isinstance(v, PY[t])


def validate(v, s, root, path="$"):
    """Return a list of 'path: message' strings."""
    if "$ref" in s:
        return validate(v, root["$defs"][s["$ref"].split("/")[-1]], root, path)
    errs = []
    if "oneOf" in s:
        key = s.get("discriminator")
        if key and isinstance(v, dict):
            hits = [x for x in s["oneOf"] if x["properties"][key].get("const") == v.get(key)]
            if not hits:
                return [f"{path}.{key}: '{v.get(key)}' không phải kiểu hợp lệ"]
            return validate(v, hits[0], root, path)
        ok = [x for x in s["oneOf"] if not validate(v, x, root, path)]
        return [] if len(ok) == 1 else [f"{path}: khớp {len(ok)} dạng trong oneOf (cần đúng 1)"]
    if "const" in s and v != s["const"]:
        errs.append(f"{path}: phải là {s['const']!r}")
    if "enum" in s and v not in s["enum"]:
        errs.append(f"{path}: '{v}' không thuộc {s['enum']}")
    if "type" in s:
        ts = s["type"] if isinstance(s["type"], list) else [s["type"]]
        if not any(_is(v, t) for t in ts):
            return errs + [f"{path}: cần {'/'.join(ts)}, có {type(v).__name__}"]
    if isinstance(v, dict):
        for k in s.get("required", []):
            if k not in v:
                errs.append(f"{path}: thiếu '{k}'")
        props = s.get("properties", {})
        for k, x in v.items():
            if k in props:
                errs += validate(x, props[k], root, f"{path}.{k}")
            elif s.get("additionalProperties") is False:
                errs.append(f"{path}: không được có '{k}'")
    if isinstance(v, list) and "items" in s:
        for i, x in enumerate(v):
            errs += validate(x, s["items"], root, f"{path}[{i}]")
    return errs


def load_schema():
    return json.loads(SCHEMA.read_text(encoding="utf-8"))


PARTS = (("world/*.json", "world_part"), ("characters/*.json", "character"),
         ("journey/journey.json", "journey"), ("journey/chapters.json", "chapters"),
         ("journey/threads.json", "threads"), ("journey/twists.json", "twists"), ("journey/stage-*.json", "stage"),
         ("visual/style.json", "visual_style_file"), ("visual/shots-*.json", "shots_file"),
         ("visual/keyframes-*.json", "keyframes_file"), ("visual/cine-*.json", "cine_file"))


def check_world(world_dir, root=None):
    """Validate every file of a world. Returns {relative file: [errors]} for files with errors."""
    root = root or load_schema()
    out = {}
    w = Path(world_dir)
    for pattern, name in PARTS:
        for f in sorted(glob.glob(str(w / pattern))):
            errs = validate(json.loads(Path(f).read_text(encoding="utf-8")), {"$ref": f"#/$defs/{name}"}, root)
            if errs:
                out[str(Path(f).relative_to(w))] = errs
    return out
