"""Tự soi một cảnh trước khi gửi cho người duyệt: ĐO SỐ trước, NHÌN TỪNG VÙNG ở cỡ đầy đủ sau, ghi phán quyết từng vùng.

  review.py run <cảnh> <f1,f2,...> --out <thư mục> [--pass refine] [--stills <thư mục có f<khung>.png>]
  review.py verdict <thư mục> <vùng|all> pass|fail|unknown "ghi chú" [--frame N]
  review.py close <thư mục>          # mã thoát 1 nếu còn số đo trượt, vùng chưa soi, vùng trượt hoặc chưa rõ
  review.py history [cảnh]           # các lần người duyệt đã chê, theo vùng (memory/reviews.jsonl)

Thứ tự cố định: số đo là CỔNG (trượt thì sửa trước, chưa cần nhìn); rồi nhìn cả khung; rồi từng ảnh cắt. "unknown" nghĩa là
nhìn chưa đủ rõ: cắt gần hơn một lần, vẫn chưa rõ thì để người duyệt quyết. Không quá 3 vòng sửa cho một khung chính; hết 3
vòng thì gửi bản tốt nhất kèm danh sách còn trượt, không tự gọi là đạt.

Bảng chuẩn ở memory/cast/style_spec.json. Công cụ không tự cho phần nhìn là đạt: người soi (agent) phải mở từng ảnh cắt
ở cỡ gốc, trả lời các câu hỏi của vùng đó rồi ghi `verdict`. Người dùng vẫn là người duyệt cuối.
"""
import importlib
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SPEC = HERE.parent / "memory" / "cast" / "style_spec.json"
REGIONS = ("neck_scarf", "shoulders_torso", "arms_hands", "face_hair", "whole")
REVIEWS = HERE.parent / "memory" / "reviews.jsonl"


def history(shot=None, region=None):
    """Các lần duyệt đã ghi (lời người duyệt nguyên văn, nguyên nhân tìm ra, cách sửa), lọc theo cảnh và vùng."""
    if not REVIEWS.exists():
        return []
    rows = [json.loads(x) for x in REVIEWS.read_text(encoding="utf-8").splitlines() if x.strip()]
    return [r for r in rows if (shot is None or r["shot"] == shot) and (region is None or region in r["regions"])]


def spec():
    return json.loads(SPEC.read_text(encoding="utf-8"))


def measure(C):
    """Số đo của hồ sơ nhân vật theo đơn vị chiều cao đầu (dáng đứng, tay buông)."""
    B, hs = C.B, C.hs
    head_w = 2 * float(np.max(C.H.skull.g[:, :, 0])) * hs
    top = B["chin_y"] + hs
    sh, r = B["shoulder"], B["arm_r"]
    elbow = sh[1] - B["upper_arm"]
    wrist = elbow - B["forearm"]
    belt = sum(B["belt"]["y"]) / 2 if isinstance(B.get("belt"), dict) and "y" in B["belt"] else None
    scarf_w = 2 * max(l[2] for l in B["scarf"]) if "scarf" in B else 0.0
    m = dict(heads_tall=top / hs, shoulder_width_heads=2 * (sh[0] + r[0]) / hs,
             shoulder_to_head_width=2 * (sh[0] + r[0]) / head_w,
             shoulder_top_below_crown_heads=(top - sh[1] - r[0]) / hs,
             chin_to_shoulder_top_heads=(B["chin_y"] - sh[1] - r[0]) / hs,
             wrist_vs_half_height=(wrist - top / 2) / hs, upper_to_forearm=B["upper_arm"] / B["forearm"],
             hand_len_heads=B.get("mitt", B["hand"])["len"] / hs, wrist_to_shoulder_radius=r[2] / r[0],
             neck_to_head_width=2 * B["neck_r"] / head_w, scarf_to_head_width=scarf_w / head_w,
             shoulder_slope_deg=float(np.degrees(np.arctan2(B["neck_base"][1] - (sh[1] + r[0]), sh[0] - B["neck_r"]))))
    if belt is not None:
        m["elbow_vs_waist"] = (elbow - belt) / hs
    return {k: round(float(v), 3) for k, v in m.items()}


def judge(m, sp):
    out = {}
    for k, v in m.items():
        lo, hi = sp["measures"][k]["range"]
        out[k] = dict(value=v, range=[lo, hi], ok=bool(lo <= v <= hi), what=sp["measures"][k]["what"])
    return out


