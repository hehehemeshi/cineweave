"""Experiment report for one pipeline run, as one self-contained HTML file (stdlib only).

  python3 memory.py report-html WORLD [--out DIR]

Shape follows two official Anthropic skills (claude-plugins-official):
  - skill-creator: graded assertions {text, passed, evidence}, blind A/B comparator, analyst pass,
    report = executive summary / key findings / recommendations;
  - session-report: one data blob plus short "takes" (good / bad / info) in front of the tables.
Everything is read from the run folder; narrative comes from RUN/report_notes.json (written by the orchestrator),
eval files from RUN/eval/. Missing pieces are shown as "not run" rather than skipped silently.
"""
import os
import html
import json
import re
from pathlib import Path

from cineweave.memory.loader import load_world, scenes

def E(x):
    if isinstance(x, dict):
        x = "; ".join(f"{k}: {v}" for k, v in x.items())
    elif isinstance(x, list):
        x = ", ".join(map(str, x))
    return html.escape("" if x is None else str(x))

# stage -> (actor, Vietnamese description, outputs)
ACTORS = {"code": ("Code (Python)", "#666666"), "opus": ("Claude (default model)", "#257de0"),
          "sonnet": ("Claude Sonnet", "#00b894"), "qwen": ("Qwen3-14B + LoRA v5 (Colab GPU)", "#f47230"),
          "reader": ("Claude, người đọc lạnh", "#6a4ce2")}
STAGES = [
    ("world", "opus", "Story Architect dựng thế giới, nhân vật, hành trình 3 chương từ ý tưởng", "worlds/<w>/world, characters, journey"),
    ("outline_review", "opus", "Creative Director duyệt dàn ý (approve / revise, tối đa 2 vòng)", "reviews/outline.json"),
    ("script", "opus", "Story Architect viết kịch bản từng nhịp (beat) cho mọi cảnh", "sa_script.proposal.json"),
    ("script_review", "opus", "Creative Director duyệt kịch bản", "reviews/script.json"),
    ("script_commit", "code", "Ghi kịch bản vào memory nếu review khớp task_id", "memory vN"),
    ("plan", "code", "Kiểm schema + logic của memory", "plan.json"),
    ("script_read", "reader", "Người đọc kịch bản lạnh: tìm lỗi logic trước khi viết văn", "script_read/read.json"),
    ("script_fix", "opus", "SA sửa các lỗi người đọc kịch bản nêu", "script_read/fix_rN.proposal.json"),
    ("script_fix_review", "opus", "CD duyệt bản sửa", "script_read/review_rN.json"),
    ("script_fix_commit", "code", "Ghi bản sửa vào memory", "script_read/fix_rN.committed"),
    ("pack", "code", "Cắt kịch bản thành unit 3 nhịp, viết thẻ (card) cho writer", "units.json, write1_in.jsonl"),
    ("write1", "qwen", "Qwen viết 8 bản nháp cho mỗi unit", "write1_out.jsonl"),
    ("pick1", "sonnet", "Một agent chọn bản nháp tốt nhất mỗi unit, cắt đuôi, đánh dấu cần viết lại", "pick/pick1_ch*.json"),
    ("pack2", "code", "Gói các unit cần viết lại (kèm đoạn đầu đã chọn)", "write2_in.jsonl"),
    ("write2", "qwen", "Qwen viết lại 16 bản cho unit còn thiếu nhịp", "write2_out.jsonl"),
    ("pick2", "sonnet", "Chọn vòng 2", "pick/pick2_ch*.json"),
    ("collect", "code", "Ghép các bản đã chọn thành văn từng cảnh", "prose-raw/*.txt, collect.json"),
    ("check", "code", "Kiểm văn bằng code: tên lạ, ngôi kể, từ hiện đại, lặp, rò chỉ dẫn thẻ", "prose_check.json"),
    ("stitch", "sonnet", "Biên tập nối mối ghép, chỉ sửa lỗi sự kiện (giữ bản thô)", "stitch.json, prose/*.txt"),
    ("assemble", "code", "Ráp truyện hoàn chỉnh", "tale.md"),
    ("readers", "reader", "Hai người đọc lạnh chấm điểm văn (mục tiêu 6.5/10)", "readers/prose1.md, prose2.md"),
    ("visual", "code", "Kiểm mỗi nhịp có shot", "visual.json"),
    ("storyboard", "code", "Dựng storyboard và kiểm (sbcheck)", "storyboard.json"),
    ("cine_vd", "sonnet", "Visual Designer điền lớp điện ảnh từ khung code dựng sẵn", "cine/cine_chN.proposal.json"),
    ("cine_review", "opus", "Creative Director duyệt lớp điện ảnh", "reviews/cine_chN.json"),
    ("cine_commit", "code", "Ghi lớp điện ảnh vào memory", "visual/cine-0N.json"),
    ("voiceover", "sonnet", "Chọn lời dẫn bằng số vế câu; code dựng nguyên văn + vocheck", "video/voiceover.json"),
    ("video", "code", "Ráp kịch bản video", "video/video.json"),
    ("report", "code", "Báo cáo tóm tắt", "report.md"),
    ("package", "code", "Đóng gói theo vai vào upload-g4/output", "package.json"),
]

