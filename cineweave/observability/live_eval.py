"""Live evaluation: run CineWeave's code evaluators NOW and push the results to Langfuse as scores.

    python3 observability/live_eval.py worlds/elder-thirty runs/pipe-elder-thirty

Evaluators (all deterministic, standard library):
  schema      memory.py schema   -> schema_errors
  logic       memory.py check    -> logic_errors, logic_warnings, warn_<CODE> (HARD_RULE, DEADLINE, PROTECTOR_IDLE ...)
  storyboard  storyboard.json    -> storyboard_panels, storyboard_errors, storyboard_warnings
  coverage    pipeline cinecheck -> cine_<aspect>_pct, cine_coverage_min_pct
  beats       visual.json        -> beats_missing_shot
Each run creates trace "eval:<world>" (timestamped now) and also attaches the headline scores to the
pipeline trace, so the Langfuse Scores view shows code checks next to the LLM-judge scores.
"""
import json
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from authormem import tracing  # noqa: E402
from authormem.tracing import Batch, new_id  # noqa: E402


def cli(*args):
    t0 = time.time()
    p = subprocess.run([sys.executable, "memory.py", *args], cwd=ROOT, capture_output=True, text=True)
    return p.stdout + p.stderr, t0, time.time()


def main(world_dir, R):
    world = Path(world_dir).name
    R = ROOT / R
    b = Batch()
    t_all = time.time()
    tid = new_id("eval", world, time.strftime("%Y%m%d%H%M%S"))
    pipe = new_id("pipeline", world)
    results = {}

    out, t0, t1 = cli("schema", world_dir)
    m = re.search(r"(\d+) lỗi schema", out)
    results["schema_errors"] = int(m.group(1)) if m else -1
    sid = b.span(tid, "evaluator:schema", t0, t1, output=out[-1500:], metadata={"cmd": f"memory.py schema {world_dir}"})
    b.score(tid, "schema_errors", results["schema_errors"], observation_id=sid)

    out, t0, t1 = cli("check", world_dir)
    m = re.search(r"(\d+) lỗi, (\d+) cảnh báo", out)
    results["logic_errors"], results["logic_warnings"] = (int(m.group(1)), int(m.group(2))) if m else (-1, -1)
    codes = Counter(re.findall(r"\[([A-Z_]+)\]", out))
    sid = b.span(tid, "evaluator:logic+hard_rules", t0, t1, output=out[-3000:], metadata={"codes": dict(codes)})
    b.score(tid, "logic_errors", results["logic_errors"], observation_id=sid)
    b.score(tid, "logic_warnings", results["logic_warnings"], observation_id=sid,
            comment=", ".join(f"{k} x{v}" for k, v in codes.items()))
    for code, n in codes.items():
        b.score(tid, f"warn_{code}", n, observation_id=sid)
        results[f"warn_{code}"] = n

    t0 = time.time()
    sb = json.loads((R / "storyboard.json").read_text())
    ch = sb["chapters"].values()
    results.update(storyboard_panels=sum(c["panels"] for c in ch),
                   storyboard_errors=sum(c["sbcheck_errors"] for c in ch),
                   storyboard_warnings=sum(c["sbcheck_warnings"] for c in ch))
    sid = b.span(tid, "evaluator:storyboard(sbcheck)", t0, time.time(),
                 output={k: {"panels": c["panels"], "errors": c["sbcheck_errors"], "warnings": c["sbcheck_warnings"]}
                         for k, c in sb["chapters"].items()})
    for k in ("storyboard_panels", "storyboard_errors", "storyboard_warnings"):
        b.score(tid, k, results[k], observation_id=sid)

    out, t0, t1 = cli("pipeline", world_dir, "cinecheck")
    rows = re.findall(r"^\| (\d+) ([^|]+?) \| (\d+) \| (\d+) \| (\d+)% \|", out, re.M)
    names = {"2": "acting", "3": "costume", "4": "set_props", "5": "weather",
             "6": "light_color", "7": "lens_dof", "9": "sound", "10": "transition"}
    sid = b.span(tid, "evaluator:cinematic_coverage", t0, t1, output=out[-2500:])
    pcts = []
    for num, label, have, of, pct in rows:
        name = f"cine_{names.get(num, num)}_pct"
        if num == "1":  # aspect 1 has two rows: emotion words, then face
            name = "cine_face_pct" if "cine_emotion_pct" in results else "cine_emotion_pct"
        results[name] = int(pct); pcts.append(int(pct))
        b.score(tid, name, int(pct), observation_id=sid, comment=f"{have}/{of} {label.strip()}")
    if pcts:
        results["cine_coverage_min_pct"] = min(pcts)
        b.score(tid, "cine_coverage_min_pct", min(pcts), observation_id=sid)

    t0 = time.time()
    vis = json.loads((R / "visual.json").read_text())
    miss = vis.get("beats_without_shot", [])
    results["beats_missing_shot"] = len(miss) if isinstance(miss, list) else int(miss or 0)
    sid = b.span(tid, "evaluator:beat_coverage", t0, time.time(), output={"missing": miss})
    b.score(tid, "beats_missing_shot", results["beats_missing_shot"], observation_id=sid)

    b.trace(tid, f"eval:{world}", start=t_all, sessionId=world, userId="group2",
            tags=["cineweave", "evaluation", "live", "code-checks"], output=results,
            metadata={"evaluators": 5, "duration_s": round(time.time() - t_all, 2)})
    gate = results["schema_errors"] == 0 and results["logic_errors"] == 0 and results["storyboard_errors"] == 0
    b.score(tid, "quality_gate_pass", 1 if gate else 0, comment="schema=0, logic errors=0, storyboard errors=0")
    for k in ("schema_errors", "logic_warnings", "storyboard_errors", "cine_coverage_min_pct"):
        if k in results:
            b.score(pipe, k, results[k], id=new_id("pipe-live", world, k), comment="live code evaluator")
    b.score(pipe, "quality_gate_pass", 1 if gate else 0, id=new_id("pipe-live", world, "gate"))

    sent, errors = b.flush()
    print(json.dumps(results, indent=1))
    print(f"sent {sent} events; {len(errors)} errors")
    return 0 if not errors else 1


if __name__ == "__main__":
    if not tracing.enabled():
        sys.exit("set LANGFUSE_HOST, LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY first (see observability/README.md)")
    a = sys.argv[1:] or ["worlds/elder-thirty", "runs/pipe-elder-thirty"]
    sys.exit(main(a[0], a[1]))