def _fills(art, cols):
    return [np.asarray(i["pts"], float) for i in art.items if i["k"] == "fill" and i.get("col") in cols]


def frame_boxes(S, f):
    """Hộp cắt từng vùng (toạ độ nhân vật) và số đo riêng của khung f."""
    art, info = S.art_at(f)
    C = S.character()
    hs = C.hs
    hx0, hy0, hx1, hy1 = info["head"].bounds
    tx0, ty0, tx1, ty1 = info["torso"].bounds
    scarf = _fills(art, ("scarf",))
    hands = _fills(art, ("mitt", "trim"))
    pad = lambda b, d: (b[0] - d, b[1] - d, b[2] + d, b[3] + d)
    box = {"face_hair": pad((hx0, hy0, hx1, hy1), 0.22 * hs)}
    if scarf:
        P = np.vstack(scarf)
        sx0, sy0, sx1, sy1 = P[:, 0].min(), P[:, 1].min(), P[:, 0].max(), P[:, 1].max()
        box["neck_scarf"] = pad((min(sx0, hx0), max(sy0, C.B["chin_y"] - 0.9), max(sx1, hx1), C.B["chin_y"] + 0.45 * hs), 0.10)
    box["shoulders_torso"] = pad((tx0 - 0.25, max(ty0, C.B["shoulder"][1] - 1.25), tx1 + 0.25, ty1), 0.12)
    ax0, ay0, ax1, ay1 = tx0 - 0.3, C.B["shoulder"][1] - 1.9, tx1 + 0.3, C.B["shoulder"][1] + 0.3
    if hands:
        P = np.vstack(hands)
        ax0, ay0, ax1, ay1 = min(ax0, P[:, 0].min()), min(ay0, P[:, 1].min()), max(ax1, P[:, 0].max()), max(ay1, P[:, 1].max())
    box["arms_hands"] = pad((ax0, ay0, ax1, ay1), 0.10)
    fm = {}
    if scarf and info.get("facing", 1) > 0.5:       # cổ lộ ra = từ điểm thấp nhất của cằm xuống mép trên của khăn ngay dưới nó
        from shapely.geometry import LineString, Polygon
        from shapely.ops import unary_union
        ring = np.asarray(max(getattr(info["head"], "geoms", [info["head"]]), key=lambda g: g.area).exterior.coords)
        cx, cy = ring[np.argmin(ring[:, 1])]
        cloth = unary_union([Polygon(p).buffer(0) for p in scarf if len(p) >= 3])
        hit = cloth.intersection(LineString([(cx, cy + 0.3 * hs), (cx, cy - 1.2)]))
        if not hit.is_empty:
            top = hit.bounds[3]
            parts = sorted((g for g in getattr(hit, "geoms", [hit]) if g.length > 1e-4), key=lambda g: -g.bounds[3])
            if C.B.get("scarf_open") and len(parts) >= 2:
                # khăn có miệng ống: đoạn trên cùng là THÀNH KHĂN SAU GÁY (cổ che nó), cổ lộ tới mép trước của khăn
                top = parts[1].bounds[3]
            fm["neck_visible_heads"] = round(float((cy - top) / hs), 3)
    return box, fm


def to_px(box, cam, res):
    sc = res[0] / cam[2]
    x0, y0, x1, y1 = box
    L, R = (x0 - cam[0]) * sc + res[0] / 2, (x1 - cam[0]) * sc + res[0] / 2
    T, Bm = res[1] / 2 - (y1 - cam[1]) * sc, res[1] / 2 - (y0 - cam[1]) * sc
    return tuple(int(round(v)) for v in (max(L, 0), max(T, 0), min(R, res[0]), min(Bm, res[1])))