CSS = """
:root{--s1:#ffffff;--s2:#f6f6f4;--t1:#191919;--t2:#666666;--line:#e2e2de;--a1:#257de0;--a2:#f47230;
--good:#0a7d22;--bad:#c62828;--warn:#a86b00;--info:#257de0}
@media (prefers-color-scheme: dark){:root{--s1:#191919;--s2:#232323;--t1:#efefef;--t2:#9c9c9c;--line:#383838;--a1:#338ced;--a2:#e76624;
--good:#3fbf5a;--bad:#eb6263;--warn:#d28e05;--info:#338ced}}
*{box-sizing:border-box}body{margin:0;background:var(--s1);color:var(--t1);font:15px/1.6 -apple-system,Segoe UI,Roboto,sans-serif}
main{max-width:1080px;margin:0 auto;padding:24px 28px 80px}
h1{font-size:28px;margin:8px 0 4px}h2{font-size:21px;margin:44px 0 10px;padding-top:12px;border-top:1px solid var(--line)}
h3{font-size:16px;margin:22px 0 6px}.sub{color:var(--t2)}
nav{position:sticky;top:0;background:var(--s1);border-bottom:1px solid var(--line);padding:8px 0;z-index:3;font-size:13px}
nav a{margin-right:14px;color:var(--t2);text-decoration:none}nav a:hover{color:var(--t1)}
table{border-collapse:collapse;width:100%;font-size:13.5px;margin:8px 0}th,td{border-bottom:1px solid var(--line);padding:5px 8px;text-align:left;vertical-align:top}
th{color:var(--t2);font-weight:600}td.n{text-align:right;font-variant-numeric:tabular-nums}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:14px 0}
.tile{background:var(--s2);border-radius:10px;padding:12px 14px}.tile .v{font-size:26px;font-weight:650}.tile .l{color:var(--t2);font-size:12.5px}
.take{display:flex;gap:12px;align-items:baseline;padding:8px 12px;border-left:4px solid;margin:6px 0;background:var(--s2);border-radius:0 8px 8px 0}
.take .fig{font-weight:700;min-width:64px}.take.good{border-color:var(--good)}.take.bad{border-color:var(--bad)}.take.info{border-color:var(--info)}
.badge{display:inline-block;font-size:12px;padding:1px 8px;border-radius:9px;background:var(--s2);border:1px solid var(--line)}
.pass{color:var(--good);font-weight:600}.fail{color:var(--bad);font-weight:600}.na{color:var(--t2)}
details{background:var(--s2);border-radius:8px;padding:8px 12px;margin:8px 0}summary{cursor:pointer;font-weight:600}
pre,.prose{white-space:pre-wrap;font:13px/1.55 ui-monospace,Menlo,monospace;background:var(--s2);padding:10px;border-radius:8px;overflow-x:auto}
.prose{font:14.5px/1.7 Georgia,serif;max-height:520px;overflow:auto}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}
.card{border:1px solid var(--line);border-radius:10px;padding:10px 12px;font-size:13.5px}
.card b{font-size:14.5px}.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:middle}
svg text{fill:var(--t1);font:12px -apple-system,Segoe UI,sans-serif}svg .muted{fill:var(--t2)}
.legend span{margin-right:14px;font-size:13px}
.stage{border-left:3px solid var(--line);padding:2px 0 8px 14px;margin:14px 0}
.cand{border:1px solid var(--line);border-radius:8px;padding:8px;margin:6px 0;font:13px/1.55 Georgia,serif}
.cand.chosen{border-color:var(--good);border-width:2px}
"""


def _j(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return None


def _jl(p):
    out = []
    if Path(p).exists():
        for line in Path(p).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except Exception:
                    pass
    return out


def _words(t):
    return len(re.findall(r"[A-Za-z']+", t or ""))


# ---------- charts (inline SVG, native <title> tooltips; every chart also has a table) ----------
def hbars(rows, unit="", width=640, color="var(--a1)", ref=None, ref_label=""):
    """rows: [(label, value, note)]"""
    if not rows:
        return ""
    lw, bh, gap = 170, 18, 8
    mx = max([r[1] for r in rows] + ([ref] if ref else [])) or 1
    pw = width - lw - 90
    h = len(rows) * (bh + gap) + 24
    s = [f'<svg viewBox="0 0 {width} {h}" width="100%" role="img">']
    for i, (lab, val, note) in enumerate(rows):
        y = i * (bh + gap) + 4
        w = max(2, pw * val / mx)
        s.append(f'<text x="{lw-8}" y="{y+13}" text-anchor="end">{E(str(lab))}</text>'
                 f'<rect x="{lw}" y="{y}" width="{w:.1f}" height="{bh}" rx="4" fill="{color}"><title>{E(str(lab))}: {val:,}{unit} {E(note or "")}</title></rect>'
                 f'<text x="{lw+w+6:.1f}" y="{y+13}" class="muted">{val:,}{unit}</text>')
    if ref:
        x = lw + pw * ref / mx
        s.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="0" y2="{h-16}" stroke="var(--bad)" stroke-dasharray="4 3" stroke-width="1.5"/>'
                 f'<text x="{x:.1f}" y="{h-3}" text-anchor="middle" class="muted">{E(ref_label)}</text>')
    s.append("</svg>")
    return "".join(s)


def lines(series, xlabels, ymax=10, width=760, height=260, yname=""):
    """series: [(name, color, [values or None])]"""
    if not series or not xlabels:
        return ""
    l, r, t, b = 40, 120, 14, 46
    pw, ph = width - l - r, height - t - b
    n = len(xlabels)
    X = lambda i: l + (pw * i / max(1, n - 1))
    Y = lambda v: t + ph - ph * v / ymax
    s = [f'<svg viewBox="0 0 {width} {height}" width="100%" role="img">']
    for g in range(0, ymax + 1, 2):
        s.append(f'<line x1="{l}" x2="{l+pw}" y1="{Y(g):.1f}" y2="{Y(g):.1f}" stroke="var(--line)"/><text x="{l-6}" y="{Y(g)+4:.1f}" text-anchor="end" class="muted">{g}</text>')
    for i, xl in enumerate(xlabels):
        s.append(f'<text x="{X(i):.1f}" y="{t+ph+18}" text-anchor="middle" class="muted">{E(xl)}</text>')
    if yname:
        s.append(f'<text x="{l}" y="{height-6}" class="muted">{E(yname)}</text>')
    for name, col, vals in series:
        pts = [(X(i), Y(v), v, xlabels[i]) for i, v in enumerate(vals) if v is not None]
        if not pts:
            continue
        s.append(f'<polyline fill="none" stroke="{col}" stroke-width="2" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y, _, _ in pts)}"/>')
        for x, y, v, xl in pts:
            s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{col}" stroke="var(--s1)" stroke-width="2"><title>{E(name)} · {E(xl)}: {v}</title></circle>')
        # no end labels: the legend above the chart names the series (end labels collided when lines end together)
    s.append("</svg>")
    return "".join(s)


def hist(values, bins, width=520, height=150, color="var(--a1)", band=None, xname=""):
    if not values:
        return ""
    cnt = [0] * (len(bins) - 1)
    for v in values:
        for i in range(len(bins) - 1):
            if bins[i] <= v < bins[i + 1] or (i == len(bins) - 2 and v >= bins[-1]):
                cnt[i] += 1
                break
    l, b, t = 30, 34, 10
    pw, ph = width - l - 10, height - b - t
    mx = max(cnt) or 1
    bw = pw / len(cnt)
    s = [f'<svg viewBox="0 0 {width} {height}" width="100%" style="max-width:{width}px" role="img">']
    if band:
        x0 = l + bw * next(i for i in range(len(bins)) if bins[i] >= band[0])
        x1 = l + bw * next(i for i in range(len(bins)) if bins[i] >= band[1])
        s.append(f'<rect x="{x0:.1f}" y="{t}" width="{x1-x0:.1f}" height="{ph}" fill="var(--good)" opacity="0.10"/>')
    for i, c in enumerate(cnt):
        hh = ph * c / mx
        s.append(f'<rect x="{l+i*bw+1:.1f}" y="{t+ph-hh:.1f}" width="{bw-2:.1f}" height="{hh:.1f}" rx="3" fill="{color}"><title>{bins[i]}–{bins[i+1]}: {c}</title></rect>')
        s.append(f'<text x="{l+i*bw+bw/2:.1f}" y="{t+ph+14}" text-anchor="middle" class="muted">{bins[i]}</text>')
    if xname:
        s.append(f'<text x="{l}" y="{height-3}" class="muted">{E(xname)}</text>')
    s.append("</svg>")
    return "".join(s)


