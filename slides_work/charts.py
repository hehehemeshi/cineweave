import json, sys
from collections import OrderedDict
from datetime import datetime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

R = "/home/hello/project/master/MLOPS_assignment2/cineweave/runs/pipe-elder-thirty/"
OUT = "/home/hello/project/master/MLOPS_assignment2/slides_work/img/"
NAVY, AMBER, TEAL, CORAL, SLATE, LIGHT = "#14213D", "#F2A541", "#2A9D8F", "#E76F51", "#8D99AE", "#EDF2F4"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 15, "axes.edgecolor": NAVY,
    "axes.labelcolor": NAVY, "xtick.color": NAVY, "ytick.color": NAVY, "text.color": NAVY,
    "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": "white",
    "axes.facecolor": "white", "savefig.facecolor": "white", "legend.frameon": False,
})
FS = (16, 9)

def save(fig, name):
    fig.savefig(OUT + name, dpi=200)
    plt.close(fig)
    print("wrote", name)

rows = [json.loads(l) for l in open(R + "spend.jsonl") if l.strip()]
budget = json.load(open(R + "config.json"))["budget_tokens"]
total = sum(r["tokens"] for r in rows)

LABEL = {
    "sa_world": "SA · world", "sa_outline_fix": "SA · outline fix", "sa_script": "SA · script",
    "sa_script_fix": "SA · script fix", "cd_outline": "CD · outline review", "cd_script": "CD · script review",
    "cd_script_fix": "CD · script-fix review", "cd_vd": "CD · storyboard review", "cine_cd": "CD · cine review",
    "script_reader": "Script reader", "reader1": "Cold reader 1", "reader2": "Cold reader 2",
    "eval_comparator": "Blind A/B comparator", "pick1": "Picker (best draft)", "stitch": "Stitcher",
    "vd": "VD · storyboard", "vd_revise": "VD · storyboard revise", "cine_vd": "VD · cine layer",
    "cine_vd_revise": "VD · cine revise", "voiceover": "Voiceover writer",
}
def family(role):
    if role.startswith("sa_"): return "Story Architect", TEAL
    if role.startswith("cd_") or role == "cine_cd": return "Creative Director", AMBER
    if role.startswith("vd") or role.startswith("cine_vd") or role == "voiceover": return "Visual Designer / VO", NAVY
    if "reader" in role or role == "eval_comparator": return "Evaluators", CORAL
    return "Editor (pick / stitch)", SLATE

