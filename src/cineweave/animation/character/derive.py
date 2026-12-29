"""Dựng người mới (bố, mẹ, ông bà, bạn bè) từ nhân vật gốc: giữ thân, tay, chân, khung xương và mọi động tác; đổi tỷ lệ, màu, và vẽ đầu mới.

    pack = derive(record, load_base)        record: hồ sơ memory/cast/puppet/<id>.json có khoá "derive"
                                            load_base(id) -> gói của nhân vật gốc

Vì mọi nhân vật dùng chung một khung người, động tác viết cho ba bé gốc chạy được ngay cho nhân vật mới. Khoá trong "derive":
    body, legs       id nhân vật gốc cho thân + tay, và cho chân (mặc định cùng một người)
    scale            phóng cả thân (đầu giữ nguyên cỡ): người lớn 1.06-1.12
    stretch          [[y0, y1, thêm], ...] kéo dài thân ở quãng chỉ có nét dọc (toạ độ hình gốc), nên nét viền không dày lên
    leg_stretch      như trên, cho chân
    leg_dy           dời chân lên xuống khi áo và quần lấy của hai người
    head_scale       đầu nhỏ lại quanh cằm, nét giữ nguyên bề dày (người lớn 0.88-0.94)
    margin           lề giấy quanh nhân vật (tự nới thành 64 khi scale > 1.02)
    reach            độ dài tay mới; width_k nhân bề dày tay
    recolour         [{"from": rgb, "to": rgb, "parts": ["body*", ...], "rows": [y0, y1]}]  đổi màu mảng, giữ nét và dải bóng; rows giới hạn quãng cao, "shade": rgb cho màu bóng riêng
    wash             [{"parts": [...], "poly": [...], "to": rgb}]  tô phẳng một chỗ bẩn, chừa nét viền sát mép
    broad            nới mỗi bên vai và ngực thêm bấy nhiêu (người lớn 6-9), cổ áo giữ nguyên
    palette, head    bảng màu và danh sách lệnh vẽ đầu (xem ink.Sheet); "head_back" vẽ phần nằm sau thân
    under_body       danh sách lệnh vẽ thêm đồ mặc dưới gấu áo (váy), theo toạ độ thân gốc
    hips             true: vẽ lại hai tay chống hông bằng bút, đúng bề dày tay buông (cần khi thân bị phóng hay kéo dài)
"""
import copy
import fnmatch

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from cineweave.animation.character import ink, puppet

LUM = np.array([0.299, 0.587, 0.114], np.float32)
HEAD_BOX = (-34.0, -44.0, 307.0, 232.0)                                      # vùng vẽ đầu, theo toạ độ hình gốc
CHIN = 181.5                                                                # đáy cằm của ba bé gốc: đầu nào cũng phải chạm đúng chỗ này để cổ áo che kín cổ