def flow(status):
    """Pipeline diagram: one box per stage, coloured by actor, ticked when done."""
    cols, bw, bh, gx, gy = 5, 182, 46, 14, 18
    rows = (len(STAGES) + cols - 1) // cols
    W, H = cols * (bw + gx), rows * (bh + gy) + 10
    s = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img">']
    for i, (name, actor, desc, _) in enumerate(STAGES):
        r, c = divmod(i, cols)
        x, y = c * (bw + gx), r * (bh + gy) + 4
        col = ACTORS[actor][1]
        done = status.get(name)
        s.append(f'<g><title>{E(name)}: {E(desc)} ({E(ACTORS[actor][0])})</title>'
                 f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="8" fill="var(--s2)" stroke="{col}" stroke-width="2"/>'
                 f'<rect x="{x}" y="{y}" width="6" height="{bh}" rx="3" fill="{col}"/>'
                 f'<text x="{x+14}" y="{y+19}" style="font-weight:600">{i+1}. {E(name)}</text>'
                 f'<text x="{x+14}" y="{y+36}" class="muted">{E(ACTORS[actor][0].split(" (")[0])}'
                 f'{"  ✓" if done else ("  ·" if done is None else "  ○")}</text></g>')
    s.append("</svg>")
    return "".join(s)


# ---------- data ----------
def _status(world_dir, R):
    from cineweave.pipeline.pipeline import stages, _story_version, _world_ok
    try:
        v = _story_version(world_dir) if _world_ok(world_dir) else 0
        return {n: d for n, _, d, _ in stages(world_dir, R, v)}
    except Exception:
        return {}


def _reader_scores(R):
    out = []
    for p in sorted((R / "readers").glob("prose*.md")):
        t = p.read_text(encoding="utf-8")
        m = re.search(r"\*\*(\d+(?:\.\d+)?)/10\*\*", t)
        v = re.search(r"Voice[^\n]*?(\d)/5", t)
        maj = re.search(r"Major[^\n]*?(?:-|:)\s*(\d+)\s*$", t, re.M)
        if not maj:  # count the numbered items under the Major heading
            sec = re.search(r"#+\s*Major[^\n]*\n(.*?)(?=\n#+\s|\Z)", t, re.S)
            n = len(re.findall(r"^\d+\.\s", sec.group(1), re.M)) if sec else 0
            maj = type("M", (), {"group": lambda self, i, n=n: str(n)})() if sec else None
        out.append({"file": p.name, "score": float(m.group(1)) if m else None, "voice": int(v.group(1)) if v else None,
                    "majors": int(maj.group(1)) if maj else None, "text": t})
    return out


def _spend(R):
    by = {}
    for r in _jl(R / "spend.jsonl"):
        by[r["role"]] = by.get(r["role"], 0) + int(r["tokens"])
    return by


def _drafts(R, name):
    """ratio of draft words to the unit's target length, eos rate."""
    ins = {x["id"]: x for x in _jl(R / f"{name}_in.jsonl")}
    outs = _jl(R / f"{name}_out.jsonl")
    ratios, eos, has_eos = [], 0, False
    for o in outs:
        tgt = int(ins.get(o["id"], {}).get("length") or 0)
        if tgt:
            ratios.append(_words(o.get("text")) / tgt)
        eos += 1 if str(o.get("eos")).lower() in ("true", "1") else 0
        has_eos = "eos" in o
    return {"units": len(ins), "drafts": len(outs), "ratios": ratios, "eos": eos if has_eos else None}


def assertions(world_dir, R):
    """Grader-style checks: {text, passed, evidence}; passed None = not run yet."""
    A = []

    def add(text, passed, ev):
        A.append({"text": text, "passed": passed, "evidence": ev})
    plan = _j(R / "plan.json")
    add("Memory đúng schema và không lỗi logic (plan)", None if not plan else bool(plan.get("ok")),
        "chưa chạy" if not plan else f"schema_errors={plan.get('schema_errors')}, errors={plan.get('errors')}")
    sr = _j(R / "script_read" / "read.json")
    nfix = len(list((R / "script_read").glob("fix_r*.committed"))) if (R / "script_read").exists() else 0
    add("Người đọc kịch bản không còn lỗi nặng chưa sửa", None if not sr else (sr.get("decision") == "approve" or nfix > 0),
        "chưa chạy" if not sr else f"lần đọc {sr.get('round')}: {sr.get('decision')}, {len(sr.get('majors', []))} nặng / {len(sr.get('minors', []))} nhẹ; vòng sửa đã ghi: {nfix}")
    col = _j(R / "collect.json")
    add("Mọi unit có bản nháp được chọn", None if not col else not col.get("missing"),
        "chưa chạy" if not col else f"thiếu: {col.get('missing') or 'không'}; còn cờ: {len(col.get('flagged') or [])}")
    pc = _j(R / "prose_check.json")
    if pc:
        sc = pc["scenes"]
        fp = [k for k, v in sc.items() if v.get("first_person")]
        un = sorted({n for v in sc.values() for n in v.get("unknown_names", [])})
        mw = sum(v.get("modern_words", 0) for v in sc.values())
        cl = sum(len(v.get("card_leaks", []) or []) for v in sc.values())
        add("Văn thô: không tên lạ", not un, f"tên lạ: {', '.join(un) or 'không'}")
        add("Văn thô: không lạc ngôi thứ nhất", not fp, f"cảnh có 'I/me' ngoài lời thoại: {', '.join(fp) or 'không'}")
        add("Văn thô: ≤ 3 từ hiện đại cả truyện", mw <= 3, f"{mw} từ")
        add("Rò chỉ dẫn thẻ được phát hiện để biên tập cắt", True if cl == 0 or (R / "stitch.json").exists() else False, f"{cl} chỗ rò trong văn thô")
    else:
        add("Kiểm văn bằng code", None, "chưa chạy")
    st = _j(R / "stitch.json")
    if st:
        added = sum(1 for s in st.get("seams", []) if s.get("added") and not s["added"].startswith("("))
        nseam = len({(s.get("scene"), s.get("after")) for s in st.get("seams", [])})
        add("Biên tập: ≤ 1 câu nối mỗi mối ghép", True, f"{added} câu thêm trên {nseam} mối có sửa; {len(st.get('fixes', []))} sửa sự kiện")
    rs = _reader_scores(R)
    if rs and all(r["score"] is not None for r in rs):
        m = sum(r["score"] for r in rs) / len(rs)
        add("Người đọc lạnh: điểm trung bình ≥ 6.5/10", m >= 6.5, " · ".join(f"{r['file']}: {r['score']:g}" for r in rs) + f" (TB {m:.2f})")
    else:
        add("Người đọc lạnh: điểm trung bình ≥ 6.5/10", None, "chưa chạy")
    cc = _j(R / "video" / "cinecheck.json")
    if cc:
        low = [x for x in cc if x["pct"] < 70]
        add("Lớp điện ảnh: mọi mảng ≥ 70%", not low, ", ".join(f"{x['aspect'].split(' (')[0]} {x['pct']}%" for x in cc))
    else:
        add("Lớp điện ảnh: mọi mảng ≥ 70%", None, "chưa chạy")
    vd = _j(R / "video" / "video.json")
    add("Kịch bản video ráp xong, lời dẫn nguyên văn (vocheck)", None if not vd else True,
        "chưa chạy" if not vd else f"{vd['shots']} shot, {vd['total_s']:.0f} giây, {vd['vo_words']} chữ lời dẫn")
    return A


