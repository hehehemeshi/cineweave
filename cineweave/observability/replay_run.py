"""Replay a finished CineWeave run into Langfuse (standard library only).

    LANGFUSE_HOST=http://localhost:3300 LANGFUSE_PUBLIC_KEY=pk-lf-cineweave-local \
    LANGFUSE_SECRET_KEY=sk-lf-cineweave-local python3 observability/replay_run.py runs/pipe-elder-thirty

What it sends (ids are stable, so running it twice updates instead of duplicating):
  * trace "pipeline:<world>"  — the whole run as a tree: phase spans -> one generation per agent call
    (tokens from spend.jsonl, input = the brief the agent got, output = the artifact it wrote),
    with evaluation scores attached to the agent calls that produced them.
  * trace "writer:<unit>"      — one per writer unit: the 8 Qwen3-14B+LoRA drafts and the picker verdict.
Timing: agent end times are the minute stamps in spend.jsonl; start = previous ledger entry.
Writer draft times are spread over the Colab window (the notebook does not log times).
"""
import datetime as dt
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from authormem import tracing  # noqa: E402
from authormem.tracing import Batch, new_id  # noqa: E402

CLAUDE = "claude-sonnet"          # SKILL.md: `model: sonnet` for every role except readers
CLAUDE_DEFAULT = "claude-default"  # readers + comparator use the default model
QWEN = "qwen3-14b-lora-v5-unit"

PHASES = [  # (name, roles that belong to it)
    ("1 World & outline", ["sa_world", "cd_outline", "sa_outline_fix"]),
    ("2 Script", ["sa_script", "cd_script"]),
    ("3 Script read & fix", ["script_reader", "sa_script_fix", "cd_script_fix"]),
    ("4 Writer (Qwen on Colab)", []),
    ("5 Pick & stitch", ["pick1", "stitch"]),
    ("6 Evaluation (readers, blind A/B)", ["eval_comparator", "reader1", "reader2"]),
    ("7 Storyboard (VD <-> CD)", ["vd", "cd_vd", "vd_revise"]),
    ("8 Cinematic layer", ["cine_vd", "cine_cd", "cine_vd_revise"]),
    ("9 Voice-over & production pack", ["voiceover"]),
]
AGENT = {"sa": "Story Architect", "cd": "Creative Director", "script_reader": "Script Reader (cold)",
         "pick1": "Picker", "stitch": "Stitcher", "eval_comparator": "Blind A/B Comparator",
         "reader1": "Cold Reader 1", "reader2": "Cold Reader 2", "vd": "Visual Designer",
         "cine_vd": "Visual Designer (cine)", "cine_cd": "Creative Director (cine)", "voiceover": "Voice-over Writer"}

# role -> (brief, list of outputs in the order the calls happened)
IO = {
    "sa_world": ("briefs/sa_world.md", []),
    "cd_outline": ("briefs/cd_outline.md", ["reviews/outline.r1.json", "reviews/outline.json"]),
    "sa_outline_fix": ("briefs/sa_outline_fix.md", []),
    "sa_script": ("briefs/sa_script.md", ["sa_script.r0.proposal.json"]),
    "cd_script": ("briefs/cd_script.md", ["reviews/script.r1.json", "reviews/script.json"]),
    "script_reader": ("briefs/script_reader.md", ["script_read/read_r1.json", "script_read/read_r2.json"]),
    "sa_script_fix": ("briefs/sa_script_fix.md", ["script_read/fix_r1.notes.md", "script_read/fix_r1.proposal.json",
                                                  "script_read/fix_r1.proposal.json", "script_read/fix_r2.notes.md",
                                                  "script_read/fix_r2.proposal.json", "script_read/fix_r2.proposal.json"]),
    "cd_script_fix": ("briefs/cd_script_fix.md", ["script_read/review_r1.round1.json", "script_read/review_r1.json",
                                                  "script_read/review_r2.round1.json", "script_read/review_r2.json"]),
    "pick1": ("briefs/pick1_all.md", ["pick/pick1_ch1.md"]),
    "stitch": ("briefs/stitch.md", ["stitch.json"]),
    "eval_comparator": (None, ["eval/comparator.json"]),
    "reader1": ("briefs/reader1.md", ["readers/prose1.md"]),
    "reader2": ("briefs/reader2.md", ["readers/prose2.md"]),
    "vd": ("briefs/vd_ch{n}.md", ["vd_ch1.r0.proposal.json", "vd_ch2.r0.proposal.json", "vd_ch3.r0.proposal.json"]),
    "cd_vd": ("briefs/cd_vd.md", ["reviews/vd_ch1.round1.json", "reviews/vd_ch1.json"]),
    "vd_revise": (None, ["vd_ch1.proposal.json", "vd_ch2.proposal.json", "vd_ch3.proposal.json"]),
    "cine_vd": ("briefs/cine_vd{n}.md", ["cine/cine_ch1.proposal.json", "cine/cine_ch2.proposal.json",
                                         "cine/cine_ch3.r0.proposal.json"]),
    "cine_cd": ("briefs/cine_cd.md", ["reviews/cine_ch3.round1.json", "reviews/cine_ch3.json"]),
    "cine_vd_revise": ("briefs/cine_vd3_revise.md", ["cine/cine_ch3.proposal.json"]),
    "voiceover": ("briefs/voiceover.md", []),
}


