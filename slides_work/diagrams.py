import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

OUT = "/home/hello/project/master/MLOPS_assignment2/slides_work/img/"
NAVY, AMBER, TEAL, CORAL, SLATE, LIGHT = "#14213D", "#F2A541", "#2A9D8F", "#E76F51", "#8D99AE", "#EDF2F4"
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": NAVY})

def canvas(w=160, h=90):
    fig = plt.figure(figsize=(16, 9))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w); ax.set_ylim(0, h); ax.axis("off")
    return fig, ax

def box(ax, x, y, w, h, title, sub="", fc=TEAL, tc="white", fs=13, sfs=11, ec=None, lw=0, ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.6",
                                fc=fc, ec=ec or fc, lw=lw, ls=ls, zorder=2))
    if sub:
        ax.text(x + w/2, y + h*0.80, title, ha="center", va="center", fontsize=fs, fontweight="bold", color=tc, zorder=3)
        ax.text(x + w/2, y + h*0.38, sub, ha="center", va="center", fontsize=sfs, color=tc, zorder=3, linespacing=1.25)
    else:
        ax.text(x + w/2, y + h/2, title, ha="center", va="center", fontsize=fs, fontweight="bold", color=tc, zorder=3)
    return (x, y, w, h)

def arrow(ax, p, q, col=NAVY, lw=2.2, ls="-", rad=0.0, label=None, lpos=0.5, loff=(0, 1.4), lfs=11, lcol=None, head=14):
    a = FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=head, color=col, lw=lw, ls=ls,
                        connectionstyle=f"arc3,rad={rad}", zorder=1, shrinkA=0, shrinkB=0)
    ax.add_patch(a)
    if label:
        mx = p[0] + (q[0]-p[0])*lpos + loff[0]; my = p[1] + (q[1]-p[1])*lpos + loff[1]
        ax.text(mx, my, label, ha="center", va="center", fontsize=lfs, color=lcol or col, zorder=4,
                bbox=dict(fc="white", ec="none", pad=1.2))

L = lambda b: (b[0], b[1] + b[3]/2)
Rr = lambda b: (b[0] + b[2], b[1] + b[3]/2)
T = lambda b, f=0.5: (b[0] + b[2]*f, b[1] + b[3])
B = lambda b, f=0.5: (b[0] + b[2]*f, b[1])

