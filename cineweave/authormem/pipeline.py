"""CineWeave pipeline for any world: a wish -> memory -> prose -> checks -> readers (-> storyboard).

  python3 memory.py pipeline WORLD new --wish FILE [--writer qwen-beats|claude] [--lora v5-unit|v4|dunsany] [--chapters 3] [--scope prose|storyboard]
  python3 memory.py pipeline WORLD                 # status of every stage, Claude tokens spent, the next thing to do
  python3 memory.py pipeline WORLD run             # run every automatic stage that can run now; prepare the brief of
                                                   # the next agent stage or the upload folder of the next GPU stage
  python3 memory.py pipeline WORLD spend ROLE N    # record N Claude tokens spent by an agent (budget in config.json)

RUN = runs/pipe-<world>, settings in RUN/config.json. Kinds: auto = code here; agent = a Claude subagent with a
brief in RUN/briefs/; gpu = colab/qwen_writer.ipynb (or .py over ssh) on the job in upload-g4/pipeline/<world>/.
A stage is done when its output exists (and, after the memory is planned, was made from the current memory
version), so a change to memory sends the later stages back. Writer "qwen-beats": the script beats are cut into
units of about 3 beats; Qwen writes 8 drafts per unit; code keeps the 5 best; a Claude picker chooses one per unit
or asks for a redo; redo units get 16 new drafts continuing the chosen text before them; a Claude stitcher joins
the units (at most one bridging sentence per seam) and fixes facts only. Standard library only.
"""
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import authors, tracing
from .canon import _version
from .checks import validate
from .loader import load_world, scenes

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
LOGIC = {"SKILL_SOURCE", "THREAT_IDLE", "RULE_SETUP", "DEADLINE", "PROTECTOR_IDLE"}
ADAPTER = "runs/morris-qwen3-14b-v4"          # on Drive: My Drive/author-memory/runs/morris-qwen3-14b-v4 (jobs folder)
_MORRIS = ("The prose will be written by a small model trained only on William Morris's late prose romances: keep the "
           "world, names and speech in that late-medieval romance register, in English.")
_DUNSANY = ("The prose will be written by a small model trained only on Lord Dunsany's early fantasy (The King of Elfland's "
            "Daughter, Don Rodriguez and his tales of wonder): keep the world, names and speech in that fairy-tale romance "
            "register, in English, with a border between the fields men know and a land of faery or wonder.")
WRITERS = {   # one entry per trained adapter. lora: its folder on Drive (relative to My Drive/author-memory);
              # drop: card lines the adapter was never trained on; author and voice: whose prose it learned, and
              # what the Story Architect is told so the world fits that voice. One story uses one adapter.
    "v4": {"lora": "runs/morris-qwen3-14b-v4/lora_pairs", "drop": [], "author": "William Morris", "library": "morris",
           "voice": _MORRIS},
    "v5-unit": {"lora": "runs/morris-qwen3-14b-v5-unit/lora_unit", "drop": ["Value turn"], "author": "William Morris",
                "library": "morris",
                "voice": _MORRIS},
    # round 2 (short units); scored against round 1 in runs/dunsany-qwen3-14b-v2-unit/CHAM.md: cleaner, but shorter than
    # asked. About one draft in five is right as it stands, and code cannot tell which (its score did no better than
    # chance on 152 blind-judged drafts), so the picker reads every draft that is not plainly broken.
    "dunsany": {"lora": "runs/dunsany-qwen3-14b-v2-unit/lora_unit", "drop": ["Value turn"], "author": "Lord Dunsany",
                "library": "dunsany", "voice": _DUNSANY, "genre": "faery", "settings": {"keep": 16}},
    "dunsany-v1": {"lora": "runs/dunsany-qwen3-14b/lora_pairs", "drop": [], "author": "Lord Dunsany", "library": "dunsany",
                   "voice": _DUNSANY, "genre": "faery", "settings": {"keep": 16}},
}


def writer_of(c):
    """The adapter entry a run's config names (config "lora"; runs made before the field existed used v4)."""
    return WRITERS[c.get("lora", "v4")]
BRIEFS = ROOT / "docs" / "role-briefs"
EXAMPLE_WORLD = "worlds/weaver-wending"
DEFAULTS = {"writer": "qwen-beats", "scope": "prose", "chapters": 3, "budget_tokens": 600000, "length": 900,
            "beats_per_unit": 3, "n1": 8, "n2": 16, "keep": 4, "trim": 2.3, "one_picker": True, "max_review_rounds": 2,
            "lora": "v5-unit", "script_read": True, "min_score": 7}
BRIEF_OF = {"world": "sa_world", "outline_review": "cd_outline", "script": "sa_script", "script_review": "cd_script",
            "pick1": "pick1_", "pick2": "pick2_", "voiceover": "voiceover", "cine_vd": "cine_vd", "cine_review": "cine_cd", "vd": "vd_ch", "vd_review": "cd_vd", "eval_ab": "eval_ab", "script_read": "script_reader", "script_fix": "sa_script_fix", "script_fix_review": "cd_script_fix", "stitch": "stitch", "readers": "reader", "write": "writer"}


def run_dir(world_dir):
    return ROOT / "runs" / f"pipe-{Path(world_dir).name}"


def _j(p):
    return json.load(open(p)) if Path(p).exists() else None