def recolour(rgba, src, dst, tol=34.0, ink_rgb=ink.INK, shade=None):
    """Đổi một mảng màu mà giữ nét, mép mềm và dải bóng.

    Vải khác tông với mực (xanh, lục): tách mỗi điểm ảnh thành a·mực + b·màu cũ rồi thay màu cũ bằng màu mới. Bóng là b < 1 nên ra đúng
    bóng của màu mới, không lẫn với nét. Vải cùng tông nâu đỏ với mực (da, giày đỏ) thì không tách được như vậy: dời điểm ảnh từ đoạn
    nối mực -> màu cũ sang đoạn mực -> màu mới."""
    a = rgba[..., :3].astype(np.float32)
    k, s, d = (np.array(c, np.float32) for c in (ink_rgb, src, dst))
    if k @ s / np.linalg.norm(k) / np.linalg.norm(s) < 0.93:
        ks, kk, ss = k @ s, k @ k, s @ s
        ak, as_ = a @ k, a @ s
        det = kk * ss - ks * ks
        m = np.clip((ak * ss - as_ * ks) / det, 0.0, 1.15)
        c = np.clip((as_ - m * ks) / ss, 0.0, 1.5)
        m = np.clip((ak - c * ks) / kk, 0.0, 1.15)
        off = np.linalg.norm(a - m[..., None] * k - c[..., None] * s, axis=-1)
        sat = lambda q: 1.0 - q.min(-1) / np.maximum(q.max(-1), 1.0)            # sáng mà nhạt màu hơn hẳn vải: dây áo, mũi giày trắng, để yên
        white = (1.0 - puppet._smoothstep(sat(a) / sat(s), 0.25, 0.5)) * puppet._smoothstep(a @ LUM / (s @ LUM), 1.12, 1.32)
        w = (1.0 - puppet._smoothstep(off, tol * 0.8, tol * 1.6)) * (1.0 - white)
        c = np.minimum(c, 1.1)[..., None]
        cloth = c * d
        if shade is not None:                                               # vải sáng màu mà chỉ tối đi thì bóng ra xám bẩn: cho bóng một màu ấm riêng
            q = np.array(shade, np.float32)
            cloth = np.where(c > 0.97, cloth, np.where(c < 0.78, q * c / 0.78, q + (d * 0.97 - q) * (c - 0.78) / 0.19))
        new = m[..., None] * k + cloth
    else:
        v = s - k
        t = np.clip(((a - k) @ v) / (v @ v), 0.0, 1.35)
        base = k + t[..., None] * v
        off = np.linalg.norm(a - base, axis=-1)
        w = (1.0 - puppet._smoothstep(off, tol * 0.6, tol * 1.4)) * (1.0 - puppet._smoothstep(t, 1.18, 1.32)) * puppet._smoothstep(t, 0.02, 0.18)
        new = k + t[..., None] * (d - k) + (a - base) * 0.3
    w = ndimage.gaussian_filter(w, 0.7)[..., None]
    out = rgba.copy()
    out[..., :3] = np.clip(np.round(a * (1 - w) + new * w), 0, 255).astype(np.uint8)
    return out


def warm_ink(rgba, parts_ink=ink.INK):
    """Nét trong áo của hình gốc ám màu áo (xanh đen, lục đen): đổi màu áo rồi thì đưa nét về đúng màu mực chung."""
    a = rgba[..., :3].astype(np.float32)
    k = np.array(parts_ink, np.float32)
    lum = a @ LUM
    w = 1.0 - puppet._smoothstep(lum, 46.0, 76.0)
    w = ndimage.gaussian_filter(w, 0.6)[..., None]
    out = rgba.copy()
    out[..., :3] = np.clip(np.round(a * (1 - w) + (k * np.clip(lum / (k @ LUM), 0.75, 1.25)[..., None]) * w), 0, 255).astype(np.uint8)
    return out


def calm(rgba, size=9):
    """Bỏ lốm đốm của ảnh nén trong mảng màu, giữ nguyên nét mực và mép giữa hai mảng; cần trước khi kéo dài để không thành vệt."""
    ys, xs = np.nonzero(rgba[..., 3])
    if not len(ys):
        return rgba
    win = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    a = rgba[win][..., :3]
    med = np.dstack([ndimage.median_filter(a[..., c], size) for c in range(3)]).astype(np.float32)
    w = puppet._smoothstep(ndimage.minimum_filter(a.astype(np.float32) @ LUM, 3), 60.0, 100.0)[..., None]
    out = rgba.copy()
    out[win][..., :3] = np.round(a * (1 - w) + med * w).astype(np.uint8)
    return out


FIST = [[-61, 273], [-56, 278.5], [-50, 281.5], [-43, 280.6], [-37.6, 277.6], [-34.6, 269.5], [-31.4, 260], [-33, 254.5], [-39, 251], [-47, 249], [-55, 255], [-60, 264]]    # nắm tay trái trên thân chống hông của ba bé gốc, tính từ trục


def _inside(poly, shape, k, m):
    im = Image.new("1", (shape[1], shape[0]))
    ImageDraw.Draw(im).polygon([((x + m) * k, (y + m) * k) for x, y in poly], fill=1)
    return np.asarray(im)


def _comb(rgba, zones, k, m, sigma=2.5):
    """Trong quãng sắp kéo dài chỉ có nét dọc: chải mượt theo chiều dọc trước, để hạt nhiễu không bị kéo thành sọc."""
    img = rgba.astype(np.float32)
    soft = ndimage.gaussian_filter1d(img, sigma * k, axis=0)
    y = (np.arange(len(img)) + 0.5) / k - m
    w = np.zeros(len(img), np.float32)
    for y0, y1, _ in zones:
        w = np.maximum(w, puppet._smoothstep(y, y0 - 1, y0 + 3) * (1 - puppet._smoothstep(y, y1 - 3, y1 + 1)))
    return np.clip(np.round(img + (soft - img) * w[:, None, None]), 0, 255).astype(np.uint8)