def chart_tokens_by_role():
    agg = OrderedDict()
    calls = {}
    for r in rows:
        agg[r["role"]] = agg.get(r["role"], 0) + r["tokens"]
        calls[r["role"]] = calls.get(r["role"], 0) + 1
    items = sorted(agg.items(), key=lambda kv: kv[1])
    fig, ax = plt.subplots(figsize=FS)
    fig.subplots_adjust(left=0.24, right=0.97, top=0.97, bottom=0.09)
    ys = range(len(items))
    cols = [family(k)[1] for k, _ in items]
    ax.barh(list(ys), [v for _, v in items], color=cols, height=0.72)
    ax.set_yticks(list(ys))
    ax.set_yticklabels([f"{LABEL.get(k,k)}  ({calls[k]}×)" for k, _ in items], fontsize=13)
    mx = max(v for _, v in items)
    for y, (k, v) in zip(ys, items):
        ax.text(v + mx * 0.008, y, f"{v/1000:,.1f}k", va="center", fontsize=12.5)
    ax.set_xlim(0, mx * 1.13)
    ax.set_xlabel("Claude tokens (from spend.jsonl)")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"{x/1000:.0f}k"))
    ax.tick_params(axis="y", length=0)
    # legend by family (with family totals)
    fam = OrderedDict()
    for k, v in agg.items():
        n, c = family(k); fam.setdefault(n, [c, 0]); fam[n][1] += v
    from matplotlib.patches import Patch
    hs = [Patch(color=c, label=f"{n}: {t/1e6:.2f}M ({t/total*100:.0f}%)") for n, (c, t) in
          sorted(fam.items(), key=lambda kv: -kv[1][1])]
    ax.legend(handles=hs, loc="lower right", bbox_to_anchor=(1.0, 0.04), fontsize=13.5)
    ax.text(0.985, 0.62, f"Total: {total:,} tokens\n{len(rows)} agent calls · {len(agg)} roles\n"
            f"{total/budget*100:.2f}% of {budget/1e6:.1f}M budget",
            transform=ax.transAxes, ha="right", va="top", fontsize=15, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.6", fc=LIGHT, ec=AMBER, lw=2))
    save(fig, "chart_tokens_by_role.png")

def chart_token_timeline():
    ts = [datetime.strptime(r["at"], "%Y-%m-%d %H:%M") for r in rows]
    cum, c = [], 0
    for r in rows:
        c += r["tokens"]; cum.append(c)
    t0 = datetime(2026, 12, 17, 9, 28)
    xs = [t0] + ts
    ys = [0] + cum
    fig, ax = plt.subplots(figsize=FS)
    fig.subplots_adjust(left=0.09, right=0.97, top=0.88, bottom=0.10)
    D = lambda s: datetime.strptime("2026-12-17 " + s, "%Y-%m-%d %H:%M")
    phases = [
        ("09:30", "10:04", "Canon + script\nSA ⇄ CD", TEAL),
        ("10:04", "12:30", "Qwen3-14B + LoRA writes 400 drafts on Colab\n(GPU, no Claude tokens)", SLATE),
        ("12:30", "13:00", "Pick · stitch\n· eval", CORAL),
        ("13:00", "13:16", "Story-\nboard", NAVY),
        ("13:16", "13:34", "Cine\nlayer", AMBER),
        ("13:34", "13:44", "VO", TEAL),
    ]
    for a, b, lab, col in phases:
        ax.axvspan(D(a), D(b), color=col, alpha=0.10, lw=0)
        mid = D(a) + (D(b) - D(a)) / 2
        ax.text(mid, 1.015, lab, transform=ax.get_xaxis_transform(), ha="center", va="bottom",
                fontsize=12.5, color=NAVY)
    ax.step(xs, ys, where="post", color=NAVY, lw=3)
    ax.scatter(ts, cum, s=26, color=AMBER, zorder=3, edgecolor=NAVY, lw=0.6)
    ax.axhline(budget, color=CORAL, ls="--", lw=2)
    ax.text(D("09:31"), budget * 1.012, f"Budget {budget/1e6:.1f}M", color=CORAL, fontsize=14, va="bottom")
    # annotate checkpoints
    def ann(i, text, dx, dy, ha="left"):
        ax.annotate(text, (ts[i], cum[i]), xytext=(dx, dy), textcoords="offset points", fontsize=13, ha=ha, va="center",
                    arrowprops=dict(arrowstyle="-", color=SLATE, lw=1.2), color=NAVY)
    ann(19, f"Script approved\n{cum[19]/1e6:.2f}M", 30, -45)
    ann(24, f"Readers + A/B done\n{cum[24]/1e6:.2f}M", -60, 20, "right")
    ann(32, f"Storyboard approved\n{cum[32]/1e6:.2f}M", -60, 30, "right")
    ann(len(rows) - 1, f"Final {total/1e6:.3f}M\n({total/budget*100:.1f}% of budget)", -60, 0, "right")
    ax.set_ylim(0, budget * 1.1)
    ax.set_xlim(D("09:28"), D("13:46"))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    ax.xaxis.set_major_locator(mdates.MinuteLocator(byminute=[0, 30]))
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"{x/1e6:.1f}M"))
    ax.set_ylabel("Cumulative Claude tokens")
    ax.set_xlabel("Run time, 17 Dec 2026 (run pipe-elder-thirty)")
    ax.grid(axis="y", color=LIGHT, lw=1.2)
    save(fig, "chart_token_timeline.png")