def architecture():
    fig, ax = canvas()
    W, H = 20.5, 16
    # legend
    lx = 3
    for lab, c in [("Agent (LLM role)", TEAL), ("Gate / check", AMBER), ("Canon memory", NAVY), ("Output", CORAL)]:
        ax.add_patch(FancyBboxPatch((lx, 84.2), 3, 2.6, boxstyle="round,pad=0,rounding_size=0.5", fc=c, ec=c))
        ax.text(lx + 4, 85.5, lab, va="center", fontsize=13)
        lx += 25
    ax.add_patch(FancyBboxPatch((lx, 84.2), 3, 2.6, boxstyle="round,pad=0,rounding_size=0.5", fc="white", ec=SLATE, ls="--", lw=1.5))
    ax.text(lx + 4, 85.5, "Observability", va="center", fontsize=13)

    y1, y2, y3 = 62, 36, 10
    xs = [2 + i * 28.5 for i in range(5)]
    user = box(ax, xs[0], y1, W, H, "User wish", "wish.md\none idea →\nfilm plan", fc=SLATE)
    orch = box(ax, xs[1], y1, W, H, "Orchestrator", "CLI memory.py\n+ Claude Code\nskill", fc=NAVY)
    sa = box(ax, xs[2], y1, W, H, "Story Architect", "world · outline\nscript", fc=TEAL)
    cd = box(ax, xs[3], y1, W, H, "Creative Director", "review gate\napprove / revise", fc=AMBER, tc=NAVY)
    mem = box(ax, xs[4], y1, W, H, "Canon Memory", "world · characters\njourney · script\nvisual · v1…vN", fc=NAVY)
    # row 2 (right -> left)
    gate = box(ax, xs[4], y2, W, H, "Schema + Logic", "hard rules\nDEADLINE\nPROTECTOR_IDLE", fc=AMBER, tc=NAVY)
    wr = box(ax, xs[3], y2, W, H, "Writer", "Qwen3-14B + LoRA\n(Colab) or Claude\n400 drafts", fc=TEAL)
    ps = box(ax, xs[2], y2, W, H, "Picker + Stitcher", "50 units · 42 seams\n4 seam edits\n25 fact fixes", fc=TEAL)
    rd = box(ax, xs[1], y2, W, H, "Readers + A/B", "2 cold readers: 6, 6\nblind A/B: 8 vs 6\n(target 6.5)", fc=AMBER, tc=NAVY)
    # row 3 (left -> right)
    vd = box(ax, xs[1], y3, W, H, "Visual Designer", "shots · keyframes\nper chapter\n(3 chapters)", fc=TEAL)
    cd2 = box(ax, xs[2], y3, W, H, "Creative Director", "storyboard review\n28 requests (R1)\napprove (R2)", fc=AMBER, tc=NAVY)
    sb = box(ax, xs[3], y3, W, H, "Storyboard + Cine", "97 panels · 0 errors\ncine layer\n961-word voiceover", fc=TEAL)
    out = box(ax, xs[4], y3, W, H, "Production pack", "video script 82 shots\n20 min 25 s\n112 gens · HTML report", fc=CORAL)

    arrow(ax, Rr(user), L(orch))
    arrow(ax, Rr(orch), L(sa), label="brief")
    arrow(ax, (sa[0]+W, y1+H*0.68), (cd[0], y1+H*0.68), label="proposal", loff=(0, 1.5))
    arrow(ax, (cd[0], y1+H*0.30), (sa[0]+W, y1+H*0.30), col=CORAL, label="revise\n≤2", loff=(0, -2.6), lcol=CORAL)
    arrow(ax, Rr(cd), L(mem), label="approve\ncommit", loff=(0, 3.0))
    arrow(ax, B(mem), T(gate), label="check copy", loff=(5.5, 0), lfs=11)
    arrow(ax, T(gate, 0.12), B(sa, 0.8), col=CORAL, ls="--", label="fail → SA fix", lpos=0.5, loff=(0, 0), lcol=CORAL, lfs=11.5)
    arrow(ax, L(gate), Rr(wr), label="pass", loff=(0, 1.5))
    arrow(ax, L(wr), Rr(ps), label="drafts", loff=(0, 1.5))
    arrow(ax, L(ps), Rr(rd), label="tale.md", loff=(0, 1.5))
    arrow(ax, B(rd), T(vd), label="approved story", loff=(6.6, 0), lfs=11)
    arrow(ax, (vd[0]+W, y3+H*0.68), (cd2[0], y3+H*0.68), label="proposal", loff=(0, 1.5))
    arrow(ax, (cd2[0], y3+H*0.30), (vd[0]+W, y3+H*0.30), col=CORAL, label="revise", loff=(0, -2.0), lcol=CORAL)
    arrow(ax, Rr(cd2), L(sb), label="commit", loff=(0, 1.5))
    arrow(ax, Rr(sb), L(out), label="assemble", loff=(0, 1.5))

    # Langfuse band
    bx = 141
    ax.add_patch(FancyBboxPatch((bx, y3 - 1), 17, y1 + H - y3 + 2, boxstyle="round,pad=0,rounding_size=1.6",
                                fc=LIGHT, ec=SLATE, lw=1.8, ls="--", zorder=0))
    ax.text(bx + 8.5, y1 + H - 4, "Langfuse", ha="center", fontsize=16, fontweight="bold")
    ax.text(bx + 8.5, y1 + H - 7.5, "observability", ha="center", fontsize=12.5)
    items = ["trace / run", "stage spans", "agent generations\n(tokens)", "tool spans\n(CLI checks)", "review scores", "eval scores\n(readers, A/B,\ncinecheck)"]
    yy = y1 + H - 13
    for it in items:
        n = it.count("\n") + 1
        ax.text(bx + 8.5, yy, it, ha="center", va="top", fontsize=11.5, linespacing=1.15,
                bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=SLATE, lw=0.8))
        yy -= 3.6 + 2.6 * n
    for yrow in (y1, y2, y3):
        arrow(ax, (xs[4] + W + 0.3, yrow + H/2), (bx, yrow + H/2), col=SLATE, lw=1.6, ls=(0, (4, 3)), head=11)
    fig.savefig(OUT + "architecture.png", dpi=200); plt.close(fig); print("architecture")

