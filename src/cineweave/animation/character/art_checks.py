"""Phép đo mỹ thuật cho con rối cắt hình: những lỗi mắt người thấy ngay mà máy đo được, khỏi phải tranh cãi.

    r = scan(puppet, actions)        đo mọi khung của mọi động tác và dáng đứng yên -> dict số liệu
    rows = judge(r, standard, kind)  so số liệu với tiêu chuẩn -> [dict(id, ok, value, limit, why)]

Tệp này chỉ cần một đối tượng có `layers(pose)`, `k`, `margin`, `meta` nên đo được cả bản mã cũ (để hiệu chuẩn trên những bản
người dùng đã duyệt hoặc đã bác). Độ dài tính bằng điểm ảnh của hình gốc. Thứ máy không đo được (nét có duyên không, vật
có đọc ra đúng con gì không, dáng có tự nhiên không) là việc của agent soi hình, xem .claude/agents/art-critic.md.
"""
import numpy as np
from PIL import Image
from scipy import ndimage

SMALL = 8                                                                   # so khung liền nhau trên bóng thu nhỏ 8 lần


def _disk(r):
    y, x = np.mgrid[-int(r):int(r) + 1, -int(r):int(r) + 1]
    return x * x + y * y <= r * r


def _blobs(mask):
    lab, n = ndimage.label(mask)
    return lab, (ndimage.sum_labels(np.ones_like(lab), lab, np.arange(1, n + 1)) if n else np.zeros(0))


def _solid(layer):
    return np.asarray(layer)[..., 3] > 127


