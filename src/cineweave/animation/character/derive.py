"""Dựng người mới (bố, mẹ, ông bà, bạn bè) có chung nét vẽ, khung xương và nhịp động tác với ba bé gốc.

    pack = derive(record, load_base)        record: hồ sơ memory/cast/puppet/<id>.json có khoá "derive"
                                            load_base(id) -> gói của nhân vật gốc

Trẻ em (bạn bè của ba bé gốc) dùng lại thân, tay, chân cắt từ hình gốc, đổi màu và vẽ đầu mới. Người lớn thì vẽ hết bằng bút: tay trẻ em kéo
dài ra không có vai, không có khuỷu, bàn tay bé xíu; ống quần kéo dài ra thì vải bị sọc. Khoá trong "derive":
    palette, head    bảng màu và danh sách lệnh vẽ đầu (xem ink.Sheet); "head_back" vẽ phần nằm sau thân
    head_scale       đầu nhỏ lại quanh cằm, nét giữ nguyên bề dày (người lớn 0.90-0.97; thân phải đủ mốc của người lớn trước, đừng bù bằng cách thu nhỏ đầu)
    under_body       danh sách lệnh vẽ thêm đồ mặc dưới gấu áo (váy), theo toạ độ của hình đã dựng xong
  trẻ em:
    body, legs       id nhân vật gốc cho thân + tay, và cho chân (mặc định cùng một người)
    recolour         [{"from": rgb, "to": rgb, "parts": ["leg*", ...], "rows": [y0, y1]}]  đổi màu mảng, giữ nét và dải bóng; rows giới hạn quãng cao, "shade": rgb cho màu bóng riêng
  người lớn:
    upper            số đo áo, vai, xương tay, bàn tay, vẽ ở từng khung (xem đầu tệp upper.py)
    lower            {"leg": lệnh vẽ chân bên trái hình kể cả giày (chân kia lật gương), "pelvis": lệnh vẽ đũng quần che chỗ giáp hai chân,
                      "hip": [x, y] khớp hông trái, "root": y của eo, "ground": y mặt đất, "soft", "knee": như leg_soft, leg_knee trong puppet.py}
    margin           lề giấy quanh nhân vật (mặc định 64, để lúc nhảy lên không chạm mép)
"""
import copy
import fnmatch

import numpy as np
from scipy import ndimage

from cineweave.animation.character import ink, puppet

LUM = np.array([0.299, 0.587, 0.114], np.float32)
HEAD_BOX = (-34.0, -44.0, 307.0, 232.0)                                      # vùng vẽ đầu, theo toạ độ hình gốc
LEGS = ("leg_l", "leg_r", "pelvis")
AXIS = 136.5                                                                # trục giữa của mọi nhân vật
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
    """Bỏ lốm đốm của ảnh nén trong mảng màu, giữ nguyên nét mực và mép giữa hai mảng; đổi sang màu sáng hơn thì các hạt đó lộ ra."""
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


def _sheet(items, palette, box, scale, axis, zoom=1.0, pivot=(0.0, 0.0)):
    s = ink.Sheet(box, scale, axis, zoom, pivot)
    s.draw(items, palette)
    return s.rgba()


def _place(img, box, meta):
    """Đặt một ảnh vẽ trong vùng box lên khung toàn thân."""
    k, m = meta["scale"], meta["margin"]
    W, H = meta["size"]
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


