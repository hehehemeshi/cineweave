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

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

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
    ink = fig & ((L < dark) | ((hat > 45.0) & (L < dark + 60.0)))
    core = ndimage.binary_erosion(fig, iterations=3)                       # vành ngoài của hình là nét pha với giấy, không phải mảng màu
    near = ndimage.binary_dilation(ink, iterations=1)                       # sát nét: điểm pha, không lấy làm màu mảng
    fill_ok = core & ~near & ((hat < 14.0) | (L > dark + 55.0) | ~ndimage.binary_dilation(near, iterations=1))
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


def _cut(src, part, k, margin, axis_x=None):
    """Một bộ phận = phần của ảnh nguồn nằm trong đa giác, cộng các phép bù trong hồ sơ.

    drop   bỏ các điểm mang màu của vật nằm sau (bím tóc sau bàn tay, khe giấy lọt giữa hai nét)
    patch  thay một vùng bằng ảnh lật gương của nửa bên kia (vai bên tay giơ lấy lại dáng vai bên tay buông)
    grow   loang màu gần nhất vào vùng bị bộ phận khác che, để khi khớp xoay không hở; với "column": true thì kéo từng cột
           điểm ảnh thẳng lên (ống chân giữ nguyên bề ngang và nét viền khi chui vào dưới gấu váy)
    """
    off = (margin, margin)
    rgba = src.copy()
    inside = _poly_mask(src.shape, part["poly"], k, off)
    alpha = np.where(inside, rgba[..., 3], 0).astype(np.uint8)
    for d in part.get("drop", []):                                         # bỏ các điểm có màu của vật nằm sau (ví dụ bím tóc sau bàn tay)
        region = _poly_mask(src.shape, d["poly"], k, off) if "poly" in d else np.ones(alpha.shape, bool)
        near = np.abs(rgba[..., :3].astype(int) - np.array(d["colour"])).sum(2) < d.get("tol", 45)
        alpha[region & ndimage.binary_dilation(near, iterations=int(d.get("grow", 1)))] = 0
    solid = alpha > 127
    lab, n = ndimage.label(solid)
    if n > 1:                                                              # vụn rời sau khi cắt
        keep = lab == 1 + int(np.argmax(ndimage.sum(solid, lab, range(1, n + 1))))
        alpha[~ndimage.binary_dilation(keep, iterations=2)] = 0
    rgba[..., 3] = alpha
    for pt in part.get("patch", []):
        region = _poly_mask(src.shape, pt["poly"], k, off)
        rgba[region] = _mirror(rgba, axis_x, k, margin)[region]
    for g in part.get("grow", []):                                         # bù phần bị che: loang màu gần nhất vào vùng cho phép
        if g.get("column"):
            region = ndimage.binary_dilation(_poly_mask(src.shape, g["poly"], k, off), structure=np.ones((2 * k + 1, 1), bool))
            for y in range(rgba.shape[0] - 2, -1, -1):                     # từ dưới lên: hàng trên lấy lại hàng dưới
                fill = region[y] & (rgba[y, :, 3] < rgba[y + 1, :, 3])
                rgba[y, fill] = rgba[y + 1, fill]
            continue
        region = _poly_mask(src.shape, g["poly"], k, off) & (rgba[..., 3] < 128)
        solid = rgba[..., 3] > 127
        if "from" in g:
            solid &= _poly_mask(src.shape, g["from"], k, off)
        if not solid.any():
            continue
        dist, idx = ndimage.distance_transform_edt(~solid, return_indices=True)
        region &= dist <= g.get("px", 12) * k
        rgba[region, :3] = rgba[idx[0][region], idx[1][region], :3]
        rgba[region, 3] = 255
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
        up = clean_upscale(a, k)
        canvas = np.zeros((up.shape[0] + 2 * margin * k, up.shape[1] + 2 * margin * k, 4), np.uint8)
        canvas[margin * k:margin * k + up.shape[0], margin * k:margin * k + up.shape[1]] = up
        hi[name] = canvas
    parts = {}
    for name, part in spec["parts"].items():
        if "mirror_of" in part:
            continue
        parts[name] = _cut(hi[part["source"]], part, k, margin, spec["axis_x"])
    for name, part in spec["parts"].items():
        if "mirror_of" in part:
            parts[name] = _mirror(parts[part["mirror_of"]], spec["axis_x"], k, margin)
    parts = {n: _bleed(p) for n, p in parts.items()}
    meta = dict(id=spec["id"], scale=k, margin=margin, size=list(next(iter(hi.values())).shape[1::-1]), axis_x=spec["axis_x"],
                ground_y=spec["ground_y"], joints=spec["joints"], order=spec["order"], arms=spec.get("arms", {}),
                parts={n: {key: v for key, v in p.items() if key in ("pivot", "parent", "mirror_of", "bend")} for n, p in spec["parts"].items()})
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        for n, p in parts.items():
            Image.fromarray(p, "RGBA").save(os.path.join(out_dir, f"{n}.png"))
        with open(os.path.join(out_dir, "pack.json"), "w") as f:
            json.dump(meta, f, ensure_ascii=False, indent=1)
    return dict(meta=meta, parts=parts)


