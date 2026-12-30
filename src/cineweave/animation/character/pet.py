"""Con vật bốn chân (chó, mèo...) đứng cạnh ba bé gốc: cùng bút, cùng màu mực, cùng mặt đất và tỉ lệ, nhưng là con vật thật, không mặc đồ.

    pet = Pet(record)                record: hồ sơ memory/cast/puppet/<id>.json có khoá "pet"
    pet.render(pose, height=640)     một khung hình; pet.layers(pose) trả về từng lớp như Puppet

Thân, chân, đuôi không phải miếng cắt mà được vẽ lại ở từng khung từ bộ xương (ink.Sheet.blob), nên chân gập, thân cong, ngồi xuống
đều không rách khớp. Thân nhìn nghiêng, quay sang phải; mặt nhìn thẳng ra người xem như ba bé. Đầu gồm mặt mở mắt, mặt nhắm mắt và hai
tai, vẽ một lần rồi xoay.

Khoá trong "pet" (toạ độ theo tờ mẫu, mặt đất ở y = 414):
    palette          bảng màu: fur, fur_shade, far, far_shade (hai chân bên kia), paw, paw_far và các màu của đầu
    stand, sit       bộ xương lúc đứng và lúc ngồi: spine [[x, y, bán kính]...] từ mông tới cổ, front/hind [x, y] gốc chân trước/sau,
                     feet {"front": x, "hind": x}, chin [x, y] vị trí cằm, belly [x, y, r] (tuỳ chọn) bụng xệ che khe giữa hai cặp chân lúc ngồi, tail {"at": [x, y], "angle": độ, "curl": độ}
    front, hind      chân: "bones" [đoạn trên, đoạn dưới], "r" [bán kính gốc, giữa, cổ chân], "sock" cao độ phần lông chân khác màu, "fade" và "fade_sit"
                     [y0, y1] tính từ gốc chân: trong khoảng này nét viền đùi hiện dần trên thân
                     "bones_sit" (tuỳ chọn) đoạn chân lúc ngồi: ngắn hơn thì gối hạ xuống, đùi thành một vòng cung thay vì cột thẳng
    tail             "length", "r" [gốc, chóp], "tip" (tỉ lệ chóp khác màu), "rings" số vằn
    marks            đốm hay vằn trên thân, theo chỗ trên xương sống: {"at": [u 0..1, v -1..1], "r": [rx, ry], "fill": màu}
    collar           {"at": u, "fill": màu, "tag": màu}
    head, head_zoom  danh sách lệnh vẽ mặt (ink.Sheet), cỡ so với đầu ba bé; ear, ear_hub, ear_front: một tai bên trái, gốc xoay, nằm trước mặt hay sau
Tư thế: offset, body [dx, dy, độ ngẩng], sit 0..1, feet {fn, hn, ff, hf: [dx, nhấc, nghiêng bàn]} (n = bên này, f = bên kia),
head [độ, dx, dy], ears [trái, phải], tail [vẫy, cong thêm], blink.
"""
import math

import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage

from cineweave.animation.character import ink

HEAD_BOX = (-34.0, -44.0, 307.0, 232.0)
AXIS, CHIN, GROUND = 136.5, 181.5, 414.0
FAR = (16.0, -3.5)                                                          # hai chân bên kia: lệch ra trước và cao hơn một chút


def _mix(a, b, t):
    return a + (b - a) * t


def _turn(p, c, deg):
    a = math.radians(deg)
    x, y = p[..., 0] - c[0], p[..., 1] - c[1]
    return np.stack([c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a)], -1)