def agent_name(role):
    for k in sorted(AGENT, key=len, reverse=True):
        if role == k or role.startswith(k + "_"):
            return AGENT[k]
    return role


def text(R, rel, n=2500):
    if not rel:
        return None
    p = R / rel
    return p.read_text(errors="replace")[:n] if p.exists() else None


def j(R, rel):
    p = R / rel
    return json.loads(p.read_text()) if p.exists() else None


def ts(s):
    return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").astimezone()


def main(R):
    R = Path(R).resolve()
    world = R.name.replace("pipe-", "")
    cfgj = j(R, "config.json")
    ledger = [json.loads(l) for l in (R / "spend.jsonl").read_text().splitlines() if l.strip()]
    b = Batch()
    tid = new_id("pipeline", world)
    t_start = ts(ledger[0]["at"]) - dt.timedelta(minutes=3)
    t_end = ts(ledger[-1]["at"]) + dt.timedelta(minutes=2)
    total = sum(e["tokens"] for e in ledger)
    b.trace(tid, f"pipeline:{world}", start=t_start, sessionId=world, userId="group2",
            tags=["cineweave", "pipeline", "replay", f"writer:{cfgj['writer']}"],
            input=text(R, "wish.md", 1500), output=text(R, "tale.md", 1500),
            metadata={"config": cfgj, "claude_tokens_total": total, "budget_tokens": cfgj["budget_tokens"],
                      "agent_calls": len(ledger), "timing": "reconstructed from spend.jsonl minute stamps"})

    # phase spans
    role_phase = {r: name for name, roles in PHASES for r in roles}
    by_phase = defaultdict(list)
    for e in ledger:
        by_phase[role_phase[e["role"]]].append(e)
    w1, w2 = ts(ledger[19]["at"]) + dt.timedelta(minutes=2), ts(ledger[20]["at"]) - dt.timedelta(minutes=30)
    phase_id = {}
    for name, _ in PHASES:
        es = by_phase.get(name)
        if es:
            s, e = ts(es[0]["at"]) - dt.timedelta(minutes=3), ts(es[-1]["at"])
        else:  # writer phase: Colab window between script fix and picking
            s, e = w1, w2
        phase_id[name] = b.span(tid, name, s, e, id=new_id("phase", world, name),
                                metadata={"agent_calls": len(es or []), "tokens": sum(x["tokens"] for x in es or [])})

    # one generation per agent call
    seen, prev, gen_of = Counter(), t_start, defaultdict(list)
    for i, e in enumerate(ledger):
        role, end = e["role"], ts(e["at"])
        k = seen[role]; seen[role] += 1
        start = max(prev, end - dt.timedelta(minutes=12))
        if start >= end:
            start = end - dt.timedelta(seconds=40)
        prev = end
        brief, outs = IO.get(role, (None, []))
        if brief and "{n}" in brief:
            brief = brief.format(n=k + 1)
        out = outs[k] if k < len(outs) else None
        model = CLAUDE_DEFAULT if role.startswith("reader") or role == "eval_comparator" else CLAUDE
        gid = b.generation(tid, f"{agent_name(role)} · {role}" + (f" #{k + 1}" if seen[role] > 1 or k else ""),
                           start, end, model=model, tokens=e["tokens"], parent=phase_id[role_phase[role]],
                           id=new_id("call", world, i), input=text(R, brief), output=text(R, out),
                           metadata={"role": role, "agent": agent_name(role), "call_index": i,
                                     "brief": brief, "artifact": out})
        gen_of[role].append(gid)

    # writer: 50 units x 8 drafts, each unit its own trace (same session) + a summary span in the pipeline tree
    drafts = [json.loads(l) for l in (R / "write1_out.jsonl").read_text().splitlines() if l.strip()]
    cards = {d["id"]: d for d in (json.loads(l) for l in (R / "write1_in.jsonl").read_text().splitlines() if l.strip())}
    picks = {}
    for f in sorted((R / "pick").glob("pick1_ch*.json")):
        picks.update(json.loads(f.read_text()))
    units = sorted({d["id"] for d in drafts}, key=lambda u: list(cards).index(u) if u in cards else 999)
    span_w = (w2 - w1) / max(1, len(units))
    for ui, uid in enumerate(units):
        us = w1 + span_w * ui
        utid = new_id("writer", world, uid)
        pk = picks.get(uid, {})
        b.trace(utid, f"writer:{uid}", start=us, sessionId=world, userId="group2",
                tags=["cineweave", "writer", "qwen", "colab"], input=cards.get(uid, {}).get("card", "")[:2500],
                output={"pick": pk.get("pick"), "problems": pk.get("problems", [])},
                metadata={"unit": uid, "scene": uid.split("/")[0], "drafts": 8, "lora": cfgj["lora"]})
        for d in [d for d in drafts if d["id"] == uid]:
            ds = us + span_w * d["k"] / 8
            b.generation(utid, f"qwen draft k={d['k']}", ds, ds + span_w / 8, model=QWEN,
                         id=new_id("draft", world, uid, d["k"]), input=None, output=d["text"][:3000],
                         metadata={"eos": d.get("eos"), "words": len(d["text"].split())})
        if pk:
            b.score(utid, "picker_problems", len(pk.get("problems", [])), comment="; ".join(pk.get("problems", []))[:500])
            b.score(utid, "picker_redo", 1 if pk.get("redo") else 0)
            b.score(utid, "missing_beats", len(pk.get("missing", [])))
    b.span(tid, "write1: 50 units x 8 drafts (see writer:* traces)", w1, w2, parent=phase_id["4 Writer (Qwen on Colab)"],
           metadata={"units": len(units), "drafts": len(drafts), "model": QWEN, "gpu": "Colab >= 15 GB"})

    # evaluation scores attached to the agent call that produced them
    def review_scores(role, files):
        for gid, f in zip(gen_of[role], files):
            d = j(R, f)
            if not d:
                continue
            b.score(tid, "cd_decision_approve", 1 if d.get("decision") == "approve" else 0, observation_id=gid, comment=f)
            b.score(tid, "cd_change_requests", len(d.get("requests", [])), observation_id=gid, comment=f)
    review_scores("cd_outline", ["reviews/outline.r1.json", "reviews/outline.json"])
    review_scores("cd_script", ["reviews/script.r1.json", "reviews/script.json"])
    review_scores("cine_cd", ["reviews/cine_ch3.round1.json", "reviews/cine_ch3.json"])
    vd_r1 = [j(R, f"reviews/vd_ch{n}.round1.json") for n in (1, 2, 3)]
    if gen_of["cd_vd"]:
        b.score(tid, "cd_change_requests", sum(len(d["requests"]) for d in vd_r1 if d), observation_id=gen_of["cd_vd"][0],
                comment="storyboard round 1: ch1 %d, ch2 %d, ch3 %d" % tuple(len(d["requests"]) for d in vd_r1))
        b.score(tid, "cd_decision_approve", 0, observation_id=gen_of["cd_vd"][0])
        b.score(tid, "cd_decision_approve", 1, observation_id=gen_of["cd_vd"][1])
    for gid, f in zip(gen_of["script_reader"], ["script_read/read_r1.json", "script_read/read_r2.json"]):
        d = j(R, f)
        b.score(tid, "script_major_issues", len(d.get("majors", [])), observation_id=gid, comment=f)
        b.score(tid, "script_minor_issues", len(d.get("minors", [])), observation_id=gid, comment=f)
    for gid, f in zip(gen_of["reader1"] + gen_of["reader2"], ["readers/prose1.md", "readers/prose2.md"]):
        t = (R / f).read_text()
        m = re.search(r"\*\*(\d+)/10\*\*", t); v = re.search(r"Voice: (\d)/5", t)
        if m:
            b.score(tid, "reader_score_10", int(m.group(1)), observation_id=gid, comment="target 6.5")
        if v:
            b.score(tid, "reader_voice_5", int(v.group(1)), observation_id=gid)
    comp = j(R, "eval/comparator.json")
    if comp and gen_of["eval_comparator"]:
        gid = gen_of["eval_comparator"][0]
        key = j(R, "eval/comparator_key.json") or {}
        new = "B" if "this run" in key.get("B", "") else "A"
        old = "A" if new == "B" else "B"
        b.score(tid, "ab_overall_new", comp["overall"][new], observation_id=gid, comment=key.get(new))
        b.score(tid, "ab_overall_baseline", comp["overall"][old], observation_id=gid, comment=key.get(old))
        b.score(tid, "ab_win", 1 if comp["winner"] == new else 0, observation_id=gid)
        for dim, d in comp["rubric"].items():
            b.score(tid, f"ab_{dim}_new", d[new], observation_id=gid, comment=f"baseline {d[old]}: {d.get('note', '')[:300]}")
    b.score(tid, "claude_tokens_total", total, comment=f"budget {cfgj['budget_tokens']:,}")
    b.score(tid, "budget_used_pct", round(100 * total / cfgj["budget_tokens"], 1))

    sent, errors = b.flush()
    print(f"sent {sent} events; {len(errors)} errors")
    for e in errors[:5]:
        print("  ", e)
    return 0 if not errors else 1


if __name__ == "__main__":
    if not tracing.enabled():
        sys.exit("set LANGFUSE_HOST, LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY first (see observability/README.md)")
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "runs/pipe-elder-thirty"))
