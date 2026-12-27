"""Fill Langfuse with every log of a finished run that can be recovered (standard library only).

Run observability/replay_run.py first, then (LANGFUSE_* variables set):

    python observability/push_full_logs.py run    runs/pipe-elder-thirty
    python observability/push_full_logs.py fill   runs/pipe-elder-thirty
    python observability/push_full_logs.py tools  runs/pipe-elder-thirty
    python observability/push_full_logs.py toollog runs/pipe-elder-thirty <folder with calls.jsonl and tasks.json>
    python observability/push_full_logs.py claude <session.jsonl> [--until ISO_TIME] [--dry OUT.json]

run     full prompts and outputs on the replayed calls, tool results the agents recorded, memory commits,
        writer inputs/settings, Prompts, Datasets + a dataset run, Score configs.
fill    inputs/outputs of stages, evaluators and phases that the live tracing leaves empty. Run it last.
tools   RE-RUNS the memory.py commands the agents were told to use, on a temporary copy, and logs each one.
        These are new executions, tagged "rerun"; they are not the agents' original tool calls.
toollog the agents' ORIGINAL tool calls, exported from the machine that ran the pipeline. Run it after "run":
        it replaces the reconstructed times, models and prompts with the logged ones.
claude  imports a Claude Code transcript: user prompts, model calls with token usage and cost, real tool
        calls with input and output, and subagents. Personal paths, e-mails and secrets are masked.

Ids are stable, so "run", "toollog" and "claude" update instead of duplicating.
"""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from base64 import b64encode
from collections import Counter
from pathlib import Path

from cineweave.core import paths  # noqa: E402

ROOT = paths.DATA_ROOT
from cineweave.core import tracing
from cineweave.core.tracing import Batch, new_id  # noqa: E402

tracing.TIMEOUT = 60
CAP = 200_000


def rd(p):
    return p.read_text(encoding="utf-8", errors="replace")


def jsonl(p):
    return [json.loads(x) for x in rd(p).splitlines() if x.strip()]


def private(x):
    """Mask home-folder names and personal claude.ai links in anything that is sent."""
    if isinstance(x, dict):
        return {k: private(v) for k, v in x.items()}
    if isinstance(x, list):
        return [private(v) for v in x]
    if isinstance(x, str):
        x = re.sub(r"/Users/(?!\.)[\w.-]+", "/Users/user", x)
        return re.sub(r"https://claude\.ai/artifact/[A-Za-z0-9]{8,}", "<link>", x)
    return x