def load(pack_dir):
    with open(os.path.join(pack_dir, "pack.json")) as f:
        meta = json.load(f)
    return dict(meta=meta, parts={n: np.asarray(Image.open(os.path.join(pack_dir, f"{n}.png")).convert("RGBA")) for n in meta["parts"]})


# ---------------------------------------------------------------- 3. khung xương và tư thế
def _rot(p, c, deg):
    """Xoay các điểm p quanh c một góc deg (dương = ngược chiều kim đồng hồ trên màn hình, trục y hướng xuống)."""
    t = math.radians(deg)
    co, si = math.cos(t), math.sin(t)
    d = p - c
    return np.stack([c[0] + d[..., 0] * co + d[..., 1] * si, c[1] - d[..., 0] * si + d[..., 1] * co], -1)


def _bend_inv(q, elbow, shoulder, wrist, deg, band):
    """Nghịch đảo của phép gập khuỷu: điểm q trên cánh tay đã gập ứng với điểm nào trên cánh tay vẽ sẵn.

    Phần cẳng tay xoay quanh khuỷu một góc deg; quanh khuỷu là một dải chuyển tiếp mềm rộng 2*band nên nét viền cong liền.
    """
    if abs(deg) < 1e-3:
        return q
    u = (elbow - shoulder) / np.linalg.norm(elbow - shoulder)
    f = (wrist - elbow) / np.linalg.norm(wrist - elbow)
    f2 = _rot(elbow + f, elbow, deg) - elbow                                # hướng cẳng tay sau khi gập
    n = u + f2
    n = n / max(np.linalg.norm(n), 1e-6)                                    # pháp tuyến của mặt phân giác tại khuỷu
    w = _smoothstep((q - elbow) @ n, -band, band)[..., None]
    return q + w * (_rot(q, elbow, -deg) - q)