def _stretcher(zones):
    """Hàm toạ độ cũ -> mới khi chèn thêm chiều dài vào các quãng [y0, y1, thêm]."""
    xs, ys, add = [-1e4], [-1e4], 0.0
    for y0, y1, more in sorted(zones or []):
        xs += [y0, y1]
        ys += [y0 + add, y1 + add + more]
        add += more
    xs.append(1e4)
    ys.append(1e4 + add)
    return lambda v: np.interp(v, xs, ys), lambda v: np.interp(v, ys, xs), add


def _resample(part, src_x, src_y):
    """Lấy lại ảnh theo lưới tách trục: điểm ảnh (i, j) mới = part[src_y[i], src_x[j]] (song tuyến, alpha nhân sẵn)."""
    p = part.astype(np.float32)
    p[..., :3] *= p[..., 3:] / 255.0

    def along(a, pos, axis):
        n = a.shape[axis]
        i = np.clip(np.floor(pos).astype(int), 0, n - 2)
        f = np.clip(pos - i, 0, 1).astype(np.float32).reshape([-1 if d == axis else 1 for d in range(3)])
        inside = ((pos >= 0) & (pos <= n - 1)).astype(np.float32).reshape(f.shape)
        return (np.take(a, i, axis) * (1 - f) + np.take(a, i + 1, axis) * f) * inside
    p = along(along(p, src_y, 0), src_x, 1)
    al = p[..., 3:]
    rgb = np.where(al > 0.5, p[..., :3] * 255.0 / np.maximum(al, 0.5), 0)
    return puppet._bleed(np.clip(np.round(np.dstack([rgb, al])), 0, 255).astype(np.uint8))


def _sheet(items, palette, box, scale, axis, zoom=1.0, pivot=(0.0, 0.0)):
    s = ink.Sheet(box, scale, axis, zoom, pivot)
    s.draw(items, palette)
    return s.rgba()


def _place(img, box, meta, size):
    """Đặt một ảnh vẽ trong vùng box lên khung toàn thân."""
    k, m = meta["scale"], meta["margin"]
    W, H = size
    out = np.zeros((H, W, 4), np.uint8)
    x, y = round((box[0] + m) * k), round((box[1] + m) * k)
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + img.shape[1], W), min(y + img.shape[0], H)
    out[y0:y1, x0:x1] = img[y0 - y:y1 - y, x0 - x:x1 - x]
    return puppet._bleed(out)


def _over(top, under):
    """Chồng một ảnh RGBA lên ảnh khác, ra ảnh RGBA."""
    top, under = top.astype(np.float32), under.astype(np.float32)
    a, b = top[..., 3:] / 255.0, under[..., 3:] / 255.0
    al = a + b * (1 - a)
    rgb = (top[..., :3] * a + under[..., :3] * b * (1 - a)) / np.maximum(al, 1e-4)
    return puppet._bleed(np.clip(np.round(np.dstack([rgb, al * 255])), 0, 255).astype(np.uint8))


def _inside(poly, shape, k, m):
    im = Image.new("1", (shape[1], shape[0]))
    ImageDraw.Draw(im).polygon([((x + m) * k, (y + m) * k) for x, y in poly], fill=1)
    return np.asarray(im)


def _comb(rgba, zones, k, m, sigma=2.5):
    """Trong quãng sắp kéo dài chỉ có nét dọc: chải mượt theo chiều dọc trước, để hạt nhiễu không bị kéo thành sọc."""
    img = rgba.astype(np.float32)
    soft = ndimage.gaussian_filter1d(img, sigma * k, axis=0)
    y = (np.arange(len(img)) + 0.5) / k - m
    w = np.zeros(len(img), np.float32)
    for y0, y1, _ in zones:
        w = np.maximum(w, puppet._smoothstep(y, y0 - 1, y0 + 3) * (1 - puppet._smoothstep(y, y1 - 3, y1 + 1)))
    return np.clip(np.round(img + (soft - img) * w[:, None, None]), 0, 255).astype(np.uint8)


