"""Memory as the shared canon of a CineWeave project.

Roles read memory through view() and write only through a proposal (schema $defs/proposal):
a list of ops, each one edit inside one memory file. apply() runs the ops on a copy, runs the
schema and the checks, and writes the copy back only when a review says "approve". Every write
keeps the previous files in <world>/.history/vN/ and a line in <world>/.history/log.jsonl.
"""
import datetime
import json
import shutil
import tempfile
from pathlib import Path

from cineweave.core import schema as S
from cineweave.checks.checks import validate
from cineweave.memory.loader import index, load_world, scenes
from cineweave.memory.state import replay
from cineweave.memory import visual

SKIP = {".history", "proposals"}


# ---------- view ----------

def view(world_dir, role, scope):
    """The slice of memory a role needs. scope: a scene id (s1-2) or a chapter number (1)."""
    w = load_world(world_dir)
    ix = index(w)
    sc_of = {sc["id"]: (st, sc) for st, sc in scenes(w)}
    chapters = w["journey"].get("chapters", [])
    if str(scope).isdigit():
        ids = next(c["scenes"] for c in chapters if c["n"] == int(scope))
    else:
        ids = [scope]
    first = ids[0]
    st = replay(w, ix, stop_before=first)
    cast = sorted({c for i in ids for c in sc_of[i][1].get("present", [])})
    state = {c: {"at": st["last_seen"].get(c), "injuries": st["injuries"].get(c, []),
                 "holds": sorted(i for i, h in st["items"].items() if h == c), "look": st["look"].get(c, {}),
                 "knows": {k: v for k, v in st["knowledge"].get(c, {}).items()},
                 "alive": st["alive"].get(c, True)} for c in cast if c in ix["chars"]}
    out = {"role": role, "scope": scope, "day": st["day"], "state_before": state,
           "scenes": [sc_of[i][1] for i in ids],
           "places": {p: ix["places"][p] for p in {sc_of[i][1]["place"] for i in ids}},
           "characters": {c: ix["chars"][c] for c in cast},
           "rules": w["canon"].get("rules", {})}
    if role == "story":
        out.update({"journey": {k: v for k, v in w["journey"].items() if k not in ("stages",)},
                    "themes": w["canon"].get("themes", []), "secrets": w["canon"].get("secrets", []),
                    "power": w["canon"].get("power", {}), "items": w["canon"].get("items", [])})
    elif role == "visual":
        out.update({"style": w["visual"].get("style", {}),
                    "items": {i: ix["items"][i] for i in ix["items"]},
                    "shots": [s for s in w["visual"]["shots"] if s["scene"] in ids],
                    "keyframes": [k for k in w["visual"]["keyframes"]
                                  if any(s["id"] == k["shot"] and s["scene"] in ids for s in w["visual"]["shots"])]})
    return out


# ---------- ops ----------

def _step(node, key, create=False):
    if isinstance(key, str) and key.startswith("id=") and isinstance(node, list):
        hit = [x for x in node if isinstance(x, dict) and x.get("id") == key[3:]]
        if not hit:
            raise KeyError(f"không có mục id={key[3:]}")
        return hit[0]
    if isinstance(node, list):
        return node[int(key)]
    if key not in node:
        if not create:
            raise KeyError(f"không có khoá '{key}'")
        node[key] = {}
    return node[key]


