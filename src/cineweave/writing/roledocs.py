"""Readable Markdown for each role's work, for the output package. Code only: it renders memory and run logs."""
import json
import re
from pathlib import Path

from cineweave.memory.loader import scenes


def _s(x):
    if isinstance(x, str):
        return x
    if isinstance(x, list):
        return "; ".join(_s(v) for v in x)
    if isinstance(x, dict):
        return "; ".join(f"{k}: {_s(v)}" for k, v in x.items() if v not in (None, "", [], {}))
    return str(x)


def _names(w):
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


def _unid(t, names):
    return re.sub(r"\b[a-z]{1,3}_[a-z0-9_]+\b", lambda m: names.get(m.group(0), m.group(0)), t)


def world_md(w, title):
    n = _names(w)
    c = w["canon"]
    L = [f"# {title}: thế giới (Story Architect)", ""]
    meta = c.get("meta", {})
    L += [f"- **Thể loại**: {meta.get('genre', '')} / {meta.get('category', '')}", ""]
    for key, head in (("themes", "Chủ đề"), ("hard_rules", "Luật cứng của thế giới"), ("power", "Phép / sức mạnh"),
                      ("society", "Xã hội"), ("narrative_style", "Giọng kể")):
        v = c.get(key)
        if v:
            L += [f"## {head}", ""]
            for it in (v if isinstance(v, list) else [v]):
                L.append(f"- {_unid(_s(it), n)}")
            L.append("")
    L += ["## Nhân vật", ""]
    for ch in w["characters"]:
        L.append(f"### {ch['name']}")
        for k in ("role", "age_at_start", "gender", "want", "wound", "look", "voice", "arc"):
            if ch.get(k):
                L.append(f"- **{k}**: {_unid(_s(ch[k]), n)}")
        L.append("")
    for key, head in (("places", "Địa điểm"), ("items", "Vật phẩm"), ("factions", "Phe phái"),
                      ("prehistory", "Tiền sử (chuyện trước truyện)"), ("secrets", "Bí mật")):
        v = c.get(key) or []
        if v:
            L += [f"## {head}", ""]
            for it in (v if isinstance(v, list) else [v]):
                name = it.get("name") or it.get("id", "") if isinstance(it, dict) else ""
                body = {k: x for k, x in it.items() if k not in ("id", "name")} if isinstance(it, dict) else it
                L.append(f"- **{name}**: {_unid(_s(body), n)}" if name else f"- {_unid(_s(body), n)}")
            L.append("")
    return "\n".join(L)


def outline_md(w, title):
    n = _names(w)
    L = [f"# {title}: dàn ý (Story Architect)", ""]
    stages = {}
    for st, sc in scenes(w):
        stages.setdefault(id(st), (st, []))[1].append(sc)
    chap = {sid: ch for ch in w["journey"]["chapters"] for sid in ch["scenes"]}
    for ch in w["journey"]["chapters"]:
        L += [f"## Chương {ch['n']}: {ch.get('title', '')}", "", f"- **Kết chương**: {_unid(ch.get('ends_on', ''), n)}", ""]
        for st, scs in stages.values():
            for sc in scs:
                if chap.get(sc["id"]) is not ch:
                    continue
                L += [f"### Cảnh {sc['id']} ({_unid(sc.get('place', ''), n)}, {sc.get('time', '')}, góc nhìn {n.get(sc.get('pov'), sc.get('pov', ''))})", "",
                      _unid(sc.get("summary", ""), n), ""]
                if sc.get("value"):
                    v = sc["value"]
                    L.append(f"- **Giá trị**: {v.get('name', '')} {v.get('in', '')} → {v.get('out', '')}")
                for e in sc.get("events", []):
                    L.append(f"- {'**[chính]** ' if e.get('key') else ''}{_unid(e['text'], n)}")
                L.append("")
    return "\n".join(L)


def script_md(w, title):
    n = _names(w)
    L = [f"# {title}: kịch bản theo nhịp (Story Architect)", "",
         "Mỗi cảnh là một chuỗi nhịp; Qwen viết văn theo các nhịp này, và video lấy thoại từ đây.", ""]
    chap = {sid: ch["n"] for ch in w["journey"]["chapters"] for sid in ch["scenes"]}
    last = None
    for _, sc in scenes(w):
        if chap.get(sc["id"]) != last:
            last = chap.get(sc["id"])
            L += [f"## Chương {last}", ""]
        L += [f"### Cảnh {sc['id']}", ""]
        for b in sc.get("script", []):
            t = _unid(b["text"], n)
            if b["kind"] in ("dialogue", "voice_over"):
                who = n.get(b.get("speaker"), b.get("speaker", ""))
                L.append(f"{b['beat']}. **{who}**{' (nghĩ)' if b['kind'] == 'voice_over' else ''}: \"{t}\"")
            else:
                L.append(f"{b['beat']}. {t}")
        L.append("")
    return "\n".join(L)