def _stretcher(zones):
    """Hàm toạ độ cũ -> mới khi chèn thêm chiều dài vào các quãng [y0, y1, thêm]."""
    xs, ys, add = [-1e4], [-1e4], 0.0
    for y0, y1, more in sorted(zones or []):
        xs += [y0, y1]
        ys += [y0 + add, y1 + add + more]
        add += more
    xs.append(1e4)
    ys.append(1e4 + add)
    return lambda v: np.interp(v, xs, ys), lambda v: np.interp(v, ys, xs), add


def _resample(part, src_x, src_y):
    """Lấy lại ảnh theo lưới tách trục: điểm ảnh (i, j) mới = part[src_y[i], src_x[j]] (song tuyến, alpha nhân sẵn)."""
    p = part.astype(np.float32)
    p[..., :3] *= p[..., 3:] / 255.0

    def along(a, pos, axis):
        n = a.shape[axis]
        i = np.clip(np.floor(pos).astype(int), 0, n - 2)
        f = np.clip(pos - i, 0, 1).astype(np.float32).reshape([-1 if d == axis else 1 for d in range(3)])
        inside = ((pos >= 0) & (pos <= n - 1)).astype(np.float32).reshape(f.shape)
        return (np.take(a, i, axis) * (1 - f) + np.take(a, i + 1, axis) * f) * inside
    p = along(along(p, src_y, 0), src_x, 1)
    al = p[..., 3:]
    rgb = np.where(al > 0.5, p[..., :3] * 255.0 / np.maximum(al, 0.5), 0)
    return puppet._bleed(np.clip(np.round(np.dstack([rgb, al])), 0, 255).astype(np.uint8))


def _sheet(items, palette, box, scale, axis, zoom=1.0, pivot=(0.0, 0.0)):
    s = ink.Sheet(box, scale, axis, zoom, pivot)
    s.draw(items, palette)
    return s.rgba()


def _place(img, box, meta, size):
    """Đặt một ảnh vẽ trong vùng box lên khung toàn thân."""
    k, m = meta["scale"], meta["margin"]
    W, H = size
    out = np.zeros((H, W, 4), np.uint8)
    x, y = round((box[0] + m) * k), round((box[1] + m) * k)
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + img.shape[1], W), min(y + img.shape[0], H)
    out[y0:y1, x0:x1] = img[y0 - y:y1 - y, x0 - x:x1 - x]
    return puppet._bleed(out)


def _over(top, under):
    """Chồng một ảnh RGBA lên ảnh khác, ra ảnh RGBA."""
    top, under = top.astype(np.float32), under.astype(np.float32)
    a, b = top[..., 3:] / 255.0, under[..., 3:] / 255.0
    al = a + b * (1 - a)
    rgb = (top[..., :3] * a + under[..., :3] * b * (1 - a)) / np.maximum(al, 1e-4)
    return puppet._bleed(np.clip(np.round(np.dstack([rgb, al * 255])), 0, 255).astype(np.uint8))


def _cuff(arms, art, axis):
    """Khung của cổ tay áo (tay trái): điểm giữa, hướng ngang, hướng ra bàn tay, bề rộng."""
    e = puppet.sleeve_edges(arms[art], np.linspace(0, 1, 45))
    if arms[art]["side"] == "r":
        e = [np.stack([2 * axis - q[:, 0], q[:, 1]], -1) for q in e]
    v = e[1][-1] - e[0][-1]
    w = np.linalg.norm(v)
    return (e[0][-1] + e[1][-1]) / 2, v / w, np.array([-v[1], v[0]]) / w, w