class Pet:
    k, margin = 4, 44

    def __init__(self, record):
        d = self.d = record["pet"]
        self.pal = {n: tuple(c) for n, c in d["palette"].items()}
        self.W, self.H = round((d.get("width", 300) + 2 * self.margin) * self.k), 512 * self.k          # cao bằng khung giấy của ba bé: xuất cùng chiều cao là đúng tỉ lệ
        self.meta = dict(id=record["id"], scale=self.k, margin=self.margin, axis_x=d.get("axis_x", 136.5), ground_y=GROUND, size=[self.W, self.H], shadow=d.get("shadow", 84),
                         joints=dict(root=[d["stand"]["spine"][1][0], GROUND], neck=d["stand"]["chin"]), pet=d)
        zoom = d.get("head_zoom", 0.74)
        self.parts = {}
        for name, shut in (("mat_mo", False), ("mat_nham", True)):
            s = ink.Sheet(HEAD_BOX, self.k, AXIS, zoom, (AXIS, CHIN))
            self.parts[name] = s.draw([dict(it, shut=shut) if it.get("op") == "eyes" else it for it in d["head"]], self.pal).rgba()
        ear = ink.Sheet(HEAD_BOX, self.k, AXIS, zoom, (AXIS, CHIN)).draw(d["ear"], self.pal).rgba()
        self.parts.update(tai_l=ear, tai_r=np.asarray(ImageOps.mirror(Image.fromarray(ear, "RGBA"))))
        self.hub = np.array([AXIS, CHIN]) + (np.array(d["ear_hub"], float) - (AXIS, CHIN)) * zoom
        self._img = {n: Image.fromarray(np.ascontiguousarray(p), "RGBA") for n, p in self.parts.items()}

    # ------------------------------------------------ bộ xương của một tư thế
    def bones(self, pose=None):
        pose, d = pose or {}, self.d
        t = float(np.clip(pose.get("sit", 0.0), 0.0, 1.0))
        a, b = d["stand"], d.get("sit", d["stand"])
        get = lambda key: _mix(np.array(a[key], float), np.array(b[key], float), t)
        off = np.array(pose.get("offset", (0.0, 0.0)), float)
        dx, dy, pitch = pose.get("body", (0.0, 0.0, 0.0))
        spine = get("spine")
        c = spine[len(spine) // 2, :2].copy()
        move = lambda p: _turn(np.asarray(p, float), c, -pitch) + off + (dx, dy)
        spine[:, :2] = move(spine[:, :2])
        out = dict(spine=spine, sit=t, chin=move(get("chin")), legs={}, turn=-pitch)
        for key, kind, far in (("fn", "front", 0), ("hn", "hind", 0), ("ff", "front", 1), ("hf", "hind", 1)):
            fx, lift, tilt = pose.get("feet", {}).get(key, (0.0, 0.0, 0.0))
            top = move(get(kind)) + np.array(FAR) * far * 0.3              # gốc chân bên kia nằm khuất sau ngực, sau mông
            set_ = pose.get("plant", {}).get(key, t)                       # đang ngồi xuống thì từng chân sau bước lên một lúc khác nhau (motion.follow)
            aside = np.array(FAR) * far * (1.0 - set_ if kind == "hind" else 1.0)   # ngồi thì đùi bên này che kín chân sau bên kia
            foot = np.array([_mix(a["feet"][kind], b["feet"][kind], set_) + fx, GROUND - lift]) + aside + (off[0], min(off[1], 0.0))
            up = min(1.0, (GROUND + aside[1] - foot[1]) / 4.0)              # vừa rời đất thì kéo về dần, không giật
            if up > 0.0:                                                    # bàn chân đang ở trên không thì không được xa hơn tầm xương: kéo về, chân khỏi dài ra
                g = d[kind]
                heel = _turn(foot + np.array((g.get("ankle", -2.0), -18.0)), foot + (9.0, 0.0), tilt)
                far_by = np.linalg.norm(heel - top)
                foot = foot - up * up * (3.0 - 2.0 * up) * (heel - top) * max(0.0, 1.0 - 1.03 * sum(g["bones"]) / far_by)
            out["legs"][key] = dict(kind=kind, top=top, foot=foot, tilt=tilt, far=bool(far), sit=t, lift=float(GROUND + aside[1] - foot[1]))
        ta, tb = a["tail"], b["tail"]
        swing, curl = pose.get("tail", (0.0, 0.0))
        belly = _mix(np.array(a.get("belly", (*spine[2, :2], 0.0)), float), np.array(b.get("belly", (*spine[2, :2], 0.0)), float), t)
        out["belly"] = np.append(move(belly[:2]), belly[2])
        out["tail"] = dict(at=move(_mix(np.array(ta["at"], float), np.array(tb["at"], float), t)), angle=_mix(ta["angle"], tb["angle"], t) + pitch + swing * 0.5, curl=_mix(ta["curl"], tb["curl"], t) + curl + swing)
        return out

    def leg_discs(self, leg):
        """Chân thành một chuỗi đĩa: gốc, gối, cổ chân, bàn chân."""
        g = self.d[leg["kind"]]
        l1, l2 = (_mix(u, v, leg["sit"]) for u, v in zip(g["bones"], g.get("bones_sit", g["bones"])))
        foot = leg["foot"]
        toe, heel, ankle = (_turn(foot + np.array(p), foot + (9.0, 0.0), leg["tilt"]) for p in ((8.0, -8.6), (-1.0, -9.2), (g.get("ankle", -2.0), -18.0)))
        knee = ink.bend(leg["top"], ankle, l1, l2, 1.0 if leg["kind"] == "hind" else -1.0)
        r0, r1, r2 = g["r"]
        limb = ink.chain([leg["top"], knee, ankle, heel], [r0, r1, r2, 9.2])
        paw = ink.chain([heel, toe], [9.2, 8.6])
        return limb, paw

    # ------------------------------------------------ vẽ
    def _leg(self, s, leg, into=None):
        limb, paw = self.leg_discs(leg)
        g, far = self.d[leg["kind"]], leg["far"]
        fur, shade = ("far", "far_shade") if far else ("fur", "fur_shade")
        name, whole = "chan", np.vstack([limb, paw])
        fade = [leg["top"][1] + _mix(u, v, leg["sit"]) for u, v in zip(g["fade"], g.get("fade_sit", g["fade"]))] if into else None
        front = leg["kind"] == "front"
        if fade and not front and leg["sit"] > 0.5:                         # lúc ngồi, vòng đùi vuốt nhọn rồi hết ở đỉnh, không vòng xuống phía lưng
            late = 60.0 * (2.0 - 2.0 * leg["sit"])                          # vào dần theo lúc ngồi, không bật
            fade += [leg["top"][0] - 9.0 - late, leg["top"][0] + 13.0 - late]
        u = np.linspace(0, 1, len(limb))                                    # chân trước: bóng hiện dần từ nách xuống; chân sau: chỉ ở mông và đùi, hết trước khuỷu
        much = np.r_[np.clip(u / 0.5, 0, 1) if front else np.clip(1.5 - u / 0.24, 0, 1), np.full(len(paw), float(front))]
        lean = (4.0, 0.0) if front else (_mix(4.0, 2.6, leg["sit"]), _mix(0.0, -3.4, leg["sit"]))
        tone = [(self.pal[shade], *lean, much)]
        s.blob(whole, self.pal[fur], line=0, name=name, shade=tone if front or not into else None)
        sock = g.get("sock", 0.0)
        if sock:                                                            # bàn chân khác màu, mép trên cong ôm quanh ống chân
            i = int(np.argmin(np.abs(limb[:, 1] - (leg["foot"][1] - sock)) + (np.arange(len(limb)) < len(limb) // 2) * 1e3))
            low = np.vstack([limb[i:], paw])
            colour = self.pal["paw_far" if far else "paw"]
            s.blob(low + (0.0, 0.0, 1.0), colour, line=0, name="tat", clip=name)
        axis = limb[np.r_[True, np.diff(np.maximum.accumulate(limb[:, 1])) > 0]][:, :2]                    # trục chân, từ trên xuống
        s.blob(whole, line=ink.LIMB, into=into, fade=fade, hush=axis if into and front else None)
        if into:                                                            # ngực chảy liền xuống chân trước, lưng chảy liền xuống mông và kheo
            (x0, y0), f, r = leg["top"], leg["foot"], g["r"][0]
            at = lambda y: np.interp(y, axis[:, 1], axis[:, 0])
            if front:
                s.weld([into, name], (x0 - r, y0 - 30, x0 + 60, f[1] + 16), 8.0, self.pal[fur], lambda x, y: (x > at(y)) & (y < f[1] - 24), ink.LIMB)
            else:
                s.weld([into, name], (x0 - 75, y0 - 90, x0 + r, f[1] + 16), 14.0, self.pal[fur], lambda x, y: (x < at(y)) & (y < f[1] - _mix(20.0, -16.0, leg["sit"])), ink.LIMB, wipe=True)
                if sock:                                                    # tô lại bàn chân trắng: chỗ vừa vuốt không được cắn màu lông vào nó
                    s.zones["tat_lai"] = (s._clip(np.s_[:, :], [name]) & ((s.rgb.sum(-1) > 330) | s._clip(np.s_[:, :], ["han_trong"])), np.s_[:, :])
                    s.blob(low + (0.0, 0.0, 1.0), colour, line=0, clip="tat_lai")
                both = s._clip(np.s_[:, :], [into, name])                   # bóng đùi vẽ sau cùng, chỉ nằm sát viền ngoài, không vắt ngang qua thân lúc ngồi
                y = np.arange(s.h)[:, None] / s.q + s.box[1]                # và thon dần tới kheo
                deep = 7.0 * np.clip((y0 + r * _mix(0.95, 3.0, leg["sit"]) - y) / (0.8 * r), 0, 1)
                mid = min(1.0, 5.2 * leg["sit"] * (1.0 - leg["sit"]))       # đang ngồi xuống, đứng lên: dải bóng thon hết trước khi tới kheo, không thòi ra thành vệt
                deep = deep * (1.0 - mid + mid * np.clip((f[1] - 38.0 - y) / 24.0, 0, 1))
                if leg["sit"] > 0.5:                                        # ngồi: dải bóng dưới đùi cũng thon rồi hết trước khi chạm bàn chân
                    deep = deep * np.clip((leg["foot"][0] - 13.0 - (np.arange(s.w)[None] / s.q + s.box[0])) / 26.0, 0, 1)
                s.zones["mep"] = (both & (ndimage.distance_transform_edt(both) < deep * s.q) & (s.rgb.sum(-1) > 330), np.s_[:, :])
                s.blob(whole, line=0, clip="mep", shade=tone)
        f = leg["foot"]
        for x in (6.5, 11.5):
            p = np.array([[x + 1.2, -7.4], [x + 0.6, -4.4], [x + 0.9, -1.6]]) + f
            s.brush(_turn(p, f + (9.0, 0.0), leg["tilt"]), [0.9, 1.9, 2.0])

    def _sag(self, b):
        """Bụng xệ lúc ngồi, căng liền từ hông qua chỗ thấp nhất tới sau chân trước: để một đĩa rời thì lúc đang ngồi xuống nó lồi ra thành một cục dưới bụng."""
        x, y, r = b["belly"]
        hip, chest = b["spine"][1], np.append(b["legs"]["fn"]["top"], self.d["front"]["r"][0])
        u = np.linspace(0.0, 1.0, 24)[:, None]
        return np.vstack([hip * (1 - u) + (x, y, r) * u, chest * u + np.array((x, y, r)) * (1 - u)])

    def _torso(self, s, discs, b, whole):
        ahead = np.clip((b["legs"]["fn"]["top"][0] - 2.0 - whole[:, 0]) / 52.0, 0, 1)
        ahead = np.sin(ahead * np.pi / 2) * (1.0 - b["legs"]["hn"]["sit"])      # bóng bụng thon lại rồi hết trước khi tới ngực
        s.blob(whole, self.pal["fur"], line=0, name="than", shade=[(self.pal["fur_shade"], 0.0, -8.0, ahead)])
        s.area(ink.ellipse(b["chin"] + (-4.0, 0.0), (46.0, 15.0), b["turn"] + 15.0), fill=self.pal["fur_shade"], line=0, clip="than")      # đầu đổ bóng xuống cổ và ngực
        i = lambda u: int(np.clip(u, 0, 1) * (len(discs) - 1))
        way = np.gradient(discs[:, :2], axis=0)
        way /= np.linalg.norm(way, axis=1)[:, None] + 1e-9
        up = np.stack([way[:, 1], -way[:, 0]], 1)
        for m in self.d.get("marks", []):
            j = i(m["at"][0])
            c = discs[j, :2] + up[j] * discs[j, 2] * m["at"][1]
            rot = math.degrees(math.atan2(way[j, 1], way[j, 0])) + m.get("rot", 0.0)
            if "stripe" in m:                                               # vằn: nét thon chạy từ lưng xuống sườn
                a = [c, c - up[j] * m["stripe"] * 0.5 + way[j] * 1.5, c - up[j] * m["stripe"]]
                s.brush(ink.curve([p.tolist() for p in a], closed=False), [m["w"], m["w"] * 0.9, 1.4], self.pal[m["fill"]], "than")
            else:
                s.area(ink.ellipse(c, m["r"], rot), fill=self.pal[m["fill"]], line=0, clip="than")
        col = self.d.get("collar")
        if not col:
            s.blob(whole, line=ink.LIMB)
        if col:
            j = i(col["at"])
            c, r = discs[j, :2], discs[j, 2]
            band = ink.curve([(c + up[j] * (r + 1)).tolist(), (c - way[j] * 4.0).tolist(), (c - up[j] * (r + 1)).tolist()], closed=False)
            s.brush(band, 9.6 + 2 * ink.LIMB, clip="than")
            s.brush(band, 9.6, self.pal[col["fill"]], "than")
            s.blob(whole, line=ink.LIMB)                                    # viền thân vẽ sau vòng cổ, để chỗ có vòng nét vẫn dày như chỗ khác
            if col.get("tag"):                                              # thẻ tên treo dưới cằm, phía trước cổ
                s.area(ink.ellipse(c - up[j] * (r - 8.0) + way[j] * -8.0, (5.6, 5.6)), fill=self.pal[col["tag"]], line=2.4)

    def tail_discs(self, b):
        g, t = self.d["tail"], b["tail"]
        n = 24
        a = np.radians(t["angle"] + t["curl"] * (np.linspace(0, 1, n) ** 1.3))
        p = np.cumsum(np.vstack([[t["at"]], np.stack([np.cos(a), -np.sin(a)], 1) * g["length"] / n]), axis=0)
        r = np.interp(np.linspace(0, 1, n + 1), np.linspace(0, 1, len(g["r"])), g["r"])
        return ink.chain(p[::3], r[::3])

    def _tail(self, s, discs):
        g = self.d["tail"]
        s.blob(discs, self.pal["fur"], line=0, name="duoi", shade=[(self.pal["fur_shade"], -1.0, -4.8)])
        way = np.gradient(discs[:, :2], axis=0)
        way /= np.linalg.norm(way, axis=1)[:, None] + 1e-9
        for u in g.get("rings", []):
            j = int(u * (len(discs) - 1))
            q = np.stack([way[j, 1], -way[j, 0]]) * (discs[j, 2] + 2)
            s.brush(np.array([discs[j, :2] - q, discs[j, :2], discs[j, :2] + q]), g.get("ring_w", 6.0), self.pal["stripe"], "duoi")
        if g.get("tip"):
            j = int((1 - g["tip"]) * (len(discs) - 1))
            low = discs[j:]
            s.blob(np.column_stack([low[:, :2] + way[j:] * low[:, 2:] * 0.5, low[:, 2] + 1.5]), self.pal["paw"], line=0, clip="duoi")
        s.blob(discs, line=ink.LIMB)

    def _place(self, name, chin, rot, hub=None, spin=0.0):
        """Miếng của đầu: xoay quanh gốc tai rồi xoay quanh cổ và đặt đúng chỗ."""
        a, c = math.radians(rot), np.array([AXIS, CHIN - 16.0])
        R = lambda q: np.array([[math.cos(q), -math.sin(q)], [math.sin(q), math.cos(q)]])
        M, v = R(a), np.asarray(chin, float) + (0.0, -16.0) - R(a) @ c      # điểm đích = M · nguồn + v
        if hub is not None:
            Q = R(math.radians(spin))
            v = M @ (hub - Q @ hub) + v
            M = M @ Q
        inv = np.linalg.inv(M)
        k, m = self.k, self.margin
        e = (inv @ (-m - v) - np.array(HEAD_BOX[:2])) * k                   # đích (điểm ảnh) -> toạ độ -> nguồn -> điểm ảnh của miếng
        im = self._img[name]
        return im.transform((self.W, self.H), Image.AFFINE, (inv[0, 0], inv[0, 1], e[0], inv[1, 0], inv[1, 1], e[1]), Image.BICUBIC, fillcolor=ink.INK + (0,))

    def _sheet(self, discs):
        """Tờ vẽ vừa đủ ôm các đĩa, cho nhanh."""
        d = np.vstack(discs)
        lo, hi = np.floor((d[:, :2] - d[:, 2:3]).min(0) - 14), np.ceil((d[:, :2] + d[:, 2:3]).max(0) + 14)
        return ink.Sheet((*lo.tolist(), *hi.tolist()), self.k, AXIS)

    def _full(self, s):
        im = Image.new("RGBA", (self.W, self.H), ink.INK + (0,))
        im.paste(Image.fromarray(s.rgba(), "RGBA"), (round((s.box[0] + self.margin) * self.k), round((s.box[1] + self.margin) * self.k)))
        return im

    def _tidy(self, far, *front):
        """Chân bên kia chỉ ló ra một dải hẹp hơn hai nét viền thì hai nét dính nhau thành vệt đen: giấu luôn dải đó."""
        box = far.getbbox()
        if not box:
            return far
        q, line = self.k, ink.LIMB
        cut = lambda im: np.asarray(im.crop(box))
        own = cut(far)[..., 3] > 127
        hide = np.max([cut(f)[..., 3] for f in front], axis=0) > 127
        fur = ndimage.binary_erosion(np.pad(own, 1), iterations=round(line * q))[1:-1, 1:-1] & ~hide
        part, n = ndimage.label(own & ~hide)
        wide = ndimage.maximum(ndimage.distance_transform_edt(np.pad(fur, 1))[1:-1, 1:-1], part, range(1, n + 1)) if n else []
        keep = np.isin(part, [i + 1 for i in range(n) if wide[i] * 2 > 3.6 * q])        # mảnh nào còn thấy một mảng màu lông đủ rộng thì để nguyên
        cover = ndimage.binary_dilation(keep, iterations=2) | hide
        out = np.array(far)
        view = out[box[1]:box[3], box[0]:box[2]]
        view[..., 3] = (view[..., 3] * cover).astype(np.uint8)
        return Image.fromarray(out, "RGBA")

    def layers(self, pose=None):
        pose = pose or {}
        b = self.bones(pose)
        out, tail, trunk = [], self.tail_discs(b), ink.chain(b["spine"][:, :2], b["spine"][:, 2])
        whole = np.vstack([trunk, self._sag(b)]) if b["belly"][2] > 1.0 else trunk
        limb = {key: np.vstack(self.leg_discs(leg)) for key, leg in b["legs"].items()}
        s = self._sheet([tail])
        self._tail(s, tail)
        out.append(("tail", self._full(s)))
        s = self._sheet([limb["hf"], limb["ff"]])
        for key in ("hf", "ff"):
            self._leg(s, b["legs"][key])
        out.append(("leg_l", self._full(s)))
        s = self._sheet([whole])
        self._torso(s, trunk, b, whole)
        out.append(("body", self._full(s)))
        s = self._sheet([limb["hn"], limb["fn"], whole])
        s.blob(whole, line=0, name="than")
        for key in ("hn", "fn"):
            self._leg(s, b["legs"][key], "than")
        out.append(("leg_r", self._full(s)))
        out[1] = ("leg_l", self._tidy(out[1][1], out[2][1], out[3][1]))
        rot, dx, dy = pose.get("head", (0.0, 0.0, 0.0))
        chin, rot = b["chin"] + (dx, dy), rot + b["turn"] * 0.4
        el, er = pose.get("ears", (0.0, 0.0))
        mirror = np.array([2 * AXIS - self.hub[0], self.hub[1]])
        ears = [("ear_l", self._place("tai_l", chin, rot, self.hub, el)), ("ear_r", self._place("tai_r", chin, rot, mirror, -er))]
        face = [("head", self._place("mat_nham" if pose.get("blink") else "mat_mo", chin, rot))]
        return out + (face + ears if self.d.get("ear_front") else ears + face)

    def render(self, pose=None, height=None, bg=None):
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