def frame(p, pose):
    """Số liệu của một khung."""
    k = p.k
    layers = p.layers(pose)
    im = Image.new("RGBA", layers[0][1].size, (0, 0, 0, 0))
    for _, layer in layers:
        im.alpha_composite(layer)
    M = np.asarray(im)[..., 3] > 127
    by = {}
    for n, layer in layers:
        by[n] = by.get(n, False) | _solid(layer)
    out = {}
    _, sizes = _blobs(M)
    out["detached"] = [round(float(s) / k ** 2, 2) for s in np.sort(sizes)[:-1] if s > 0.3 * k ** 2]
    lab, _ = ndimage.label(~M)
    rim = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
    ids, cnt = np.unique(lab, return_counts=True)
    out["pinholes"] = [round(float(c) / k ** 2, 2) for i, c in zip(ids, cnt) if i and i not in rim and 0.2 * k ** 2 < c < 14 * k ** 2]
    head = ndimage.binary_dilation(by["head"], iterations=2) if "head" in by else np.zeros_like(M)
    small = M[::2, ::2]                                                     # gai nhọn: phần mất đi khi mài bằng đĩa bán kính 1,1 điểm
    thin = small & ~ndimage.binary_opening(small, _disk(1.1 * k / 2)) & ~head[::2, ::2]
    lab, _ = ndimage.label(thin)
    out["spikes"] = [round(float(max(s[0].stop - s[0].start, s[1].stop - s[1].start)) * 2 / k, 1) for s in ndimage.find_objects(lab)
                     if max(s[0].stop - s[0].start, s[1].stop - s[1].start) * 2 > 2.6 * k]
    rows, cols = np.where(M.any(1))[0], np.where(M.any(0))[0]
    out["box"] = [float(v) / k for v in (cols[0], rows[0], cols[-1], rows[-1])]
    out["edge_gap"] = float(min(cols[0], rows[0], M.shape[1] - 1 - cols[-1], M.shape[0] - 1 - rows[-1])) / k
    tread = by["leg_l"] | by["leg_r"] if "tail" in by else M                # đuôi quét trên đất không phải bàn chân
    low = np.where(tread.any(1))[0][-1]
    foot = np.where(tread[max(0, low - 6 * k):low + 1].any(0))[0]
    out["feet"] = [float(foot[0]) / k, float(foot[-1]) / k, float(low) / k]
    for side in ("l", "r"):
        sleeve = by.get(f"sleeve_{side}", by.get(f"arm_{side}"))
        if sleeve is None or not sleeve.any():
            continue
        J = p.meta["joints"]                                                # khớp vai trái là đủ, bên phải lấy đối xứng; bản cũ chưa ghi khớp vai thì suy từ cổ
        cx, cy = J["shoulder_l"] if "shoulder_l" in J else (J["neck"][0] - 36, J["neck"][1] + 21)
        c = (np.array([cx if side == "l" else 2 * p.meta["axis_x"] - cx, cy], float) + p.margin) * k
        c = c + np.asarray(pose.get("offset", (0, 0)), float) * k + np.asarray(pose.get("body", (0, 0, 0))[:2], float) * k
        ys, xs = np.nonzero(sleeve)
        d = np.hypot(ys - c[1], xs - c[0])
        far = np.percentile(d, 98)
        edt = ndimage.distance_transform_edt(sleeve[ys.min() - 1:ys.max() + 2, xs.min() - 1:xs.max() + 2])[ys - ys.min() + 1, xs - xs.min() + 1]
        bins = [edt[(d >= a * far) & (d < (a + 0.08) * far)] for a in (0.55, 0.63, 0.71, 0.79)]
        out[f"thick_{side}"] = float(np.median([2 * b.max() for b in bins if len(b)])) / k
        out[f"reach_{side}"] = float(far) / k
        hand = by.get(f"hand_{side}")
        if hand is not None:
            out[f"hand_{side}"] = float(hand.sum()) / k ** 2
    out["_mask"] = M[SMALL // 2::SMALL, SMALL // 2::SMALL]
    return out


def still(p, pose):
    """Dáng đứng yên: tỷ lệ cơ thể, độ cân hai bên, bề dày và màu nét viền theo từng vùng."""
    k = p.k
    layers = p.layers(pose)
    im = Image.new("RGBA", layers[0][1].size, (0, 0, 0, 0))
    by = {}
    for n, layer in layers:
        im.alpha_composite(layer)
        by[n] = by.get(n, False) | _solid(layer)
    a = np.asarray(im).astype(np.float32)
    M = a[..., 3] > 127
    span = lambda m, ax: (lambda v: (v[-1] - v[0] + 1) / k)(np.where(m.any(ax))[0])
    top = lambda m: np.where(m.any(1))[0][0] / k
    low = lambda m: np.where(m.any(1))[0][-1] / k
    legs = by["leg_l"] | by["leg_r"]
    total = low(M) - top(M)
    out = dict(total=total, head_h=low(by["head"]) - top(by["head"]), head_w=span(by["head"], 0), body_w=span(by["body"], 0))
    out["heads_tall"] = total / out["head_h"]
    out["body_to_head_w"] = out["body_w"] / out["head_w"]
    out["leg_share"] = (low(M) - low(by["body"])) / total
    arm = [by.get(f"hand_{s}", by.get(f"arm_{s}")) for s in ("l", "r")]
    arm = [m for m in arm if m is not None]
    if arm:
        out["hand_low"] = (max(low(m) for m in arm) - top(by["body"])) / (low(M) - top(by["body"]))         # 0 = cổ, 1 = đất: tay buông tới đâu
    ax = (p.meta["axis_x"] + p.margin) * k
    core = by["body"] | legs
    cols = np.arange(M.shape[1])
    mir = np.clip(np.round(2 * ax - cols).astype(int), 0, M.shape[1] - 1)
    out["symmetry"] = float((core & core[:, mir]).sum() / (core | core[:, mir]).sum())
    # nét viền: từ mép bóng đi vào trong theo pháp tuyến, đếm quãng tối
    lum = a[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
    sm = ndimage.gaussian_filter(M.astype(np.float32), 1.5 * k / 4)
    gy, gx = np.gradient(sm)
    edge = M & ~ndimage.binary_erosion(M)
    ys, xs = np.nonzero(edge)
    pick = np.linspace(0, len(ys) - 1, min(6000, len(ys))).astype(int)
    ys, xs = ys[pick], xs[pick]
    n = np.stack([gy[ys, xs], gx[ys, xs]], -1)
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
    steps = np.arange(0, 12 * k)
    yy, xx = ys[:, None] + n[:, :1] * steps, xs[:, None] + n[:, 1:] * steps
    prof = ndimage.map_coordinates(lum, [yy, xx], order=1, mode="nearest")
    tint = np.maximum(a[..., 1], a[..., 2]) - a[..., 0]                     # mực là nâu ấm; bóng đậm của áo xanh, quần bò thì xanh hơn đỏ, không được đếm thành nét
    cool = ndimage.map_coordinates(tint, [yy, xx], order=1, mode="nearest") > 14
    dark = (prof < 58) | ((prof < 100) & ~cool)
    first = np.argmax(dark, axis=1)
    run = np.array([np.argmin(np.append(q[f:], False)) for q, f in zip(dark, first)]) / k
    ok = dark.any(1) & (first < 2 * k)
    regions = {"head": by["head"], "body": by["body"] & ~by["head"], "legs": legs & ~by["body"], "arms": np.any([by[n] for n in by if n.startswith(("sleeve", "hand", "arm"))], axis=0) & ~by["body"] & ~by["head"]}
    out["line"], out["ink"], out["bare_edge"] = {}, {}, {}
    for name, reg in regions.items():
        here = reg[ys, xs]
        good = here & ok & (run < 8)
        if here.sum() < 40:
            continue
        out["bare_edge"][name] = float(1 - ok[here].mean())                 # phần mép không có nét viền tối
        if good.sum() > 30:
            out["line"][name] = float(np.median(run[good]))
            mid = np.clip(np.round(ys + n[:, 0] * run * k / 2).astype(int), 0, M.shape[0] - 1), np.clip(np.round(xs + n[:, 1] * run * k / 2).astype(int), 0, M.shape[1] - 1)
            out["ink"][name] = [int(v) for v in np.median(a[mid][good][:, :3], axis=0)]
    return out


def combine(actions, frames):
    """Gộp số liệu từng khung thành số liệu của từng động tác. frames: {tên: [frame(...)]}"""
    out = {}
    for name, fs in frames.items():
        d = np.array([float(np.logical_xor(a["_mask"], b["_mask"]).sum()) for a, b in zip(fs, fs[1:] + fs[:1])])
        near = np.array([np.median(np.r_[np.roll(d, -i)[[1, 2]], np.roll(d, -i)[[-1, -2]]]) for i in range(len(d))])
        jump = d / (near + 12.0)                                            # 12 ô: nền để động tác chậm không bị chia cho gần 0
        rng = lambda key: [f[key] for f in fs if key in f]
        both = lambda key: (lambda v: round(max(v), 3) if v else None)([float(max(q) / min(q)) for q in (rng(f"{key}_{s}") for s in "lr") if q])     # không có tay để đo thì để trống, không ghi là đạt
        ground = max(f["feet"][2] for f in fs)
        on = [f for f in fs if ground - f["feet"][2] < 1.0]
        out[name] = dict(
            frames=len(fs), detached=max(([round(sum(f["detached"]), 2), i] for i, f in enumerate(fs)), default=[0, 0]),
            pinholes=max([round(sum(f["pinholes"]), 2), i] for i, f in enumerate(fs)),
            spikes=max([max(f["spikes"], default=0.0), i] for i, f in enumerate(fs)),
            pop=[round(float(jump.max()), 2), int(jump.argmax())], loop=round(float(jump[-1]), 2),
            edge_gap=min([round(f["edge_gap"], 1), i] for i, f in enumerate(fs)),
            slide=round(max(max(f["feet"][j] for f in on) - min(f["feet"][j] for f in on) for j in (0, 1)), 1),
            thick=both("thick"), reach=both("reach"), hand=both("hand"),
            thick_px=[round(v, 1) for s in "lr" for v in rng(f"thick_{s}")[:1] + rng(f"thick_{s}")[-1:]])
    every = [f[f"thick_{s}"] for fs in frames.values() for f in fs for s in "lr" if f"thick_{s}" in f]
    whole = round(float(max(every) / min(every)), 3) if every else None     # cùng một cánh tay, so giữa mọi động tác và hai bên
    for r in out.values():
        r["thick_all"] = whole
    return out


def judge(result, standard, kind="tre_em"):
    """So số liệu với tiêu chuẩn. Trả về danh sách phép kiểm, mỗi phép có đạt hay không, trị số, giới hạn, và vì sao có luật đó."""
    known = {k for rule in standard["measured"] for k in rule.get("by_kind", {})}
    if known and kind not in known:
        raise ValueError(f"loại nhân vật lạ: {kind}; tiêu chuẩn có {sorted(known)}")
    rows = []

    def add(rule, where, value, ok, limit):
        rows.append(dict(id=rule["id"], where=where, value=value, limit=limit, ok=bool(ok), level=rule["level"], why=rule["why"]))

    for rule in standard["measured"]:
        if rule["scope"] == "action":
            for name, r in result["actions"].items():
                if name in rule.get("skip", []):
                    continue
                v = r[rule["key"]]
                if v is None:
                    continue
                num = v[0] if isinstance(v, list) else v
                where = f"{name}, khung {v[1]}" if isinstance(v, list) else name
                add(rule, where, num, (num >= rule["min"]) if "min" in rule else (num <= rule["max"]), rule.get("max", rule.get("min")))
        elif rule["scope"] == "still":
            lim = rule["by_kind"].get(kind, rule["by_kind"].get("khac")) if "by_kind" in rule else [rule.get("min", -1e9), rule.get("max", 1e9)]
            v = result["still"].get(rule["key"])
            if v is not None and lim is not None:
                add(rule, "dáng đứng", round(v, 3), lim[0] <= v <= lim[1], lim)
        elif rule["scope"] == "region":
            for name, v in result["still"][rule["key"]].items():
                if rule["key"] == "ink":
                    v = float(np.linalg.norm(np.array(v) - standard["base"]["ink"]))
                    add(rule, name, round(v, 1), v <= rule["max"], rule["max"])
                else:
                    add(rule, name, round(v, 2), rule.get("min", -1e9) <= v <= rule["max"], [rule.get("min"), rule["max"]])
    return rows