def loop():
    fig, ax = canvas()
    W, H = 27, 15
    # positions around a loop
    st = box(ax, 4, 60, W, H, "① Stage machine", "pipeline.stages() picks the\nnext ready stage (35 defined)", fc=NAVY, sfs=11.5)
    br = box(ax, 45, 60, W, H, "② Brief", "role brief + memory slice\nwritten to briefs/*.md", fc=SLATE)
    ag = box(ax, 86, 60, W, H, "③ Agent proposal", "SA / VD / Writer returns\nJSON proposal", fc=TEAL)
    ck = box(ax, 86, 25, W, H, "④ Schema + logic", "applied on a COPY of memory\nhard rules · DEADLINE · …", fc=AMBER, tc=NAVY, sfs=11)
    rv = box(ax, 45, 25, W, H, "⑤ CD review", "approve / revise\n(max_review_rounds = 2)", fc=AMBER, tc=NAVY)
    cm = box(ax, 4, 25, W, H, "⑥ Commit", "canon memory version + 1\nreviews/*.json kept", fc=NAVY)
    arrow(ax, Rr(st), L(br), lw=2.6)
    arrow(ax, Rr(br), L(ag), lw=2.6)
    arrow(ax, B(ag, 0.5), T(ck, 0.5), lw=2.6)
    arrow(ax, L(ck), Rr(rv), lw=2.6, label="pass", loff=(0, 1.6))
    arrow(ax, L(rv), Rr(cm), lw=2.6, label="approve", loff=(0, 1.6))
    arrow(ax, T(cm, 0.5), B(st, 0.5), lw=2.6, label="next stage", loff=(-0.2, 0), lfs=12.5)
    # retry arrows
    arrow(ax, Rr(ck), (ag[0] + W, 60 + H/2), col=CORAL, lw=2.4, rad=0.3, label="fail → fix", loff=(6.5, 0), lcol=CORAL, lfs=12.5)
    arrow(ax, T(rv, 0.7), B(ag, 0.15), col=CORAL, lw=2.4, rad=-0.25, label="revise\n(round 2)", lpos=0.5, loff=(-2.2, 1.2), lcol=CORAL, lfs=12.5)
    # wait state
    ax.text(70.5, 50.8, "", fontsize=1)
    # right panel: not ReAct
    px = 129.5
    ax.add_patch(FancyBboxPatch((px, 18), 28.5, 62, boxstyle="round,pad=0,rounding_size=1.6", fc=LIGHT, ec=AMBER, lw=2))
    ax.text(px + 14.25, 76.5, "Custom loop\n(not ReAct)", ha="center", va="top", fontsize=14.5, fontweight="bold")
    lines = [
        ("Deterministic control", "code, not the LLM, picks\nthe next action"),
        ("Checkpointed", "every artifact is a file;\nrun resumes from disk"),
        ("Human-in-the-loop", "Claude Code / GPU stages\npause until output exists"),
        ("Bounded retries", "≤ 2 review rounds per gate"),
        ("This run", "6 gates revised once,\nall 6 approved in round 2"),
    ]
    yy = 67.5
    for h, d in lines:
        ax.text(px + 2, yy, h, fontsize=12.5, fontweight="bold", va="top")
        ax.text(px + 2, yy - 2.8, d, fontsize=11.5, va="top", linespacing=1.2)
        yy -= 10
    ax.text(4, 12, "Stage outcome states: done · auto-run · waiting for agent / GPU · revise · blocked by gate",
            fontsize=13, color=SLATE)
    fig.savefig(OUT + "orchestration_loop.png", dpi=200); plt.close(fig); print("loop")