def _sides(body, y0, y1, k, m, axis):
    """Kéo dài và nới thân làm hai nét sườn áo nhòe: tìm lại mép áo ở từng hàng, vuốt trơn rồi vẽ nét mới sắc như nét tay, mảnh dần lên nách."""
    r0, r1 = int((y0 + m) * k), min(int((y1 + m) * k), len(body))
    rgb, al = body[..., :3].astype(np.float32), body[..., 3].astype(np.float32) / 255.0
    n, w = r1 - r0, body.shape[1]
    if n < 10 * k:                                                          # thân ngắn quá thì không có quãng nét dọc nào để vẽ lại
        return body
    centre = (axis + m) * k
    top = np.clip(np.arange(n) / (16.0 * k), 0, 1)
    foot = np.clip((n - np.arange(n)) / (8.0 * k), 0, 1)[:, None]           # hoà vào nét gốc trước khi tới gấu áo
    foot = foot * foot * (3 - 2 * foot)
    line = ink.LIMB * k * (0.25 + 0.75 * top * (2 - top))[:, None]
    for sign in (-1, 1):
        reach = np.arange(w // 2 - 1)
        cols = np.clip(np.round(centre + sign * reach - (sign > 0)).astype(int), 0, w - 1)
        side_a, side_c = al[r0:r1][:, cols], rgb[r0:r1][:, cols]
        edge = np.array([np.where(v > 0.5)[0][-1] if (v > 0.5).any() else 0 for v in side_a], np.float32)
        a, b = 5 * k, min(20 * k, n)                                        # sát nách, mép áo lẫn với chỗ cắt ống tay: kéo thẳng từ quãng dưới lên
        edge[:a] = np.polyval(np.polyfit(np.arange(a, b), edge[a:b], 1), np.arange(a))
        edge = ndimage.gaussian_filter1d(edge, 3.0 * k, mode="nearest")[:, None]
        inside = edge - reach[None]                                         # khoảng cách vào trong tính từ mép ngoài
        cloth = side_c[np.arange(n), np.clip(edge[:, 0] - 8.0 * k, 0, len(reach) - 1).astype(int)]
        cloth = ndimage.gaussian_filter1d(cloth, 3.0 * k, axis=0, mode="nearest")[:, None]
        t = np.clip((inside - 6.0 * k) / (2.5 * k), 0, 1)[..., None]
        new = cloth * (1 - t) + side_c * t
        pen = np.clip(line - inside + 0.5, 0, 1)[..., None]
        new = new * (1 - pen) + np.array(ink.INK, np.float32) * pen
        cover = np.clip(inside + 0.5, 0, 1)
        zone = (reach > edge - 9.0 * k).astype(np.float32) * foot
        rgb[r0:r1][:, cols] = side_c * (1 - zone[..., None]) + new * zone[..., None]
        al[r0:r1][:, cols] = side_a * (1 - zone) + cover * zone
    return np.dstack([np.round(rgb), np.round(al * 255)]).astype(np.uint8)


def _hem(part, y0, k, m):
    """Mép áo từ hoành y0 xuống gấu: vuốt trơn răng cưa và lấy mực phủ hết phần màu lem ra ngoài nét."""
    r0 = int((y0 + m) * k)
    if r0 >= len(part):
        return part
    al = part[r0:, :, 3].astype(np.float32) / 255.0
    al = np.clip((ndimage.gaussian_filter(al, 0.75 * k, mode="nearest") - 0.5) * 4.0 + 0.5, 0, 1)
    rim = 1.0 - puppet._smoothstep(ndimage.distance_transform_edt(np.pad(al > 0.5, 1, mode="edge"))[1:-1, 1:-1] / k, 1.6, 2.6)
    rgb = part[r0:, :, :3] * (1 - rim[..., None]) + np.array(ink.INK, np.float32) * rim[..., None]
    return np.concatenate([part[:r0], np.dstack([np.round(rgb), np.round(al * 255)]).astype(np.uint8)])


def _hips(fists, body, meta, wide, s, off):
    """Thân chống hông: áo như lúc đứng, hai tay vẽ bằng bút đúng bề dày và độ dài của tay buông, nắm tay lấy từ hình gốc.

    Hình gốc vẽ liền tay với thân; phóng to, kéo dài thân thì tay phồng theo. fists: thân chống hông của người gốc, chưa kéo."""
    k, m, axis, (W, H) = meta["scale"], meta["margin"], meta["axis_x"], meta["size"]
    shape = meta["arm_shape"]
    chest = body[int((225 + m) * k):int((250 + m) * k), int((axis - 25 + m) * k):int((axis + 25 + m) * k), :3]
    cloth = np.median(chest.reshape(-1, 3), axis=0)
    dark = tuple(cloth * 0.8)
    neck, fist0 = meta["joints"]["neck"][1], np.array([axis - 46.0, 265.5])
    at = lambda u: float(np.interp(u, *zip(*shape["width"]))) / 2 - 0.6
    long = shape["reach"] * 0.86
    top = np.array([axis - wide(45.0), neck + 26.0 * s])
    wrist = np.array([axis - wide(50.0) - 3.0, top[1] + long * 0.66])
    elbow = ink.bend(top, wrist, long * 0.51, long * 0.49, -1.0)
    way = (wrist - elbow) / np.linalg.norm(wrist - elbow)
    side = np.array([-way[1], way[0]])
    tip, big = wrist + way * 4.0 * s, at(0.86) * 2.2                         # miệng tay áo: cung thoải, đường may song song với nó
    fist = tip + way * 9.5 * s + side * -1.0
    y, x = np.mgrid[0:H, 0:W]
    x, y = np.abs((x + 0.5) / k - m - axis) / s, ((y + 0.5) / k - m - neck) / s
    collar = (np.hypot(x / 27.0, (y + 4.0) / 25.4) < 1) & (x < 25.2)                       # cổ áo nằm trên đầu vai; vụn thân thừa hai bên cổ bỏ đi
    strap = ~collar & (y < 14) & (x > 20)
    body, neckline = np.where(strap[..., None], 0, body).astype(np.uint8), np.where(collar[..., None], body, 0).astype(np.uint8)
    grid = lambda n, c: (np.arange(n) + 0.5) / k - m - c
    gx, gy = fist0[0] + grid(W, fist[0]) / s, fist0[1] + grid(H, fist[1]) / s
    solid = np.dstack([fists[..., :3], np.where(_inside([[axis + x, y] for x, y in FIST], fists.shape, k, off), fists[..., 3], 0)]).astype(np.uint8)
    out = _over(_resample(solid, (gx + off) * k - 0.5, (gy + off) * k - 0.5), body)
    out = _over(puppet._bleed(puppet._mirror(_resample(solid, (gx + off) * k - 0.5, (gy + off) * k - 0.5), axis, k, m)), out)
    box = (axis - 130.0, 160.0, axis + 130.0, 340.0)
    pen = ink.Sheet(box, k, axis)
    view = np.s_[int((box[1] + m) * k):int((box[3] + m) * k), int((box[0] + m) * k):int((box[2] + m) * k)]
    pen.zones["ao"] = (np.repeat(np.repeat(body[view][..., 3] > 127, pen.SS, 0), pen.SS, 1), np.s_[0:pen.h, 0:pen.w])
    cap = np.array([axis - 13.0 * s, neck + 4.5 * s])                       # đầu vai chui dưới cổ áo
    p1, p2 = top + (elbow - top) * 0.82, elbow + (wrist - elbow) * 0.2      # khuỷu tròn vừa phải: thấy chỗ gập mà không thành góc hộp
    q1, q2 = cap + (top - cap) * 0.62, top + (p1 - top) * 0.42
    path = [cap, q1, top * 0.4 + (q1 + q2) * 0.3, q2 * 0.5 + p1 * 0.5, elbow * 0.5 + (p1 + p2) * 0.25, p2, elbow + (wrist - elbow) * 0.75, wrist]
    under = (top + elbow) / 2 + np.array([1.0, 1.0]) * at(0.3) * 0.7        # mặt dưới cánh tay trên: quãng quá ngắn, bóng ở đây chỉ còn một mẩu vụn nên bỏ
    for sign in (1, -1):
        mir = lambda p: np.array([axis + (p[0] - axis) * sign, p[1]])
        discs = ink.chain([mir(p) for p in path], [7.0 * s, at(0.0) * 0.8, at(0.12), at(0.4), at(0.5), at(0.6), at(0.8), at(0.86) * 0.93])
        discs = ndimage.gaussian_filter1d(discs, 6.0, axis=0, mode="nearest")                # vai, khuỷu cong đều, không gãy góc
        shape_end = dict(into="ao", fade=[top[1] + 13.5, top[1] + 20.0], end=(mir(tip), way * (sign, 1), big))
        pen.blob(discs, tuple(cloth), line=0, name="tay", shade=[(dark, 1.0 * sign, -6.4)], calm=(*mir(under), 15.0 * s, 26.0 * s), **shape_end)
        pen.area(ink.ellipse((axis, neck - 5.0 * s), (37.0 * s, 17.0 * s)), fill=dark, line=0, clip="tay")                 # đầu đổ bóng xuống hai vai như lúc đứng
        pen.blob(discs, line=ink.LIMB, **shape_end)
        turn = np.linspace(-1, 1, 25)[:, None] * np.arcsin((at(0.86) * 0.95 - 1.8) / big)
        seam = tip - way * (big + 8.0 * s) + big * (np.cos(turn) * way + np.sin(turn) * side)
        pen.brush(np.array([mir(q) for q in seam]), [2.6, 2.8, 2.6])
        inner = elbow + np.array([1.0, 0.0]) * at(0.5) * 1.25               # nếp gấp ở khuỷu
        pen.brush(ink.curve([mir(inner + (2.0, 0.5)).tolist(), mir(inner + (-5.0, -2.5)).tolist(), mir(inner + (-10.0, -8.0)).tolist()], closed=False), [2.8, 2.2, 0.8])
    return _over(neckline, _over(_place(pen.rgba(), box, meta, (W, H)), out))


def derive(record, load_base):
    d = record["derive"]
    base = load_base(d["body"])
    legs = load_base(d["legs"]) if d.get("legs") else base
    meta, parts = copy.deepcopy(base["meta"]), dict(base["parts"])
    if legs is not base:                                                    # chân, đũng quần và khớp hông lấy của người kia
        for n in ("leg_l", "leg_r", "pelvis"):
            parts.pop(n, None)
            if n in legs["parts"]:
                parts[n] = legs["parts"][n]
        for j in ("root", "hip_l", "hip_r"):
            meta["joints"][j] = list(legs["meta"]["joints"][j])
        for key in ("leg_soft", "leg_knee", "ground_y"):
            meta[key] = copy.deepcopy(legs["meta"].get(key))
        meta["order"] = [n for n in legs["meta"]["order"]]
    meta["id"] = record["id"]
    k, m, axis = meta["scale"], meta["margin"], meta["axis_x"]

    touched = [pat for rc in d.get("recolour", []) for pat in rc["parts"]] + (["body*"] if d.get("stretch") else []) + (["leg*", "pelvis"] if d.get("leg_stretch") else [])
    for n in list(parts):
        if any(fnmatch.fnmatch(n, pat) for pat in touched):
            parts[n] = calm(parts[n])
    for rc in d.get("recolour", []):
        for n in list(parts):
            if any(fnmatch.fnmatch(n, pat) for pat in rc["parts"]):
                new, (y0, y1) = recolour(parts[n], rc["from"], rc["to"], rc.get("tol", 34.0), shade=rc.get("shade")), rc.get("rows", (-1e3, 1e3))
                rows = slice(*(int(np.clip((y + meta["margin"]) * meta["scale"], 0, len(new))) for y in (y0, y1)))
                parts[n] = np.concatenate([parts[n][:rows.start], new[rows], parts[n][rows.stop:]])

    for w in d.get("wash", []):
        names = [n for n in parts if any(fnmatch.fnmatch(n, pat) for pat in w["parts"])]
        solid = np.max([parts[n][..., 3] for n in names], axis=0) > 127
        region = _inside(w["poly"], solid.shape, k, m)
        edge = (1.0 - puppet._smoothstep(ndimage.distance_transform_edt(solid) / k, 3.0, 3.8))[..., None]
        flat = edge * np.array(ink.INK, np.float32) + (1 - edge) * np.array(w["to"], np.float32)
        for n in names:
            cover = ndimage.gaussian_filter(region.astype(np.float32), 0.25 * k)[..., None]
            parts[n] = np.dstack([np.round(parts[n][..., :3] * (1 - cover) + flat * cover), parts[n][..., 3]]).astype(np.uint8)

    if d.get("stretch"):
        parts["body"] = _hem(parts["body"], 240.0, k, m)
    pal = {n: tuple(c) for n, c in d.get("palette", {}).items()}
    if d.get("under_body"):                                                 # váy, tạp dề...: vẽ theo toạ độ thân gốc, nằm dưới gấu áo và đi theo thân
        box = (HEAD_BOX[0], 170.0, HEAD_BOX[2], 420.0)
        cloth = _place(_sheet(d["under_body"], pal, box, k, axis), box, meta, meta["size"])
        for n in [n for n in parts if n.startswith("body")]:
            parts[n] = _over(parts[n], cloth)

    for n in list(parts):
        if any(fnmatch.fnmatch(n, pat) for rc in d.get("recolour", []) for pat in rc["parts"]):
            parts[n] = warm_ink(parts[n])

    for n in list(parts):
        zones = d.get("stretch") if n.startswith("body") else d.get("leg_stretch") if n.startswith(("leg", "pelvis")) else None
        if zones and n != "body_hips":                                      # thân chống hông vẽ liền cả tay nên có nét ngang trong quãng này
            parts[n] = _comb(parts[n], zones, meta["scale"], meta["margin"])

    # tỷ lệ: kéo dài ở quãng nét dọc rồi phóng cả thân quanh cổ
    s, neck = float(d.get("scale", 1.0)), float(meta["joints"]["neck"][1])
    torso, torso_inv, more = _stretcher(d.get("stretch"))
    leg, leg_inv, leg_more = _stretcher(d.get("leg_stretch"))
    y_body = lambda y: neck + s * (torso(y) - neck)
    more += d.get("leg_dy", 0.0)                                           # kéo cạp quần lên dưới gấu áo khi áo và quần lấy của hai người
    y_leg = lambda y: neck + s * (leg(y) + more - neck)
    wide, wide_inv, _ = _stretcher([[23.0, 43.0, d["broad"]]] if d.get("broad") else None)       # tính từ trục ra: ngoài cổ áo, trong nách
    x_leg = lambda x: axis + s * (np.asarray(x, float) - axis)
    x_new = lambda x: axis + s * np.sign(np.asarray(x, float) - axis) * wide(np.abs(np.asarray(x, float) - axis))
    ground = float(y_leg(meta["ground_y"]))
    m0, m = m, float(d.get("margin", m if s <= 1.02 else 64))               # người lớn to hơn thì nới khung, để lúc nhảy lên không chạm mép
    W = int(round(meta["size"][0] + 2 * (m - m0) * k))
    meta["margin"] = m
    H = int(round((ground + 24 + 2 * m) * k / 2) * 2)
    grid_x = axis + ((np.arange(W) + 0.5) / k - m - axis) / s
    grid_y = neck + ((np.arange(H) + 0.5) / k - m - neck) / s
    fists = parts.get("body_hips")
    body_x = axis + np.sign(grid_x - axis) * wide_inv(np.abs(grid_x - axis))
    same_x, same_y = (grid_x + m0) * k - 0.5, lambda y: (y + m0) * k - 0.5
    for n in list(parts):
        if n == "head":
            continue
        rows = torso_inv(grid_y) if n.startswith("body") else (leg_inv(grid_y - more) if n in ("leg_l", "leg_r", "pelvis") else grid_y)
        parts[n] = _resample(parts[n], same_x if n.startswith(("leg", "pelvis")) else (body_x + m0) * k - 0.5, same_y(rows))
    J = meta["joints"]
    for j in ("root", "hip_l", "hip_r"):
        J[j] = [float(x_leg(J[j][0])), float(y_leg(J[j][1]))]
    J["shoulder_l"] = [float(x_new(J["shoulder_l"][0])), float(neck + s * (J["shoulder_l"][1] - neck))]
    move = lambda e: [[[float(x_new(p[0])), float(neck + s * (p[1] - neck))] for p in seg] for seg in e]
    for a in meta["arms"].values():
        a["outer"], a["inner"] = move(a["outer"]), move(a["inner"])
    for key in ("leg_soft", "leg_knee"):
        if meta.get(key):
            meta[key] = [float(y_leg(v)) for v in meta[key]]
    meta["ground_y"], meta["size"] = ground, [W, H]
    shape = meta["arm_shape"]
    shape["reach"] = float(d.get("reach", shape["reach"] * s))
    shape["width"] = [[u, w * s * d.get("width_k", 1.0)] for u, w in shape["width"]]

    if d.get("stretch"):
        parts["body"] = _sides(parts["body"], float(y_body(204.5)), float(y_body(262.0)), k, m, axis)
    if d.get("hips"):
        parts["body_hips"] = _hips(fists, parts["body"], meta, lambda v: s * float(wide(v)), s, m0)

    view = (HEAD_BOX, k, axis, float(d.get("head_scale", 1.0)), (axis, CHIN))
    parts["head"] = _place(_sheet(d["head"], pal, *view), HEAD_BOX, meta, (W, H))
    order = [n for n in meta["order"]]
    if d.get("head_back"):
        parts["head_back"] = _place(_sheet(d["head_back"], pal, *view), HEAD_BOX, meta, (W, H))
        order.insert(0, "head_back")
    meta["order"] = order
    meta["parts"] = {n: meta["parts"].get(n, {}) for n in parts}
    return dict(meta=meta, parts=parts)