def _put(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def _lines(p):
    return [json.loads(l) for l in open(p) if l.strip()] if Path(p).exists() else []


def cfg(R):
    own = _j(R / "config.json") or {}
    return {**DEFAULTS, **writer_of(own if "lora" in own else DEFAULTS).get("settings", {}), **own}


def _rel(p):
    p = Path(p).resolve()
    return str(p.relative_to(ROOT)) if str(p).startswith(str(ROOT)) else str(p)


def _world_ok(world_dir):
    return (Path(world_dir) / "world" / "meta.json").exists()


def _scenes(world_dir):
    return [sc for _, sc in scenes(load_world(world_dir))]


def _scripted(world_dir):
    return _world_ok(world_dir) and all(sc.get("script") for sc in _scenes(world_dir))


def _approved(p):
    r = _j(p)
    return bool(r) and r.get("decision") == "approve"


def _brief(R, name, template, **kv):
    t = (BRIEFS / template).read_text(encoding="utf-8")
    for k, v in kv.items():
        t = t.replace("{" + k + "}", str(v))
    left = sorted(set(re.findall(r"\{[A-Z_]+\}", t)))
    if left:
        raise ValueError(f"brief {template}: unfilled {left}")
    p = R / "briefs" / f"{name}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(t, encoding="utf-8")
    return p


# ---------- new ----------
def new(world_dir, wish_file, **opts):
    R = run_dir(world_dir)
    R.mkdir(parents=True, exist_ok=True)
    opts = {k: v for k, v in opts.items() if v is not None}
    c = {**DEFAULTS, **writer_of({**DEFAULTS, **opts}).get("settings", {}), **opts}
    _put(R / "config.json", c)
    shutil.copy(wish_file, R / "wish.md")
    return f"{_rel(R)}: writer {c['writer']}, {c['chapters']} chapters, scope {c['scope']}, budget {c['budget_tokens']:,} tokens"


# ---------- story stages (agent) ----------
def prep_world(world_dir, R, v):
    c = cfg(R)
    voice = writer_of(c)["voice"] if c["writer"] == "qwen-beats" else "Match the voice the wish asks for."
    ways = authors.world_menu(c.get("lora")) if c["writer"] == "qwen-beats" else ""
    if ways:        # only for a world written for that author's own adapter
        voice += "\n\nDevelop the world the way this author does (never with the author's own places, people or plots):" + ways
        voice += "\n\nElements to build a new tale from:" + authors.elements_menu(c["lora"])
    own = writer_of(c) if c["writer"] == "qwen-beats" else {}
    if own.get("genre"):
        voice += (f"\n\nSet meta.genre to \"{own['genre']}\". Its fields and change types are described at the top of "
                  f"authormem/packs/{own['genre']}.py; the example world shows the file layout only.")
    return _brief(R, "sa_world", "sa_world_from_wish.md", WORLD=world_dir, RUN=_rel(R),
                  WISH=(R / "wish.md").read_text(encoding="utf-8").strip(), STAGES=c["chapters"], EXAMPLE=EXAMPLE_WORLD, VOICE=voice,
                  PATTERNS=authors.menu(own.get("library", "")))


def prep_outline_review(world_dir, R, v):
    p = _brief(R, "cd_outline", "cd_outline.md", WORLD=world_dir, OUT=_rel(R / "reviews" / "outline.json"), TASK="outline")
    _brief(R, "sa_outline_fix", "sa_fix.md", WORLD=world_dir, REVIEW=_rel(R / "reviews" / "outline.json"), WISH=_rel(R / "wish.md"))
    return p


def prep_script(world_dir, R, v):
    w = load_world(world_dir)
    silent = [c["id"] for c in w["characters"] if c.get("speaks") is False]
    return _brief(R, "sa_script", "story_architect_script.md", WORLD=world_dir, OUT=_rel(R / "sa_script.proposal.json"),
                  SILENT=", ".join(silent) or "(none)", PROJECT=Path(world_dir).name, VERSION=v,
                  PATTERNS="\n".join("  - " + authors.line(p) for p in authors.linked(w)) or "  (none)")


def prep_script_review(world_dir, R, v):
    return _brief(R, "cd_script", "cd_script.md", WORLD=world_dir, PROPOSAL=_rel(R / "sa_script.proposal.json"),
                  OUT=_rel(R / "reviews" / "script.json"))


def script_commit(world_dir, R, v):
    from .canon import apply
    res = apply(world_dir, _j(R / "sa_script.proposal.json"), _j(R / "reviews" / "script.json"), commit=True)
    if not res["ok"]:
        return False, "script proposal does not apply: " + "; ".join(f"{e['code']} {e['where']}" for e in res["errors"][:5])
    return True, f"scripts committed, memory v{res['version']}"


# ---------- script read (cold logic pass before prose; at most 2 fix rounds) ----------
MAX_SCRIPT_FIX = 2
SONNET_STAGES = {"pick1", "pick2", "stitch", "voiceover", "cine_vd", "vd"}      # production steps; judges stay on the default model


def _sr(R):
    d = R / "script_read"
    fixes = sorted(d.glob("fix_r*.committed")) if d.exists() else []
    return d, len(fixes)


def _sr_state(R, v):
    """(read is fresh for v, review dict, fixes committed, a fix is needed now)."""
    d, nfix = _sr(R)
    r = _j(d / "read.json") or {}
    fresh = r.get("version") == v
    need = fresh and r.get("decision") == "revise" and nfix < MAX_SCRIPT_FIX
    return fresh, r, nfix, need


def prep_script_read(world_dir, R, v):
    from . import scriptread
    d, nfix = _sr(R)
    doc = scriptread.doc(world_dir, d / f"doc_v{v}.md")
    return _brief(R, "script_reader", "script_reader.md", AUTHOR=writer_of(cfg(R))["author"], DOC=_rel(doc), OUT=_rel(d / "read.json"), VERSION=v,
                  ROUND=nfix + 1, WORLD=world_dir)


def prep_script_fix(world_dir, R, v):
    d, nfix = _sr(R)
    n = nfix + 1
    shutil.copy(d / "read.json", d / f"read_r{n}.json")
    rv = d / f"review_r{n}.json"
    note = (f"The Creative Director asked for changes to your last proposal in {_rel(rv)}: follow them too."
            if (_j(rv) or {}).get("decision") == "revise" else "")
    return _brief(R, "sa_script_fix", "sa_script_fix.md", ROUND=n, WORLD=world_dir, READ=_rel(d / f"read_r{n}.json"),
                  OUT=_rel(d / f"fix_r{n}.proposal.json"), NOTES=_rel(d / f"fix_r{n}.notes.md"), CD_NOTE=note,
                  PROJECT=Path(world_dir).name, VERSION=v)


def _fix_proposed(R, v):
    fresh, r, nfix, need = _sr_state(R, v)
    if not need:
        return True
    d = R / "script_read"
    p, rv = d / f"fix_r{nfix + 1}.proposal.json", d / f"review_r{nfix + 1}.json"
    if not p.exists():
        return False
    return not ((_j(rv) or {}).get("decision") == "revise" and _newer(rv, p))


def prep_script_fix_review(world_dir, R, v):
    d, nfix = _sr(R)
    return _brief(R, "cd_script_fix", "cd_script.md", WORLD=world_dir, PROPOSAL=_rel(d / f"fix_r{nfix + 1}.proposal.json"),
                  OUT=_rel(d / f"review_r{nfix + 1}.json"))


def _fix_reviewed(R, v):
    fresh, r, nfix, need = _sr_state(R, v)
    if not need:
        return True
    d = R / "script_read"
    rv, p = d / f"review_r{nfix + 1}.json", d / f"fix_r{nfix + 1}.proposal.json"
    return _approved(rv) and _newer(rv, p)


def script_fix_commit(world_dir, R, v):
    from .canon import apply
    d, nfix = _sr(R)
    n = nfix + 1
    res = apply(world_dir, _j(d / f"fix_r{n}.proposal.json"), _j(d / f"review_r{n}.json"), commit=True)
    if not res["ok"]:
        return False, "script fix does not apply: " + "; ".join(f"{e['code']} {e['where']}" for e in res["errors"][:5])
    (d / f"fix_r{n}.committed").write_text(str(res["version"]))
    return True, f"script fix round {n} committed, memory v{res['version']}; the script reader reads again" + \
        ("" if n < MAX_SCRIPT_FIX else " (last round: no further fixes)")


def scriptlint(world_dir, path):
    from . import scriptread
    return scriptread.lint(_j(path) or {}, world_dir)


# ---------- plan ----------
def plan(world_dir, R, v):
    from .schema import check_world
    bad_schema = sum(len(e) for e in check_world(world_dir).values())
    w = load_world(world_dir)
    errs, warns = validate(w)
    logic = [x for x in warns if x["code"] in LOGIC]
    no_script = [sc["id"] for _, sc in scenes(w) if not sc.get("script")]
    ok = not bad_schema and not errs and not logic and not no_script
    _put(R / "plan.json", {"version": v, "ok": ok, "schema_errors": bad_schema, "errors": len(errs),
                           "logic": [f"{x['code']} {x['where']}: {x['msg']}" for x in logic], "no_script": no_script})
    if ok:
        return True, f"memory v{v}: schema, checks and logic rules clean; {len(list(scenes(w)))} scenes with scripts"
    why = []
    if bad_schema: why.append(f"{bad_schema} schema errors (memory.py schema)")
    if errs: why.append(f"{len(errs)} check errors (memory.py check)")
    why += [f"{x['code']} {x['where']}" for x in logic]
    if no_script: why.append(f"no script: {', '.join(no_script)}")
    return False, "Story Architect fix needed (proposal + CD review): " + "; ".join(why)


# ---------- cards and units ----------
def _card(world_dir, sid, length):
    return subprocess.run([sys.executable, str(ROOT / "memory.py"), "card", world_dir, sid, "--format", "train",
                           "--lang", "en", "--narration", "third", "--allow-draft", "--length", str(length)],
                          capture_output=True, text=True, check=True).stdout.strip()


def _split_events(c):
    head, rest = c.split("\nEvents:\n", 1)
    lines = rest.split("\n")
    evs, k = [], 0
    while k < len(lines) and re.match(r"^\d+\. ", lines[k]):
        evs.append(re.sub(r"^\d+\. ", "", lines[k]))
        k += 1
    return head, evs, "\n".join(lines[k:])


def _groups(n, per):
    out, i = [], 0
    while i < n:
        out.append(list(range(i, min(n, i + per))))
        i += per
    if len(out) > 1 and len(out[-1]) == 1:          # a lone last item joins the group before it
        last = out.pop()
        out[-1] = out[-1] + last
    return out


def _id_names(w):
    """Every canon id (characters, places, spots, items, factions, regions) -> its name."""
    out = {c["id"]: c["name"] for c in w["characters"]}
    def walk(x):
        if isinstance(x, dict):
            if isinstance(x.get("id"), str) and isinstance(x.get("name"), str):
                out.setdefault(x["id"], x["name"])
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(w["canon"])
    return out


def _unid(text, names):
    """Replace raw ids that leaked into a beat or a draft (c_ermyn, sp_gate) by their names."""
    def rep(m):
        n = names.get(m.group(0))
        if n is None:
            return m.group(0)
        return n[0].upper() + n[1:] if m.start() == 0 or text[max(0, m.start() - 2):m.start()].strip() in (".", "!", "?", '"', "") else n
    return re.sub(r"\b[a-z]{1,3}_[a-z0-9_]+\b", rep, text)


def _beat_line(b, names):
    t = _unid(b["text"], names)
    if b["kind"] == "dialogue":
        return f'{names.get(b.get("speaker"), b.get("speaker"))} says: "{t}"'
    if b["kind"] == "voice_over":
        return f'{names.get(b.get("speaker"), b.get("speaker"))}, in thought: "{t}"'
    return t


def _known(w):
    known = set()
    for c in w["characters"]:
        known |= {x.lower() for x in re.findall(r"[A-Z][a-z]+", json.dumps(c, ensure_ascii=False))}
    for part in ("places", "factions", "items", "power", "prehistory", "secrets", "regions"):
        known |= {x.lower() for x in re.findall(r"[A-Z][a-z]+", json.dumps(w["canon"].get(part, ""), ensure_ascii=False))}
    for _, sc in scenes(w):
        for b in sc.get("script", []):
            known |= {x.lower() for x in re.findall(r"[A-Z][a-z]+", b["text"])}
    return known


def _hide_until(w, sc, beats):
    """[(secret text, index of the first beat that may know it)] for the twists this scene turns (journey/twists.json):
    the card of an earlier unit of the scene must not hand the writer the answer."""
    text = {s["id"]: s["text"] for s in w["canon"].get("secrets", [])}
    out = []
    for t in w["journey"].get("twists", []):
        if t["revealed_in"] != sc["id"]:
            continue
        evs = {e["id"] for e in sc.get("events", []) for c in e.get("changes", [])
               if c.get("secret") == t["secret"] and c.get("type") in ("knowledge", "reveal")}
        at = [i for i, b in enumerate(beats) if evs & set(b.get("events", []))]
        if at:
            out.append((text[t["secret"]], at[0]))
    return out


def units(world_dir, length=900, per=3, scene_length=None):
    """Scene units of about `per` script beats, each with a train-shaped card whose events are the beats.
    scene_length {scene id: words} gives a fuller scene more room than `length`."""
    from readback import fact_sheet
    w = load_world(world_dir)
    names = _id_names(w)
    out = []
    base = length
    for _, sc in scenes(w):
        length = (scene_length or {}).get(sc["id"], base)
        full = _card(world_dir, sc["id"], length)
        lit = "; ".join(x["what"] for x in sc.get("light", {}).get("sources", []) if x.get("lit", True))
        hour = ", ".join(x for x in [str(sc.get("time", "")).replace("_", " "), lit] if x)
        if hour:
            full = re.sub(r"^Time: (.+)$", lambda m: f"Time: {m.group(1)}; {hour}", full, count=1, flags=re.M)
        head, _, tail = _split_events(full)
        beats = sc["script"]
        hidden = _hide_until(w, sc, beats)
        for gi, g in enumerate(_groups(len(beats), per)):
            n = max(100, round(length * len(g) / len(beats)))
            lines = [_beat_line(beats[i], names) for i in g]
            before = _beat_line(beats[g[0] - 1], names) if g[0] > 0 else "(this opens the scene)"
            ev = "\n".join(f"{j + 1}. {t}" for j, t in enumerate(lines))
            t = re.sub(r"Length: about \d+ words", f"Length: about {n} words", tail)
            hide = [x for x, at in hidden if g[-1] < at]
            t = "\n".join(l for l in t.split("\n") if not any(x in l for x in hide))
            out.append({"id": f"{sc['id']}/u{gi + 1}", "scene": sc["id"], "beats": [beats[i]["beat"] for i in g],
                        "must": lines, "before": before, "length": n, "facts": fact_sheet(w, sc["id"]),
                        "card": f"{head}\nJust before: {before}\nEvents:\n{ev}\n{t}".strip()})
    return out


# ---------- pack / write rounds ----------
GUIDE = """# Lượt viết {round} cho thế giới `{name}` (chạy 1 lần)

1. Trên Google Drive, tải `{job}_in.jsonl` (cùng thư mục với file này) vào đúng chỗ: `{drive}/jobs/{name}/{job}_in.jsonl` (tạo thư mục nếu chưa có; KHÔNG để ở `My Drive/author-memory/jobs/`). Adapter mà job ghi trong trường `lora` phải có trên Drive; với writer của lần chạy này ({author}) đó là `My Drive/author-memory/{lora}/adapter_model.safetensors`.
2. Trên Colab: chọn **File → Upload notebook** → `qwen_writer.ipynb`. GPU nào cũng được (L4, A100, G4). Chọn **Runtime → Run all**.
   - Nếu phiên bị ngắt, Run all lại là chạy tiếp từ chỗ dừng.
3. Tải `jobs/{name}/{job}_out.jsonl` về thư mục `{run}/` trên Mac, rồi báo Claude.
"""


def _upload(world_dir, R, job, rnd):
    name = Path(world_dir).name
    up = ROOT / "upload-g4" / "pipeline" / name
    up.mkdir(parents=True, exist_ok=True)
    shutil.copy(R / f"{job}_in.jsonl", up / f"{job}_in.jsonl")
    shutil.copy(ROOT / "colab" / "qwen_writer.ipynb", up / "qwen_writer.ipynb")
    (up / f"HUONG-DAN-{job}.md").write_text(GUIDE.format(name=name, run=_rel(R), drive="My Drive/author-memory/" + ADAPTER,
                                                         job=job, round=rnd, lora=writer_of(cfg(R))["lora"],
                                                         author=writer_of(cfg(R))["author"]), encoding="utf-8")
    return up


def _job(c, item):
    """Card as the chosen writer adapter was trained on it, plus the adapter path for the notebook."""
    w = writer_of(c)
    card = "\n".join(l for l in item["card"].split("\n") if not any(l.startswith(d + ":") for d in w["drop"]))
    return {**item, "card": card, "lora": w["lora"]}


def pack(world_dir, R, v):
    c = cfg(R)
    us = units(world_dir, c["length"], c["beats_per_unit"], c.get("scene_length"))
    _put(R / "units.json", {"version": v, "units": us, "known": sorted(_known(load_world(world_dir)))})
    with open(R / "write1_in.jsonl", "w") as f:
        for u in us:
            f.write(json.dumps(_job(c, {"id": u["id"], "card": u["card"], "prefix": "", "length": u["length"], "n": c["n1"],
                                "temperature": 0.8}), ensure_ascii=False) + "\n")
    up = _upload(world_dir, R, "write1", 1)
    return True, f"{len(us)} units from {len({u['scene'] for u in us})} scenes -> {_rel(R)}/write1_in.jsonl; upload folder {_rel(up)}"


def _written(R, job):
    want = {x["id"]: x["n"] for x in _lines(R / f"{job}_in.jsonl")}
    got = {}
    for x in _lines(R / f"{job}_out.jsonl"):
        got[x["id"]] = got.get(x["id"], 0) + 1
    return bool(want) and all(got.get(i, 0) >= n for i, n in want.items())


# ---------- pick (agent) ----------
LETTERS = "ABCDEFGHIJKLMNOP"


def _chapter_of(world_dir):
    w = load_world(world_dir)
    return {s: ch["n"] for ch in w["journey"]["chapters"] for s in ch["scenes"]}


def _shortlist(R, job, prefixes=None):
    import chunk_pick as cp
    U = _j(R / "units.json")
    known = set(U["known"])
    by = {}
    c = cfg(R)
    for x in _lines(R / f"{job}_out.jsonl"):
        by.setdefault(x["id"], []).append(x["text"])
    keep = c["keep"]
    out = {}
    for u in U["units"]:
        if u["id"] not in by:
            continue
        pre = (prefixes or {}).get(u["id"], "")
        texts = [_trim(t, int(c["trim"] * u["length"])) for t in by[u["id"]]]
        rows = [dict(cp.score(t, {"events": u["must"], "length": u["length"]}, pre, known), k=i) for i, t in enumerate(texts)]
        ok = [r for r in rows if r["words"] >= 0.4 * u["length"] and not r["first_person"]] or rows
        if len(ok) > keep:                                  # rank only when some must go; otherwise the order says nothing
            ok.sort(key=lambda r: -r["score"])
        out[u["id"]] = [{"letter": LETTERS[i], "k": r["k"], "score": r["score"], "text": r["text"]} for i, r in enumerate(ok[:keep])]
    return out


def _trim(text, max_words):
    """Cut a draft after the last sentence that ends within max_words (deletion only; the raw draft stays in *_out.jsonl)."""
    words = text.split()
    if len(words) <= max_words:
        return text
    head = " ".join(words[:max_words])
    m = list(re.finditer(r'[.!?]["\u201d\u2019\')]?(?=\s|$)', head))
    if not m or m[-1].end() < len(head) * 0.6:
        return text
    cut = head[:m[-1].end()]
    # keep the original paragraph breaks
    out, i = [], 0
    for para in text.split("\n\n"):
        n = len(" ".join(para.split()))
        if i + n <= len(cut):
            out.append(para); i += n + 1
        else:
            rest = cut[i:].strip()
            if rest:
                out.append(rest)
            break
    return "\n\n".join(out)


def _cut(text, end):
    """Keep the text up to and including the picker's exact end words (deletion only); unchanged if not found."""
    if end and isinstance(end, str):
        i = text.find(end.strip())
        if i >= 0:
            return text[:i + len(end.strip())].rstrip()
    return text


def _chosen(R):
    """unit id -> chosen text (round 2 where it picked something, else round 1), and the units without a clean pick."""
    out, clean = {}, set()
    for rnd in (1, 2):
        sl = _j(R / "pick" / f"short{rnd}.json") or {}
        for f in sorted((R / "pick").glob(f"pick{rnd}_ch*.json")):
            for uid, p in (_j(f) or {}).items():
                cand = {c["letter"]: c["text"] for c in sl.get(uid, [])}
                if p.get("pick") in cand:
                    out[uid] = _cut(cand[p["pick"]], p.get("end"))
                    if not p.get("redo"):
                        clean.add(uid)
                    elif rnd == 2:
                        clean.discard(uid)
                elif rnd == 1 and sl.get(uid):
                    out[uid] = sl[uid][0]["text"]
    for uid, text in (_j(R / "pick" / "rescue.json") or {}).items():
        if text:
            out[uid] = text
            clean.add(uid)
    return out, sorted(set(out) - clean)


def _problems(R):
    """unit id -> the faults the picker saw in the text that was finally chosen (the stitcher repairs them)."""
    out, rescued = {}, _j(R / "pick" / "rescue.json") or {}
    for rnd in (1, 2):
        for f in sorted((R / "pick").glob(f"pick{rnd}_ch*.json")):
            for uid, p in (_j(f) or {}).items():
                if p.get("pick") or rnd == 1:
                    out[uid] = (p.get("problems") or []) + [f"missing beat {m}" for m in p.get("missing") or []]
    return {u: x for u, x in out.items() if x and not rescued.get(u)}


def _pick_doc(world_dir, R, rnd, short, context=None):
    U = {u["id"]: u for u in _j(R / "units.json")["units"]}
    chap = _chapter_of(world_dir)
    docs = {}
    for uid, cands in short.items():
        u = U[uid]
        d = docs.setdefault(chap[u["scene"]], {"scenes": [], "parts": []})
        if u["scene"] not in d["scenes"]:
            d["scenes"].append(u["scene"])
            d["parts"].append(f"\n# Scene {u['scene']}: facts\n\n{u['facts']}\n")
        p = [f"\n## Unit {uid}\n\nMust show, in order:"] + [f"{i + 1}. {m}" for i, m in enumerate(u["must"])]
        if context and context.get(uid):
            p.append("\nText already chosen just before this unit (for continuity):\n> " + context[uid][-1500:].replace("\n", "\n> "))
        for c in cands:
            p.append(f"\n### Candidate {c['letter']}\n\n{c['text']}")
        d["parts"].append("\n".join(p))
    briefs, pairs, author = [], [], writer_of(cfg(R))["author"]
    for n, d in sorted(docs.items()):
        doc = R / "pick" / f"pick{rnd}_ch{n}.md"
        doc.write_text("\n".join(d["parts"]), encoding="utf-8")
        pairs.append((doc, R / "pick" / f"pick{rnd}_ch{n}.json"))
    for old in (R / "briefs").glob(f"pick{rnd}_*.md"):
        old.unlink()
    if cfg(R).get("one_picker") and len(pairs) > 1:
        # one agent per round: each agent costs a fixed ~45k tokens before it reads anything
        briefs.append(_brief(R, f"pick{rnd}_all", "beat_picker.md",
                             DOC=", then ".join(_rel(a) for a, _ in pairs) + " (one document per chapter, read them all)",
                             OUT="one file per document, the same path with .json: " + ", ".join(_rel(b) for _, b in pairs),
                             ROUND=rnd, WORLD=world_dir, AUTHOR=author))
    else:
        for a, b in pairs:
            briefs.append(_brief(R, a.stem, "beat_picker.md", DOC=_rel(a), OUT=_rel(b), ROUND=rnd, WORLD=world_dir, AUTHOR=author))
    return briefs


def prep_pick1(world_dir, R, v):
    short = _shortlist(R, "write1")
    _put(R / "pick" / "short1.json", short)
    return _pick_doc(world_dir, R, 1, short)


def _picks_done(R, rnd):
    sl = _j(R / "pick" / f"short{rnd}.json")
    if sl is None:
        return False
    got = set()
    for f in (R / "pick").glob(f"pick{rnd}_ch*.json"):
        got |= set((_j(f) or {}).keys())
    return set(sl) <= got


def pack2(world_dir, R, v):
    c = cfg(R)
    U = _j(R / "units.json")["units"]
    chosen, _ = _chosen(R)
    redo = []
    for f in sorted((R / "pick").glob("pick1_ch*.json")):
        redo += [uid for uid, p in (_j(f) or {}).items() if p.get("redo")]
    ids = [u["id"] for u in U]
    prefixes = {}
    with open(R / "write2_in.jsonl", "w") as f:
        for i, u in enumerate(U):
            if u["id"] not in redo:
                continue
            pre = chosen.get(ids[i - 1], "") if i > 0 and U[i - 1]["scene"] == u["scene"] else ""
            pre = " ".join(pre.split()[-300:])
            prefixes[u["id"]] = pre
            f.write(json.dumps(_job(c, {"id": u["id"], "card": u["card"], "prefix": pre, "length": u["length"], "n": c["n2"],
                                "temperature": 0.9}), ensure_ascii=False) + "\n")
    _put(R / "pick" / "prefix2.json", prefixes)
    if not redo:
        _put(R / "pick" / "short2.json", {})
        return True, "no unit needs a redo; round 2 skipped"
    up = _upload(world_dir, R, "write2", 2)
    return True, f"{len(redo)} units to redo -> {_rel(R)}/write2_in.jsonl; upload folder {_rel(up)}"


def prep_pick2(world_dir, R, v):
    pre = _j(R / "pick" / "prefix2.json") or {}
    short = _shortlist(R, "write2", pre)
    _put(R / "pick" / "short2.json", short)
    return _pick_doc(world_dir, R, 2, short, context=pre)


# ---------- collect / check / stitch ----------
def collect(world_dir, R, v):
    U = _j(R / "units.json")["units"]
    chosen, flagged = _chosen(R)
    names = _id_names(load_world(world_dir))
    fixed = {u: _unid(t, names) for u, t in chosen.items()}
    _put(R / "pick" / "id_fixes.json", {u: True for u in chosen if fixed[u] != chosen[u]})
    chosen = fixed
    (R / "prose").mkdir(exist_ok=True)
    (R / "prose-raw").mkdir(exist_ok=True)
    if (R / "stitch.json").exists() and any((R / "prose").glob("*.txt")):
        # prose/ holds stitched text: keep a copy before it is replaced by the raw picks
        import time
        shutil.copytree(R / "prose", R / f"prose-stitched-{time.strftime('%Y%m%d-%H%M%S')}")
    by = {}
    for u in U:
        by.setdefault(u["scene"], []).append(chosen.get(u["id"], ""))
    for sid, parts in by.items():
        text = "\n\n".join(p for p in parts if p)
        (R / "prose-raw" / f"{sid}.txt").write_text(text, encoding="utf-8")
        (R / "prose" / f"{sid}.txt").write_text(text, encoding="utf-8")
    seams = [{"scene": u["scene"], "after": U[i - 1]["id"], "before": u["id"]} for i, u in enumerate(U) if i and U[i - 1]["scene"] == u["scene"]]
    _put(R / "collect.json", {"version": v, "missing": [u["id"] for u in U if u["id"] not in chosen], "flagged": flagged, "seams": seams,
                                "problems": _problems(R)})
    _tale(world_dir, R)
    return True, f"{len(by)} scenes; {len(flagged)} units without a clean pick: {', '.join(flagged) or '-'}"


def _tale(world_dir, R):
    w = load_world(world_dir)
    title = re.sub(r"\s*\(.*\)$", "", str(w["canon"].get("meta", {}).get("name", Path(world_dir).name)))
    lines = [f"# {title}", ""]
    for ch in w["journey"]["chapters"]:
        lines += [f"## Chapter {ch['n']}" + (f": {ch['title']}" if ch.get("title") else ""), ""]
        for sid in ch["scenes"]:
            p = R / "prose" / f"{sid}.txt"
            if p.exists():
                lines += [p.read_text(encoding="utf-8"), ""]
    (R / "tale.md").write_text("\n".join(lines), encoding="utf-8")
    (ROOT / "upload-g4" / "tale-doc").mkdir(parents=True, exist_ok=True)
    shutil.copy(R / "tale.md", ROOT / "upload-g4" / "tale-doc" / f"{Path(world_dir).name}.md")
    return len(" ".join(lines).split())


def card_leaks(text, must):
    """Stage-direction pieces of the beat lines (a heading before ':', a short opening sentence, a parenthesis)
    that the writer copied into the prose word for word."""
    low = re.sub(r"\s+", " ", text.lower())
    out = []
    for m in must:
        m = re.sub(r"^\d+\.\s*", "", m).strip()
        pieces = []
        head = m.split(":", 1)[0]
        if ":" in m and '"' not in head and 3 <= len(head.split()) <= 16:
            pieces.append(head + ":")
        first = re.split(r"(?<=[.!?])\s", m, 1)[0]
        if len(first.split()) <= 6 and '"' not in first:
            pieces.append(first)
        pieces += [f"({x})" for x in re.findall(r"\(([^)]{3,60})\)", m)]
        out += [x for x in pieces if re.sub(r"\s+", " ", x.lower()) in low]
    return sorted(set(out))


def check(world_dir, R, v):
    import chunk_pick as cp
    U = _j(R / "units.json")
    known = set(U["known"])
    out = {"version": v, "scenes": {}}
    n_flags = 0
    for sid in dict.fromkeys(u["scene"] for u in U["units"]):
        text = (R / "prose" / f"{sid}.txt").read_text(encoding="utf-8")
        inv = sorted(cp.invented(text, known))
        rep = cp.repetition(text)
        flags = {"unknown_names": inv, "first_person": cp.first_person(text), "repetition": round(rep, 3),
                 "modern_words": len(cp.MODERN.findall(text)), "words": len(text.split()),
                 "card_leaks": card_leaks(text, [m for u in U["units"] if u["scene"] == sid for m in u["must"]])}
        n_flags += len(inv) + int(flags["first_person"]) + int(rep > 0.03) + len(flags["card_leaks"])
        out["scenes"][sid] = flags
    _put(R / "prose_check.json", out)
    return True, f"{n_flags} flags -> {_rel(R)}/prose_check.json"


def prep_stitch(world_dir, R, v):
    return _brief(R, "stitch", "stitcher.md", WORLD=world_dir, RUN=_rel(R), VERSION=v, AUTHOR=writer_of(cfg(R))["author"])


def after_stitch(world_dir, R, v):
    return True, f"tale re-assembled after stitching: {_tale(world_dir, R)} words -> upload-g4/tale-doc/{Path(world_dir).name}.md"


# ---------- claude writer ----------
def prep_claude_write(world_dir, R, v):
    ids = ", ".join(sc["id"] for sc in _scenes(world_dir))
    return _brief(R, "writer", "writer_claude_pipe.md", WORLD=world_dir, RUN=_rel(R), SCENES=ids)


def claude_collect(world_dir, R, v):
    shutil.copytree(R / "prose", R / "prose-raw", dirs_exist_ok=True)
    _put(R / "units.json", {"version": v, "units": [{"id": f"{sc['id']}/u1", "scene": sc["id"]} for sc in _scenes(world_dir)],
                            "known": sorted(_known(load_world(world_dir)))})
    _put(R / "collect.json", {"version": v, "missing": [], "flagged": [], "seams": []})
    return True, f"{_tale(world_dir, R)} words"


# ---------- readers / storyboard / report ----------
def prep_readers(world_dir, R, v):
    tale = (ROOT / "upload-g4" / "tale-doc" / f"{Path(world_dir).name}.md").resolve()
    rules = (Path(world_dir) / "world" / "rules.json").resolve()
    return [_brief(R, f"reader{i}", "cold_reader_prose.md", TALE=tale, RULES=rules, OUT=(R / "readers" / f"prose{i}.md").resolve(),
                   AUTHOR=writer_of(cfg(R))["author"])
            for i in (1, 2)]


def reader_scores(R):
    """{review file: the reader's N/10, None when no score can be read}."""
    out = {}
    for f in sorted((R / "readers").glob("prose[0-9].md")):
        m = re.search(r"(\d+(?:\.\d+)?)\s*/\s*10\b", f.read_text(encoding="utf-8"))
        out[f.name] = float(m.group(1)) if m else None
    return out


def quality_ok(R):
    """Every cold reader gave the tale at least `min_score` (0 turns the gate off)."""
    need, got = cfg(R).get("min_score") or 0, reader_scores(R)
    return not need or (bool(got) and all(x is not None and x >= need for x in got.values()))


def quality(world_dir, R, v):
    """No pictures, voice or package for a tale that its readers do not find good: stop and ask the user."""
    got = ", ".join(f"{k} {x if x is not None else 'no score found'}" for k, x in reader_scores(R).items()) or "no reviews"
    if quality_ok(R):
        return True, f"readers: {got}"
    return False, (f"readers: {got}; the gate asks {cfg(R)['min_score']}/10 from each. Do not go on to pictures: tell the user why "
                   f"the tale is not good yet and what could mend it (script, writer, line edit); only the user may lower min_score")


# ---------- eval: blind A/B comparator (skill-creator's comparator), against an earlier tale ----------
def _eval_merged(R):
    """The comparator's answer, with the A/B key added by code once the blind agent has written it."""
    blind, out = R / "eval" / "blind" / "comparator.json", R / "eval" / "comparator.json"
    if out.exists():
        return True
    d, key = _j(blind), _j(R / "eval" / "key.json")
    if not d or not key:
        return False
    d["key"] = {k: key[k] for k in ("A", "B")}
    _put(out, d)
    return True


def prep_eval_ab(world_dir, R, v):
    import random
    c = cfg(R)
    old, new_ = Path(c["compare_with"]), R / "tale.md"
    if not old.is_absolute():
        old = ROOT / old
    pair = [(old, f"{old.stem} (earlier run)"), (new_, f"{Path(world_dir).name} (this run)")]
    random.shuffle(pair)
    b = R / "eval" / "blind"
    b.mkdir(parents=True, exist_ok=True)
    for lab, (src, _) in zip("AB", pair):
        shutil.copy(src, b / f"tale_{lab}.md")
    _put(R / "eval" / "key.json", {"A": pair[0][1], "B": pair[1][1], "order": "random.shuffle"})
    return _brief(R, "eval_ab", "eval_comparator.md", A=(b / "tale_A.md").resolve(), B=(b / "tale_B.md").resolve(),
                  OUT=(b / "comparator.json").resolve())


def reporthtml(world_dir, R, v):
    from . import report_html
    _eval_merged(R)
    return True, _rel(Path(report_html.build(world_dir, None)))


# ---------- base visual layer: shots + keyframes per chapter (Visual Designer), reviewed by the CD ----------
def _vd_chapters(world_dir):
    """Chapters with a scene that has no shots yet, with their scene ids."""
    w = load_world(world_dir)
    have = {s["scene"] for s in w.get("visual", {}).get("shots", [])}
    return [(c["n"], c["scenes"]) for c in w["journey"]["chapters"] if any(s not in have for s in c["scenes"])]


def _silent(world_dir):
    """Characters who never speak in any scene's script."""
    w = load_world(world_dir)
    spoke = set(re.findall(r'"speaker":\s*"([^"]+)"', json.dumps([sc.get("script") for _, sc in scenes(w)])))
    return [c["id"] for c in w["characters"] if c["id"] not in spoke]


def _vd_files(R, n):
    return R / f"vd_ch{n}.proposal.json", R / "reviews" / f"vd_ch{n}.json"


def _vd_proposed(world_dir, R):
    from .canon import apply
    for n, _ in _vd_chapters(world_dir):
        f, rv = _vd_files(R, n)
        if not f.exists() or not apply(world_dir, _rebased(world_dir, f))["ok"]:
            return False
        if (_j(rv) or {}).get("decision") == "revise" and _newer(rv, f):
            return False
    return True


def _rebased(world_dir, f):
    """The proposal with base_version moved to the current memory version. Safe only because a VD proposal creates
    its own new files (shots-NN, keyframes-NN, style once); anything else keeps its base and goes STALE as usual."""
    from .canon import _version
    p = _j(f)
    if all(op.get("op") == "create" for op in p.get("content", {}).get("ops", [])):
        p["base_version"] = _version(world_dir)
    return p


def prep_vd(world_dir, R, v):
    todo = _vd_chapters(world_dir)
    silent = ", ".join(_silent(world_dir)) or "none"
    first = todo[0][0] if todo else None
    briefs = []
    for n, scs in todo:
        f, rv = _vd_files(R, n)
        base = R / "briefs" / f"vd_ch{n}.md"
        if f.exists() and (_j(rv) or {}).get("decision") == "revise" and _newer(rv, f):
            rnd = len(list(R.glob(f"vd_ch{n}.r*.proposal.json")))
            shutil.copy(f, R / f"vd_ch{n}.r{rnd}.proposal.json")
            shutil.copy(rv, R / "reviews" / f"vd_ch{n}.round{rnd + 1}.json")
            briefs.append(_brief(R, f"vd_ch{n}_revise", "vd_revise.md", CHAPTER=n, WORLD=world_dir, REVIEW=_rel(rv),
                                 OUT=_rel(f), BRIEF=_rel(base), RUN=_rel(R)))
            continue
        if f.exists():
            continue
        p = _brief(R, f"vd_ch{n}", "visual_designer.md", CHAPTER=n, SCENES=", ".join(scs), WORLD=world_dir, RUN=_rel(R),
                   CH2=f"{n:02d}", SILENT=silent, PROSE=", ".join(_rel(R / "prose" / f"{s}.txt") for s in scs))
        if n != first and not (Path(world_dir) / "visual" / "style.json").exists():
            p.write_text(p.read_text(encoding="utf-8") + (
                f"\n\nNote: the chapter {first} designer writes visual/style.json in parallel with you. Do NOT create "
                f"style.json yourself; read {_rel(R)}/vd_ch{first}.proposal.json for the style if it exists, otherwise keep "
                "to the world's genre with natural light.\n"), encoding="utf-8")
        briefs.append(p)
    return briefs


def _vd_reviewed(world_dir, R):
    for n, _ in _vd_chapters(world_dir):
        f, rv = _vd_files(R, n)
        if (_j(rv) or {}).get("decision") != "approve" or not _newer(rv, f):
            return False
    return True


def prep_vd_review(world_dir, R, v):
    todo = _vd_chapters(world_dir)
    for n, _ in todo:                         # keep round-1 reviews before the CD overwrites them
        f, rv = _vd_files(R, n)
        if rv.exists() and (_j(rv) or {}).get("decision") == "revise" and not (R / "reviews" / f"vd_ch{n}.round1.json").exists():
            shutil.copy(rv, R / "reviews" / f"vd_ch{n}.round1.json")
    return _brief(R, "cd_vd", "cd_vd_all.md", RUN=_rel(R), WORLD=world_dir, SILENT=", ".join(_silent(world_dir)) or "none",
                  CHAPTERS=", ".join(str(n) for n, _ in todo))


def vd_commit(world_dir, R, v):
    from .canon import apply
    done = []
    for n, _ in _vd_chapters(world_dir):
        f, rv = _vd_files(R, n)
        res = apply(world_dir, _rebased(world_dir, f), _j(rv), commit=True)
        if not res["ok"]:
            return False, f"vd ch{n} does not apply: " + "; ".join(f"{e['code']} {e['where']}" for e in res["errors"][:5])
        done.append(n)
    return True, f"shots and keyframes committed for chapters {done}"


def visual_gate(world_dir, R, v):
    w = load_world(world_dir)
    errs, warns = validate(w)
    vis_err = [e for e in errs if e["code"].startswith(("SHOT", "KF", "SCRIPT", "LIGHT"))]
    no_shot = [x for x in warns if x["code"] == "BEAT_NO_SHOT"]
    shot_scenes = {s["scene"] for s in w.get("visual", {}).get("shots", [])}
    missing = [sc["id"] for _, sc in scenes(w) if sc["id"] not in shot_scenes]
    ok = not vis_err and not no_shot and not missing
    _put(R / "visual.json", {"version": v, "ok": ok, "missing_scenes": missing, "beats_without_shot": len(no_shot)})
    if ok:
        return True, "every scene and beat has shots; visual checks clean"
    return False, ("Visual Designer + CD per chapter (docs/role-briefs/visual_designer.md, creative_director.md): "
                   f"scenes without shots {missing or '-'}, beats without shot {len(no_shot)}, visual errors {len(vis_err)}")


def storyboard(world_dir, R, v):
    from . import visual, sbcheck
    w = load_world(world_dir)
    w["visual"]["keyframes"] = visual.fill_states(w)
    name = Path(world_dir).name
    res = {"version": v, "chapters": {}}
    for ch in w["journey"]["chapters"]:
        n = ch["n"]
        sb = visual.storyboard(w, n)
        p = ROOT / "upload-g4" / "storyboard" / f"{name}-ch{n}-storyboard.md"
        p.write_text(visual.storyboard_md(sb, w), encoding="utf-8")
        f = sbcheck.check(load_world(world_dir), n)
        res["chapters"][str(n)] = {"panels": len(sb["panels"]), "sbcheck_errors": sum(1 for x in f if x[0] == "error"),
                                   "sbcheck_warnings": sum(1 for x in f if x[0] == "warn"),
                                   "findings": [f"{c} {wh}: {m}" for _, c, wh, m in f]}
        _brief(R, f"sb_reader{n}", "cold_reader_storyboard.md", SB=p.resolve(), OUT=(R / "readers" / f"sb{n}.md").resolve())
    _put(R / "storyboard.json", res)
    return True, ", ".join(f"ch{n} {r['panels']} panels/{r['sbcheck_errors']} err" for n, r in res["chapters"].items())


CHECKLIST = next((p for p in (ROOT / "skills" / "cinematic-checklist" / "SKILL.md",
                               ROOT.parent / ".claude" / "skills" / "cinematic-checklist" / "SKILL.md") if p.exists()),
                 ROOT.parent / ".claude" / "skills" / "cinematic-checklist" / "SKILL.md")


def _chapters(world_dir):
    return [c["n"] for c in load_world(world_dir)["journey"]["chapters"]]


def _cine_proposed(world_dir, R):
    from . import cine
    if cine.complete(world_dir):
        return True
    for n in _chapters(world_dir):
        f = R / "cine" / f"cine_ch{n}.proposal.json"
        if not f.exists() or cine.lint_proposal(world_dir, n, f) or _cine_blanks(f):
            return False
        rv = R / "reviews" / f"cine_ch{n}.json"
        if (_j(rv) or {}).get("decision") == "revise" and _newer(rv, f):
            return False
    return True


def _cine_blanks(f):
    from . import cine
    ops = (_j(f) or {}).get("content", {}).get("ops", [])
    return cine.blanks(ops[0]["value"]) if ops else ["no ops"]


def prep_cine_vd(world_dir, R, v):
    from . import cine
    briefs = []
    for n in _chapters(world_dir):
        f = R / "cine" / f"cine_ch{n}.proposal.json"
        rv0 = R / "reviews" / f"cine_ch{n}.json"
        if f.exists() and not cine.lint_proposal(world_dir, n, f) and not _cine_blanks(f) and not (
                (_j(rv0) or {}).get("decision") == "revise" and _newer(rv0, f)):
            continue
        doc = cine.doc(world_dir, n, R / "cine" / f"doc_ch{n}.md")
        rv = R / "reviews" / f"cine_ch{n}.json"
        if f.exists() and (_j(rv) or {}).get("decision") == "revise" and _newer(rv, f):
            # revision: the Visual Designer sees only the entries the Creative Director named
            rnd = len(list((R / "cine").glob(f"cine_ch{n}.r*.proposal.json"))) + 1
            shutil.copy(f, R / "cine" / f"cine_ch{n}.r{rnd - 1}.proposal.json")
            shutil.copy(rv, R / "reviews" / f"cine_ch{n}.r{rnd - 1}.json")
            work = R / "cine" / f"cine_ch{n}.work.json"
            cine.patch_extract(f, rv, work)
            briefs.append(_brief(R, f"cine_vd{n}_revise", "vd_cine_revise.md", ROUND=rnd, CHAPTER=n, REVIEW=_rel(rv),
                                 WORK=_rel(work), OUT=_rel(f), DOC=_rel(doc), WORLD=world_dir, RUN=_rel(R)))
            continue
        if not f.exists():
            _put(f, cine.skeleton(world_dir, n, Path(world_dir).name))
        briefs.append(_brief(R, f"cine_vd{n}", "vd_cine.md", CHAPTER=n, CH2=f"{n:02d}", DOC=_rel(doc), OUT=_rel(f),
                             CHECKLIST=CHECKLIST, PROJECT=Path(world_dir).name, WORLD=world_dir, RUN=_rel(R)))
    return briefs


def _cine_reviewed(world_dir, R):
    from . import cine
    if cine.complete(world_dir):
        return True
    return all((_j(R / "reviews" / f"cine_ch{n}.json") or {}).get("decision") == "approve" for n in _chapters(world_dir))


def prep_cine_review(world_dir, R, v):
    return _brief(R, "cine_cd", "cd_cine.md", CHECKLIST=CHECKLIST, CHAPTERS=", ".join(str(n) for n in _chapters(world_dir)),
                  RUN=_rel(R), WORLD=world_dir)


def cine_commit(world_dir, R, v):
    from .canon import apply
    from . import cine
    for n in _chapters(world_dir):
        res = apply(world_dir, _j(R / "cine" / f"cine_ch{n}.proposal.json"), _j(R / "reviews" / f"cine_ch{n}.json"), commit=True)
        if not res["ok"]:
            return False, f"cine ch{n} does not apply: " + "; ".join(f"{e['code']} {e['where']}" for e in res["errors"][:5])
    return cine.complete(world_dir), "cinematic layer committed"


def cinelint(world_dir, n, proposal):
    from . import cine
    return cine.lint_proposal(world_dir, int(n), proposal)


def prep_voiceover(world_dir, R, v):
    from . import vo_qwen
    (R / "video").mkdir(parents=True, exist_ok=True)
    doc = vo_qwen.claude_doc(world_dir, R, R / "video" / "voiceover_clauses.md")
    return _brief(R, "voiceover", "voiceover_picker.md", DOC=_rel(doc), OUT=_rel(R / "video" / "vo_answer.json"), WORLD=world_dir)


def voapply(world_dir):
    from . import vo_qwen
    R = run_dir(world_dir)
    probs = vo_qwen.claude_apply(world_dir, R, R / "video" / "vo_answer.json", R / "video" / "voiceover_clauses.md")
    return probs + vocheck(world_dir)


def vocheck(world_dir):
    from . import videoscript as vs
    R = run_dir(world_dir)
    if not (R / "video" / "voiceover.json").exists():
        return ["no voiceover.json yet"]
    return vs.check_voiceover(world_dir, R)


def video(world_dir, R, v):
    from . import videoscript as vs
    d = vs.build(world_dir, R)
    up = ROOT / "upload-g4" / "video" / Path(world_dir).name
    up.mkdir(parents=True, exist_ok=True)
    (up / "video-script.md").write_text(vs.to_md(d), encoding="utf-8")
    _put(up / "video-script.json", d)
    from . import cinecheck as cc
    rows = cc.coverage(d)
    (up / "cinecheck.md").write_text(cc.to_md(rows, d["title"]), encoding="utf-8")
    _put(R / "video" / "cinecheck.json", rows)
    vo_words = sum(len(s["voice_over"].split()) for s in d["shots"])
    _put(R / "video" / "video.json", {"version": v, "shots": len(d["shots"]), "total_s": d["total_s"], "vo_words": vo_words})
    weak = [r["aspect"] for r in rows if r["pct"] < 70]
    return True, (f"{len(d['shots'])} shots, {d['total_s']} s, {vo_words} voice-over words -> {_rel(up / 'video-script.md')}"
                  + (f"; cinematic gaps (<70%): {len(weak)} - see cinecheck.md" if weak else ""))


def cinecheck(world_dir):
    from . import cinecheck as cc, videoscript as vs
    R = run_dir(world_dir)
    if not (R / "video" / "voiceover.json").exists():
        return "no video script yet (needs the voiceover stage)"
    d = vs.build(world_dir, R)
    return cc.to_md(cc.coverage(d), d["title"])


def set_scope(world_dir, scope):
    R = run_dir(world_dir)
    c = _j(R / "config.json") or {}
    c["scope"] = scope
    _put(R / "config.json", c)
    return f"scope = {scope}"


def _score(p):
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*/\s*10", Path(p).read_text(encoding="utf-8"))
    return float(m.group(1).replace(",", ".")) if m else None


def spent(R):
    return sum(x["tokens"] for x in _lines(R / "spend.jsonl"))


def report(world_dir, R, v):
    rd = R / "readers"
    prose = [s for s in (_score(p) for p in sorted(rd.glob("prose[0-9].md"))) if s is not None]
    st = _j(R / "stitch.json") or {}
    col = _j(R / "collect.json") or {}
    by_role = {}
    for x in _lines(R / "spend.jsonl"):
        by_role[x["role"]] = by_role.get(x["role"], 0) + x["tokens"]
    c = cfg(R)
    lines = [f"# Pipeline report: {Path(world_dir).name} (memory v{v}, writer {c['writer']})", "",
             f"- Prose readers: {', '.join(str(x) for x in prose)} /10" + (f" (mean {sum(prose) / len(prose):.1f})" if prose else ""),
             f"- Units without a clean pick: {', '.join(col.get('flagged', [])) or 'none'}",
             f"- Stitcher: {len(st.get('seams', []))} seam edits ({sum(1 for x in st.get('seams', []) if x.get('added'))} added sentences), {len(st.get('fixes', []))} fact fixes, left: {len(st.get('left', []))}",
             f"- Claude tokens: {spent(R):,} of {c['budget_tokens']:,} (" + ", ".join(f"{k} {n:,}" for k, n in by_role.items()) + ")",
             f"- Tale: upload-g4/tale-doc/{Path(world_dir).name}.md"]
    vj = _j(R / "video" / "video.json")
    cj = _j(R / "video" / "cinecheck.json") or []
    if cj:
        lines.append("- Cinematic coverage: " + ", ".join(f"{r['aspect'].split(' (')[0]} {r['pct']}%" for r in cj))
    if vj:
        lines.append(f"- Video script: {vj['shots']} shots, {vj['total_s']} s, {vj['vo_words']} voice-over words -> "
                     f"upload-g4/video/{Path(world_dir).name}/video-script.md")
    (R / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return True, f"{_rel(R)}/report.md"


def _title(world_dir):
    w = load_world(world_dir)
    return re.sub(r"\s*\(.*\)$", "", str(w["canon"].get("meta", {}).get("name", Path(world_dir).name))).strip()


def package(world_dir, R, v):
    """Everything a person needs, in upload-g4/output/<tale title>/, one folder per role (copies and readable renders)."""
    from . import roledocs as rdoc
    name = Path(world_dir).name
    w = load_world(world_dir)
    title = re.sub(r'[\\/:*?"<>|]', "", _title(world_dir)) or name
    out = ROOT / "upload-g4" / "output" / title
    owner = out / ".world"
    if out.exists() and owner.exists() and owner.read_text().strip() != name:
        out = ROOT / "upload-g4" / "output" / f"{title} ({name})"     # another run of the same tale: never overwrite it
        owner = out / ".world"
    if out.exists():
        shutil.rmtree(out)
    up = ROOT / "upload-g4"
    files, have = [], []

    def copy(src, dst):
        files.append((Path(src), dst))

    def write(dst, text):
        (out / dst).parent.mkdir(parents=True, exist_ok=True)
        (out / dst).write_text(text, encoding="utf-8")
        have.append(dst)

    # 00 finished products
    copy(R / "tale.md", "00-thanh-pham/truyen.md")
    copy(R / "tale.vi.md", "00-thanh-pham/truyen-vi.md")
    copy(up / "video" / name / "video-script.md", "00-thanh-pham/video-script.md")
    copy(up / "video" / name / "video-script.json", "00-thanh-pham/video-script.json")
    copy(up / "video" / name / "cinecheck.md", "00-thanh-pham/cinecheck.md")
    # 01 story architect
    write("01-story-architect/the-gioi.md", rdoc.world_md(w, title))
    write("01-story-architect/dan-y.md", rdoc.outline_md(w, title))
    write("01-story-architect/kich-ban.md", rdoc.script_md(w, title))
    # 02 creative director
    reviews = sorted((R / "reviews").glob("*.json"))
    write("02-creative-director/nhan-xet.md", rdoc.reviews_md(reviews, title))
    # 03 writer (Qwen raw)
    for f in sorted((R / "prose-raw").glob("*.txt")):
        copy(f, f"03-writer-qwen/van-goc/{f.name}")
    # 04 editor (picker + stitcher)
    write("04-editor/chon-ban.md", rdoc.picks_md(R, title))
    write("04-editor/noi-doan.md", rdoc.stitch_md(R, title))
    # 05 visual designer
    write("05-visual-designer/phong-cach-va-shot.md", rdoc.style_md(w, title))
    for f in sorted((up / "storyboard").glob(f"{name}-ch*-storyboard.md")):
        copy(f, f"05-visual-designer/storyboard/{f.name.replace(name + '-', '')}")
    # 06 readers and reports
    for f in sorted((R / "readers").glob("*.md")):
        copy(f, f"06-danh-gia/{f.name}")
    copy(up / "agent-plan" / f"{name}-ket-qua.md", "06-danh-gia/ket-qua.md")
    copy(R / "report.md", "06-danh-gia/bao-cao-pipeline.md")
    vs_json = up / "video" / name / "video-script.json"
    if vs_json.exists():
        from . import production
        production.write(world_dir, json.load(open(vs_json)), out / "07-san-xuat")
        have += [f"07-san-xuat/{f}" for f in ("generations.json", "elements.md", "kling.md", "seedance.md", "dung-phim.csv", "chi-phi.md")]
    # 08 experiment report (HTML, built by `pipeline WORLD reporthtml`) and its eval inputs
    files += [(up / "report" / name / "index.html", "08-bao-cao-thuc-nghiem/bao-cao.html"),
              (R / "eval" / "comparator.json", "08-bao-cao-thuc-nghiem/so-sanh-mu-AB.json"),
              (R / "report_notes.json", "08-bao-cao-thuc-nghiem/nhan-dinh.json")]
    for src, dst in files:
        if src.exists():
            (out / dst).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(src, out / dst)
            have.append(dst)
    rep = (R / "report.md").read_text(encoding="utf-8") if (R / "report.md").exists() else ""
    vj = _j(R / "video" / "video.json") or {}
    lines = [f"# {title}", "", f"Gói kết quả của pipeline CineWeave cho thế giới `{name}` (memory v{v}). Mỗi thư mục là sản phẩm của một vai.", "",
             "| Thư mục | Vai | Có gì |", "|---|---|---|",
             "| 00-thanh-pham | (sản phẩm cuối) | truyen.md (tiếng Anh); truyen-vi.md nếu có (bản dịch tiếng Việt); video-script.md (đọc) và .json (đưa vào công cụ dựng video) |",
             "| 01-story-architect | Story Architect (Claude) | thế giới, dàn ý, kịch bản theo nhịp |",
             "| 02-creative-director | Creative Director (Claude) | nhận xét duyệt dàn ý / kịch bản / hình |",
             f"| 03-writer-qwen | Writer (Qwen 14B + LoRA {writer_of(cfg(R))['author'].split()[-1]}) | văn gốc Qwen từng cảnh, trước khi nối |",
             "| 04-editor | Picker + Stitcher (Claude) | đoạn nào chọn bản nào, viết lại; chỗ nối và sửa dữ kiện |",
             "| 05-visual-designer | Visual Designer (Claude) | phong cách hình, danh sách shot, storyboard từng chương |",
             "| 06-danh-gia | Người đọc độc lập + báo cáo | điểm, lỗi, chi phí |",
             "| 07-san-xuat | Gói sản xuất video AI (code) | Elements và ảnh tham chiếu, các lần sinh ≤15 s, prompt cho Kling 3.0 và Seedance 2.0, danh sách dựng, chi phí |",
             "| 08-bao-cao-thuc-nghiem | Báo cáo thực nghiệm (code + Claude) | bao-cao.html: mọi bước chạy có minh hoạ và phần Eval (mở bằng trình duyệt); kết quả so sánh mù A/B; nhận định |", ""]
    if vj:
        lines += [f"Video: {vj.get('shots')} shot, khoảng {round(vj.get('total_s', 0) / 60)} phút, {vj.get('vo_words')} chữ lời dẫn.", ""]
    lines += ["## Số liệu", "", rep.split("\n", 2)[-1] if rep else "(chưa có báo cáo)"]
    write("README.md", "\n".join(lines) + "\n")
    _put(R / "package.json", {"version": v, "dir": _rel(out), "files": sorted(have)})
    owner.write_text(name)
    return True, f"{len(have)} files -> {_rel(out)}/"


# ---------- driver ----------
def _story_version(world_dir):
    """Memory version as the prose sees it: visual-only commits (cinematic layer, shots) do not make the tale stale."""
    log = Path(world_dir) / ".history" / "log.jsonl"
    if not log.exists():
        return 0
    rows = [json.loads(x) for x in open(log, encoding="utf-8") if x.strip()]
    n = len(rows)
    while n and rows[n - 1].get("role") == "visual_designer":
        n -= 1
    return n


def _fresh(p, v):
    x = _j(p)
    return bool(x) and x.get("version") == v


def _newer(a, b):
    return Path(a).exists() and Path(b).exists() and Path(a).stat().st_mtime >= Path(b).stat().st_mtime


def stages(world_dir, R, v):
    """(name, kind, done, fn): fn runs an auto stage, or prepares the brief / upload of an agent or gpu stage."""
    c = cfg(R)
    rd = R / "readers"
    S = [
        ("world", "agent", _world_ok(world_dir), prep_world),
        ("outline_review", "agent", _approved(R / "reviews" / "outline.json") or _scripted(world_dir), prep_outline_review),
        ("script", "agent", _scripted(world_dir) or (R / "sa_script.proposal.json").exists(), prep_script),
        ("script_review", "agent", _scripted(world_dir) or _approved(R / "reviews" / "script.json"), prep_script_review),
        ("script_commit", "auto", _scripted(world_dir), script_commit),
        ("plan", "auto", _fresh(R / "plan.json", v) and _j(R / "plan.json")["ok"], plan),
    ]
    if c.get("script_read"):
        fresh, r, nfix, need = _sr_state(R, v)
        S += [
            ("script_read", "agent", fresh or nfix >= MAX_SCRIPT_FIX, prep_script_read),
            ("script_fix", "agent", _fix_proposed(R, v), prep_script_fix),
            ("script_fix_review", "agent", _fix_reviewed(R, v), prep_script_fix_review),
            ("script_fix_commit", "auto", not need, script_fix_commit),
        ]
    if c["writer"] == "qwen-beats":
        packed = _fresh(R / "units.json", v)
        S += [
            ("pack", "auto", packed, pack),
            ("write1", "gpu", packed and _written(R, "write1"), None),
            ("pick1", "agent", packed and _picks_done(R, 1), prep_pick1),
            ("pack2", "auto", packed and (R / "pick" / "prefix2.json").exists(), pack2),
            ("write2", "gpu", packed and (_j(R / "pick" / "short2.json") == {} or _written(R, "write2")), None),
            ("pick2", "agent", packed and _picks_done(R, 2), prep_pick2),
            ("collect", "auto", _fresh(R / "collect.json", v), collect),
        ]
    else:
        wrote = _world_ok(world_dir) and all((R / "prose" / f"{sc['id']}.txt").exists() for sc in _scenes(world_dir))
        S += [("write", "agent", wrote, prep_claude_write),
              ("collect", "auto", _fresh(R / "collect.json", v), claude_collect)]
    S += [
        ("check", "auto", _fresh(R / "prose_check.json", v), check),
        ("stitch", "agent", _fresh(R / "stitch.json", v), prep_stitch),
        ("assemble", "auto", _fresh(R / "stitch.json", v) and _newer(R / "tale.md", R / "stitch.json")
         and all(_newer(R / "tale.md", f) for f in (R / "prose").glob("*.txt")), after_stitch),
        ("readers", "agent", (rd / "prose1.md").exists() and (rd / "prose2.md").exists(), prep_readers),
        ("quality", "auto", quality_ok(R), quality),
    ]
    if c.get("compare_with"):
        S += [("eval_ab", "agent", (R / "eval" / "comparator.json").exists() or _eval_merged(R), prep_eval_ab)]
    if c["scope"] in ("storyboard", "video"):
        if _scripted(world_dir) and _vd_chapters(world_dir):
            S += [("vd", "agent", _vd_proposed(world_dir, R), prep_vd),
                  ("vd_review", "agent", _vd_reviewed(world_dir, R), prep_vd_review),
                  ("vd_commit", "auto", False, vd_commit)]
        S += [("visual", "auto", _fresh(R / "visual.json", v) and _j(R / "visual.json")["ok"], visual_gate),
              ("storyboard", "auto", _fresh(R / "storyboard.json", v), storyboard)]
    if c["scope"] == "video" and _scripted(world_dir):
        from . import cine
        vo = R / "video" / "voiceover.json"
        cine_files = sorted((Path(world_dir) / "visual").glob("*.json"))
        S += [("cine_vd", "agent", _cine_proposed(world_dir, R), prep_cine_vd),
              ("cine_review", "agent", _cine_reviewed(world_dir, R), prep_cine_review),
              ("cine_commit", "auto", cine.complete(world_dir), cine_commit),
              ("voiceover", "agent", vo.exists() and _newer(vo, R / "stitch.json") and not vocheck(world_dir), prep_voiceover),
              ("video", "auto", (_newer(R / "video" / "video.json", vo) and all(_newer(R / "video" / "video.json", f) for f in cine_files))
               if vo.exists() else False, video)]
    last = [rd / "prose1.md", rd / "prose2.md"] + ([R / "video" / "video.json"] if c["scope"] == "video" else [])
    html = ROOT / "upload-g4" / "report" / Path(world_dir).name / "index.html"
    S += [("report", "auto", all(_newer(R / "report.md", x) for x in last), report),
          ("reporthtml", "auto", _newer(html, R / "report.md")
           and (not (R / "report_notes.json").exists() or _newer(html, R / "report_notes.json")), reporthtml),
          ("package", "auto", _fresh(R / "package.json", v) and _newer(R / "package.json", R / "report.md"), package)]
    return S


def _how(name, kind, R, world_dir, prepared):
    if kind == "gpu":
        return (f"GPU run: follow upload-g4/pipeline/{Path(world_dir).name}/HUONG-DAN-{name}.md, "
                f"then put {name}_out.jsonl in {_rel(R)}/")
    if prepared:
        ps = prepared if isinstance(prepared, list) else [prepared]
        model = ("default model, fresh agents that saw nothing else" if name in ("readers", "script_read")
                 else "model sonnet" if name in SONNET_STAGES else "default model")
        return f"run one agent per brief ({model}), then `pipeline WORLD spend ROLE TOKENS`: " + ", ".join(_rel(p) for p in ps)
    return "python3 memory.py pipeline WORLD run (prepares the brief)"


def status(world_dir):
    R = run_dir(world_dir)
    v = _story_version(world_dir) if _world_ok(world_dir) else 0
    c = cfg(R)
    out = [f"pipeline {Path(world_dir).name}: memory v{v}, writer {c['writer']}, run folder {_rel(R)}",
           f"Claude tokens spent: {spent(R):,} of {c['budget_tokens']:,}"]
    nxt = None
    for name, kind, done, _ in stages(world_dir, R, v):
        out.append(f"  [{'x' if done else ' '}] {name:<15} {kind}")
        if not done and not nxt:
            nxt = (name, kind)
    if nxt:
        pre = BRIEF_OF.get(nxt[0])
        briefs = sorted((R / "briefs").glob(f"{pre}*.md")) if pre else []
        out.append(f"next: {nxt[0]} ({nxt[1]}): {_how(nxt[0], nxt[1], R, world_dir, briefs)}")
    else:
        out.append("all stages done")
    if spent(R) > c["budget_tokens"]:
        out.append("OVER BUDGET: stop and ask the user before any further agent stage")
    return "\n".join(out)


def run(world_dir):
    R = run_dir(world_dir)
    R.mkdir(parents=True, exist_ok=True)
    log = []
    for _ in range(30):                       # a stage can unlock the next (e.g. a commit changes the version)
        v = _story_version(world_dir) if _world_ok(world_dir) else 0
        st = next(((n, k, fn) for n, k, d, fn in stages(world_dir, R, v) if not d), None)
        if not st:
            break
        name, kind, fn = st
        if kind == "auto":
            t0 = time.time()
            ok, msg = fn(world_dir, R, v)
            tracing.log_stage(world_dir, name, kind, ok, msg, t0, time.time())
            log.append(f"{name}: {msg}")
            if not ok:
                log.append(f"STOP at {name}")
                break
            continue
        t0 = time.time()
        prepared = fn(world_dir, R, v) if fn else None
        how = _how(name, kind, R, world_dir, prepared)
        tracing.log_stage(world_dir, name, kind, True, f"handoff to {kind}: {how}", t0, time.time())
        log.append(f"STOP at {name} ({kind}): {how}")
        break
    return "\n".join(log) if log else "nothing to do"


def spend(world_dir, role, tokens):
    R = run_dir(world_dir)
    R.mkdir(parents=True, exist_ok=True)
    with open(R / "spend.jsonl", "a") as f:
        f.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M"), "role": role, "tokens": int(tokens)}) + "\n")
    tracing.log_spend(world_dir, role, tokens)
    c = cfg(R)
    return f"spent {spent(R):,} of {c['budget_tokens']:,} Claude tokens" + (" — OVER BUDGET, ask the user" if spent(R) > c["budget_tokens"] else "")