def _child(record, load_base):
    """Bạn bè cùng tuổi: thân, tay, chân của ba bé gốc, đổi màu."""
    d = record["derive"]
    base, legs = load_base(d["body"]), load_base(d.get("legs", d["body"]))
    meta, parts = copy.deepcopy(base["meta"]), dict(base["parts"])
    if d.get("legs", d["body"]) != d["body"]:                               # chân, đũng quần và khớp hông lấy của người kia
        for n in LEGS:
            parts.pop(n, None)
            if n in legs["parts"]:
                parts[n] = legs["parts"][n]
        for j in ("root", "hip_l", "hip_r"):
            meta["joints"][j] = list(legs["meta"]["joints"][j])
        for key in ("leg_soft", "leg_knee", "ground_y"):
            meta[key] = copy.deepcopy(legs["meta"].get(key))
        meta["order"] = list(legs["meta"]["order"])
    k, m = meta["scale"], meta["margin"]
    changes = d.get("recolour", [])
    for n in [n for n in parts if any(fnmatch.fnmatch(n, pat) for rc in changes for pat in rc["parts"])]:
        a = calm(parts[n])
        for rc in changes:
            if any(fnmatch.fnmatch(n, pat) for pat in rc["parts"]):
                new, (y0, y1) = recolour(a, rc["from"], rc["to"], rc.get("tol", 34.0), shade=rc.get("shade")), rc.get("rows", (-1e3, 1e3))
                rows = slice(*(int(np.clip((y + m) * k, 0, len(new))) for y in (y0, y1)))
                a = np.concatenate([a[:rows.start], new[rows], a[rows.stop:]])
        parts[n] = warm_ink(a)
    return meta, parts


def _adult(record):
    """Người lớn: thân trên để upper.py vẽ ở từng khung, chân và giày vẽ một lần ở đây rồi xoay quanh hông."""
    d = record["derive"]
    low, up, k, m = d["lower"], d["upper"], 4, int(d.get("margin", 64))
    hip, ground = low["hip"], float(low["ground"])
    meta = dict(id=record["id"], scale=k, margin=m, size=[round((2 * AXIS + 2 * m) * k), round((ground + 24 + 2 * m) * k / 2) * 2], axis_x=AXIS, ground_y=ground,
                joints=dict(root=[AXIS, float(low["root"])], neck=[AXIS, 179.0], hip_l=list(hip), hip_r=[2 * AXIS - hip[0], hip[1]], shoulder_l=[AXIS - up["shoulder"][0], float(up["shoulder"][1])]),
                order=["arms", "leg_l", "leg_r", *(["pelvis"] if low.get("pelvis") else []), "body", "head", "arms_front"],
                arms={}, arm_shape={}, leg_soft=low.get("soft"), leg_knee=low.get("knee"), upper=copy.deepcopy(up), parts={})
    box, pal = (AXIS - 100.0, 270.0, AXIS + 100.0, ground + 12.0), _palette(d)
    leg = _sheet(low["leg"], pal, box, k, AXIS)
    parts = dict(leg_l=_place(leg, box, meta), leg_r=_place(leg[:, ::-1], box, meta))
    if low.get("pelvis"):
        parts["pelvis"] = _place(_sheet(low["pelvis"], pal, box, k, AXIS), box, meta)
    return meta, parts


def _palette(d):
    return {n: tuple(c) for n, c in d.get("palette", {}).items()}


def derive(record, load_base):
    d = record["derive"]
    meta, parts = _adult(record) if "upper" in d else _child(record, load_base)
    meta["id"], k, axis, pal = record["id"], meta["scale"], meta["axis_x"], _palette(d)
    if d.get("under_body"):                                                 # váy, tạp dề...: nằm dưới gấu áo và đi theo thân
        box = (HEAD_BOX[0], 170.0, HEAD_BOX[2], 520.0)
        cloth = _place(_sheet(d["under_body"], pal, box, k, axis), box, meta)
        for n in [n for n in parts if n.startswith("body")] or ["body"]:
            parts[n] = _over(parts[n], cloth) if n in parts else cloth
    view = (HEAD_BOX, k, axis, float(d.get("head_scale", 1.0)), (axis, CHIN))
    parts["head"] = _place(_sheet(d["head"], pal, *view), HEAD_BOX, meta)
    if d.get("head_back"):
        parts["head_back"] = _place(_sheet(d["head_back"], pal, *view), HEAD_BOX, meta)
        meta["order"].insert(0, "head_back")
    meta["parts"] = {n: meta["parts"].get(n, {}) for n in parts}
    meta.pop("sway", None)                                                  # phần mềm là của riêng từng người: tóc, váy của nhân vật gốc không đi theo
    if record.get("sway"):
        meta["sway"] = copy.deepcopy(record["sway"])
    return dict(meta=meta, parts=parts)