def run(shot, frames, out, pass_="refine", stills=None):
    from PIL import Image
    sys.path.insert(0, str(HERE))
    mod = importlib.import_module(shot)
    S = getattr(mod, "B", mod)                       # cảnh dựng trên bản sao của turn.py giữ nó ở biến B
    sp = spec()
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    C = S.character()
    rec = dict(shot=shot, character=C.spec["id"], outfit=C.spec.get("outfit"), spec=sp["id"], spec_version=sp["version"],
               measures=judge(measure(C), sp), frames={})
    for f in frames:
        png = Path(stills) / f"f{f}.png" if stills else out / f"f{f}.png"
        if not png.exists():
            subprocess.run([sys.executable, str(HERE / f"{shot}.py"), "still", str(f), "--pass", pass_, "--to", str(png)],
                           check=True, cwd=HERE, stdout=subprocess.DEVNULL)
        im = Image.open(png).convert("RGB")
        box, fm = frame_boxes(S, f)
        fr = dict(still=str(png), size=list(im.size), measures={}, regions={})
        for k, v in fm.items():
            lim = sp["frame_measures"][k]
            fr["measures"][k] = dict(value=v, min=lim["min"], max=lim.get("max"),
                                     ok=bool(lim["min"] <= v <= lim.get("max", 1e9)), what=lim["what"])
        for name in REGIONS:
            if name == "whole":
                path = str(png)
            elif name in box:
                px = to_px(box[name], S.T["cam"](f), im.size)
                if px[2] - px[0] < 40 or px[3] - px[1] < 40:
                    continue
                path = str(out / f"f{f}_{name}.png")
                im.crop(px).save(path)               # cắt ở cỡ điểm ảnh gốc: không thu nhỏ
            else:
                continue
            past = [f"{r['date']} bản {r['version']} ({r['verdict']}): {r['reviewer_words'] or r['cause']}"
                    for r in history(shot, name)]
            fr["regions"][name] = dict(image=path, questions=sp["regions"][name], past=past, verdict=None, note="")
        rec["frames"][str(f)] = fr
    (out / "review.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    return rec


def summary(rec):
    bad = [f"số đo {k} = {v['value']} ngoài {v['range']}" for k, v in rec["measures"].items() if not v["ok"]]
    for f, fr in rec["frames"].items():
        bad += [f"khung {f}: {k} = {v['value']} < {v['min']}" for k, v in fr["measures"].items() if not v["ok"]]
        for name, r in fr["regions"].items():
            if r["verdict"] is None:
                bad.append(f"khung {f}: vùng {name} CHƯA SOI ({r['image']})")
            elif r["verdict"] != "pass":
                bad.append(f"khung {f}: vùng {name} {'CHƯA RÕ, để người duyệt quyết' if r['verdict'] == 'unknown' else 'trượt'}: {r['note']}")
    return bad


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ("run", "verdict", "close", "history"):
        print(__doc__)
        return 2
    if a[0] == "history":
        for r in history(a[1] if len(a) > 1 else None):
            print(f"{r['date']} {r['shot']} bản {r['version']} [{r['verdict']}] {', '.join(r['regions'])}\n    lời: {r['reviewer_words']}"
                  f"\n    nguyên nhân: {r['cause']}\n    sửa: {r['fix']}")
        return 0
    if a[0] == "run":
        rec = run(a[1], [int(x) for x in a[2].split(",")], a[a.index("--out") + 1],
                  a[a.index("--pass") + 1] if "--pass" in a else "refine", a[a.index("--stills") + 1] if "--stills" in a else None)
        for k, v in rec["measures"].items():
            print(f"{'ok ' if v['ok'] else 'SAI'} {k:32s} {v['value']:6.3f}  {v['range']}  {v['what']}")
        for f, fr in rec["frames"].items():
            for k, v in fr["measures"].items():
                print(f"{'ok ' if v['ok'] else 'SAI'} khung {f} {k} {v['value']}")
            for name, r in fr["regions"].items():
                print(f"    soi: {r['image']}")
        return 0
    p = Path(a[1]) / "review.json"
    rec = json.loads(p.read_text(encoding="utf-8"))
    if a[0] == "verdict":
        only = a[a.index("--frame") + 1] if "--frame" in a else None
        assert a[3] in ("pass", "fail", "unknown"), a[3]
        for f, fr in rec["frames"].items():
            for name, r in fr["regions"].items():
                if (only is None or only == f) and a[2] in ("all", name):
                    r["verdict"], r["note"] = a[3], a[4] if len(a) > 4 and not a[4].startswith("--") else ""
        p.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        return 0
    bad = summary(rec)
    print("\n".join(bad) if bad else "Tự soi: số đo đạt, mọi vùng đã soi và đạt. Vẫn cần người duyệt.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