def sequence(name, actors, msgs, notes=(), loops=()):
    fig, ax = canvas()
    n = len(actors)
    x0, x1 = 12, 148
    xs = [x0 + i * (x1 - x0) / (n - 1) for i in range(n)]
    top = 84; bot = 4
    for x, (a, c) in zip(xs, actors):
        tc = NAVY if c == AMBER else "white"
        ax.add_patch(FancyBboxPatch((x - 9.5, top - 6.5), 19, 7.5, boxstyle="round,pad=0,rounding_size=1.2", fc=c, ec=c, zorder=3))
        ax.text(x, top - 2.75, a, ha="center", va="center", fontsize=12.5, fontweight="bold", color=tc, zorder=4, linespacing=1.1)
        ax.plot([x, x], [bot, top - 6.5], color=SLATE, lw=1.4, ls=(0, (5, 4)), zorder=0)
    step = (top - 12 - bot - 2) / len(msgs)
    y = top - 12
    ys = []
    for i, (s, d, text, kind) in enumerate(msgs):
        col = {"call": NAVY, "ret": TEAL, "rev": CORAL, "self": NAVY}[kind]
        ls = "-" if kind in ("call", "self") else (0, (5, 3))
        if s == d:
            xx = xs[s]
            ax.plot([xx, xx + 5, xx + 5], [y + 0.8, y + 0.8, y - 1.6], color=col, lw=2)
            arrow(ax, (xx + 5, y - 1.6), (xx + 0.3, y - 1.6), col=col, lw=2, head=12)
            ax.text(xx + 6, y - 0.4, f"{i+1}. {text}", fontsize=11.5, va="center", color=NAVY, bbox=dict(fc="white", ec="none", pad=0.6))
        else:
            arrow(ax, (xs[s], y), (xs[d] + (-0.3 if d > s else 0.3), y), col=col, lw=2, ls=ls, head=12)
            ax.text((xs[s] + xs[d]) / 2, y + 1.3, f"{i+1}. {text}", ha="center", va="center", fontsize=11.5,
                    color=NAVY, bbox=dict(fc="white", ec="none", pad=0.6))
        ys.append(y)
        y -= step
    for (i0, i1, label) in loops:
        ya, yb = ys[i0] + 3.0, ys[i1] - 1.5
        ax.add_patch(Rectangle((2, yb), 156, ya - yb, fc="none", ec=CORAL, lw=1.6, ls="--", zorder=0))
        ax.text(2.8, ya - 1.6, label, fontsize=11.5, color=CORAL, fontweight="bold", va="center",
                bbox=dict(fc="white", ec=CORAL, lw=1.2, pad=2.5))
    for (i, a, text) in notes:
        ax.text(xs[a] + 1.2, ys[i] - 2.3, text, fontsize=10.5, color=SLATE, va="center", style="italic")
    fig.savefig(OUT + name, dpi=200); plt.close(fig); print(name)

def seq_uc1():
    actors = [("User", SLATE), ("CLI /\nOrchestrator", NAVY), ("Story\nArchitect", TEAL),
              ("Memory\nchecks", AMBER), ("Creative\nDirector", AMBER), ("Canon\nMemory", NAVY)]
    msgs = [
        (0, 1, "wish.md + memory.py pipeline", "call"),
        (1, 1, "stages(): next = world / outline / script", "self"),
        (1, 2, "brief (sa_world.md + memory slice)", "call"),
        (2, 1, "proposal.json", "ret"),
        (1, 3, "apply to COPY: schema + logic", "call"),
        (3, 1, "errors / warnings", "ret"),
        (1, 4, "review brief (proposal + check report)", "call"),
        (4, 1, "revise: 6 requests (outline)", "rev"),
        (1, 2, "fix brief (sa_outline_fix.md)", "rev"),
        (2, 1, "revised proposal", "ret"),
        (1, 4, "review round 2", "call"),
        (4, 1, "approve (task id matches)", "ret"),
        (1, 5, "commit → memory version + 1", "call"),
        (1, 0, "next stage ready / waiting for agent", "ret"),
    ]
    sequence("seq_uc1.png", actors, msgs, loops=[(7, 11, "loop  revise ≤ 2 rounds")])

def seq_uc2():
    actors = [("Orchestrator", NAVY), ("Writer\nQwen3 / Colab", TEAL), ("Picker /\nStitcher", TEAL),
              ("Cold Readers\n+ A/B", AMBER), ("Visual\nDesigner", TEAL), ("Creative\nDirector", AMBER), ("Production\npack / report", CORAL)]
    msgs = [
        (0, 1, "write1_in.jsonl: 50 unit cards", "call"),
        (1, 0, "400 drafts (8 per unit)", "ret"),
        (0, 2, "pick brief: candidates per unit", "call"),
        (2, 0, "picks · tale.md (42 seams, 25 fact fixes)", "ret"),
        (0, 3, "blind tale + baseline (random order)", "call"),
        (3, 0, "scores: 6, 6 /10 · A/B 8 vs 6", "ret"),
        (0, 4, "chapter brief ×3 (vd_ch1..3)", "call"),
        (4, 0, "storyboard proposals", "ret"),
        (0, 5, "review storyboard (sbcheck report)", "call"),
        (5, 4, "revise: 7 / 10 / 11 requests", "rev"),
        (4, 5, "revised chapters → approve", "ret"),
        (0, 4, "cine layer + voiceover briefs", "call"),
        (4, 0, "cine shots · 961-word voiceover", "ret"),
        (0, 6, "video script 82 shots · 112 gens · HTML", "call"),
    ]
    sequence("seq_uc2.png", actors, msgs, loops=[(8, 10, "loop  revise ≤ 2")])

for n in sys.argv[1:]:
    globals()[n]()