class Puppet:
    """Dựng khung hình từ gói bộ phận.

    Tư thế là một dict, mọi khoá đều tuỳ chọn (dài tính bằng điểm ảnh hình gốc, góc tính bằng độ, dương = ngược chiều
    kim đồng hồ khi nhìn hình):
        offset    (dx, dy)        dời cả người (nhảy lên: dy âm)
        squash    (sx, sy)        co giãn cả người quanh điểm chạm đất
        body      (dx, dy, góc)   dời và nghiêng thân trên (thân, đầu, tay) quanh hông; chân đứng yên
        head      (góc, dx, dy)   nghiêng đầu quanh cổ, dời đầu
        arm_l, arm_r  dict(art="down"|"up"|None, rot=góc quanh vai, bend=góc gập khuỷu, hand=góc gập cổ tay, front=True/False)
        leg_l, leg_r  góc xoay quanh hông, hoặc dict(rot=..., lift=nhấc bàn chân lên bao nhiêu)
        body_art  tên bộ phận thân dùng thay (ví dụ thân vẽ sẵn dáng chống hông)
    """

    def __init__(self, pack):
        self.meta, self.parts = pack["meta"], pack["parts"]
        self.k, self.margin = self.meta["scale"], self.meta["margin"]
        self.W, self.H = self.meta["size"]
        self._img = {n: Image.fromarray(p, "RGBA") for n, p in self.parts.items()}
        self._box = {}
        for n, p in self.parts.items():
            rows, cols = np.where(p[..., 3].any(1))[0], np.where(p[..., 3].any(0))[0]
            self._box[n] = (cols[0] - 2, cols[-1] + 2, rows[0] - 2, rows[-1] + 2) if len(rows) else (0, 0, 0, 0)

    def _pt(self, p):
        return (np.asarray(p, float) + self.margin) * self.k

    def joint(self, name):
        return self._pt(self.meta["joints"][name])

    def _warp(self, name, inv, step=24):
        """Vẽ một bộ phận qua phép biến đổi cho bởi ánh xạ ngược inv(điểm đích) -> điểm nguồn, trên lưới ô vuông."""
        xs = np.arange(0, self.W + step, step, dtype=float)
        ys = np.arange(0, self.H + step, step, dtype=float)
        gx, gy = np.meshgrid(xs, ys)
        src = inv(np.stack([gx, gy], -1))
        x0, x1, y0, y1 = self._box[name]
        sx, sy = src[..., 0], src[..., 1]
        mesh = []
        for i in range(len(ys) - 1):
            for j in range(len(xs) - 1):
                qx, qy = sx[i:i + 2, j:j + 2], sy[i:i + 2, j:j + 2]
                if qx.max() < x0 or qx.min() > x1 or qy.max() < y0 or qy.min() > y1:
                    continue                                                # ô này không lấy gì từ bộ phận
                mesh.append(((int(xs[j]), int(ys[i]), int(min(xs[j + 1], self.W)), int(min(ys[i + 1], self.H))),
                             (qx[0, 0], qy[0, 0], qx[1, 0], qy[1, 0], qx[1, 1], qy[1, 1], qx[0, 1], qy[0, 1])))
        if not mesh:
            return Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        return self._img[name].transform((self.W, self.H), Image.MESH, mesh, Image.BILINEAR)   # song tuyến: không viền sáng ở mép cắt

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

        def body_inv(p):                                                    # ... -> trước khi dời và nghiêng thân trên
            return _rot(all_inv(p) - shift, root, -brot)

        out = {}
        hrot, hdx, hdy = pose.get("head", (0.0, 0.0, 0.0))
        neck = J("neck")
        out["head"] = ("head", lambda p: _rot(body_inv(p) - np.array([hdx, hdy]) * k, neck, -hrot))
        out["body"] = (pose.get("body_art", "body"), body_inv)
        for side in ("l", "r"):
            leg = pose.get(f"leg_{side}", 0.0)
            leg = dict(rot=leg) if not isinstance(leg, dict) else leg
            hip, up = J(f"hip_{side}"), np.array([0.0, -leg.get("lift", 0.0) * k])
            out[f"leg_{side}"] = (f"leg_{side}", lambda p, hip=hip, up=up, ang=leg.get("rot", 0.0): _rot(all_inv(p) - up, hip, -ang))
            arm = dict(art="down", rot=0.0, bend=0.0, hand=0.0)
            arm.update(pose.get(f"arm_{side}", {}))
            if arm["art"] not in self.meta["arms"]:                         # None hoặc kiểu tay nhân vật này không có: không vẽ tay
                continue
            info = self.meta["arms"][arm["art"]]
            flip = side != info["side"]
            S, E, Wr = (self._pt([2 * self.meta["axis_x"] - info[key][0], info[key][1]] if flip else info[key]) for key in ("shoulder", "elbow", "wrist"))
            W1 = _rot(Wr, E, arm["bend"])                                   # cổ tay sau khi gập khuỷu
            T1 = W1 + (W1 - E)                                              # bàn tay nối dài hướng cẳng tay
            band, hband = info.get("band", 9.0) * k, info.get("hand_band", 4.0) * k

            def arm_inv(p, S=S, E=E, Wr=Wr, W1=W1, T1=T1, a=arm, band=band, hband=hband):
                q = _rot(body_inv(p), S, -a["rot"])
                q = _bend_inv(q, W1, E, T1, a["hand"], hband)
                return _bend_inv(q, E, S, Wr, a["bend"], band)

            front = bool(arm.get("front", info.get("front", False)))
            out[f"arm_{side}"] = (f"arm_{arm['art']}_{side}", arm_inv, "arm_mid" if front else "arm_back")
            if front:                                                       # phần bàn tay vẽ thêm một lần nữa, đè lên đầu
                out[f"hand_{side}"] = (f"arm_{arm['art']}over_{side}", arm_inv, "arm_front")
        order = []
        for key in self.meta["order"]:                                      # ví dụ ["arm_back", "leg_l", "leg_r", "body", "arm_mid", "head", "arm_front"]
            if key.startswith("arm_"):
                order += [n for n in ("arm_l", "arm_r", "hand_l", "hand_r") if n in out and out[n][2] == key]
            elif key in out:
                order.append(key)
        return [(n, self._warp(out[n][0], out[n][1])) for n in order if out[n][0] in self.parts]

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