def reviews_md(files, title):
    L = [f"# {title}: nhận xét của Creative Director", ""]
    if not files:
        return "\n".join(L + ["(Không có nhận xét nào được lưu cho lần chạy này.)"])
    for f in files:
        try:
            d = json.load(open(f))
        except (OSError, ValueError):
            continue
        L += [f"## {d.get('task_id', Path(f).stem)}: **{d.get('decision', '?')}**", ""]
        for r in d.get("requests", []):
            L.append(f"- Yêu cầu: {_s(r)}")
        for k, v in (d.get("checks") or {}).items():
            L.append(f"- {k}: {_s(v)}")
        L.append("")
    return "\n".join(L)


def picks_md(R, title):
    L = [f"# {title}: chọn bản (Editor / Picker)", "",
         "Qwen viết nhiều bản cho mỗi đoạn; Claude chọn một bản, có thể cắt đuôi, hoặc đánh dấu viết lại. "
         "Claude không viết văn ở bước này.", ""]
    for rnd, base in ((1, R / "pick"), (2, R / "pick"), (3, R / "rescue" / "pick")):
        files = sorted(base.glob(f"pick{rnd}_ch*.json"))
        if not files:
            continue
        L += [f"## Lượt {rnd}", "", "| Đoạn | Bản chọn | Viết lại? | Vấn đề |", "|---|---|---|---|"]
        for f in files:
            for uid, p in json.load(open(f)).items():
                prob = "; ".join(p.get("problems", [])).replace("|", "/")
                L.append(f"| {uid} | {p.get('pick') or '-'}{' (cắt)' if p.get('end') else ''} | "
                         f"{'có' if p.get('redo') else ''} | {prob} |")
        L.append("")
    return "\n".join(L)


def stitch_md(R, title):
    st = json.load(open(R / "stitch.json")) if (R / "stitch.json").exists() else {}
    L = [f"# {title}: nối đoạn và sửa dữ kiện (Editor / Stitcher)", "",
         "Chỉ được: thêm tối đa 1 câu ở chỗ nối, cắt câu lặp, sửa dữ kiện nhỏ nhất. Bản Qwen gốc ở thư mục writer.", ""]
    L += [f"## Chỗ nối ({len(st.get('seams', []))})", ""]
    for x in st.get("seams", []):
        bits = [f"thêm: \"{x['added']}\"" if x.get("added") else "", f"cắt: {x['cut']}" if x.get("cut") else ""]
        L.append(f"- {x.get('scene', '')} sau {x.get('after', '')}: " + "; ".join(b for b in bits if b))
    L += ["", f"## Sửa dữ kiện ({len(st.get('fixes', []))})", "", "| Cảnh | Loại | Trước | Sau | Vì sao |", "|---|---|---|---|---|"]
    for x in st.get("fixes", []):
        cell = lambda v: str(v or "").replace("|", "/").replace("\n", " ")
        L.append(f"| {x.get('scene', '')} | {x.get('kind', '')} | {cell(x.get('before'))} | {cell(x.get('after'))} | {cell(x.get('why'))} |")
    L += ["", f"## Còn lại, chưa sửa được ({len(st.get('left', []))})", ""]
    L += [f"- {_s(x)}" for x in st.get("left", [])]
    return "\n".join(L) + "\n"


def style_md(w, title):
    n = _names(w)
    st = w["visual"].get("style", {})
    st = st.get("style", st)
    L = [f"# {title}: phong cách hình và danh sách shot (Visual Designer)", "", "## Phong cách", ""]
    L += [f"- **{k}**: {_s(v)}" for k, v in st.items()]
    L += ["", "## Danh sách shot", "", "| Shot | Nhịp | Cỡ / góc / chuyển động | Giây | Hành động | Lý do tách |", "|---|---|---|---|---|---|"]
    for s in w["visual"]["shots"]:
        cell = lambda v: _unid(str(v or ""), n).replace("|", "/").replace("\n", " ")
        L.append(f"| {s['id']} | {', '.join(s.get('beats', []))} | {s['size']} / {s['angle']} / {s['movement']} | "
                 f"{s['duration_s']} | {cell(s['action'])} | {cell(s.get('split_reason'))} |")
    return "\n".join(L) + "\n"