def api(method, path, body=None):
    body = private(body)
    host = os.environ.get("LANGFUSE_HOST", "http://localhost:3300").rstrip("/")
    auth = b64encode(f"{os.environ['LANGFUSE_PUBLIC_KEY']}:{os.environ['LANGFUSE_SECRET_KEY']}".encode()).decode()
    req = urllib.request.Request(host + "/api/public/" + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", "Authorization": "Basic " + auth})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        if method == "GET" and e.code == 404:
            return None
        raise RuntimeError(f"{method} {path}: {e.code} {e.read()[:300]}") from None


def send(b, what):
    n, errors = len(b.events), []
    for i in range(0, n, 20):
        for attempt in range(4):  # a tunnel may drop; ids are stable, so sending a chunk again is safe
            ok, errs = tracing._post({"batch": private(b.events[i:i + 20])})
            if ok:
                break
            time.sleep(5)
        errors += errs
        if not ok:
            print(f"{what}: stopped at event {i} of {n}, server unreachable")
            break
    print(f"{what}: {n} events, {len(errors)} errors")
    for e in errors[:5]:
        print("   ", str(e)[:400])
    return not errors


def update(b, kind, id, trace_id, **kw):
    b._add(f"{kind}-update", {"id": id, "traceId": trace_id, **{k: v for k, v in kw.items() if v is not None}})


def git_sha():
    p = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    return p.stdout.strip() or None


# ---- run -----------------------------------------------------------------------

CH = (1, 2, 3)
REVIEWS = {  # (role, nth call) -> review files that call wrote
    ("cd_outline", 0): ["reviews/outline.r1.json"], ("cd_outline", 1): ["reviews/outline.json"],
    ("cd_script", 0): ["reviews/script.r1.json"], ("cd_script", 1): ["reviews/script.json"],
    ("cd_script_fix", 0): ["script_read/review_r1.round1.json"], ("cd_script_fix", 1): ["script_read/review_r1.json"],
    ("cd_script_fix", 2): ["script_read/review_r2.round1.json"], ("cd_script_fix", 3): ["script_read/review_r2.json"],
    ("cd_vd", 0): [f"reviews/vd_ch{n}.round1.json" for n in CH], ("cd_vd", 1): [f"reviews/vd_ch{n}.json" for n in CH],
    ("cine_cd", 0): ["reviews/cine_ch1.json", "reviews/cine_ch2.json", "reviews/cine_ch3.round1.json"],
    ("cine_cd", 1): ["reviews/cine_ch3.json"],
}
FIX = "script_read/fix_r%d.%s"
OUTPUTS = {
    "sa_script": [["sa_script.r0.proposal.json"]],
    # call 1 answered the script review; calls 2-7 are the two script-read fix rounds
    "sa_script_fix": [["sa_script.proposal.json"], [FIX % (1, "notes.md")], [FIX % (1, "proposal.json")],
                      [FIX % (1, "proposal.json")], [FIX % (2, "notes.md")], [FIX % (2, "proposal.json")],
                      [FIX % (2, "proposal.json")]],
    "script_reader": [["script_read/read_r1.json"], ["script_read/read_r2.json"]],
    "pick1": [[f"pick/pick1_ch{n}.json" for n in CH]],
    "stitch": [["stitch.json"]],
    "eval_comparator": [["eval/comparator.json"]],
    "reader1": [["readers/prose1.md"]], "reader2": [["readers/prose2.md"]],
    "vd": [[f"vd_ch{n}.r0.proposal.json"] for n in CH],
    "vd_revise": [[f"vd_ch{n}.proposal.json"] for n in CH],
    "cine_vd": [["cine/cine_ch1.proposal.json"], ["cine/cine_ch2.proposal.json"], ["cine/cine_ch3.r0.proposal.json"]],
    "cine_vd_revise": [["cine/cine_ch3.proposal.json"]],
    "voiceover": [["video/vo_answer.json"]],
}
# calls whose brief was not saved: show the saved document the call had to answer
ANSWERS = {("sa_script_fix", 0): "reviews/script.r1.json",
           **{("vd_revise", n - 1): f"reviews/vd_ch{n}.round1.json" for n in CH}}
COMMIT_PHASE = [(3, "2 Script"), (3, "3 Script read & fix"), (3, "3 Script read & fix"),
                *[(7, "7 Storyboard (VD <-> CD)")] * 3, *[(8, "8 Cinematic layer")] * 3]


def files_text(R, rels):
    parts = [(r, rd(R / r)) for r in rels if (R / r).exists()]
    if not parts:
        return None
    if len(parts) == 1:
        return parts[0][1][:CAP]
    return "\n\n".join(f"===== {r} =====\n{t}" for r, t in parts)[:CAP]


def put_prompts(R, world):
    """Every brief and skill as a Langfuse prompt; returns {brief stem: (name, version)}."""
    out = {}
    docs = [(f"{world}/{p.stem}", rd(p), ["cineweave", "brief"], {"file": f"briefs/{p.name}"})
            for p in sorted((R / "briefs").glob("*.md"))]
    docs += [(f"skill/{p.parent.name}", rd(p), ["cineweave", "skill"], {"file": f"skills/{p.parent.name}/SKILL.md"})
             for p in sorted((ROOT / "skills").glob("*/SKILL.md"))]
    new = 0
    for name, body, tags, config in docs:
        old = api("GET", "v2/prompts/" + urllib.parse.quote(name, safe=""))
        if not old or old.get("prompt") != private(body):
            old = api("POST", "v2/prompts", {"type": "text", "name": name, "prompt": body, "tags": tags,
                                             "labels": ["production"], "config": config})
            new += 1
        out[name.split("/", 1)[1]] = (name, old["version"])
    print(f"prompts: {len(docs)} ({new} new versions)")
    return out


def put_score_configs():
    have = {c["name"] for c in api("GET", "score-configs?limit=100")["data"]}
    pct = {"minValue": 0, "maxValue": 100}
    yes = {"minValue": 0, "maxValue": 1}
    want = {
        "reader_score_10": ({"minValue": 0, "maxValue": 10}, "Cold reader's overall score, target 6.5"),
        "reader_voice_5": ({"minValue": 0, "maxValue": 5}, "Cold reader's score for voice"),
        "cd_decision_approve": (yes, "Creative Director approved (1) or asked for a revision (0)"),
        "cd_change_requests": ({"minValue": 0}, "Number of changes the Creative Director asked for"),
        "ab_win": (yes, "This run won the blind A/B comparison"),
        "picker_problems": ({"minValue": 0}, "Problems the picker listed in the chosen draft"),
        "picker_redo": (yes, "The picker asked for the unit to be written again"),
        "missing_beats": ({"minValue": 0}, "Planned beats missing from the chosen draft"),
        "draft_picked": (yes, "The picker chose this draft"),
        "budget_used_pct": (pct, "Claude tokens used, as a share of the budget"),
        "cine_coverage_min_pct": (pct, "Lowest cinematic checklist coverage"),
        "schema_errors": ({"minValue": 0}, "memory.py schema"),
        "logic_errors": ({"minValue": 0}, "memory.py check"),
    }
    for name, (rng, desc) in want.items():
        if name not in have:
            api("POST", "score-configs", {"name": name, "dataType": "NUMERIC", "description": desc, **rng})
    print(f"score configs: {len(want)}")


def put_dataset(name, desc, items, meta):
    api("POST", "v2/datasets", {"name": name, "description": desc, "metadata": meta})
    for it in items:
        api("POST", "dataset-items", {"datasetName": name, **it})
    print(f"dataset {name}: {len(items)} items")


def push_run(R):
    from cineweave.observability import replay_run as rr
    R = Path(R).resolve()
    world = R.name.replace("pipe-", "")
    W = ROOT / "worlds" / world
    cfg = json.loads(rd(R / "config.json"))
    ledger = jsonl(R / "spend.jsonl")
    tid = new_id("pipeline", world)
    prompts = put_prompts(R, world)
    put_score_configs()

    b = Batch()
    sha = git_sha()
    b._add("trace-create", {"id": tid, "release": sha, "version": "v5-unit", "input": rd(R / "wish.md"),
                            "output": rd(R / "tale.md")[:CAP]})
    seen = Counter()
    snapshot = "\n\n".join(f"===== {p.relative_to(W / '.history/v1').as_posix()} =====\n{rd(p)}"
                           for p in sorted((W / ".history/v1").rglob("*.json")))
    for i, e in enumerate(ledger):
        role, k = e["role"], seen[e["role"]]
        seen[role] += 1
        gid = new_id("call", world, i)
        meta = {"role": role, "agent": rr.agent_name(role), "call_index": i, "tokens_source": "spend.jsonl (total only)"}
        brief = rr.IO.get(role, (None,))[0]
        if brief:
            brief = brief.format(n=k + 1)
        inp, link = None, {}
        if (role, k) in ANSWERS:
            inp = rd(R / ANSWERS[role, k])
            meta["input_source"] = ANSWERS[role, k] + " (the review this call answered; its own prompt was not saved)"
        elif brief and (R / brief).exists():
            inp = [{"role": "user", "content": rd(R / brief)}]
            meta["input_source"] = brief
            if Path(brief).stem in prompts:
                n, v = prompts[Path(brief).stem]
                link = {"promptName": n, "promptVersion": v}
        else:
            meta["input_source"] = "not saved in the run folder"
        rels = REVIEWS.get((role, k)) or (OUTPUTS.get(role, [])[k:k + 1] or [None])[0]
        if rels:
            out = files_text(R, rels)
            meta["output_source"] = rels
        elif role in ("sa_world", "sa_outline_fix"):
            out = snapshot[:CAP]
            meta["output_source"] = "worlds/%s/.history/v1 (the world as it stood after the outline fix)" % world
        else:
            out = None
        update(b, "generation", gid, tid, input=inp, output=out, metadata=meta, **link)

        # tool results the reviewing agent wrote into its own review file
        end = rr.ts(e["at"])
        for rel in REVIEWS.get((role, k), []):
            d = json.loads(rd(R / rel))
            for tool, result in (d.get("checks") or {}).items():
                if tool == "notes":
                    continue
                cmd = "memory.py check" if "memory.py check" in result else \
                    {"apply": "memory.py apply", "lint": "memory.py pipeline cinelint"}.get(tool, tool)
                b.span(tid, f"review check: {cmd}", end - dt.timedelta(seconds=20), end, parent=gid,
                       id=new_id("recorded-tool", world, i, rel, tool),
                       input={"command": cmd, "task_id": d.get("task_id")}, output=result,
                       metadata={"kind": "recorded_result", "evidence": f"{rel} checks.{tool}",
                                 "timing": "approximate: the review stores the result, not the time"})

    for n, c in enumerate(jsonl(W / ".history/log.jsonl")):
        at = dt.datetime.fromisoformat(c["at"]).astimezone()
        b.span(tid, f"memory commit v{c['version']}", at, at + dt.timedelta(seconds=1),
               parent=new_id("phase", world, COMMIT_PHASE[n][1]) if n < len(COMMIT_PHASE) else None,
               id=new_id("commit", world, c["version"]), input={"task_id": c["task_id"], "role": c["role"]}, output=c,
               metadata={"kind": "recorded_result", "evidence": "worlds/%s/.history/log.jsonl (exact time)" % world})

    # writer units: input card, settings, which draft was picked
    jobs = {d["id"]: d for d in jsonl(R / "write1_in.jsonl")}
    drafts = jsonl(R / "write1_out.jsonl")
    for d in drafts:
        j, u = jobs[d["id"]], new_id("writer", world, d["id"])
        update(b, "generation", new_id("draft", world, d["id"], d["k"]), u, input=j["card"], output=d["text"],
               modelParameters={"temperature": j["temperature"], "n": j["n"], "length_words": j["length"],
                                "lora": cfg["lora"]},
               metadata={"eos": d.get("eos"), "words": len(d["text"].split()), "draft": d["k"],
                         "tokens": "not logged by the notebook"})
    for uid, j in jobs.items():
        b._add("trace-create", {"id": new_id("writer", world, uid), "input": j["card"], "release": sha,
                                "version": cfg["lora"]})
    for scene, d in json.loads(rd(R / "prose_check.json"))["scenes"].items():
        for key in ("words", "repetition", "modern_words"):
            b.score(tid, f"prose_{key}_{scene}", d[key], comment="prose_check.json")
    ok = send(b, "run")

    H = ROOT / "data/rehearsal-morris"
    ref = {d["id"]: d["text"] for d in jsonl(H / "heldout_reference.jsonl")}
    put_dataset("morris-heldout", "Held-out scene cards with William Morris's own passage as the reference",
                [{"id": new_id("ds", "heldout", d["id"]), "input": d["input"], "expectedOutput": ref.get(d["id"]),
                  "metadata": {"id": d["id"]}} for d in jsonl(H / "heldout_cards.jsonl")],
                {"source": "data/rehearsal-morris/heldout_*.jsonl"})
    ds = f"{world}-writer-units"
    put_dataset(ds, "One scene card per writer unit (no reference text: the picker judges the drafts)",
                [{"id": new_id("ds", world, u), "input": j["card"], "metadata": {"unit": u, "length": j["length"]}}
                 for u, j in jobs.items()], {"source": "write1_in.jsonl"})
    for u in jobs:
        api("POST", "dataset-run-items", {"runName": "qwen3-14b-lora-v5-unit", "datasetItemId": new_id("ds", world, u),
                                          "traceId": new_id("writer", world, u),
                                          "runDescription": "write1: 8 drafts per unit, then the picker"})
    print(f"dataset run: {len(jobs)} items linked to writer traces")
    return ok


# ---- fill ----------------------------------------------------------------------

EVAL_CMD = {"schema": "memory.py schema {w}", "logic+hard_rules": "memory.py check {w}",
            "cinematic_coverage": "memory.py pipeline {w} cinecheck",
            "storyboard(sbcheck)": "read {r}/storyboard.json", "beat_coverage": "read {r}/visual.json"}


def push_fill(R):
    """Inputs and outputs that tracing.py and live_eval.py leave empty, derived from what was logged."""
    world = Path(R).name.replace("pipe-", "")
    ctx = {"w": f"worlds/{world}", "r": f"runs/pipe-{world}"}
    b = Batch()
    for tr in tracing.api_all("/api/public/traces", sessionId=world):
        kind = tr["name"].split(":")[0]
        if kind not in ("pipeline", "pipeline.run", "eval", "tools"):
            continue
        obs = sorted(tracing.api_all("/api/public/observations", traceId=tr["id"]), key=lambda o: o["startTime"])
        if kind == "pipeline.run":
            b._add("trace-create", {"id": tr["id"], "input": {"command": "memory.py pipeline {w} run".format(**ctx)},
                                    "output": {o["name"][6:]: o["output"] for o in obs}})
        elif kind == "eval":
            b._add("trace-create", {"id": tr["id"],
                                    "input": {"command": "observability/live_eval.py {w} {r}".format(**ctx)}})
        for o in obs:
            if o["type"] != "SPAN":
                continue
            head, _, rest = o["name"].partition(":")
            kids = [k for k in obs if k["parentObservationId"] == o["id"]]
            if head == "stage":
                update(b, "span", o["id"], tr["id"], input={"stage": rest, **ctx})
            elif head == "evaluator":
                update(b, "span", o["id"], tr["id"], input={"command": EVAL_CMD[rest].format(**ctx)})
            elif head == "write1":
                update(b, "span", o["id"], tr["id"], input={"file": "{r}/write1_in.jsonl".format(**ctx), "units": 50},
                       output={"file": "{r}/write1_out.jsonl".format(**ctx), "drafts": 400})
            elif kids:
                calls = [k["name"] for k in kids if k["type"] == "GENERATION"] or [k["name"] for k in kids]
                update(b, "span", o["id"], tr["id"], input={"steps": calls},
                       output={"steps_done": len(calls), "errors": sum(k["level"] == "ERROR" for k in kids)})
    return send(b, "fill")


# ---- tools ---------------------------------------------------------------------

def push_tools(R):
    R = Path(R).resolve()
    world = R.name.replace("pipe-", "")
    tmp = Path(tempfile.mkdtemp(prefix="cineweave-tools-"))
    # The copy below holds only the forwarding stubs of authormem/ and scripts/; the real code is the installed
    # package, so child processes started in the copy must still find it.
    src = str(paths.REPO / "src")
    os.environ["PYTHONPATH"] = os.pathsep.join(x for x in (src, os.environ.get("PYTHONPATH", "")) if x)
    try:
        for d in ("authormem", "schema", "worlds", "runs", "scripts"):
            shutil.copytree(ROOT / d, tmp / d, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(ROOT / "memory.py", tmp)
        w, r = f"worlds/{world}", f"runs/{R.name}"
        log = jsonl(tmp / w / ".history/log.jsonl")
        for v in range(1, len(log) + 1):  # the memory as it stood before commit v
            shutil.copytree(tmp / w / f".history/v{v}", tmp / f"worlds/before-v{v}")
            h = tmp / f"worlds/before-v{v}/.history"
            h.mkdir()
            (h / "log.jsonl").write_text("".join(json.dumps(x) + "\n" for x in log[:v - 1]), encoding="utf-8")
        scenes = [s["id"] for n in CH for s in json.loads(rd(tmp / w / f"journey/stage-0{n}.json"))["scenes"]]

        def ap(v, f):
            return ["apply", f"worlds/before-v{v}", f"{r}/{f}"]
        pl = ["pipeline", w]
        plan = [
            ("Story Architect", [["schema", w], ["check", w], ["parts", w]]
             + [["card", w, s, "--format", "train", "--lang", "en", "--narration", "third", "--allow-draft",
                 "--length", "900"] for s in scenes]
             + [ap(1, "sa_script.proposal.json"), ap(2, FIX % (1, "proposal.json")), ap(3, FIX % (2, "proposal.json"))]),
            ("Visual Designer", [["view", w, "visual", s] for s in scenes]
             + [ap(3 + n, f"vd_ch{n}.proposal.json") for n in CH]
             + [pl + ["cinelint", str(n), f"{r}/cine/cine_ch{n}.proposal.json"] for n in CH]
             + [ap(6 + n, f"cine/cine_ch{n}.proposal.json") for n in CH]),
            ("Creative Director", [["view", w, "story", str(n)] for n in CH] + [["sbcheck", w, str(n)] for n in CH]),
            ("Voice-over Writer", [pl + ["vocheck"]]),
            ("Orchestrator", [pl + ["status"], pl + ["cinecheck"]]),
        ]
        env = {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
        for k in [k for k in env if k.startswith("LANGFUSE_")]:
            del env[k]  # this script logs the calls; the child must not log them again
        b, t0, bad, total = Batch(), time.time(), 0, 0
        tid = new_id("tools", world, t0)
        for agent, cmds in plan:
            pid, a0 = new_id(tid, agent), time.time()
            for c in cmds:
                s = time.time()
                p = subprocess.run([sys.executable, "memory.py", *c], cwd=tmp, env=env, capture_output=True,
                                   text=True, encoding="utf-8")
                total += 1
                bad += p.returncode != 0
                name = c[2] if c[0] == "pipeline" else c[0]
                b.span(tid, f"tool:memory.py {name}", s, time.time(), parent=pid,
                       input={"command": "python memory.py " + " ".join(c)},
                       output=(p.stdout + p.stderr).replace(str(tmp), "<copy>")[:CAP],
                       level="DEFAULT" if p.returncode == 0 else "ERROR",
                       metadata={"kind": "tool_call", "exit_code": p.returncode, "rerun": True})
                if p.returncode:
                    print("  exit", p.returncode, " ".join(c), (p.stdout + p.stderr)[-200:])
            b.span(tid, f"agent tools: {agent}", a0, time.time(), id=pid, metadata={"tool_calls": len(cmds)})
        b.trace(tid, f"tools:{world}", start=t0, sessionId=world, userId="group2", release=git_sha(),
                tags=["cineweave", "tool-calls", "rerun"], input={"tool_calls": total},
                output={"ok": total - bad, "failed": bad},
                metadata={"note": "The commands named in the agents' briefs, executed again on a copy. "
                                  "Not the agents' original calls."})
        return send(b, f"tools ({total} calls, {bad} failed)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---- toollog -------------------------------------------------------------------

def push_toollog(R, folder):
    from cineweave.observability import replay_run as rr
    R, folder = Path(R).resolve(), Path(folder)
    world = R.name.replace("pipe-", "")
    tid = new_id("pipeline", world)
    tasks = json.loads(rd(folder / "tasks.json"))["tasks_list"]
    calls = jsonl(folder / "calls.jsonl")
    ledger = jsonl(R / "spend.jsonl")
    phase_of = {r: name for name, roles in rr.PHASES for r in roles}
    b, spans, cost_sum = Batch(), {}, 0.0

    # the full prompt of each task is in the orchestrator's Agent / SendMessage call
    sent = {}
    for c in calls:
        if c["tool"] == "Agent":
            sent.setdefault(re.search(r"agentId: (\w+)", c["result"]).group(1), []).append((c["at"], c["input"]["prompt"]))
        elif c["tool"] == "SendMessage":
            sent.setdefault(c["input"]["to"], []).append((c["at"], c["input"]["message"]))
    nth, done = Counter(), Counter()
    for t in sorted(tasks, key=lambda t: (t["start"], t.get("spend_n") or 0)):
        aid, i = t["agent_id"], t.get("spend_n")
        role = t.get("role") or t["role_guess"]
        msg = sorted(sent[aid])[nth[aid]][1]
        nth[aid] += 1
        mine = [c for c in calls if c["agent_id"] == aid and t["start"] <= c["at"] <= t["end"]]
        assert len(mine) == t["tool_uses"], (role, len(mine), t["tool_uses"])
        s, e = when(t["start"]), when(t["end"])
        model = "claude-sonnet" if t["model"] == "sonnet" else t["model"]
        inp = [{"role": "user", "content": msg}]
        link, m = {}, re.search(r"briefs/(\w+)\.md", msg)
        if m and (R / "briefs" / (m.group(1) + ".md")).exists():
            inp.append({"role": "user", "content": rd(R / "briefs" / (m.group(1) + ".md"))})
            link = {"promptName": f"{world}/{m.group(1)}", "promptVersion": 1}
        else:  # a brief that was not kept in the run folder: take it from the agent's own Read
            inp += [{"role": "user", "content": c["result"]} for c in mine
                    if c["tool"] == "Read" and c["input"].get("file_path", "").endswith("/brief.md")]
        report = next((c["input"]["message"] for c in mine if c["tool"] == "SubagentHandback"), "")
        if role in ("vd", "cine_vd", "vd_revise"):  # these ran in parallel: take the chapter from the agent
            k = int(re.search(r"ch(\d)", t["description"]).group(1)) - 1
        elif i is not None:
            k = sum(x["role"] == role for x in ledger[:i])
        rels = REVIEWS.get((role, k)) or (OUTPUTS.get(role, [])[k:k + 1] or [None])[0]
        arts = files_text(R, rels) if rels else None
        out = report + (f"\n\n===== files written: {', '.join(rels)} =====\n{arts}" if arts else "")
        u = t["usage"]
        p = PRICE["claude-sonnet-5-5" if model == "claude-sonnet" else model]
        ci = (u["input_tokens"] * p[0] + u["cache_creation_input_tokens"] * p[1]
              + u["cache_read_input_tokens"] * p[3]) / 1e6
        co = u["output_tokens"] * p[4] / 1e6
        cost_sum += ci + co
        body = dict(startTime=tracing.iso(s), endTime=tracing.iso(e), model=model, input=inp, output=out[:CAP],
                    usage={"total": t.get("spend_tokens"), "unit": "TOKENS", "inputCost": ci, "outputCost": co,
                           "totalCost": ci + co},
                    metadata={"role": role, "agent": rr.agent_name(role), "call_index": i, "agent_id": aid,
                              "task": t["task"], "tool_calls": t["tool_uses"], "tools": t["tools"],
                              "billed_tokens": u, "timing": "logged", "output_source": rels,
                              # Langfuse merges metadata, so the replay's guesses must be overwritten
                              "artifact": ", ".join(rels or []), "brief": f"briefs/{m.group(1)}.md" if link else "",
                              "input_source": "orchestrator's Agent/SendMessage call" + (" + brief" if link else ""),
                              "tokens_note": "total = spend.jsonl (context size); billed_tokens counts every request",
                              "cost_note": "estimate at list prices; cache writes priced at the 5-minute rate"
                                           + ("; 'sonnet' priced as Sonnet 5.5" if model == "claude-sonnet" else "")},
                    **link)
        pid = new_id("phase", world, phase_of[role])
        if i is None:
            gid = new_id("call", world, "extra", aid, t["task"])
            body["usage"].pop("total")
            b._add("generation-create", {"id": gid, "traceId": tid, "parentObservationId": pid,
                                         "name": f"{rr.agent_name(role)} · {role} (follow-up, not in spend.jsonl)", **body})
        else:
            assert ledger[i]["role"] == role and ledger[i]["tokens"] == t["spend_tokens"], (i, role)
            gid = new_id("call", world, i)
            update(b, "generation", gid, tid, **body)
        a, z = spans.get(pid, (s, e))
        spans[pid] = (min(a, s), max(z, e))
        for c in mine:
            log_call(b, tid, c, gid, (world, aid, done[aid]))
            done[aid] += 1
    for pid, (s, e) in spans.items():
        update(b, "span", pid, tid, startTime=tracing.iso(s), endTime=tracing.iso(e))

    b._add("trace-create", {"id": tid, "metadata": {
        "timing": "agent and tool times are logged; only the Qwen draft times are spread over the Colab window"}})

    orch = [c for c in calls if c["actor"] == "orchestrator"]
    oid = new_id("orchestrator", world)
    b.trace(oid, f"orchestrator:{world}", start=when(orch[0]["at"]), sessionId=world, userId="group2",
            tags=["cineweave", "orchestrator", "tool-calls"], input=orch[0]["input"],
            output={"tool_calls": len(orch), "errors": sum(c["is_error"] for c in orch)},
            metadata={"note": "The main Claude Code session that started the agents and ran the code stages. "
                              f"The agents' own tool calls are in pipeline:{world}."})
    for n, c in enumerate(orch):
        log_call(b, oid, c, None, (world, "main", n))
    print(f"{len(tasks)} tasks, {sum(done.values())} agent + {len(orch)} orchestrator tool calls, cost ${cost_sum:.2f}")
    return send(b, "toollog")


def log_call(b, tid, c, parent, key):
    b.span(tid, f"tool:{c['tool']}", when(c["at"]), when(c["end"]), parent=parent, id=new_id("toollog", *key),
           input=c["input"], output=c["result"][:CAP], level="ERROR" if c["is_error"] else "DEFAULT",
           metadata={"kind": "tool_call", "source": "original run log", "agent_id": c["agent_id"], "ms": c["ms"]})


# ---- claude --------------------------------------------------------------------

PRICE = {  # USD per million tokens: input, cache write 5m, cache write 1h, cache read, output (Anthropic price list)
    "claude-opus-5-5": (4, 5, 8, 0.20, 20), "claude-sonnet-5-5": (2, 2.5, 4, 0.10, 10),
    "claude-haiku-5-5": (0.10, 0.125, 0.20, 0.01, 0.50),
}
MASKS = [
    (r"<system-reminder>.*?</system-reminder>", ""),
    (r"[\w.+-]+@(?!cineweave\.local)[\w-]+\.[\w.-]+", "<email>"),
    (r"\b(?:gh[opsu]_|github_pat_|sk-ant-|AIza|hf_|xox[bp]-|AKIA)[\w*-]{6,}", "<secret>"),
    (r"(?i)\b(bearer|authorization:?\s*basic)\s+[\w.=+/-]{12,}", r"\1 <secret>"),
    (r"\b[A-Z0-9]{4}-[A-Z0-9]{4}\b(?!-)", "<code>"),
    (r"(?i)(?:[a-z]:|/[a-z])[\\/]+users[\\/]+[^\\/\s\"']+", "~"),
    (r"(?i)(?:[a-z]:|/[a-z])[\\/]+_PARA[\\/]+Claude", "<workspace>"),
]


def clean(x, cap=CAP):
    if isinstance(x, dict):
        return {k: clean(v, cap) for k, v in x.items()}
    if isinstance(x, list):
        return [clean(v, cap) for v in x]
    if isinstance(x, str):
        for pat, rep in MASKS:
            x = re.sub(pat, rep, x, flags=re.S)
        return x[:cap]
    return x


def blocks(content):
    """Text of a message or tool result; pictures become a marker."""
    if isinstance(content, str):
        return content
    return "\n".join(c.get("text", "") if c.get("type") == "text" else f"[{c.get('type')}]" for c in content or [])


def when(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def emit(b, tid, rows, parent, subs, stats):
    """Generations and tool spans for a list of transcript rows. Returns the last text Claude wrote."""
    results = {c["tool_use_id"]: (r, c) for r in rows if r["type"] == "user" and isinstance(r["message"]["content"], list)
               for c in r["message"]["content"] if c.get("type") == "tool_result"}
    msgs, order, prev, pending, last = {}, [], when(rows[0]["timestamp"]), None, None
    for r in rows:
        if r["type"] == "user":
            t = blocks([{"type": "text", "text": blocks(c.get("content"))} if c.get("type") == "tool_result" else c
                        for c in r["message"]["content"]] if isinstance(r["message"]["content"], list)
                       else r["message"]["content"])
            pending = (pending + "\n" if pending else "") + t
            prev = when(r["timestamp"])
            continue
        mid = r["message"]["id"]
        if mid not in msgs:
            msgs[mid] = {"start": prev, "input": pending, "rows": []}
            order.append(mid)
            pending = None
        msgs[mid]["rows"].append(r)
    for mid in order:
        m = msgs[mid]
        head = m["rows"][-1]["message"]
        if head.get("model") == "<synthetic>":
            continue
        content = [c for r in m["rows"] for c in r["message"]["content"]]
        end = max(when(r["timestamp"]) for r in m["rows"])
        text = "\n".join(c["text"] for c in content if c["type"] == "text")
        calls = [c for c in content if c["type"] == "tool_use"]
        last = text or last
        u = head["usage"]
        cw = u.get("cache_creation") or {}
        w1, w5 = cw.get("ephemeral_1h_input_tokens", 0), cw.get("ephemeral_5m_input_tokens", 0)
        usage = {"input": u["input_tokens"], "input_cache_write": w1 + w5,
                 "input_cache_read": u.get("cache_read_input_tokens", 0), "output": u["output_tokens"]}
        usage["total"] = sum(usage.values())
        # Langfuse v2 only knows input/output/total, so cache tokens count as input; the split goes to metadata
        use = {"input": usage["total"] - usage["output"], "output": usage["output"], "total": usage["total"],
               "unit": "TOKENS"}
        p = next((v for k, v in PRICE.items() if head["model"].startswith(k)), None)
        if p:
            cost = {"input": usage["input"] * p[0] / 1e6, "input_cache_write": (w5 * p[1] + w1 * p[2]) / 1e6,
                    "input_cache_read": usage["input_cache_read"] * p[3] / 1e6, "output": usage["output"] * p[4] / 1e6}
            cost["total"] = sum(cost.values())
            use.update(inputCost=cost["total"] - cost["output"], outputCost=cost["output"], totalCost=cost["total"])
            stats["cost"] += cost["total"]
        gid = new_id("cc-gen", mid)
        b.generation(tid, "claude: " + (", ".join(c["name"] for c in calls) or "answer"), min(m["start"], end), end,
                     model=head["model"], parent=parent, id=gid, input=clean(m["input"] or ""),
                     output=clean({"text": text, "tool_calls": [{"name": c["name"], "input": c["input"]} for c in calls]}
                                  if calls else text),
                     usage=use, metadata={"stop_reason": head.get("stop_reason"), "message_id": mid,
                                          "token_split": usage})
        stats["generations"] += 1
        for c in calls:
            row = next(r for r in m["rows"] if c in r["message"]["content"])
            res = results.get(c["id"])
            sid = new_id("cc-tool", c["id"])
            err = bool(res and res[1].get("is_error"))
            b.span(tid, f"tool:{c['name']}", when(row["timestamp"]), when(res[0]["timestamp"]) if res else None,
                   parent=parent, id=sid, input=clean(c["input"]),
                   output=clean(blocks(res[1].get("content"))) if res else None, level="ERROR" if err else "DEFAULT",
                   metadata={"kind": "tool_call", "tool_use_id": c["id"], "called_by": gid})
            stats["tool_calls"] += 1
            stats["tool_errors"] += err
            if c["id"] in subs:
                emit(b, tid, subs[c["id"]], sid, {}, stats)
    return last


def load_rows(path):
    return [r for r in jsonl(path) if r.get("type") in ("user", "assistant") and r.get("timestamp")
            and isinstance(r.get("message"), dict) and not r.get("isCompactSummary")]


def push_claude(path, until=None, dry=False):
    path = Path(path)
    rows = load_rows(path)
    subs = {}
    for m in (path.with_suffix("") / "subagents").glob("*.meta.json"):
        f = m.with_name(m.name.replace(".meta.json", ".jsonl"))
        if f.exists():
            subs[json.loads(rd(m)).get("toolUseId")] = load_rows(f)
    turns = []
    for r in rows:
        c = r["message"]["content"]
        typed = r["type"] == "user" and not r.get("isMeta") and \
            ((r.get("origin") or {}).get("kind") == "human"
             or isinstance(c, list) and any(x.get("type") == "text" for x in c) and "[Request interrupted" not in blocks(c))
        if typed:
            turns.append([])
        if turns:
            turns[-1].append(r)
    if until:
        turns = [t for t in turns if when(t[0]["timestamp"]) < when(until)]
    b, stats = Batch(), Counter()
    for n, t in enumerate(turns, 1):
        tid = new_id("cc-turn", t[0]["uuid"])
        prompt = clean(blocks(t[0]["message"]["content"]))
        before = Counter(stats)
        out = emit(b, tid, t, None, subs, stats)
        b.trace(tid, f"claude-code:turn {n:02d}", start=when(t[0]["timestamp"]), sessionId=f"claude-code-{path.stem[:8]}",
                userId="group2", tags=["claude-code", "tool-calls"], input=prompt, output=clean(out or ""),
                metadata={"turn": n, "tool_calls": stats["tool_calls"] - before["tool_calls"],
                          "claude_code_version": t[0].get("version"), "masked": "paths, e-mails, secrets, pictures"})
    print(f"{len(turns)} turns", dict(stats))
    if dry:
        Path(dry).write_text(json.dumps(b.events, ensure_ascii=False, indent=1), encoding="utf-8")
        return True
    return send(b, "claude")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("run", "fill", "tools", "toollog", "claude") or (a[0] == "toollog" and len(a) < 3):
        sys.exit(__doc__)
    if not tracing.enabled() and "--dry" not in a:
        sys.exit("set LANGFUSE_HOST, LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY first (see observability/README.md)")
    if a[0] == "claude":
        ok = push_claude(a[1], a[a.index("--until") + 1] if "--until" in a else None,
                         a[a.index("--dry") + 1] if "--dry" in a else False)
    elif a[0] == "toollog":
        ok = push_toollog(a[1], a[2])
    else:
        ok = {"run": push_run, "fill": push_fill, "tools": push_tools}[a[0]](a[1])
    sys.exit(0 if ok else 1)