def apply_op(root_dir, op):
    f = Path(root_dir) / op["file"]
    if op["op"] == "create":
        if f.exists():
            raise ValueError(f"{op['file']} đã có")
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(op["value"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return
    doc = json.loads(f.read_text(encoding="utf-8"))
    path = op.get("path", [])
    parent = doc
    for k in path[:-1]:
        parent = _step(parent, k, create=op["op"] == "set")
    last = path[-1] if path else None
    if op["op"] == "set":
        if isinstance(parent, list):
            parent[int(last)] = op["value"]
        else:
            parent[last] = op["value"]
    elif op["op"] == "append":
        target = _step(parent, last, create=False) if last is not None else parent
        if not isinstance(target, list):
            raise ValueError(f"append cần một danh sách: {path}")
        target.append(op["value"])
    elif op["op"] == "remove":
        if isinstance(last, str) and last.startswith("id="):
            parent.remove(_step(parent, last))
        elif isinstance(parent, list):
            parent.pop(int(last))
        else:
            del parent[last]
    f.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# ---------- apply ----------

def _copy(src, dst):
    shutil.copytree(src, dst, ignore=lambda d, names: [n for n in names if n in SKIP])


def _version(world_dir):
    log = Path(world_dir) / ".history" / "log.jsonl"
    return sum(1 for _ in open(log, encoding="utf-8")) if log.exists() else 0


def apply(world_dir, proposal, review=None, commit=False):
    """Try a proposal on a copy. Returns {"ok", "errors", "warnings", "version"}.
    With commit=True and an approving review for the same task, writes the result into the world."""
    root = S.load_schema()
    perr = S.validate(proposal, {"$ref": "#/$defs/proposal"}, root)
    if perr:
        return {"ok": False, "errors": [{"code": "PROPOSAL", "where": "proposal", "msg": e} for e in perr],
                "warnings": [], "version": _version(world_dir)}
    if proposal.get("base_version") is not None and proposal["base_version"] != _version(world_dir):
        return {"ok": False, "errors": [{"code": "STALE", "where": "proposal",
                                         "msg": f"đề xuất dựa trên bản {proposal['base_version']}, memory đang ở bản {_version(world_dir)}"}],
                "warnings": [], "version": _version(world_dir)}
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "w"
        _copy(world_dir, work)
        errors = []
        for i, op in enumerate(proposal["content"]["ops"]):
            try:
                apply_op(work, op)
            except (KeyError, ValueError, IndexError, TypeError, FileNotFoundError) as e:
                errors.append({"code": "OP", "where": f"ops[{i}]", "msg": str(e)})
        if not errors:
            for f, es in S.check_world(work, root).items():
                errors += [{"code": "SCHEMA", "where": f, "msg": e} for e in es]
        warnings = []
        if not errors:
            try:
                errors, warnings = validate(load_world(work))
            except (KeyError, ValueError) as e:
                errors = [{"code": "LOAD", "where": "world", "msg": str(e)}]
        res = {"ok": not errors, "errors": errors, "warnings": warnings, "version": _version(world_dir)}
        if not commit or errors:
            return res
        if not review or review.get("task_id") != proposal["task_id"] or review.get("decision") != "approve":
            res.update(ok=False, errors=[{"code": "REVIEW", "where": "review",
                                          "msg": "cần review 'approve' cho đúng task_id trước khi ghi"}])
            return res
        hist = Path(world_dir) / ".history"
        n = _version(world_dir) + 1
        hist.mkdir(exist_ok=True)
        _copy(world_dir, hist / f"v{n}")                    # the files before this write
        for f in sorted(p for p in work.rglob("*.json")):
            rel = f.relative_to(work)
            dst = Path(world_dir) / rel
            new = f.read_text(encoding="utf-8")
            if not dst.exists() or dst.read_text(encoding="utf-8") != new:
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(new, encoding="utf-8")
        with open(hist / "log.jsonl", "a", encoding="utf-8") as lg:
            lg.write(json.dumps({"version": n, "task_id": proposal["task_id"], "role": proposal["role"],
                                 "artifact_type": proposal["artifact_type"], "ops": len(proposal["content"]["ops"]),
                                 "warnings": len(warnings), "at": datetime.datetime.now().isoformat(timespec="seconds"),
                                 "model": proposal.get("model", "")}, ensure_ascii=False) + "\n")
        res["version"] = n
        return res


def rollback(world_dir, version):
    """Restore the files as they were before write number `version`."""
    snap = Path(world_dir) / ".history" / f"v{version}"
    if not snap.is_dir():
        raise KeyError(f"không có bản v{version}")
    for d in Path(world_dir).iterdir():
        if d.name not in SKIP:
            shutil.rmtree(d) if d.is_dir() else d.unlink()
    for d in snap.iterdir():
        (shutil.copytree if d.is_dir() else shutil.copy2)(d, Path(world_dir) / d.name)
