"""Con rối cắt từ một hình vẽ có sẵn: làm nét hình, cắt thành bộ phận, gắn khung xương, rồi dựng tư thế.

Ba bước, mỗi bước một hàm:

    clean_upscale(rgb)        hình vẽ phẳng -> ảnh RGBA lớn gấp k lần, viền nét sắc, nền giấy thành trong suốt
    build(spec, sources)      cắt ảnh đã làm nét thành các bộ phận theo đa giác trong hồ sơ, bù phần bị che
    Puppet(pack).render(pose) xoay, gập, dời các bộ phận theo khung xương và chồng lại thành một khung hình

Toạ độ trong hồ sơ tính theo điểm ảnh của hình gốc (trước khi phóng), gốc ở góc trên trái của vùng cắt.
Không cần Blender: chỉ dùng numpy, scipy và PIL.
"""
import json
import math
import os
from functools import partial

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from cineweave.animation.character import hands

LUM = np.array([0.299, 0.587, 0.114])


# ---------------------------------------------------------------- 1. làm nét
def _smoothstep(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _resize(a, k, mode=Image.BICUBIC):
    if a.ndim == 2:
        return np.asarray(Image.fromarray(a.astype(np.float32), "F").resize((a.shape[1] * k, a.shape[0] * k), mode))
    return np.dstack([_resize(a[..., c], k, mode) for c in range(a.shape[2])])


def _nearest(a, valid):
    """Mỗi điểm chưa hợp lệ nhận giá trị của điểm hợp lệ gần nhất."""
    idx = ndimage.distance_transform_edt(~valid, return_distances=False, return_indices=True)
    return a[idx[0], idx[1]]


def clean_upscale(rgb, k=4, dark=None, line=9):
    """Phóng một hình vẽ phẳng lên k lần mà nét không nhoè.

    Hình được tách thành hai lớp màu và một mặt nạ giữa hai lớp:
      - lớp nét: mọi chỗ tối cỡ màu mực (ngưỡng `dark`, mặc định tự dò từ đỉnh tối nhất của hình), cộng các vệt tối
        mảnh hơn `line` điểm ảnh so với nền quanh nó (nét viền trên giày nâu,
        trên tóc...), nhờ vậy mảng màu sẫm rộng (giày, tóc) vẫn là mảng màu chứ không bị coi là nét;
      - lớp mảng: phần còn lại, kể cả các chuyển màu mềm (má hồng, bóng trên giày).
    Hai lớp màu được phóng mềm; mặt nạ được phóng rồi siết lại cho sắc, nên viền nét sắc mà màu vẫn đúng hình gốc.
    Nền giấy (màu ở mép ảnh, kể cả các khoảng giấy nằm lọt trong hình) thành trong suốt.
    """
    a = np.asarray(rgb, np.float32)[..., :3]
    border = np.vstack([a[:3].reshape(-1, 3), a[-3:].reshape(-1, 3), a[:, :3].reshape(-1, 3), a[:, -3:].reshape(-1, 3)])
    bg = np.median(border, axis=0)
    d_bg = np.abs(a - bg).sum(2)
    lab, n = ndimage.label(d_bg < 42)
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    paper = np.isin(lab, edge[edge > 0])
    fig = ndimage.binary_opening(ndimage.binary_fill_holes(~paper), iterations=1)
    lab, n = ndimage.label(fig)
    if n > 1:                                                              # bỏ chữ chú thích và vụn rời: chỉ giữ khối lớn nhất
        fig = lab == 1 + int(np.argmax(ndimage.sum(fig, lab, range(1, n + 1))))
    hole = fig & (d_bg < 30)                                               # khoảng giấy lọt trong hình (giữa cánh tay chống hông và thân...)
    lab, n = ndimage.label(hole)                                           # chỉ nhận khoảng đủ dày: dải mảnh 1 điểm là mép pha màu, không phải giấy
    thick = np.unique(lab[ndimage.binary_erosion(hole, np.ones((3, 3), bool))])
    fig &= ~np.isin(lab, thick[thick > 0])

    L, lum_bg = a @ LUM, float(bg @ LUM)
    if dark is None:                                                       # màu mực = đỉnh tối nhất; tóc sẫm, giày sẫm nằm trên ngưỡng
        hist = np.convolve(np.histogram(L[fig], bins=np.arange(0, 58, 2))[0], [1, 2, 1], 'same')
        dark = 2.0 * int(np.argmax(hist)) + 1.0 + 12.0
    hat = ndimage.grey_closing(L, size=(line, line)) - L                   # tối hơn nền quanh nó bao nhiêu (chỉ khác 0 ở vệt mảnh)
    thin = (hat > 45.0) & (L < dark + 60.0)                                # vệt mảnh yếu chỉ là nét khi dính với nét thật (tóc nằm giữa hai vệt bóng sáng thì không)
    ink = fig & ((L < dark) | (thin & ((hat > 64.0) | ndimage.binary_dilation(L < dark, iterations=1))))
    core = ndimage.binary_erosion(fig, iterations=3)                       # vành ngoài của hình là nét pha với giấy, không phải mảng màu
    near = ndimage.binary_dilation(ink, iterations=1)                       # sát nét: điểm pha, không lấy làm màu mảng
    flat = ndimage.maximum_filter(L, 3) - ndimage.minimum_filter(L, 3) < 26.0               # chỗ màu đều thì chắc chắn là mảng (tóc sát nét mái)
    fill_ok = core & ~near & ((hat < 14.0) | (L > dark + 55.0) | flat | ~ndimage.binary_dilation(near, iterations=1))
    ink_ok = fig & (ndimage.binary_erosion(ink, iterations=1) | (L < dark - 22.0))
    if ink_ok.sum() < 10:
        ink_ok = ink if ink.any() else fig
    if fill_ok.sum() < 10:
        fill_ok = fig & ~ink if (fig & ~ink).any() else fig
    Lf, Li = _nearest(a, fill_ok), _nearest(a, ink_ok)
    lf, li = Lf @ LUM, Li @ LUM
    m = np.clip((lf - L) / np.maximum(lf - li, 20.0), 0.0, 1.0)
    m[fig & ~core & (L < lum_bg - 30)] = 1.0                               # mép hình: màu nét thuần, phần pha với giấy nằm ở alpha
    m[~fig] = 0.0
    cov = np.clip((lum_bg - L) / np.maximum(lum_bg - li, 20.0), 0.0, 1.0)  # độ phủ của nét trên giấy
    alpha = fig.astype(np.float32)
    band = ndimage.binary_dilation(fig, iterations=2) & ~fig
    alpha[band] = cov[band]
    rim = fig & ndimage.binary_dilation(~fig, iterations=1)
    alpha[rim] = np.maximum(cov[rim], 0.5)
    soft = ndimage.gaussian_filter(_resize(m, k), k * 0.4)
    w = _smoothstep(ndimage.gaussian_filter(_resize(lf - li, k), k * 0.8), 28.0, 60.0)      # chỉ siết nét ở nơi nét và mảng khác nhau rõ
    M = (soft * (1.0 - w) + _smoothstep(soft, 0.30, 0.56) * w)[..., None]
    A = _smoothstep(ndimage.gaussian_filter(_resize(alpha, k), k * 0.4), 0.36, 0.64)
    F = ndimage.gaussian_filter(_resize(Lf, k), (k * 0.35, k * 0.35, 0))
    I = ndimage.gaussian_filter(_resize(Li, k), (k * 0.5, k * 0.5, 0))
    return np.dstack([np.clip(I * M + F * (1.0 - M), 0, 255), A * 255.0]).astype(np.uint8)


def smooth_upscale(rgb, k=4, amount=1.0):
    """Như clean_upscale nhưng giữ nét đúng như hình vẽ: viền ngoài trơn, nét mảnh (đường may trên mũ) không đứt.

    - Mép ngoài: đường viền đi qua chỗ mực phủ đúng một nửa điểm ảnh, đọc thẳng từ độ pha giữa mực và giấy, nên cong đều.
    - Bên trong: phóng mềm rồi làm rõ, giới hạn trong khoảng màu có sẵn quanh đó (không quầng sáng, không màu lạ).
    - Dải sát mép lấy màu của clean_upscale, vì ở đó màu gốc đã pha với giấy.
    """
    up = clean_upscale(rgb, k)
    a = np.asarray(rgb, np.float32)[..., :3]
    border = np.vstack([a[:3].reshape(-1, 3), a[-3:].reshape(-1, 3), a[:, :3].reshape(-1, 3), a[:, -3:].reshape(-1, 3)])
    L, lum_bg = a @ LUM, float(np.median(border, axis=0) @ LUM)
    fig = up[k // 2::k, k // 2::k, 3] > 127
    near = ndimage.binary_dilation(fig, iterations=2)
    ink = ndimage.minimum_filter(np.where(near, L, 255.0), 5)              # màu mực của nét viền ngay tại đó
    cov = np.clip((lum_bg - L) / np.maximum(lum_bg - ink, 40.0), 0.0, 1.0)
    alpha = np.where(ndimage.binary_erosion(fig, iterations=2), 1.0, np.where(near, cov, 0.0))
    A = _smoothstep(ndimage.gaussian_filter(_resize(alpha, k), k * 0.45), 0.34, 0.66)
    big = _resize(a, k)
    lo, hi = (ndimage.gaussian_filter(np.repeat(np.repeat(f(a, (3, 3, 1)), k, 0), k, 1), (k * 0.6, k * 0.6, 0)) for f in (ndimage.minimum_filter, ndimage.maximum_filter))
    big = np.clip(big + amount * (big - ndimage.gaussian_filter(big, (k * 0.8, k * 0.8, 0))), lo, hi)
    big = ndimage.gaussian_filter(big, (k * 0.22, k * 0.22, 0))
    w = _smoothstep(ndimage.distance_transform_edt(A > 0.5) / k, 1.6, 3.0)[..., None]
    return np.dstack([np.clip(up[..., :3] * (1.0 - w) + big * w, 0, 255), A * 255.0]).astype(np.uint8)


# ---------------------------------------------------------------- 2. cắt bộ phận
def _poly_mask(shape, poly, k, off=(0.0, 0.0)):
    im = Image.new("L", (shape[1], shape[0]), 0)
    ImageDraw.Draw(im).polygon([((x + off[0]) * k, (y + off[1]) * k) for x, y in poly], fill=255)
    return np.asarray(im) > 127


def _bleed(rgba):
    """Điểm trong suốt nhận màu của điểm đặc gần nhất, để khi xoay và nội suy mép không bị viền lạ."""
    solid = rgba[..., 3] > 8
    if not solid.any():
        return rgba
    out = rgba.copy()
    out[..., :3] = _nearest(rgba[..., :3], solid)
    return out


def _curve(pts, u):
    """Điểm trên đường gấp khúc trơn (Catmull-Rom hướng tâm) tại các tỉ lệ độ dài u trong [0, 1]."""
    p = np.asarray(pts, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1:i + 3]
        t0, t1 = 0.0, math.sqrt(np.linalg.norm(p1 - p0)) + 1e-9
        t2 = t1 + math.sqrt(np.linalg.norm(p2 - p1)) + 1e-9
        t3 = t2 + math.sqrt(np.linalg.norm(p3 - p2)) + 1e-9
        t = np.linspace(t1, t2, 12, endpoint=False)[:, None]
        a1, a2, a3 = ((t1 - t) * p0 + (t - t0) * p1) / (t1 - t0), ((t2 - t) * p1 + (t - t1) * p2) / (t2 - t1), ((t3 - t) * p2 + (t - t2) * p3) / (t3 - t2)
        b1, b2 = ((t2 - t) * a1 + (t - t0) * a2) / (t2 - t0), ((t3 - t) * a2 + (t - t1) * a3) / (t3 - t1)
        out.append(((t2 - t) * b1 + (t - t1) * b2) / (t2 - t1))
    c = np.vstack(out + [p[-2:-1]])
    d = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    u = np.asarray(u, float) * d[-1]
    return np.stack([np.interp(u, d, c[:, 0]), np.interp(u, d, c[:, 1])], -1)


CUFF = 0.86                                                                 # tỉ lệ u của đường nối thân tay áo với cổ tay áo


def sleeve_edges(arm, u):
    """Hai mép ống tay áo (mép ngoài, mép trong) tại các tỉ lệ u: 0 = gốc (cổ áo / nách), CUFF = đường may cổ tay, 1 = hết tay áo.

    Hồ sơ ghi mỗi mép thành hai đoạn [gốc -> đường may, đường may -> hết] để hai hình vẽ tay khác nhau khớp nhau từng chỗ.
    """
    u = np.asarray(u, float)
    out = []
    for key in ("outer", "inner"):
        a, b = arm[key]
        out.append(np.where((u <= CUFF)[..., None], _curve(a, np.clip(u / CUFF, 0, 1)), _curve(b, np.clip((u - CUFF) / (1 - CUFF), 0, 1))))
    return out


def _cut(src, part, k, margin, axis_x=None):
    """Một bộ phận = phần của ảnh nguồn nằm trong đa giác, cộng các phép bù trong hồ sơ.

    drop   bỏ các điểm mang màu của vật nằm sau (bím tóc sau bàn tay, khe giấy lọt giữa hai nét)
    patch  thay một vùng bằng ảnh lật gương của nửa bên kia (vai bên tay giơ lấy lại dáng vai bên tay buông)
    trim   gọt mép cắt về đúng nét viền: trong vùng cho trước, bỏ mọi điểm nằm ngoài nét ("side": phía bên ngoài, "l" hoặc "r")
    feather  làm mềm mép cắt nằm giữa hai mảng cùng màu (vai áo gối lên tay áo) để không lộ đường ghép
    grow   loang màu gần nhất vào vùng bị bộ phận khác che, để khi khớp xoay không hở; với "column": true thì kéo từng cột
           điểm ảnh thẳng lên (ống chân giữ nguyên bề ngang và nét viền khi chui vào dưới gấu váy)
    """
    off = (margin, margin)
    rgba = src.copy()
    inside = _poly_mask(src.shape, part["poly"], k, off)                    # (ống tay áo: build() dựng đa giác từ hai mép tay)
    alpha = np.where(inside, rgba[..., 3], 0).astype(np.uint8)
    for d in part.get("drop", []):                                         # bỏ các điểm có màu của vật nằm sau (ví dụ bím tóc sau bàn tay)
        region = _poly_mask(src.shape, d["poly"], k, off) if "poly" in d else np.ones(alpha.shape, bool)
        near = np.abs(rgba[..., :3].astype(int) - np.array(d["colour"])).sum(2) < d.get("tol", 45)
        if d.get("open"):                                                  # chỉ mảng đủ rộng; vệt chuyển màu mảnh giữa nét và da thì giữ
            near = ndimage.binary_opening(near, iterations=int(d["open"]))
        alpha[region & ndimage.binary_dilation(near, iterations=int(d.get("grow", 1)))] = 0
    solid = alpha > 127
    lab, n = ndimage.label(solid)
    if n > 1:                                                              # vụn rời sau khi cắt
        keep = lab == 1 + int(np.argmax(ndimage.sum(solid, lab, range(1, n + 1))))
        alpha[~ndimage.binary_dilation(keep, iterations=2)] = 0
    rgba[..., 3] = alpha
    for tr in part.get("trim", []):
        region = _poly_mask(src.shape, tr["poly"], k, off)
        ink = (rgba[..., :3].astype(float) @ LUM < tr.get("lum", 95.0)) & region & (rgba[..., 3] > 127)
        run = np.cumsum(ink if tr["side"] == "l" else ink[:, ::-1], axis=1) == 0       # chưa gặp nét khi đi từ ngoài vào
        run = run if tr["side"] == "l" else run[:, ::-1]
        rgba[region & run & ink.any(1)[:, None], 3] = 0
    for pt in part.get("patch", []):
        region = _poly_mask(src.shape, pt["poly"], k, off)
        if pt.get("soft"):                                                 # hai nửa lệch nhau chưa tới một điểm ảnh: hoà dần để không lộ bậc
            w = ndimage.gaussian_filter(region.astype(np.float32), pt["soft"] * k)[..., None]
            rgba = np.round(rgba * (1.0 - w) + _mirror(rgba, axis_x, k, margin) * w).astype(np.uint8)
        else:
            rgba[region] = _mirror(rgba, axis_x, k, margin)[region]
    for g in part.get("grow", []):                                         # bù phần bị che: loang màu gần nhất vào vùng cho phép
        if g.get("column"):
            region = ndimage.binary_dilation(_poly_mask(src.shape, g["poly"], k, off), structure=np.ones((2 * k + 1, 1), bool))
            for y in range(rgba.shape[0] - 2, -1, -1):                     # từ dưới lên: hàng trên lấy lại hàng dưới
                fill = region[y] & (rgba[y, :, 3] < rgba[y + 1, :, 3])
                rgba[y, fill] = rgba[y + 1, fill]
            continue
        region = _poly_mask(src.shape, g["poly"], k, off) & (rgba[..., 3] < 128)
        if "colour" in g:                                                  # tô thẳng một màu: nét viền nối tiếp ra sau vật che
            rgba[region] = (*g["colour"], 255)
            continue
        solid = rgba[..., 3] > 127
        if "from" in g:
            solid &= _poly_mask(src.shape, g["from"], k, off)
        if not solid.any():
            continue
        dist, idx = ndimage.distance_transform_edt(~solid, return_indices=True)
        region &= dist <= g.get("px", 12) * k
        rgba[region, :3] = rgba[idx[0][region], idx[1][region], :3]
        rgba[region, 3] = 255
        if g.get("blur"):                                                  # vùng loang rộng: làm mờ theo chiều ngang cho hết vệt kéo dọc
            soft = ndimage.gaussian_filter1d(_bleed(rgba)[..., :3].astype(np.float32), g["blur"] * k, axis=1)
            rgba[region, :3] = np.round(soft[region]).astype(np.uint8)
    for fe in part.get("feather", []):
        line = Image.new("L", (src.shape[1], src.shape[0]), 255)
        ImageDraw.Draw(line).line([((x + margin) * k, (y + margin) * k) for x, y in fe["line"]], fill=0, width=2)
        dist = ndimage.distance_transform_edt(np.asarray(line) > 0) / k
        rgba[..., 3] = np.round(rgba[..., 3] * _smoothstep(dist, 0.0, fe.get("px", 3.0))).astype(np.uint8)
    return rgba


def _mirror(rgba, axis_x, k, margin):
    """Lật ngang quanh trục x = axis_x (toạ độ hình gốc)."""
    w = rgba.shape[1]
    c = (axis_x + margin) * k
    xs = np.round(2 * c - 1 - np.arange(w)).astype(int)
    ok = (xs >= 0) & (xs < w)
    out = np.zeros_like(rgba)
    out[:, ok] = rgba[:, xs[ok]]
    return out


def build(spec, sources, out_dir=None):
    """Cắt các bộ phận. `sources` là {tên nguồn: ảnh PIL hoặc mảng RGB đã cắt đúng vùng trong hồ sơ}.

    Trả về gói {"meta": ..., "parts": {tên: mảng RGBA cỡ toàn khung}}; nếu có out_dir thì ghi ra PNG và pack.json.
    """
    k, margin = int(spec.get("scale", 4)), int(spec.get("margin", 40))
    hi = {}
    for name, im in sources.items():
        a = np.asarray(im.convert("RGB") if isinstance(im, Image.Image) else im)
        up = (smooth_upscale if spec.get("upscale") == "smooth" else clean_upscale)(a, k)
        for poly in spec.get("soft", {}).get(name, []):                    # chi tiết nhỏ hơn nét viền (kẽ ngón tay): tách lớp làm nét dính cục, nên phóng thẳng rồi làm rõ
            big = _resize(a.astype(np.float32), k)
            lo, hi_ = (np.repeat(np.repeat(f(a, (3, 3, 1)), k, 0), k, 1) for f in (ndimage.minimum_filter, ndimage.maximum_filter))
            big = np.clip(big + 1.2 * (big - ndimage.gaussian_filter(big, (k * 0.8, k * 0.8, 0))), lo, hi_)      # không vượt màu có sẵn quanh đó: không viền sáng, không màu lạ
            w = ndimage.gaussian_filter(_poly_mask(up.shape[:2], poly, k).astype(np.float32), k * 0.35)[..., None]
            up[..., :3] = np.round(up[..., :3] * (1 - w) + big * w).astype(np.uint8)
        canvas = np.zeros((up.shape[0] + 2 * margin * k, up.shape[1] + 2 * margin * k, 4), np.uint8)
        canvas[margin * k:margin * k + up.shape[0], margin * k:margin * k + up.shape[1]] = up
        hi[name] = canvas
    parts = {}
    for name, part in spec["parts"].items():
        if "mirror_of" in part:
            continue
        if "sleeve" in part:                                               # ống tay áo: đa giác = mép ngoài + mép trong + phần gốc nằm dưới thân
            o, i = sleeve_edges(spec["arms"][part["sleeve"]], np.linspace(0, 1, 90))
            t = np.gradient(o, axis=0)                                     # "pad": nới mép ngoài ra ngoài nét một chút để giữ đủ viền mềm
            t = np.stack([-t[:, 1], t[:, 0]], -1) / np.linalg.norm(t, axis=1)[:, None]
            o = o + part.get("pad", 0.0) * t * np.sign(((o - i) * t).sum(1))[:, None]
            part = dict(part, poly=[tuple(p) for p in o] + [tuple(p) for p in part.get("end", [])] + [tuple(p) for p in i[::-1]] + [tuple(p) for p in part["root"]])
        parts[name] = _cut(hi[part["source"]], part, k, margin, spec["axis_x"])
    for name, part in spec["parts"].items():
        if "mirror_of" in part:
            parts[name] = _mirror(parts[part["mirror_of"]], spec["axis_x"], k, margin)
    parts = {n: _bleed(p) for n, p in parts.items()}
    meta = dict(id=spec["id"], scale=k, margin=margin, size=list(next(iter(hi.values())).shape[1::-1]), axis_x=spec["axis_x"],
                ground_y=spec["ground_y"], joints=spec["joints"], order=spec["order"], arms=spec.get("arms", {}),
                front_from=spec.get("front_from", 0.6), arm_shape=spec.get("arm_shape", {}), leg_soft=spec.get("leg_soft"), leg_knee=spec.get("leg_knee"), swing_top=spec.get("swing_top", 1.0), **({"sway": spec["sway"]} if "sway" in spec else {}),
                parts={n: {key: v for key, v in p.items() if key in ("pivot", "parent", "mirror_of", "bend")} for n, p in spec["parts"].items()})
    pack = dict(meta=meta, parts=parts)
    return save(pack, out_dir) if out_dir else pack


def save(pack, out_dir):
    """Ghi gói ra thư mục: mỗi bộ phận một PNG, số liệu ở pack.json."""
    os.makedirs(out_dir, exist_ok=True)
    for n, p in pack["parts"].items():
        Image.fromarray(p, "RGBA").save(os.path.join(out_dir, f"{n}.png"))
    with open(os.path.join(out_dir, "pack.json"), "w") as f:
        json.dump(pack["meta"], f, ensure_ascii=False, indent=1)
    return pack


def load(pack_dir):
    with open(os.path.join(pack_dir, "pack.json")) as f:
        meta = json.load(f)
    return dict(meta=meta, parts={n: np.asarray(Image.open(os.path.join(pack_dir, f"{n}.png")).convert("RGBA")) for n in meta["parts"]})


def shrink(pack, n=2):
    """Gói nhỏ lại n lần cho video xem thử: hình vẽ, khớp, động tác giữ nguyên, chỉ bớt điểm ảnh nên dựng nhanh gấp mấy lần."""
    meta, parts = dict(pack["meta"]), {}
    W, H = (v // n for v in meta["size"])
    for name, p in pack["parts"].items():
        a = p[:H * n, :W * n].astype(np.float32)
        a[..., :3] *= a[..., 3:] / 255.0
        a = a.reshape(H, n, W, n, 4).mean((1, 3))
        a[..., :3] *= 255.0 / np.maximum(a[..., 3:], 1.0)
        parts[name] = _bleed(np.clip(np.round(a), 0, 255).astype(np.uint8))
    meta.update(scale=meta["scale"] // n, size=[W, H])
    return dict(meta=meta, parts=parts)


# ---------------------------------------------------------------- 3. khung xương và tư thế
def _rot(p, c, deg):
    """Xoay các điểm p quanh c một góc deg (dương = ngược chiều kim đồng hồ trên màn hình, trục y hướng xuống)."""
    t = math.radians(deg)
    co, si = math.cos(t), math.sin(t)
    d = p - c
    return np.stack([c[0] + d[..., 0] * co + d[..., 1] * si, c[1] - d[..., 0] * si + d[..., 1] * co], -1)


def _paint(img, dst, src, u=None, u_from=None, size=None):
    """Kéo một ảnh RGBA theo lưới: điểm src[i, j] của ảnh rơi đúng vào điểm dst[i, j] của khung (nội suy trong từng tam giác).

    u, u_from: chỉ vẽ phần lưới có tỉ lệ u >= u_from (phần ngoài của tay áo, vẽ đè lên đầu).
    """
    W, H = size
    out = np.zeros((H, W, 4), np.uint8)
    x0, y0 = np.maximum(np.floor(dst.reshape(-1, 2).min(0)).astype(int) - 1, 0)
    x1, y1 = np.minimum(np.ceil(dst.reshape(-1, 2).max(0)).astype(int) + 2, (W, H))
    if x1 <= x0 or y1 <= y0:
        return Image.fromarray(out, "RGBA")
    m = np.full((y1 - y0, x1 - x0, 2), -1.0)
    val = np.dstack([src, np.zeros(src.shape[:2]) if u is None else np.broadcast_to(u[:, None], src.shape[:2])])
    lev = np.zeros(m.shape[:2])
    for i in range(dst.shape[0] - 1):
        for j in range(dst.shape[1] - 1):
            for tri in (((i, j), (i + 1, j), (i, j + 1)), ((i + 1, j + 1), (i, j + 1), (i + 1, j))):
                a, b, c = (dst[t] for t in tri)
                det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
                if abs(det) < 1e-6:
                    continue
                lo = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)).astype(int), (x0, y0))
                hi = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1, (x1, y1))
                if (hi <= lo).any():
                    continue
                gx, gy = np.arange(lo[0], hi[0])[None, :] - a[0], np.arange(lo[1], hi[1])[:, None] - a[1]
                p = (gx * (c[1] - a[1]) - gy * (c[0] - a[0])) / det
                r = (gy * (b[0] - a[0]) - gx * (b[1] - a[1])) / det
                hit = (p >= -1e-4) & (r >= -1e-4) & (p + r <= 1 + 1e-4)
                va, vb, vc = (val[t] for t in tri)
                win = np.s_[lo[1] - y0:hi[1] - y0, lo[0] - x0:hi[0] - x0]
                for ch, tgt in ((0, m[..., 0]), (1, m[..., 1]), (2, lev)):
                    tgt[win][hit] = (va[ch] + p * (vb[ch] - va[ch]) + r * (vc[ch] - va[ch]))[hit]
    hit = m[..., 0] >= 0
    if u_from is not None:
        hit &= lev >= u_from
    a = np.asarray(img)
    px = np.stack([ndimage.map_coordinates(a[..., c].astype(np.float32), [m[..., 1][hit], m[..., 0][hit]], order=1, mode="nearest") for c in range(4)], -1)
    block = out[y0:y1, x0:x1]
    block[hit] = np.clip(np.round(px), 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


class Puppet:
    """Dựng khung hình từ gói bộ phận.

    Tư thế là một dict, mọi khoá đều tuỳ chọn (dài tính bằng điểm ảnh hình gốc, góc tính bằng độ, dương = ngược chiều
    kim đồng hồ khi nhìn hình):
        offset    (dx, dy)        dời cả người (nhảy lên: dy âm)
        squash    (sx, sy)        co giãn cả người quanh điểm chạm đất
        body      (dx, dy, góc)   dời và nghiêng thân trên (thân, đầu, tay) quanh hông; chân đứng yên
        bend, breath              lưng uốn: vai lệch ngang bao nhiêu so với hông; ngực nâng: vai nhô lên bao nhiêu (hông đứng yên, thân cong đều ở giữa)
        head      (góc, dx, dy)   nghiêng đầu quanh cổ, dời đầu
        sway      {tên: (dx, dy)} ngọn của các phần mềm (tóc bím, búi tóc, gấu váy, dây áo) lệch bao nhiêu; phần nào mềm thì hồ sơ ghi ở "sway",
                          số lệch do cineweave.animation.motion.follow tính từ chuyển động của người
        arm_l, arm_r  dict(swing=0..1, rot=, bend=, hand=) hoặc None nếu thân vẽ sẵn cả tay. swing: 0 = tay buông như hình
                          vẽ, 1 = tay giơ như hình vẽ, ở giữa là dáng nắn dần giữa hai hình. rot, bend, hand: góc thêm ở
                          vai, khuỷu, cổ tay; dương = đưa lên, tính như nhau cho cả hai tay. palm="up"/"down": giữ một hình
                          bàn tay (xoè / khép) suốt động tác, thay vì tự đổi hình khi tay ngang vai. turn=0..1: cổ tay xoay nghiêng, bàn tay hẹp lại (1 = lúc đổi hình).
                          to, morph=0..1: đang hoá từ bàn tay palm sang bàn tay to (motion.follow.mix dùng lúc nối hai động tác)
        leg_l, leg_r  góc xoay quanh hông, hoặc dict(rot=..., lift=nhấc bàn chân lên bao nhiêu)
        body_art  tên bộ phận thân dùng thay (ví dụ thân vẽ sẵn dáng chống hông)

    Cánh tay: ống tay áo là một dải mềm neo ở hai điểm cố định trên thân (cổ áo và nách) và nằm SAU thân áo, nên gốc tay
    luôn được thân áo che và nách không đổi chỗ khi tay đưa lên. Bàn tay là miếng cứng gắn vào cổ tay áo.

    Nhân vật mặc quần: mỗi ống quần nằm trong bộ phận chân; "leg_soft" cho ống quần uốn dần từ đũng xuống, nên hai ống không
    rách ra ở đũng khi dang chân; "leg_knee" cho cạp quần đi theo thân áo khi khuỵu, chân co ngắn lại và gối hé mở, bàn chân
    đứng yên. Bộ phận "pelvis" (đũng quần, đặt sau hai chân trong "order") che đường giáp giữa hai chân.
    """

    SLEEVE_SPLIT = 0.03                                                     # swing trên mức này: ống tay lấy từ hình tay giơ (nét dưới nách đều hơn)
    HAND_SPLIT = 0.5                                                        # swing trên mức này: bàn tay xoè của hình tay giơ
    HAND_TURN = 0.18                                                        # quanh mức trên, bàn tay hẹp lại rồi mở ra (cổ tay xoay) thay vì bật đổi hình

    def __init__(self, pack):
        self.meta, self.parts = pack["meta"], pack["parts"]
        self.k, self.margin = self.meta["scale"], self.meta["margin"]
        self.W, self.H = self.meta["size"]
        self._img = {n: Image.fromarray(p, "RGBA") for n, p in self.parts.items()}
        self._edge, self._hands = {}, {}
        self._box, self._give = {}, {}
        for n, p in self.parts.items():
            self._box[n] = self._bounds(p)

    @staticmethod
    def _bounds(p):
        rows, cols = np.where(p[..., 3].any(1))[0], np.where(p[..., 3].any(0))[0]
        return (cols[0] - 2, cols[-1] + 2, rows[0] - 2, rows[-1] + 2) if len(rows) else (0, 0, 0, 0)

    @property
    def soft(self):
        """Các phần mềm của nhân vật (hồ sơ, khoá "sway"): [{"name", "on": "head" | "body", ...}].

        Lọn tóc, dây áo, khuyên tai: "at" gốc, "tip" ngọn, "poly" vùng của nó, "fade" ra ngoài vùng bao nhiêu điểm thì hết lay.
        Váy: "rows" [y bắt đầu mềm, y gấu váy], "flare" gấu xoè ra bao nhiêu khi nó bốc lên một điểm.
        Còn "hz", "damp", "much", "most", "hang", "out" là số của con lắc, xem motion/follow.py."""
        return self.meta.get("sway") or []

    def _loose(self, q):
        """Độ mềm 0..1 của một phần, trên lưới một điểm mỗi đơn vị của tờ mẫu (tính một lần)."""
        if q["name"] not in self._give:
            w, h = (int(v / self.k) + 2 for v in (self.W, self.H))
            X, Y = np.meshgrid(np.arange(w) - self.margin, np.arange(h) - self.margin)
            if "rows" in q:
                y0, y1 = q["rows"]
                give = np.clip((Y - y0) / (y1 - y0), 0.0, 1.1) ** 1.5
            else:
                at, way = np.array(q["at"], float), np.array(q["tip"], float) - q["at"]
                along = ((X - at[0]) * way[0] + (Y - at[1]) * way[1]) / (way @ way)
                im = Image.new("L", (w, h), 0)
                ImageDraw.Draw(im).polygon([(x + self.margin, y + self.margin) for x, y in q["poly"]], fill=255)
                away = ndimage.distance_transform_edt(np.asarray(im) == 0)
                give = np.clip(along, 0.0, 1.1) ** 1.5 * (1.0 - _smoothstep(away, 0.0, q.get("fade", 10.0)))
            self._give[q["name"]] = give.astype(np.float32)
        return self._give[q["name"]]

    def _swaying(self, on, pose, inv):
        """Thêm phần đung đưa vào phép biến đổi ngược của đầu hoặc thân: điểm càng gần ngọn càng lệch theo "sway" của tư thế."""
        got = [(q, pose["sway"][q["name"]]) for q in self.soft if q["on"] == on and q["name"] in (pose.get("sway") or {})]
        if not got:
            return inv

        def bent(p):
            p, k = inv(p), self.k
            x, y = p[..., 0] / k - self.margin, p[..., 1] / k - self.margin
            dx, dy = np.zeros(x.shape), np.zeros(x.shape)
            for q, (sx, sy) in got:
                w = ndimage.map_coordinates(self._loose(q), [y + self.margin, x + self.margin], order=1, mode="nearest")
                dx += w * (sx - sy * q.get("flare", 0.0) * (x - self.meta["axis_x"]) / 60.0)
                dy += w * sy
            return p - np.stack([dx, dy], -1) * k
        return bent

    def world(self, pose, p, on="body"):
        """Một điểm của thân hoặc đầu (toạ độ tờ mẫu) nằm ở đâu, cũng theo toạ độ tờ mẫu, trong một tư thế."""
        J, p = self.meta["joints"], np.asarray(p, float)
        root, neck = (np.array(J[n], float) for n in ("root", "neck"))
        if on == "head":
            rot, dx, dy = pose.get("head", (0.0, 0.0, 0.0))
            p = _rot(p, neck, rot) + (dx, dy)
        w = float(_smoothstep(root[1] - p[1], 0.0, root[1] - neck[1]))
        dx, dy, rot = pose.get("body", (0.0, 0.0, 0.0))
        p = _rot(p + (pose.get("bend", 0.0) * w, -pose.get("breath", 0.0) * w), root, rot) + (dx, dy)
        ground = np.array([root[0], self.meta["ground_y"]])
        return ground + (p - ground) * pose.get("squash", (1.0, 1.0)) + pose.get("offset", (0.0, 0.0))

    def _pt(self, p):
        return (np.asarray(p, float) + self.margin) * self.k

    def joint(self, name):
        return self._pt(self.meta["joints"][name])

    def drawn(self, pose):
        """Lớp vẽ mới ở từng khung, trong hệ toạ độ của thân: {tên trong "order": [(tên lớp, mảng RGBA)...]}. Con rối cắt hình không có; xem upper.Grown."""
        return {}

    def _warp(self, art, inv, step=24):
        """Vẽ một bộ phận (tên, hoặc mảng RGBA) qua phép biến đổi cho bởi ánh xạ ngược inv(điểm đích) -> điểm nguồn, trên lưới ô vuông."""
        img, box = (self._img[art], self._box[art]) if isinstance(art, str) else (Image.fromarray(art, "RGBA"), self._bounds(art))
        xs = np.arange(0, self.W + step, step, dtype=float)
        ys = np.arange(0, self.H + step, step, dtype=float)
        gx, gy = np.meshgrid(xs, ys)
        src = inv(np.stack([gx, gy], -1))
        x0, x1, y0, y1 = box
        sx, sy = src[..., 0], src[..., 1]
        quad = lambda v: np.stack([v[:-1, :-1], v[1:, :-1], v[1:, 1:], v[:-1, 1:]])
        qx, qy = quad(sx), quad(sy)
        use = (qx.max(0) >= x0) & (qx.min(0) <= x1) & (qy.max(0) >= y0) & (qy.min(0) <= y1)              # ô không lấy gì từ bộ phận thì bỏ
        mesh = [((int(xs[j]), int(ys[i]), int(min(xs[j + 1], self.W)), int(min(ys[i + 1], self.H))), tuple(np.stack([qx[:, i, j], qy[:, i, j]], 1).ravel()))
                for i, j in zip(*np.nonzero(use))]
        if not mesh:
            return Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        return img.transform((self.W, self.H), Image.MESH, mesh, Image.BILINEAR)   # song tuyến: không viền sáng ở mép cắt

    def layers(self, pose=None):
        """Danh sách (tên lớp, ảnh RGBA) từ sau ra trước cho một tư thế."""
        pose = pose or {}
        J, k = self.joint, self.k
        root = J("root")
        ground = np.array([root[0], (self.meta["ground_y"] + self.margin) * k])
        off = np.asarray(pose.get("offset", (0.0, 0.0)), float) * k
        sqx, sqy = pose.get("squash", (1.0, 1.0))
        bdx, bdy, brot = pose.get("body", (0.0, 0.0, 0.0))
        shift = np.array([bdx, bdy]) * k

        def all_inv(p):                                                     # đích -> trước khi dời cả người và co giãn
            p = p - off
            return np.stack([ground[0] + (p[..., 0] - ground[0]) / sqx, ground[1] + (p[..., 1] - ground[1]) / sqy], -1)

        lean, rise = pose.get("bend", 0.0) * k, pose.get("breath", 0.0) * k
        spine = lambda y: _smoothstep(root[1] - y, 0.0, root[1] - J("neck")[1])                          # 0 ở hông, 1 từ cổ trở lên

        def body_inv(p):                                                    # ... -> trước khi dời và nghiêng thân trên
            p = _rot(all_inv(p) - shift, root, -brot)
            if lean or rise:
                y = p[..., 1]
                for _ in range(5):
                    y = p[..., 1] + rise * spine(y)
                p = np.stack([p[..., 0] - lean * spine(y), y], -1)
            return p

        def fwd(p):                                                         # trước -> đích, ngược của body_inv
            if lean or rise:
                w = spine(p[..., 1])
                p = np.stack([p[..., 0] + lean * w, p[..., 1] - rise * w], -1)
            p = _rot(p, root, brot) + shift
            return np.stack([ground[0] + (p[..., 0] - ground[0]) * sqx, ground[1] + (p[..., 1] - ground[1]) * sqy], -1) + off

        soft, knee = self.meta.get("leg_soft"), self.meta.get("leg_knee")    # soft: ống quần uốn dần từ đũng (đứng yên) tới y1 (xoay trọn góc)

        def leg_inv(p, hip, ang, out_dir):                                  # knee: đoạn chân co ngắn khi khuỵu gối, cạp quần đi theo thân áo
            if not soft:
                return _rot(p, hip, ang)
            y0, y1 = ((v + self.margin) * k for v in soft)
            full = _rot(p, hip, ang)
            t = np.radians(ang) * _smoothstep((p[..., 1] + full[..., 1]) / 2, y0, y1)
            d = p - hip
            x, y = hip[0] + d[..., 0] * np.cos(t) + d[..., 1] * np.sin(t), hip[1] - d[..., 0] * np.sin(t) + d[..., 1] * np.cos(t)
            if knee:
                y0, y1 = ((v + self.margin) * k for v in knee)
                src = y
                for _ in range(6):                                          # giải ngược: đích = nguồn + độ hạ còn lại tại nguồn
                    src = y - shift[1] * (1.0 - _smoothstep(src, y0, y1))
                x = x - shift[0] * (1.0 - _smoothstep(src, y0, y1)) - out_dir * 0.16 * max(shift[1], 0.0) * np.sin(math.pi * np.clip((src - y0) / (y1 - y0), 0, 1)) ** 2
                y = src
            return np.stack([x, y], -1)

        out, shapes = {}, {}
        hrot, hdx, hdy = pose.get("head", (0.0, 0.0, 0.0))
        neck = J("neck")
        out["head"] = ("head", self._swaying("head", pose, lambda p: _rot(body_inv(p) - np.array([hdx, hdy]) * k, neck, -hrot)))
        out["head_back"] = ("head_back", out["head"][1])                    # tóc dài, tai sau: đi theo đầu nhưng nằm sau thân
        art = pose.get("body_art", "body")
        out["body"] = (art if art in self.parts else "body", self._swaying("body", pose, body_inv))
        if "tail" in self.meta["joints"]:                                   # đuôi: gốc đi theo thân, ngoe nguẩy quanh gốc, càng về chóp càng cong
            hub, wag, size = J("tail"), pose.get("tail", 0.0), float(self.meta.get("tail_len", 60.0)) * k

            def tail_inv(p):
                p = body_inv(p)
                t = np.clip(np.linalg.norm(p - hub, axis=-1) / size, 0.0, 1.0)
                th = np.radians(-wag) * (0.45 + 0.55 * t)
                d = p - hub
                return np.stack([hub[0] + d[..., 0] * np.cos(th) + d[..., 1] * np.sin(th), hub[1] - d[..., 0] * np.sin(th) + d[..., 1] * np.cos(th)], -1)
            out["tail"] = ("tail", tail_inv)
        for side in ("l", "r"):
            leg = pose.get(f"leg_{side}", 0.0)
            leg = dict(rot=leg) if not isinstance(leg, dict) else leg
            hip, up = J(f"hip_{side}"), np.array([0.0, -leg.get("lift", 0.0) * k])
            out[f"leg_{side}"] = (f"leg_{side}", lambda p, hip=hip, up=up, ang=leg.get("rot", 0.0), o=-1 if side == "l" else 1: leg_inv(all_inv(p) - up, hip, -ang, o))
            arm = pose.get(f"arm_{side}", {})
            if arm is not None and self.meta["arms"]:
                shapes[side] = self.arm(side, **arm)
        lifts = [q.get("lift", 0.0) if isinstance(q, dict) else 0.0 for q in (pose.get("leg_l", 0.0), pose.get("leg_r", 0.0))]
        mid = np.array([0.0, -sum(lifts) / 2 * k])                          # đũng quần đi với hai chân, không đi với thân áo
        out["pelvis"] = ("pelvis", lambda p: leg_inv(all_inv(p) - mid, root, 0.0, 0))
        done, drawn = [], self.drawn(pose)
        for key in self.meta["order"]:                                      # ví dụ ["arms", "leg_l", "leg_r", "body", "head", "arms_front"]
            if key in ("arms", "arms_front"):
                for side, a in shapes.items():
                    if key == "arms_front" and not a["front"]:              # tay buông không bao giờ đè lên thân hay đầu
                        continue
                    done.append((f"hand_{side}", _paint(a["hand_img"]() if a["hand_img"] else self._img[f"hand_{a['hand_art']}_{side}"], fwd(a["hand_dst"]), a["hand_src"], size=(self.W, self.H))))
                    u_from = self.meta.get("front_from", 0.6) if key == "arms_front" else None
                    done.append((f"sleeve_{side}", _paint(self._img[f"sleeve_{a['art']}_{side}"], fwd(a["dst"]), a["src"], a["u"], u_from, (self.W, self.H))))
            elif key in out and out[key][0] in self.parts:
                bent = key.startswith("leg") and (self.meta.get("leg_knee") or self.meta.get("leg_soft")) or pose.get("sway") and any(q["on"] in key for q in self.soft)
                done.append((key, self._warp(*out[key], step=10 if bent else 24)))                        # ống quần uốn cong: lưới dày hơn để viền không gãy khúc
            done += [(name, self._warp(art, body_inv)) for name, art in drawn.get(key, [])]
        return done

    @staticmethod
    def _even(edges, rows, shoulder, swing, shape):
        """Giữ cánh tay một cỡ ở mọi góc, dù hai hình vẽ gốc có tay to nhỏ, dài ngắn khác nhau.

        shape["reach"]: khoảng cách vai -> hết cổ tay áo; shape["width"]: bề dày ống tay [[u, điểm ảnh], ...];
        shape["push"]: lúc buông, mép ngoài nới ra bao nhiêu. Mép ngoài (đường vai) đứng yên, chỉ mép trong dời; lúc tay
        buông phần dày thêm nằm khuất sau thân áo.
        """
        o, i = edges
        if "reach" in shape:
            far = np.linalg.norm((o[-1] + i[-1]) / 2 - shoulder)
            z = (1.0 + (shape["reach"] / far - 1.0) * _smoothstep(rows, 0.0, 1.0))[:, None]
            o, i = shoulder + (o - shoulder) * z, shoulder + (i - shoulder) * z
        if "width" in shape:
            v = i - o
            o = o - v / np.linalg.norm(v, axis=1)[:, None] * (shape.get("push", 0.0) * np.clip(1.0 - swing, 0, 1) * _smoothstep(rows, 0.1, 0.5))[:, None]
            v = i - o
            t = np.gradient((o + i) / 2, axis=0)
            now = np.abs(v[:, 0] * t[:, 1] - v[:, 1] * t[:, 0]) / np.linalg.norm(t, axis=1)             # bề dày đo vuông góc với trục tay
            f = np.interp(rows, *np.array(shape["width"], float).T) / now
            f = np.where(f > 1.0, 1.0 + (f - 1.0) * _smoothstep(rows, 0.0, 0.35), f)                   # sát nách chỉ được bớt, không được phình ra ngoài thân
            i = o + v * ndimage.gaussian_filter1d(f, 2.0, mode="nearest")[:, None]
        return [o, i]

    def arm(self, side, swing=0.0, rot=0.0, bend=0.0, hand=0.0, palm=None, turn=0.0, to=None, morph=0.0):
        """Lưới của một cánh tay ở một tư thế: mỗi điểm lưới nằm ở đâu trên khung hình (dst) và trên hình vẽ (src)."""
        arms, ax = self.meta["arms"], self.meta["axis_x"]
        swing = swing * self.meta.get("swing_top", 1.0)                     # giơ hết cỡ thì dừng ở đâu: thấp hơn hình vẽ một chút để ngón cái không đè lên tai
        rows = np.linspace(0.0, 1.0, 45)
        shape = self.meta.get("arm_shape", {})

        def flip(p):                                                        # đưa mọi thứ về tay trái, tính xong lật lại
            return np.stack([2 * ax - p[..., 0], p[..., 1]], -1)

        def edges(art):
            if art not in self._edge:                                       # hai mép của hình vẽ gốc không đổi theo tư thế: tính một lần
                e = sleeve_edges(arms[art], rows)
                self._edge[art] = [flip(x) for x in e] if arms[art]["side"] == "r" else e
            return self._edge[art]

        # 1. nắn giữa hai hình: từng điểm mép đi theo cung tròn quanh vai (góc và bán kính nội suy riêng) nên tay không ngắn lại giữa chừng
        c = np.asarray(self.meta["joints"]["shoulder_l"], float)
        dst = []
        for lo, hi in zip(edges("down"), edges("up")):
            pol = [(np.unwrap(np.arctan2(c[0] - e[:, 0], c[1] - e[:, 1])), np.linalg.norm(e - c, axis=1)) for e in (lo, hi)]
            ang, rad = (pol[0][n] + (pol[1][n] - pol[0][n]) * swing for n in (0, 1))
            ang = ang + math.radians(-rot) * _smoothstep(rows, 0.0, 0.5)
            dst.append(np.stack([c[0] - rad * np.sin(ang), c[1] - rad * np.cos(ang)], -1))
        dst = self._even(dst, rows, c, swing, shape)
        # 2. gập khuỷu: xoay dần quanh giữa ống tay
        if bend:
            mid = (dst[0][len(rows) // 2] + dst[1][len(rows) // 2]) / 2
            w = _smoothstep(rows, 0.25, 0.75)
            dst = [np.stack([_rot(p, mid, -bend * wi) for p, wi in zip(e, w)]) for e in dst]
        art = "down" if swing < self.SLEEVE_SPLIT else "up"
        hand_art = palm or ("down" if swing < self.HAND_SPLIT else "up")

        swell = np.interp(rows, [0.0, 0.6, CUFF, 1.0], [0.0, 0.0, 1.0, 0.0])
        bow = {n: arms[n].get("bow", 0.0) for n in ("down", "up")}

        def grid(e, b):                                                     # hai mép -> lưới; thêm một hàng lấn vào trong thân cho phần gốc bị che
            v = e[1] - e[0]
            w = np.linalg.norm(v, axis=1)[:, None]
            n = np.stack([-v[:, 1], v[:, 0]], -1) / w                       # hướng về phía bàn tay
            one, rim = np.ones_like(w), np.minimum(6.0 / w, 0.3)            # dải 6 điểm sát mỗi mép giữ cỡ thật: tay nắn to nhỏ mà nét viền vẫn dày đều
            cols = np.hstack([-3.0 / w, 0 * one, rim, one / 3, one * 2 / 3, 1 - rim, one, 1 + 3.0 / w])
            arch = b * swell[:, None] * np.clip(4 * cols * (1 - cols), 0, 1)                  # đường may cổ tay cong, không thẳng
            g = e[0][:, None] + v[:, None] * cols[..., None] + n[:, None] * arch[..., None]
            return np.vstack([g[:1] + np.array([9.0, 0.0]), g])

        def frame(e):                                                       # khung của cổ tay: điểm giữa, hướng ngang, bề rộng
            v = e[1][-1] - e[0][-1]
            return (e[0][-1] + e[1][-1]) / 2, v / np.linalg.norm(v), np.linalg.norm(v)
        (m0, x0, w0), (m1, x1, w1) = frame(edges(hand_art)), frame(dst)
        x1 = _rot(np.zeros(2) + x1, np.zeros(2), -hand)
        g = np.stack(np.meshgrid(np.linspace(-70, 70, 3), np.linspace(-70, 70, 36), indexing="ij"), -1)
        k1 = (1.0 + 0.5 * (w1 / w0 - 1.0)) * shape.get("hand", {}).get(hand_art, 1.0)
        turn = max(turn, 0.0 if palm else 1.0 - abs(swing - self.HAND_SPLIT) / self.HAND_TURN)  # 1 = đúng lúc đổi bàn tay
        wide, long = (1.0 - 0.22 * turn, 1.0) if hand_art == "down" else (1.0 - 0.24 * turn, 1.0 - 0.18 * turn)
        slim = 1.0 - (1.0 - wide) * _smoothstep(g[..., 1:], 0.0, 14.0)                         # chỉ hẹp phần bàn tay, chỗ chui vào cổ áo giữ nguyên bề rộng
        place = lambda m, x, zx, zy: m + zx * g[..., :1] * x + zy * g[..., 1:] * np.array([-x[1], x[0]])
        out = lambda p: (flip(p) if side == "r" else p) * self.k + self.margin * self.k
        size = lambda name, w: (1.0 + 0.5 * (w1 / w - 1.0)) * shape.get("hand", {}).get(name, 1.0)
        mid = None
        if to and to != hand_art and 0.0 < morph < 1.0:                      # đang đổi bàn tay: vẽ hình ở giữa ngay trên khung của cổ tay
            def mid():                                                      # chỉ vẽ khi cần tới hình: phép đo bộ xương gọi arm() hàng nghìn lần
                def at(m, x):                                               # điểm trên ảnh gốc của từng điểm trong khung cổ tay
                    fine = np.stack(np.meshgrid(*[np.arange(round(140 * self.k)) / self.k - 70.0] * 2, indexing="xy"), -1)
                    return out(m + fine[..., :1] * x + fine[..., 1:] * np.array([-x[1], x[0]]))
                return self._hand_between([(name, side, partial(at, *frame(edges(name))[:2])) for name in (hand_art, to)], morph)
            long = slim = 1.0
            k1 = size(hand_art, w0) * (1.0 - morph) + size(to, frame(edges(to))[2]) * morph
        return dict(art=art, hand_art=hand_art, hand_img=mid, front=swing >= self.HAND_SPLIT, u=np.concatenate([[-0.1], rows]), src=out(grid(edges(art), bow[art])),
                    dst=out(grid(dst, bow["down"] + (bow["up"] - bow["down"]) * swing)),
                    hand_src=out(place(m0, x0, 1.0, 1.0)) if mid is None else (g + 70.0) * self.k, hand_dst=out(place(m1 - 1.2 * np.array([-x1[1], x1[0]]) * min(swing, 1.0), x1, k1 * slim, k1 * long)))

    def _hand_field(self, art, side, at):
        """Một bàn tay cắt sẵn đặt trong khung cổ tay: (viền da, nét vẽ trên da) theo đơn vị của tờ mẫu, màu da có bóng, màu nét. Nhớ lại vì cả lúc đổi tay dùng chung."""
        key = (art, side)
        if key not in self._hands:
            k, far = self.k, ndimage.distance_transform_edt
            signed = lambda m: (np.where(m, 0.5 - far(m), far(~m) - 0.5) / k).astype(np.float32) if m.any() else np.full(m.shape, 99.0, np.float32)
            im, at = self.parts[f"hand_{art}_{side}"].astype(np.float32), at()
            rgb = np.stack([ndimage.map_coordinates(im[..., c], [at[..., 1], at[..., 0]], order=1) for c in range(4)], -1)
            solid = im[..., 3] > 250
            tone, ink = (np.median(im[solid & m][:, :3], axis=0) for m in (im[..., 0] > 200, im[..., 0] < 120))
            light = (rgb[..., 3] > 127) & (rgb[..., 0] > 0.62 * tone[0])
            seen, _ = ndimage.label(light)                                  # bỏ vài đốm sáng lẻ trong nét viền
            light = np.concatenate([[False], np.bincount(seen.ravel())[1:] > (1.6 * k) ** 2])[seen]
            skin = far(far(~light) <= 0.95 * k) > 0.95 * k if light.any() else light                    # lấp nét mảnh vẽ trên da, chừa kẽ ngón
            line = signed(ndimage.binary_opening(skin & ~light, iterations=max(1, round(0.3 * k))))
            near = far(~ndimage.binary_erosion(light, iterations=max(1, round(0.9 * k))), return_indices=True, return_distances=False)      # màu da loang qua chỗ có nét
            self._hands[key] = (signed(skin), line), ndimage.uniform_filter(rgb[..., :3][tuple(near)], (round(2 * k), round(2 * k), 0)), ink
        return self._hands[key]

    def _hand_between(self, look, w):
        """Ảnh bàn tay cắt sẵn đang hoá sang hình khác; look: hai bàn tay (tên, bên, cách lấy điểm). Năm ngón có xương như bàn tay người lớn
        (hands.between); viền, bóng và nét chỉ tay ở hai đầu lấy từ chính hai ảnh."""
        (A, ta, la), (B, tb, lb) = (self._hand_field(*q) for q in look)
        k = self.k
        h, v = np.meshgrid(*[np.arange(n) / k - 70.0 for n in A[0].shape[::-1]])
        box = np.s_[round(48 * k):round(112 * k), round(42 * k):round(98 * k)]                              # vùng có bàn tay, đỡ phải tính cả khung
        d, seam = (f * k for f in hands.between([f[box] for f in A], [f[box] for f in B], *(hands.KID_BONES[q[0]] for q in look), w, h[box], v[box]))
        ink_w = 2.6 * k                                                     # nét viền tay của ba bé
        out = np.zeros((*h.shape, 4), np.float32)
        cover = (np.clip(0.5 - d, 0, 1) * np.clip(0.5 + seam, 0, 1))[..., None]
        out[box] = np.dstack([(la * (1 - w) + lb * w) * (1 - cover) + (ta[box] * (1 - w) + tb[box] * w) * cover, 255.0 * np.clip(0.5 - (d - ink_w), 0, 1)])
        return Image.fromarray(np.rint(out).astype(np.uint8), "RGBA")

    def render(self, pose=None, height=None, bg=None):
        """Một khung hình RGBA (hoặc RGB trên nền bg). height: chiều cao ảnh trả về, mặc định cỡ dựng."""
        im = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        for _, layer in self.layers(pose):
            im.alpha_composite(layer)
        if height and height != self.H:
            im = im.resize((round(self.W * height / self.H), height), Image.LANCZOS)
        if bg is not None:
            base = Image.new("RGBA", im.size, tuple(bg) + (255,))
            base.alpha_composite(im)
            im = base.convert("RGB")
        return im