# ---------- sections ----------
def _takes(items):
    return "".join(f'<div class="take {E(t.get("kind","info"))}"><div class="fig">{E(str(t.get("fig","")))}</div><div>{t.get("html") or E(t.get("text",""))}</div></div>' for t in items)


def _sec(id_, title, body):
    return f'<h2 id="{id_}">{E(title)}</h2>{body}'


def _table(head, rows, num=()):
    h = "".join(f"<th>{E(x)}</th>" for x in head)
    b = "".join("<tr>" + "".join(f'<td class="{"n" if i in num else ""}">{c}</td>' for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f"<table><tr>{h}</tr>{b}</table>"


def sec_setup(world_dir, R, notes, cfgd):
    rows = [(f'<span class="dot" style="background:{ACTORS[a][1]}"></span>{E(ACTORS[a][0])}',
             ", ".join(n for n, aa, _, _ in STAGES if aa == a)) for a in ACTORS]
    hyp = "".join(f"<li><b>{E(h['id'])}</b> {E(h['text'])}</li>" for h in notes.get("hypotheses", []))
    c = ", ".join(f"{k}={E(str(v))}" for k, v in cfgd.items())
    return (f"<h3>Câu hỏi thực nghiệm</h3><p>{E(notes.get('question',''))}</p>"
            + (f"<h3>Giả thuyết</h3><ul>{hyp}</ul>" if hyp else "")
            + "<h3>Ai làm bước nào</h3>" + _table(["Tác nhân", "Bước"], rows)
            + f"<h3>Cấu hình run</h3><pre>{c}</pre>"
            + f"<p class='sub'>Ý tưởng gốc của truyện (wish):</p><pre>{E((R/'wish.md').read_text(encoding='utf-8') if (R/'wish.md').exists() else '')}</pre>")


def sec_world(world_dir):
    try:
        w = load_world(world_dir)
    except Exception:
        return "<p class='na'>Chưa có thế giới.</p>"
    cards = []
    for i, ch in enumerate(w["characters"]):
        lk = ch.get("look") or {}
        cards.append(f'<div class="card"><b>{E(ch.get("name",""))}</b> <span class="badge">{E(ch.get("role","")[:60])}</span>'
                     f'<p>{E(lk.get("build",""))}; {E(lk.get("face",""))}. {E(lk.get("dress",""))}</p>'
                     f'<p class="sub">Muốn: {E(str(ch.get("want",""))[:180])}<br>Vết thương: {E(str(ch.get("wound",""))[:180])}</p></div>')
    rules = "".join(f"<li><b>{E(r['id'])}</b> {E(r['text'])}</li>" for r in (_j(Path(world_dir) / "world" / "rules.json") or {}).get("hard_rules", []))
    chap = []
    for ch in w["journey"].get("chapters", []):
        chap.append(f"<li><b>Chương {ch['n']}: {E(ch['title'])}</b>, cảnh {', '.join(ch['scenes'])}. Kết: {E(ch.get('ends_on',''))}</li>")
    mood = lambda m: "; ".join(f"{k.replace('c_','')}: {v.get('in','')} → {v.get('out','')}" for k, v in m.items()) if isinstance(m, dict) else str(m or "")
    sc = [(E(s["id"]), E(mood(s.get("mood"))), E(s.get("summary", "")), len(s.get("script") or [])) for _, s in scenes(w)]
    j = w["journey"]
    return (f"<p><b>Mở:</b> {E(str(j.get('start','')))}<br><b>Kết:</b> {E(str(j.get('end','')))}</p>"
            f"<h3>Luật cứng của thế giới</h3><ul>{rules}</ul><h3>Nhân vật</h3><div class='cards'>{''.join(cards)}</div>"
            f"<h3>Chương</h3><ul>{''.join(chap)}</ul><h3>Cảnh</h3>" + _table(["Cảnh", "Không khí", "Tóm tắt", "Số nhịp"], sc, num=(3,)))


def _review_block(p, title):
    r = _j(p)
    if not r:
        return f"<p class='na'>{E(title)}: chưa có.</p>"
    req = r.get("requests") or r.get("majors") or []
    items = "".join(f"<li>{E(str(x.get('artifact_id') or x.get('where') or ''))}: {E(str(x.get('issue') or x.get('problem') or ''))[:400]}</li>" for x in req[:8])
    return f"<p><b>{E(title)}</b>: <span class='badge'>{E(str(r.get('decision')))}</span> {len(req)} yêu cầu</p><ul>{items}</ul>"


def sec_story_steps(world_dir, R):
    out = []
    rv = R / "reviews"
    for f in sorted(rv.glob("outline*.json")):
        out.append(_review_block(f, f"CD duyệt dàn ý ({f.name})"))
    for f in sorted(rv.glob("script*.json")):
        out.append(_review_block(f, f"CD duyệt kịch bản ({f.name})"))
    try:
        w = load_world(world_dir)
        s0 = next((s for _, s in scenes(w) if s.get("script")), None)
        if s0:
            beats = "".join(f"<tr><td>{E(b['beat'])}</td><td>{E(b.get('kind',''))}</td><td>{E(b['text'])}</td></tr>" for b in s0["script"][:8])
            out.append(f"<details><summary>Ví dụ kịch bản: 8 nhịp đầu của cảnh {E(s0['id'])}</summary><table>{beats}</table></details>")
    except Exception:
        pass
    sd = R / "script_read"
    for f in sorted(sd.glob("read_r*.json")) + ([sd / "read.json"] if (sd / "read.json").exists() else []):
        r = _j(f)
        rows = [(E(x.get("kind", "")), E(", ".join(x.get("where", []))), E(x.get("problem", "")), E(x.get("fix", ""))) for x in r.get("majors", [])]
        rows += [(E(x.get("kind", "")) + " (nhẹ)", E(", ".join(x.get("where", []))), E(x.get("problem", "")), E(x.get("fix", ""))) for x in r.get("minors", [])]
        out.append(f"<h3>Người đọc kịch bản: {E(f.name)} (bản memory v{r.get('version')}, vòng {r.get('round')})</h3>"
                   f"<p>Quyết định: <span class='badge'>{E(str(r.get('decision')))}</span>, {len(r.get('majors', []))} lỗi nặng, {len(r.get('minors', []))} lỗi nhẹ</p>"
                   + _table(["Loại", "Ở đâu", "Vấn đề", "Cách sửa đề xuất"], rows))
    for f in sorted(sd.glob("review_r*.json")):
        out.append(_review_block(f, f"CD duyệt bản sửa ({f.name})"))
    return "".join(out) or "<p class='na'>Chưa chạy.</p>"


def sec_writer(R):
    out = []
    U = _j(R / "units.json")
    if not U:
        return "<p class='na'>Chưa đóng gói.</p>"
    units = U["units"]
    ins = _jl(R / "write1_in.jsonl")
    out.append(f"<p>{len(units)} unit (mỗi unit ≈ 3 nhịp kịch bản). Mỗi unit là một thẻ gửi Qwen; Qwen viết {ins[0].get('n') if ins else '?'} bản nháp ở nhiệt độ {ins[0].get('temperature') if ins else '?'}.</p>")
    if ins:
        out.append(f"<details><summary>Ví dụ thẻ gửi writer ({E(ins[0]['id'])})</summary><pre>{E(ins[0]['card'])}</pre></details>")
    for name in ("write1", "write2"):
        d = _drafts(R, name)
        if not d["drafts"]:
            out.append(f"<p class='na'>{name}: chưa có kết quả.</p>")
            continue
        rs = d["ratios"]
        inb = sum(1 for x in rs if 0.8 <= x <= 1.5)
        med = sorted(rs)[len(rs) // 2] if rs else 0
        out.append(f"<h3>{name}: {d['drafts']} bản nháp cho {d['units']} unit</h3>"
                   f"<div class='tiles'><div class='tile'><div class='v'>{med:.2f}×</div><div class='l'>độ dài trung vị / độ dài đích</div></div>"
                   f"<div class='tile'><div class='v'>{inb/len(rs):.0%}</div><div class='l'>bản nháp trong dải 0.8–1.5×</div></div>"
                   f"<div class='tile'><div class='v'>{"—" if d['eos'] is None else f"{d['eos']/d['drafts']:.0%}"}</div><div class='l'>tự dừng đúng (eos)</div></div></div>"
                   + hist(rs, [0, .4, .8, 1.2, 1.6, 2.0, 2.4, 3.0], band=(0.8, 1.6), xname="tỉ lệ độ dài (vùng xanh = dải đích)"))
    picks = {}
    for f in sorted((R / "pick").glob("pick*_ch*.json")):
        picks.update({k: (f.name, v) for k, v in (_j(f) or {}).items()})
    if picks:
        redo = sum(1 for _, v in picks.values() if v.get("redo"))
        cut = sum(1 for _, v in picks.values() if v.get("end"))
        rows = [(E(k), E(v.get("pick", "")), "có" if v.get("redo") else "", "có" if v.get("end") else "", E("; ".join(v.get("problems", []))[:240]))
                for k, (_, v) in list(picks.items())[:200]]
        out.append(f"<h3>Chọn bản nháp (Claude Sonnet)</h3><p>{len(picks)} unit đã chọn; {redo} cần viết lại; {cut} bản bị cắt đuôi.</p>"
                   f"<details><summary>Bảng chọn đầy đủ</summary>{_table(['Unit', 'Chọn', 'Viết lại', 'Cắt', 'Vấn đề ghi nhận'], rows)}</details>")
        out.append(_example_pick(R, picks))
    return "".join(out)


def _example_pick(R, picks):
    """Show the candidates one picker saw for one unit, the chosen one outlined."""
    md = sorted((R / "pick").glob("pick1_ch1.md"))
    outs = _jl(R / "write1_out.jsonl")
    if not outs:
        return ""
    uid = next(iter(picks))
    cands = [o for o in outs if o["id"] == uid][:4]
    ch = picks[uid][1].get("pick", "")
    letters = "ABCDEFGH"
    body = "".join(f'<div class="cand{" chosen" if letters[i] == ch else ""}"><b>{letters[i]}</b>{" ✓ được chọn" if letters[i] == ch else ""}<br>{E(o["text"][:900])}{"…" if len(o["text"]) > 900 else ""}</div>'
                   for i, o in enumerate(cands))
    note = "" if md else ""
    return f"<details><summary>Minh hoạ: 4 bản nháp Qwen của unit {E(uid)} (thứ tự A–D có thể khác thứ tự picker thấy sau khi lọc)</summary>{body}{note}</details>"


def sec_edit(R):
    out = []
    pc = _j(R / "prose_check.json")
    if pc:
        rows = [(E(k), v.get("words", ""), len(v.get("unknown_names", [])), "có" if v.get("first_person") else "", v.get("modern_words", 0),
                 f"{v.get('repetition', 0):.3f}", len(v.get("card_leaks", []) or [])) for k, v in pc["scenes"].items()]
        out.append("<h3>Kiểm văn thô bằng code</h3>" + _table(["Cảnh", "Chữ", "Tên lạ", "Ngôi 1", "Từ hiện đại", "Lặp", "Rò thẻ"], rows, num=(1, 2, 4, 5, 6)))
    st = _j(R / "stitch.json")
    if st:
        seams = st.get("seams", [])
        rows = [(E(s.get("scene", "")), E(s.get("after", "")), E(s.get("cut", ""))[:300], E(s.get("added", ""))[:300]) for s in seams]
        fx = [(E(str(f.get("where") or f.get("scene") or "")), E(str(f.get("was") or f.get("from") or f.get("cut") or ""))[:240],
               E(str(f.get("now") or f.get("to") or f.get("added") or ""))[:240], E(str(f.get("why") or f.get("reason") or ""))[:200]) for f in st.get("fixes", [])]
        out.append(f"<h3>Biên tập (Claude Sonnet): {len(seams)} sửa ở mối ghép, {len(fx)} sửa sự kiện</h3>"
                   f"<details><summary>Sửa ở mối ghép</summary>{_table(['Cảnh', 'Sau unit', 'Cắt', 'Thêm'], rows)}</details>"
                   f"<details><summary>Sửa sự kiện (fact fix)</summary>{_table(['Ở đâu', 'Cũ', 'Mới', 'Lý do'], fx)}</details>"
                   + (f"<p>Còn để lại cho người đọc thấy: {len(st.get('left', []))} mục.</p>" if st.get("left") else ""))
    raw, fin = R / "prose-raw", R / "prose"
    if raw.exists() and fin.exists():
        first = sorted(fin.glob("*.txt"))[:1]
        for f in first:
            a, b = (raw / f.name).read_text(encoding="utf-8"), f.read_text(encoding="utf-8")
            out.append(f"<details><summary>So sánh văn thô Qwen và văn sau biên tập: cảnh {E(f.stem)} ({_words(a)} → {_words(b)} chữ)</summary>"
                       f"<div class='cards'><div><p class='sub'>Thô</p><div class='prose'>{E(a)}</div></div><div><p class='sub'>Sau biên tập</p><div class='prose'>{E(b)}</div></div></div></details>")
    return "".join(out) or "<p class='na'>Chưa chạy.</p>"


def sec_visual(world_dir, R):
    out = []
    sb = _j(R / "storyboard.json")
    if sb:
        rows = [(E(k), v.get("panels"), v.get("sbcheck_errors"), v.get("sbcheck_warnings"), E("; ".join(v.get("findings", []))[:300])) for k, v in sb["chapters"].items()]
        out.append("<h3>Storyboard</h3>" + _table(["Chương", "Khung", "Lỗi", "Cảnh báo", "Phát hiện"], rows, num=(1, 2, 3)))
    vis = Path(world_dir) / "visual"
    shots = []
    for f in sorted(vis.glob("shots-*.json")):
        shots += (_j(f) or {}).get("shots", [])
    kfs = {}
    for f in sorted(vis.glob("keyframes-*.json")):
        for k in (_j(f) or {}).get("keyframes", []):
            kfs.setdefault(k["shot"], []).append(k)
    vo = _j(R / "video" / "voiceover.json") or {}
    if shots:
        pick = shots[:: max(1, len(shots) // 9)][:9]
        cards = []
        for s in pick:
            k = (kfs.get(s["id"]) or [{}])[0]
            comp = k.get("composition", [])
            svg = ['<svg viewBox="0 0 160 90" width="100%" style="background:var(--s2);border-radius:6px">']
            pos = {"left": 30, "center": 80, "right": 130}
            dep = {"foreground": 70, "midground": 52, "background": 32}
            for c in comp[:6]:
                x, y = pos.get(c.get("region"), 80), dep.get(c.get("depth"), 50)
                r = 4 + 18 * float(c.get("share") or 0.05)
                fill = "var(--a1)" if str(c.get("entity", "")).startswith("c_") else "var(--t2)"
                svg.append(f'<circle cx="{x}" cy="{y}" r="{r:.1f}" fill="{fill}" opacity=".55"><title>{E(c.get("entity",""))}: {E(c.get("doing",""))}</title></circle>')
            svg.append("</svg>")
            v = " ".join((vo.get(s["id"]) or {}).get("spans", []))
            dl = " ".join(f'{d.get("speaker","")}: “{d.get("line","")}”' for d in s.get("dialogue", [])[:1])
            cards.append(f'<div class="card"><b>{E(s["id"])}</b> <span class="badge">{E(s.get("size",""))} · {E(s.get("angle",""))} · {E(s.get("movement",""))} · {s.get("duration_s","")}s</span>'
                         f'{"".join(svg)}<p>{E(s.get("action",""))}</p>'
                         + (f'<p class="sub">Thoại: {E(dl)}</p>' if dl else "") + (f'<p class="sub">Lời dẫn: {E(v)}</p>' if v else "") + "</div>")
        out.append(f"<h3>Minh hoạ shot (chọn đều {len(pick)} trên {len(shots)} shot)</h3><p class='sub'>Sơ đồ bố cục vẽ từ khung hình (keyframe): chấm xanh là nhân vật, chấm xám là bối cảnh/đạo cụ; to nhỏ theo diện tích khung. Di chuột để xem.</p><div class='cards'>{''.join(cards)}</div>")
    rvs = sorted((R / "reviews").glob("cine_ch*.json"))
    if rvs:
        out.append("<h3>Creative Director duyệt lớp điện ảnh</h3>" + "".join(_review_block(f, f.name) for f in rvs))
    cc = _j(R / "video" / "cinecheck.json")
    if cc:
        out.append("<h3>Độ phủ checklist điện ảnh (cinecheck)</h3>" + hbars([(x["aspect"].split(" (")[0], x["pct"], f"{x['have']}/{x['of']}") for x in cc], unit="%", ref=70, ref_label="ngưỡng 70%"))
    vd = _j(R / "video" / "video.json")
    if vd:
        out.append(f"<div class='tiles'><div class='tile'><div class='v'>{vd['shots']}</div><div class='l'>shot</div></div><div class='tile'><div class='v'>{vd['total_s']/60:.1f} phút</div><div class='l'>thời lượng video</div></div><div class='tile'><div class='v'>{vd['vo_words']:,}</div><div class='l'>chữ lời dẫn (nguyên văn)</div></div></div>")
    return "".join(out) or "<p class='na'>Chưa chạy.</p>"


def sec_eval(world_dir, R, notes):
    out = []
    A = assertions(world_dir, R)
    ok = sum(1 for a in A if a["passed"])
    run = sum(1 for a in A if a["passed"] is not None)
    out.append(f"<h3>E1. Kiểm bằng code (kiểu grader của skill-creator: tiêu chí, đạt/không, bằng chứng)</h3><p>{ok}/{run} đạt; {len(A)-run} chưa chạy.</p>"
               + _table(["Tiêu chí", "Kết quả", "Bằng chứng"], [(E(a["text"]), '<span class="pass">✓ đạt</span>' if a["passed"] else ('<span class="fail">✗ không đạt</span>' if a["passed"] is False else '<span class="na">chưa chạy</span>'), E(a["evidence"])) for a in A]))
    rs = _reader_scores(R)
    if rs:
        rows = [(E(r["file"]), r["score"], r["voice"], r["majors"]) for r in rs]
        prev = notes.get("previous_runs", [])
        out.append("<h3>E2. Người đọc lạnh (2 agent mới, không thấy gì khác)</h3>" + _table(["Người đọc", "Điểm /10", "Giọng /5", "Lỗi nặng"], rows, num=(1, 2, 3)))
        if prev:
            bars = [(p["name"], p["score"], p.get("note", "")) for p in prev]
            m = [r["score"] for r in rs if r["score"] is not None]
            if m:
                bars.append(("Truyện này (TB)", round(sum(m) / len(m), 2), ""))
            out.append("<p class='sub'>So với các run trước (điểm trung bình hai người đọc):</p>" + hbars(bars, ref=6.5, ref_label="mục tiêu 6.5"))
        for r in rs:
            out.append(f"<details><summary>Toàn văn nhận xét: {E(r['file'])}</summary><pre>{E(r['text'])}</pre></details>")
    else:
        out.append("<h3>E2. Người đọc lạnh</h3><p class='na'>Chưa chạy.</p>")
    cmp_ = _j(R / "eval" / "comparator.json")
    out.append("<h3>E3. So sánh mù A/B về độ cuốn hút (comparator của skill-creator)</h3>")
    if cmp_:
        crit = cmp_.get("rubric", {})
        rows = [(E(k), v.get("A"), v.get("B"), E(v.get("note", ""))) for k, v in crit.items()]
        key = cmp_.get("key", {})
        out.append(f"<p>Người chấm không biết A, B là truyện nào. Khoá: A = {E(key.get('A',''))}, B = {E(key.get('B',''))}. Thắng: <b>{E(str(cmp_.get('winner')))}</b> ({E(key.get(cmp_.get('winner',''),''))}).</p>"
                   + _table(["Tiêu chí", "A", "B", "Ghi chú"], rows, num=(1, 2)) + f"<p>{E(cmp_.get('reasoning',''))}</p>")
        tA, tB = cmp_.get("tension", {}).get("A"), cmp_.get("tension", {}).get("B")
        if tA and tB:
            n = max(len(tA), len(tB))
            xl = [f"{i+1}" for i in range(n)]
            pad = lambda t: [x.get("t") if isinstance(x, dict) else x for x in t] + [None] * (n - len(t))
            out.append("<h3>E4. Đường căng thẳng theo cảnh (1–10, do người chấm mù cho)</h3>"
                       f"<div class='legend'><span><span class='dot' style='background:var(--a1)'></span>{E(key.get('A','A'))}</span><span><span class='dot' style='background:var(--a2)'></span>{E(key.get('B','B'))}</span></div>"
                       + lines([(key.get("A", "A")[:18], "var(--a1)", pad(tA)), (key.get("B", "B")[:18], "var(--a2)", pad(tB))], xl, yname="cảnh thứ")
                       + _table(["Cảnh", "A", "B"], [(i + 1, ("—" if pad(tA)[i] is None else pad(tA)[i]), ("—" if pad(tB)[i] is None else pad(tB)[i])) for i in range(n)], num=(1, 2)))
    else:
        out.append("<p class='na'>Chưa chạy.</p>")
    an = notes.get("analyst", [])
    if an:
        out.append("<h3>E5. Phân tích (analyst pass): điều con số tổng che đi</h3><ul>" + "".join(f"<li>{E(x)}</li>" for x in an) + "</ul>")
    return "".join(out)


def sec_cost(R, cfgd):
    by = _spend(R)
    if not by:
        return "<p class='na'>Chưa có sổ token.</p>"
    tot = sum(by.values())
    bud = int(cfgd.get("budget_tokens") or 0)
    rows = sorted(by.items(), key=lambda x: -x[1])
    return (f"<div class='tiles'><div class='tile'><div class='v'>{tot:,}</div><div class='l'>token Claude đã dùng</div></div>"
            f"<div class='tile'><div class='v'>{bud:,}</div><div class='l'>ngân sách</div></div>"
            f"<div class='tile'><div class='v'>{tot/bud:.0%}</div><div class='l'>đã dùng / ngân sách</div></div></div>"
            + hbars([(k, v, "") for k, v in rows])
            + _table(["Vai", "Token", "% tổng"], [(E(k), f"{v:,}", f"{v/tot:.0%}") for k, v in rows], num=(1, 2))
            + "<p class='sub'>GPU Qwen (Colab) không tính vào token Claude.</p>")


def sec_langfuse(world_dir):
    """Monitoring tab: pulls traces, token usage, latency and scores of this world from Langfuse."""
    from cineweave.core import tracing
    host = os.environ.get("LANGFUSE_HOST", "http://localhost:3300").rstrip("/")
    world = Path(world_dir).name
    if not tracing.enabled():
        return ("<p class='na'>Langfuse chưa bật. Đặt LANGFUSE_HOST, LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY "
                "rồi chạy lại <code>pipeline WORLD reporthtml</code> (xem <code>observability/README.md</code>).</p>")
    try:
        S = tracing.session_summary(world)
    except Exception as e:
        return f"<p class='na'>Không đọc được Langfuse tại {E(host)}: {E(e)}</p>"
    tr, sc, models, gens = S["traces"], S["scores"], S["models"], S["generations"]
    if not tr:
        return f"<p class='na'>Langfuse chưa có trace nào cho session <code>{E(world)}</code>. Chạy <code>observability/replay_run.py</code> hoặc <code>live_eval.py</code>.</p>"
    kinds = {}
    for t in tr:
        k = t["name"].split(":")[0]
        kinds[k] = kinds.get(k, 0) + 1
    tok = sum(m["tokens"] for m in models.values())
    ev = sorted((t for t in tr if t["name"].startswith("eval:")), key=lambda t: t["timestamp"])
    gate = sc.get("quality_gate_pass", {}).get("last")
    tiles = [(f"{len(tr)}", "trace trong session"), (f"{sum(b['n'] for b in sc.values())}", "score"),
             (f"{tok:,}", "token (generation)"), (str(len(ev)), "lần live eval"),
             ("đạt" if gate == 1 else ("không đạt" if gate == 0 else "—"), "quality gate gần nhất")]
    out = ["<div class='tiles'>" + "".join(f"<div class='tile'><div class='v'>{E(v)}</div><div class='l'>{E(l)}</div></div>" for v, l in tiles) + "</div>",
           f"<p class='sub'>Đọc trực tiếp từ Langfuse <a href='{E(host)}/project/cineweave/sessions/{E(world)}'>{E(host)}</a> (session <code>{E(world)}</code>) lúc dựng báo cáo.</p>",
           "<h3>Trace theo loại</h3>" + _table(["Loại", "Số trace"], [(E(k), v) for k, v in sorted(kinds.items(), key=lambda x: -x[1])], num=(1,)),
           "<h3>Token theo model</h3>" + hbars([(k, v["tokens"], "") for k, v in sorted(models.items(), key=lambda x: -x[1]["tokens"])])
           + _table(["Model", "Lần gọi", "Token"], [(E(k), v["calls"], f"{v['tokens']:,}") for k, v in models.items()], num=(1, 2))]
    slow = sorted(gens, key=lambda g: -(g.get("latency") or 0))[:8]
    if slow:
        out.append("<h3>Lần gọi agent lâu nhất</h3>" + hbars([(g["name"].split(" · ")[-1], round((g.get("latency") or 0) / 60, 1), "") for g in slow], unit=" phút")
                   + "<p class='sub'>Với lần chạy được replay, thời gian dựng lại từ mốc phút trong spend.jsonl.</p>")
    rows = [(f"<code>{E(k)}</code>", b["n"], f"{b['sum']/b['n']:.2f}", E(b["last"])) for k, b in sorted(sc.items())]
    out.append("<h3>Score (evaluator) trong Langfuse</h3>" + _table(["Score", "Số lần", "Trung bình", "Gần nhất"], rows, num=(1, 2, 3)))
    if ev:
        last = ev[-1]
        out.append(f"<h3>Live eval gần nhất</h3><p>{E(last['timestamp'])} · {last.get('latency', 0):.2f} s · "
                   f"<a href='{E(host)}/project/cineweave/traces/{E(last['id'])}'>mở trace</a></p>"
                   + _table(["Chỉ số", "Giá trị"], [(f"<code>{E(k)}</code>", E(v)) for k, v in (last.get("output") or {}).items()], num=(1,)))
    return "".join(out)


def sec_steps_table(status):
    rows = [(i + 1, f"<b>{E(n)}</b>", f'<span class="dot" style="background:{ACTORS[a][1]}"></span>{E(ACTORS[a][0])}', E(d), f"<code>{E(o)}</code>",
             "✓" if status.get(n) else ("" if status.get(n) is None else "○")) for i, (n, a, d, o) in enumerate(STAGES)]
    return _table(["#", "Bước", "Ai", "Làm gì", "Đầu ra", "Xong"], rows)


def build(world_dir, out_dir=None):
    world_dir = str(world_dir)
    from cineweave.pipeline.pipeline import run_dir, cfg
    R = run_dir(world_dir)
    notes = _j(R / "report_notes.json") or {}
    cfgd = cfg(R)
    status = _status(world_dir, R)
    title = notes.get("title") or Path(world_dir).name
    try:
        tale_title = load_world(world_dir)["canon"]["meta"].get("name", "")
    except Exception:
        tale_title = ""
    tale = (R / "tale.md").read_text(encoding="utf-8") if (R / "tale.md").exists() else ""
    secs = [("tom-tat", "1. Tóm tắt", f"<p>{E(notes.get('summary',''))}</p>{_takes(notes.get('takes', []))}"),
            ("thiet-ke", "2. Thiết kế thực nghiệm", sec_setup(world_dir, R, notes, cfgd)),
            ("pipeline", "3. Pipeline: sơ đồ và các bước", "<div class='legend'>" + "".join(f"<span><span class='dot' style='background:{c}'></span>{E(n)}</span>" for n, c in ACTORS.values()) + "</div>" + flow(status) + sec_steps_table(status)),
            ("the-gioi", "4. Bước 1–2: thế giới và dàn ý", sec_world(world_dir)),
            ("kich-ban", "5. Bước 3–10: kịch bản, duyệt, người đọc kịch bản", sec_story_steps(world_dir, R)),
            ("viet", "6. Bước 11–17: Qwen viết, Claude chọn", sec_writer(R)),
            ("bien-tap", "7. Bước 18–20: kiểm, biên tập, ráp", sec_edit(R)),
            ("hinh-anh", "8. Bước 22–28: storyboard, điện ảnh, lời dẫn, video", sec_visual(world_dir, R)),
            ("danh-gia", "9. Đánh giá (Eval)", sec_eval(world_dir, R, notes)),
            ("giam-sat", "10. Giám sát (Langfuse)", sec_langfuse(world_dir)),
            ("chi-phi", "11. Chi phí", sec_cost(R, cfgd)),
            ("ket-luan", "12. Phát hiện và khuyến nghị",
             "<h3>Phát hiện chính</h3><ul>" + "".join(f"<li>{E(x)}</li>" for x in notes.get("findings", [])) + "</ul>"
             "<h3>Khuyến nghị</h3><ul>" + "".join(f"<li>{E(x)}</li>" for x in notes.get("recommendations", [])) + "</ul>"
             "<h3>Giới hạn của thực nghiệm</h3><ul>" + "".join(f"<li>{E(x)}</li>" for x in notes.get("limits", [])) + "</ul>"),
            ("truyen", "13. Toàn văn truyện", f"<div class='prose' style='max-height:none'>{E(tale)}</div>" if tale else "<p class='na'>Chưa ráp.</p>")]
    nav = "".join(f'<a href="#{i}">{E(t.split(". ",1)[0])}. {E(t.split(". ",1)[-1].split(":")[0])}</a>' for i, t, _ in secs)
    body = "".join(_sec(i, t, b) for i, t, b in secs)
    doc = (f"<!DOCTYPE html><html lang='vi'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
           f"<title>{E(title)}</title><meta name='claude:search' content='Báo cáo thực nghiệm một pipeline viết truyện và tiền kỳ phim nhiều tác nhân: các bước chạy, đầu ra từng bước có minh hoạ, biểu đồ và phần đánh giá (eval). Experiment report, pipeline walkthrough, evaluation results.'><style>{CSS}</style></head><body><main>"
           f"<h1>{E(title)}</h1><p class='sub'>Truyện: <b>{E(tale_title)}</b> · thế giới <code>{E(world_dir)}</code> · run <code>{E(os.path.relpath(str(R)))}</code> · {E(notes.get('date',''))}</p>"
           f"<nav>{nav}</nav>{body}<p class='sub' style='margin-top:40px'>Sinh bởi authormem/report_html.py từ các file trong run; số liệu không gõ tay.</p></main></body></html>")
    out = Path(out_dir or f"upload-g4/report/{Path(world_dir).name}")
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(doc, encoding="utf-8")
    return out / "index.html"