def chart_readers_ab():
    comp = json.load(open(R + "eval/comparator.json"))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=FS, gridspec_kw={"width_ratios": [1, 2.3]})
    fig.subplots_adjust(left=0.06, right=0.98, top=0.86, bottom=0.12, wspace=0.18)
    # readers (scores from readers/prose1.md, prose2.md)
    vals = [6, 6, 6.0]
    labs = ["Reader 1", "Reader 2", "Mean"]
    b = a1.bar(labs, vals, color=[TEAL, TEAL, NAVY], width=0.6)
    for r, v in zip(b, vals):
        a1.text(r.get_x() + r.get_width() / 2, v + 0.15, f"{v:g}/10", ha="center", fontsize=15, fontweight="bold")
    a1.axhline(6.5, color=CORAL, ls="--", lw=2.2)
    a1.text(2.35, 6.62, "Target 6.5", color=CORAL, fontsize=14, ha="right")
    a1.set_ylim(0, 10); a1.set_ylabel("Score (0–10)")
    a1.set_title("Cold prose readers (N=2)", fontsize=16, color=NAVY, pad=12)
    a1.text(0.5, -0.12, "Target not met (−0.5)", transform=a1.transAxes, ha="center", color=CORAL, fontsize=14)
    # comparator rubric
    crit = list(comp["rubric"].keys())
    A = [comp["rubric"][k]["A"] for k in crit]
    B = [comp["rubric"][k]["B"] for k in crit]
    import numpy as np
    x = np.arange(len(crit)); w = 0.38
    ba = a2.bar(x - w/2, A, w, color=SLATE, label="Baseline: The Elder Cup (earlier run)")
    bb = a2.bar(x + w/2, B, w, color=AMBER, label="This run: The Thirtieth Morning")
    for bars in (ba, bb):
        for r in bars:
            a2.text(r.get_x() + r.get_width()/2, r.get_height() + 0.07, f"{r.get_height():g}", ha="center", fontsize=14)
    a2.set_xticks(x); a2.set_xticklabels([c.capitalize() for c in crit], fontsize=14)
    a2.set_ylim(0, 7.3); a2.set_yticks(range(6)); a2.set_ylabel("Rubric score (1–5)")
    a2.set_title("Blind A/B comparator (order randomised, 1 judge)", fontsize=16, color=NAVY, pad=12)
    a2.legend(loc="upper left", fontsize=13.5, ncol=1, bbox_to_anchor=(0, 1.02))
    a2.text(0.99, 0.99, f"Overall: {comp['overall']['B']}/10 vs {comp['overall']['A']}/10\nWinner: this run",
            transform=a2.transAxes, ha="right", va="top", fontsize=15.5, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.5", fc=LIGHT, ec=AMBER, lw=2))
    for a in (a1, a2):
        a.tick_params(axis="x", length=0)
    save(fig, "chart_readers_ab.png")

def chart_cine_coverage():
    cc = json.load(open(R + "video/cinecheck.json"))
    names = ["Emotion words", "Face (eyes, mouth, gaze)", "Acting (gesture, pose)", "Costume",
             "Set / props", "Weather / atmosphere", "Lighting + colour", "Lens / depth of field",
             "Sound", "Transitions"]
    assert len(cc) == len(names)
    items = list(zip(names, cc))[::-1]
    fig, ax = plt.subplots(figsize=FS)
    fig.subplots_adjust(left=0.24, right=0.86, top=0.97, bottom=0.14)
    ys = range(len(items))
    cols = [CORAL if c["pct"] < 100 else TEAL for _, c in items]
    ax.barh(list(ys), [c["pct"] for _, c in items], color=cols, height=0.66)
    ax.barh(list(ys), [100] * len(items), color="none", edgecolor=SLATE, height=0.66, lw=0.8)
    for y, (n, c) in zip(ys, items):
        ax.text(101.5, y, f"{c['pct']}%  ({c['have']}/{c['of']})", va="center", fontsize=14,
                fontweight="bold" if c["pct"] < 100 else "normal", color=CORAL if c["pct"] < 100 else NAVY)
    ax.set_yticks(list(ys)); ax.set_yticklabels([n for n, _ in items], fontsize=15)
    ax.set_xlim(0, 100); ax.set_xlabel("Coverage of required field in video-script shots / frames (%)")
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.text(0.5, 0.5, "", transform=ax.transAxes)
    fig.text(0.985, 0.015, "Source: video/cinecheck.json · 82 shots · 97 frames · 152 character appearances",
             ha="right", fontsize=12, color=SLATE)
    save(fig, "chart_cine_coverage.png")

def chart_review_rounds():
    gates = [("Outline", "outline.r1.json", "outline.json"),
             ("Script", "script.r1.json", "script.json"),
             ("Storyboard\nCh 1", "vd_ch1.round1.json", "vd_ch1.json"),
             ("Storyboard\nCh 2", "vd_ch2.round1.json", "vd_ch2.json"),
             ("Storyboard\nCh 3", "vd_ch3.round1.json", "vd_ch3.json"),
             ("Cine layer\nCh 3", "cine_ch3.round1.json", "cine_ch3.json")]
    r1, r2, d2 = [], [], []
    for _, a, b in gates:
        ja = json.load(open(R + "reviews/" + a)); jb = json.load(open(R + "reviews/" + b))
        assert ja["decision"] == "revise"
        n=lambda q: q if isinstance(q,int) else len(q); r1.append(n(ja["requests"])); r2.append(n(jb["requests"])); d2.append(jb["decision"])
    import numpy as np
    fig, (ax, a3) = plt.subplots(1, 2, figsize=FS, gridspec_kw={"width_ratios": [3, 1]})
    fig.subplots_adjust(left=0.07, right=0.98, top=0.86, bottom=0.14, wspace=0.22)
    x = np.arange(len(gates)); w = 0.38
    b1 = ax.bar(x - w/2, r1, w, color=CORAL, label="Round 1 — CD: revise (change requests)")
    b2 = ax.bar(x + w/2, [max(v, 0.12) for v in r2], w, color=TEAL, label="Round 2 — CD: approve")
    for r, v in zip(b1, r1):
        ax.text(r.get_x() + r.get_width()/2, v + 0.2, str(v), ha="center", fontsize=16, fontweight="bold")
    for r, v, d in zip(b2, r2, d2):
        ax.text(r.get_x() + r.get_width()/2, 0.35, f"{v}\n✓", ha="center", va="bottom", fontsize=14, color=TEAL, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels([g[0] for g in gates], fontsize=14)
    ax.set_ylabel("Change requests from Creative Director")
    ax.set_ylim(0, 13.5); ax.tick_params(axis="x", length=0)
    ax.legend(loc="upper left", fontsize=13.5)
    ax.set_title(f"{sum(r1)} change requests in round 1 → all 6 gates approved in round 2",
                 fontsize=16, color=NAVY, pad=12)
    # storyboard quality (storyboard.json, verified in gap analysis)
    labs = ["Panels", "Errors", "Warnings"]; vals = [97, 0, 11]
    bb = a3.bar(labs, vals, color=[NAVY, TEAL, AMBER], width=0.62)
    for r, v in zip(bb, vals):
        a3.text(r.get_x() + r.get_width()/2, v + 1.5, str(v), ha="center", fontsize=16, fontweight="bold")
    a3.set_ylim(0, 110); a3.tick_params(axis="x", length=0)
    a3.set_title("Final storyboard check", fontsize=16, color=NAVY, pad=12)
    a3.text(0.5, -0.13, "0 beats without a shot", transform=a3.transAxes, ha="center", fontsize=13.5, color=NAVY)
    save(fig, "chart_review_rounds.png")

for name in sys.argv[1:]:
    globals()["chart_" + name]()
