"""Diễn viên: nhân vật lưu thành hồ sơ, vẽ lại lần nào cũng đúng một người.

Hồ sơ nằm ở memory/cast/ (cũng được nạp vào memory 3 tầng, loại "asset"):
  characters/<id>.json   tỉ lệ xương, khuôn mặt, tóc, màu da: thứ KHÔNG đổi giữa các cảnh
  outfits/<id>.json      trang phục: màu và kiểu từng món, gọi theo tên
  emotions.json          biểu cảm gọi theo tên: bộ tham số khuôn mặt

Khác với char.draw_girl (đoạn phim Giáng Sinh): ở đây bộ xương CỨNG. Độ dài cánh tay, cẳng tay, đùi, ống chân, cỡ
đầu và thân là hằng số lấy từ hồ sơ; dáng chỉ đổi GÓC khớp. Nhún người = gập gối (IK hai khúc), bàn chân đứng yên.
Không có ép-giãn cả người.

    ch = cast.load("sao", outfit="daily")
    ch.draw(pen, ch.pose(emotion="happy", arm_f=(40, 70)))

Dòng lệnh:
    python cast.py list                     các nhân vật, trang phục, biểu cảm đang lưu
    python cast.py sheet sao                bảng nhân vật -> out/cast_sao_*.png
    python cast.py check sao                đo độ dài xương trên nhiều dáng: phải bằng nhau
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union

from cineweave.animation.core import char
from cineweave.animation.core import gpkit as gk
from cineweave.animation.core.char import GAPS, INK, _hex, _rgb, d2, rot, tube
from cineweave.animation import paths

CAST = paths.CAST

# Khe hở chiều sâu giữa vật chắn và vật nhận bóng. Tay áp sát thân và cằm sát ngực nên khe nhỏ: bóng đổ là một dải
# mảnh ôm theo vật chắn, không phải một mảng lớn trùm lên áo. body_arm: thân che tay phía xa (góc nhìn 3/4).
GAPS = dict(GAPS, head_body=0.08, arm_body=0.045, body_arm=0.14, brim_hair=0.045)

# Dáng: chỉ có góc khớp, vị trí bàn chân và khuôn mặt. Không có tham số nào kéo giãn cơ thể.
POSE = dict(
    x=0.0, y=0.0,               # vị trí giữa hai bàn chân; y = cả người rời mặt đất bao nhiêu
    lean=0.0,                   # nghiêng thân quanh hông (độ, dương = ngả về bên trái hình)
    crouch=0.0,                 # hạ hông; gối tự gập vì bàn chân đứng yên
    hip_shift=0.0, shoulder_tilt=0.0,
    head_tilt=0.0, yaw=0.35, pitch=0.0,
    arm_f=(-70.0, -95.0),       # tay bên phải hình: hướng cánh tay, hướng cẳng tay (độ, 0 = sang phải, 90 = lên)
    arm_n=(-110.0, -80.0),      # tay bên trái hình
    front=0.0,                  # 1: tay phải hình vẽ trước thân
    far_mid=0.0,                # 1: tay phải hình cũng vẽ trước thân nhưng sau đầu (nhìn thẳng: hai tay phải cùng một lớp)
    near_mid=0.0,               # 1: tay trái hình vẽ trước thân nhưng sau khăn và sau đầu (giơ lên không che mặt)
    spread=0.0,                 # hai bàn chân dang ra
    foot_f=(0.0, 0.0, 0.0),     # bàn chân bên phải hình: (dời ngang, nhấc lên, chúc mũi chân độ)
    foot_n=(0.0, 0.0, 0.0),
    knees=None,                 # None: gối gập ra ngoài; -1 / +1: cả hai gối gập về một phía
    turn=0.0,                   # 0: nhìn thẳng; 1: quay 3/4 về bên phải hình (đi, chạy ngang khung). Vai, hông và
                                # thân hẹp lại theo phối cảnh, hai bàn chân về cùng một đường; độ dài xương không đổi
    eyes=1.0, happy=0.0, mouth=0.0, smile=1.0, brow=0.0, brow_tilt=0.0, eye_wide=0.0, blush=1.0, gaze=(0.0, 0.0),
    prop=None,                  # "star": cầm ngôi sao ở tay phải hình
    tail=None, pom=None,        # điểm đuôi khăn và quả bông từ mô phỏng; None = buông tự nhiên
    drag_hair=(0.0, 0.0),       # độ trễ của đuôi tóc so với đầu (từ mô phỏng): ngọn tóc lệch nhiều nhất, chân tóc không lệch
    drag_hem=(0.0, 0.0),        # độ trễ của gấu áo, gấu váy so với hông
)
FACE_KEYS = ("eyes", "happy", "mouth", "smile", "brow", "brow_tilt", "eye_wide", "blush", "head_tilt", "pitch")


def read(kind, id_=None):
    p = CAST / (f"{kind}.json" if id_ is None else f"{kind}/{id_}.json")
    return json.loads(p.read_text())


def ik(hip, ankle, l1, l2, side):
    """Khớp giữa của hai khúc xương dài l1, l2 nối hip với ankle. Nếu hai đầu xa hơn l1 + l2 thì đầu ankle bị kéo
    về (chân không dài ra). side: gối gập sang phải (+1) hay trái (-1) của hướng hip -> ankle nhìn trên hình."""
    hip, ankle = np.asarray(hip, float), np.asarray(ankle, float)
    v = ankle - hip
    d = float(np.linalg.norm(v)) + 1e-9
    dmax = (l1 + l2) * 0.9995
    if d > dmax:
        ankle, d = hip + v / d * dmax, dmax
    d = max(d, abs(l1 - l2) + 1e-3)
    base = math.atan2(v[1], v[0])
    ang = math.acos(float(np.clip((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1)))
    knee = hip + l1 * np.array([math.cos(base + side * ang), math.sin(base + side * ang)])
    return knee, hip + (ankle - hip) * (np.linalg.norm(ankle - hip) > 0)


def limb(a, b, c, radii):
    """Đường bao của một chi hai khúc cứng (a-b, b-c), tròn ở khớp. Chiều dài không đổi theo góc gập."""
    g = unary_union([Polygon(tube([a, b], radii[:2])).buffer(0), Polygon(tube([b, c], radii[1:])).buffer(0)])
    g = g.buffer(0.035).buffer(-0.035)                    # lấp khe nhọn ở mặt trong khớp
    if g.geom_type != "Polygon":
        g = max(g.geoms, key=lambda x: x.area)
    return gk.resample(np.asarray(g.exterior.coords)[:-1], 0.035, closed=True)


def limb_soft(a, b, c, radii, round_=0.7):
    """Chi mềm kiểu chibi: KHÔNG có bản lề. Đường tâm đi thẳng từ gốc, lượn tròn qua vùng khớp rồi thẳng tới ngọn; bề dày
    đổi dần đều từ gốc tới ngọn, không thắt ở khớp. Khớp vẫn ở đúng chỗ (b) và hai khúc giữ nguyên chiều dài, chỉ có góc
    nhọn được thay bằng một cung, nên gập lại không trông như gãy. radii: (gốc, khớp, ngọn)."""
    a, b, c = (np.asarray(q, float) for q in (a, b, c))
    l1, l2 = np.linalg.norm(b - a), np.linalg.norm(c - b)
    d = round_ * min(l1, l2)
    p0, p2 = b + unit(a - b) * d, b + unit(c - b) * d
    t = np.linspace(0.0, 1.0, 14)[:, None]
    arc = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * b + t ** 2 * p2
    line = np.concatenate([[a], arc, [c]])
    line = gk.resample(line, 0.03)
    s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    r = np.interp(s_ / s_[-1], [0.0, l1 / (l1 + l2), 1.0], radii)
    g = Polygon(tube(line, list(r), step=0.03)).buffer(0).buffer(0.03).buffer(-0.03)
    if g.geom_type != "Polygon":
        g = max(g.geoms, key=lambda x: x.area)
    return gk.resample(np.asarray(g.exterior.coords)[:-1], 0.03, closed=True)


def limb_prof(a, b, c, up, fo, bump=0.0):
    """Chi hai khúc có DÁNG: bán kính đổi dọc từng khúc (up: đầu, giữa, cuối khúc trên; fo: đầu, 30%, cuối khúc dưới).
    bump > 0: thêm mỏm xương ở mặt ngoài của khớp khi gập (khuỷu, gối nhìn nghiêng)."""
    a, b, c = (np.asarray(q, float) for q in (a, b, c))
    parts = [Polygon(tube([a, (a + b) / 2, b], list(up))).buffer(0),
             Polygon(tube([b, b + (c - b) * 0.3, c], list(fo))).buffer(0)]
    if bump > 0:
        inner = unit(unit(a - b) + unit(c - b))
        parts.append(Polygon(gk.ellipse(*(b - inner * up[2] * 0.72), bump, n=16)).buffer(0))
    g = unary_union(parts).buffer(0.03).buffer(-0.03)
    if g.geom_type != "Polygon":
        g = max(g.geoms, key=lambda x: x.area)
    return gk.resample(np.asarray(g.exterior.coords)[:-1], 0.03, closed=True)


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-9)


class Character:
    def __init__(self, spec, outfit, emotions):
        self.spec, self.outfit, self.emotions = spec, outfit, emotions
        self.P, self.F, self.H = spec["proportions"], spec["face"], spec["hair"]
        self.A = spec.get("anatomy")            # None: bộ xương đời đầu (vai cố định, tay chân ống tròn)
        self.palette = dict(char.LOCAL, **spec["palette"], **outfit.get("palette", {}))

    def pen(self, drawing, light, xf, scale=1.0, seed=0, boil_amp=0.002):
        """Bút với độ dày nét ghi trong hồ sơ; nét chỉ rung rất nhẹ để hình không phập phồng giữa các khung."""
        sh = self.spec.get("shading")
        if sh:
            light = char.TintLight(light, sh.get("tint", (1, 1, 1)), sh.get("deep", 1.0))
        pen = char.Pen(drawing, light, xf, scale=scale, seed=seed, boil_amp=boil_amp, line=self.spec.get("line", 0.024))
        if sh and sh.get("tier2"):
            pen.tier2 = (sh["tier2"]["width"], sh["tier2"]["mul"])
        if self.A and self.A.get("kid"):
            pen.shade_scale = self.A["kid"].get("shade", 0.5)
        return pen

    # ------------------------------------------------------------ dáng
    def pose(self, base=None, emotion=None, **kw):
        """Một dáng đủ tham số: POSE, chồng `base`, chồng biểu cảm gọi theo tên, chồng tham số riêng."""
        p = dict(POSE)
        p.update(base or {})
        if emotion:
            e = self.emotions["presets"][emotion]
            p.update({k: e[k] for k in FACE_KEYS if k in e})
        p.update(kw)
        return p

    def skeleton(self, p):
        """Vị trí các khớp trong toạ độ nhân vật (gốc ở mặt đất giữa hai bàn chân), chưa cộng (x, y)."""
        P = self.P
        lean = p["lean"]
        turn = p.get("turn", 0.0)
        sh_half, hip_half = P["shoulder_half"] * (1 - 0.55 * turn), P["hip_half"] * (1 - 0.6 * turn)
        stance = P["stance_half"] * (1 - 0.72 * turn)       # quay 3/4: chân xa lệch về trước một chút
        A = self.A
        ptilt = (A.get("pelvis_deg", 0.0) * p.get("weight", 0.0)) if A else 0.0     # hông bên chân trụ nhô lên
        ppiv = np.array([0.0, 0.25])
        org = np.array([p["hip_shift"] + (A.get("weight_shift", 0.0) * p.get("weight", 0.0) if A else 0.0),
                        P["hip_h"] - p["crouch"] - hip_half * abs(math.sin(math.radians(ptilt)))])

        def body(pt):
            return rot(np.asarray(pt, float), lean) + org

        cpiv = np.array([0.0, P["chest_y"]])

        def chest(pt):
            return body(rot(np.asarray(pt, float) - cpiv, p["shoulder_tilt"] - 0.7 * ptilt) + cpiv)

        def pelvis(pt):
            return body(rot(np.asarray(pt, float) - ppiv, ptilt) + ppiv)

        head_c = chest(rot((0.0, P["head_up"]), p["head_tilt"] * 0.5) + np.array([0.0, P["neck_y"]]))
        ht = lean + p["head_tilt"]

        hs = self.spec.get("head_scale", 1.0)            # đầu nhỏ lại (bản 3 đầu): mặt, tóc, mũ co theo cùng một tỉ lệ

        def head(pt):
            return rot(np.asarray(pt, float) * hs, ht) + head_c

        limbs = {}
        for key, side in (("n", -1), ("f", 1)):
            a0, a1 = p["arm_" + key]
            lift = 0.0
            if A:
                # Vai không phải bản lề cố định: quá 30 độ nâng tay thì đai vai xoay theo, điểm vai nhô lên và vào trong.
                elev = abs((a0 + 90.0 + 180.0) % 360.0 - 180.0)
                lift = A.get("shoulder_lift", 0.0) * float(np.clip((elev - 30.0) / 150.0, 0.0, 1.0))     # 30 độ đầu vai đứng yên
            s = chest((side * sh_half * (1 - 0.12 * lift), P["shoulder_y"] + 0.47 * sh_half * lift))
            e = s + d2(a0 + lean, P["upper_arm"])
            w = e + d2(a1 + lean, P["forearm"])
            wr = p.get("wrist_" + key)
            if wr is None:
                wr = -side * A.get("wrist_rest", 0.0) if A else 0.0
            hand_dir = rot(unit(w - e), wr)
            dx, lift, toe = p["foot_" + key]
            hip = pelvis((side * hip_half, P["hip_joint_y"]))
            target = np.array([side * (stance + p["spread"]) + dx, P["ankle_h"] + lift])
            knee, ankle = ik(hip, target, P["thigh"], P["shin"], side if p["knees"] is None else p["knees"])
            knee_z = 0.0
            fwd = self.spec.get("knee_forward", 0.0) * (1 - turn) if p["knees"] is None else 0.0
            if fwd > 0:
                # Bàn chân hướng về người xem thì gối gập VỀ PHÍA người xem: trên hình, gối nằm trên đường hông - cổ
                # chân (chân ngắn lại), không bè sang bên. knee_z là phần gối nhô ra khỏi mặt phẳng hình.
                ax_ = unit(ankle - hip)
                foot_pt = hip + ax_ * float(np.dot(knee - hip, ax_))
                h = float(np.linalg.norm(knee - foot_pt))
                knee = knee + (foot_pt - knee) * fwd
                knee_z = h * math.sqrt(max(1.0 - (1.0 - fwd) ** 2, 0.0))
            limbs[key] = dict(knee_z=knee_z, lift=lift, hand_dir=hand_dir, wrist_bend=wr,
                              shoulder=s, elbow=e, wrist=w, hand=w + hand_dir * P["hand_offset"], hip=hip, knee=knee,
                              ankle=ankle, toe=toe, side=side)
        return dict(pelvis=pelvis, ptilt=ptilt, body=body, chest=chest, head=head, head_c=head_c, neck=chest((0.0, P["neck_y"])), limbs=limbs,
                    knot=chest((-0.40, 1.30)), tip=head((-0.52, 1.02)))

    def measure(self, p):
        """Độ dài từng khúc xương và cỡ đầu ở dáng p: dùng để kiểm tra chúng không đổi."""
        sk = self.skeleton(p)
        out = {}
        for key, j in sk["limbs"].items():
            out[f"upper_arm_{key}"] = float(np.linalg.norm(j["elbow"] - j["shoulder"]))
            out[f"forearm_{key}"] = float(np.linalg.norm(j["wrist"] - j["elbow"]))
            out[f"thigh_{key}"] = float(math.hypot(np.linalg.norm(j["knee"] - j["hip"]), j["knee_z"]))
            out[f"shin_{key}"] = float(math.hypot(np.linalg.norm(j["ankle"] - j["knee"]), j["knee_z"]))
        a, b, c = sk["head"]((0.0, 0.0)), sk["head"]((1.0, 0.0)), sk["head"]((0.0, 1.0))
        out["head_unit_x"], out["head_unit_y"] = float(np.linalg.norm(b - a)), float(np.linalg.norm(c - a))
        piv = sk["body"]((0.0, self.P["chest_y"]))                      # thân: hông -> ngực -> gốc cổ -> tâm đầu
        out["spine"] = float(np.linalg.norm(piv - sk["body"]((0.0, 0.0))))
        out["chest"] = float(np.linalg.norm(sk["neck"] - piv))
        out["neck"] = float(np.linalg.norm(sk["head_c"] - sk["neck"]))
        return out

    # ------------------------------------------------------------ vẽ
    def draw(self, pen, p):
        saved = dict(char.LOCAL)
        char.LOCAL.clear()
        char.LOCAL.update(self.palette)
        try:
            return self._draw(pen, p)
        finally:
            char.LOCAL.clear()
            char.LOCAL.update(saved)

    def _draw(self, pen, p):
        L, P, F, O = pen.light, self.P, self.F, self.outfit
        sk = self.skeleton(p)
        head, J = sk["head"], sk["limbs"]
        turn = p.get("turn", 0.0)
        bw = np.array([1 - 0.18 * turn, 1.0])                 # quay 3/4: quần áo trên thân hẹp lại theo phối cảnh

        def body(pt):
            return sk["body"](np.asarray(pt, float) * bw)

        def chest(pt):
            return sk["chest"](np.asarray(pt, float) * bw)

        yaw, pitch = min(1.0, p["yaw"] + 0.6 * turn), p["pitch"]
        gx = np.array([p["x"], p["y"]])
        old_xf = pen.xf
        pen.xf = lambda q: old_xf(np.asarray(q, float) + gx)
        torso, sleeves, hands, legs, feet, neck, headwear = (O.get(k) or {} for k in
                                                             ("torso", "sleeves", "hands", "legs", "feet", "neck", "head"))

        dh, dm = np.asarray(p.get("drag_hair", (0, 0)), float), np.asarray(p.get("drag_hem", (0, 0)), float)

        def hem(pts):                         # vải quanh hông: càng xuống gần gấu càng trễ theo drag_hem
            pts = np.atleast_2d(np.asarray(pts, float))
            w = np.clip((0.40 - pts[:, 1]) / 0.74, 0.0, 1.0) ** 1.5
            if self.A:                      # váy treo từ thắt lưng: chỉ nghiêng theo một phần độ nghiêng của khung chậu
                pts = rot(pts - np.array([0.0, 0.25]), 0.5 * sk["ptilt"]) + np.array([0.0, 0.25])
            return np.array([body(q) for q in pts]) + w[:, None] * dm

        def upper(pts):                       # thân trên: phần vai theo đường vai, phần dưới theo hông
            return gk.smooth([chest(q) if q[1] > 1.0 else hem(q)[0] for q in pts], closed=True)

        # ---- đường bao tính trước: vừa để vẽ, vừa làm vật chắn / vật nhận của bóng đổ
        bell = [(-0.40, 1.26), (-0.52, 0.72), (-0.70, 0.20), (-0.84, -0.14), (-0.45, -0.24), (0.0, -0.27), (0.45, -0.24),
                (0.84, -0.14), (0.70, 0.20), (0.52, 0.72), (0.40, 1.26), (0.0, 1.38)]
        if torso.get("type") == "top_skirt":
            top_pts = upper([(-0.40, 1.26), (-0.50, 0.80), (-0.50, 0.40), (0.0, 0.34), (0.50, 0.40), (0.50, 0.80), (0.40, 1.26),
                             (0.0, 1.38)])
            skirt_pts = gk.smooth(hem([(-0.46, 0.50), (-0.64, 0.12), (-0.86, -0.20), (-0.45, -0.31), (0.0, -0.34),
                                        (0.45, -0.31), (0.86, -0.20), (0.64, 0.12), (0.46, 0.50), (0.0, 0.54)]), closed=True)
            tpts, low_pts = top_pts, skirt_pts
        else:
            tpts = upper(bell)
            low_pts = gk.smooth(hem([(-0.86, -0.16), (-0.45, -0.27), (0.0, -0.30), (0.45, -0.27), (0.86, -0.16), (0.80, 0.04),
                                      (0.42, -0.06), (0.0, -0.09), (-0.42, -0.06), (-0.80, 0.04)]), closed=True)
        th = np.linspace(0, 2 * math.pi, 72, endpoint=False)
        deg = np.degrees(th)
        r = np.ones_like(th)
        for c, amp in F["cheek"]:
            dd = np.minimum(np.abs(deg - c), 360 - np.abs(deg - c))
            r += amp * np.exp(-(dd / 30) ** 2)
        hs_ = self.spec.get("head_scale", 1.0)
        face = head(np.stack([P["head_rx"] / hs_ * r * np.cos(th) + 0.05 * yaw * np.clip(-np.sin(th), 0, 1),
                              P["head_ry"] / hs_ * r * np.sin(th)], axis=1))
        fringe = np.array(self.H["fringe"] + self.H["crown"]) + np.array([0.08 * yaw, 0.0])
        fringe_pts = gk.smooth(head(fringe), closed=True, step=0.03)
        brim_pts = gk.smooth(head([(-0.98, 0.30), (-0.50, 0.24), (0.0, 0.22), (0.50, 0.24), (0.98, 0.30), (0.96, 0.56),
                                   (0.50, 0.50), (0.0, 0.48), (-0.50, 0.50), (-0.96, 0.56)]), closed=True)
        if self.A and "arm_up" in self.A:
            flex = {k: abs(_wrap(p["arm_" + k][1] - p["arm_" + k][0])) for k in J}
            arm_poly = {k: limb_prof(J[k]["shoulder"], J[k]["elbow"], J[k]["wrist"], self.A["arm_up"], self.A["arm_fo"],
                                     bump=self.A["elbow_bump"] * float(np.clip((flex[k] - 45.0) / 60.0, 0.0, 1.0)))
                        for k in J}
        elif self.A and self.A.get("soft"):
            arm_poly = {k: limb_soft(J[k]["shoulder"], J[k]["elbow"], J[k]["wrist"], P["arm_r"], self.A["soft"]) for k in J}
        else:
            arm_poly = {k: limb(J[k]["shoulder"], J[k]["elbow"], J[k]["wrist"], P["arm_r"]) for k in J}

        KID = bool(self.A and self.A.get("kid"))
        # ---- tóc phía sau
        back = np.array(self.H["back"], float)
        wb = np.clip(-(back[:, 1] - 0.1) / 1.1, 0.0, 1.0) ** 1.5              # ngọn tóc (dưới) trễ, đỉnh đầu không
        pen.shape(gk.smooth(head(back) + wb[:, None] * dh, closed=True), "hair", shade_w=0.14, rim=0.05)

        # ---- tay: hai khúc cứng, có khuỷu
        def arm(key, under=None):
            """under: đường bao của bộ phận nằm trước cánh tay này (thân), để nó đổ bóng lên tay."""
            j = J[key]

            def shaded(poly, col):
                if under is not None:
                    pen.cast(under, poly, GAPS["body_arm"], col)

            e, w = j["elbow"], j["wrist"]
            dirv = unit(w - e)
            nv = np.array([-dirv[1], dirv[0]])
            if sleeves.get("length") == "short":
                pen.shape(arm_poly[key], "skin", shade_w=0.08)
                shaded(arm_poly[key], "skin")
                s = j["shoulder"]
                puff = tube([s, s + (e - s) * 0.66], [0.225, 0.215])
                pen.shape(puff, sleeves["colour"], shade_w=0.08)
            else:
                pen.shape(arm_poly[key], sleeves.get("colour", "skin"), shade_w=0.09)
                shaded(arm_poly[key], sleeves.get("colour", "skin"))
            m = j["hand"]
            ang = math.atan2(dirv[1], dirv[0])
            hand_col = hands.get("colour", "skin")
            thumb_pts = None
            if self.A and self.A.get("hand") != "mitten":
                # Bàn tay có cấu trúc: lòng bàn tay hẹp ở cổ tay, rộng ở khớp ngón; ngón cái mọc từ góc dưới phía xương quay.
                hd = j["hand_dir"]
                hn = np.array([-hd[1], hd[0]])
                ts = -j["side"] * (-1.0 if p.get("pron_" + key, 0.0) > 0.5 else 1.0)
                loc = lambda q: m + np.asarray(q, float)[:, :1] * hd + np.asarray(q, float)[:, 1:] * hn
                palm = np.array([(-0.17, -0.105), (-0.02, -0.155), (0.12, -0.15), (0.20, -0.07), (0.21, 0.03), (0.16, 0.13),
                                 (0.03, 0.155), (-0.17, 0.105)]) * np.array([1.0, -ts])
                mit = gk.smooth(loc(palm), closed=True, step=0.02)
                thumb = np.array([(-0.11, 0.09), (-0.06, 0.20), (0.03, 0.245), (0.09, 0.20), (0.06, 0.10)]) * np.array([1.0, ts])
                thumb_pts = gk.smooth(loc(thumb), closed=True, step=0.02)
                pen.shape(thumb_pts, hand_col, shade_w=0.0, lw=0.8)
                ang = math.atan2(hd[1], hd[0])
            elif KID and (p.get("hand_" + key) == "open" or (p.get("hand_" + key) is None and m[1] > j["shoulder"][1] + 0.12)):
                # Bàn tay mở (vẫy, giơ cao): lòng bàn tay tròn, bốn ngón xoè như nan quạt và ngón cái ở phía trong
                r0 = P["hand_r"][0]
                parts = [Polygon(gk.ellipse(m[0], m[1], r0 * 0.92, r0 * 0.86, n=28, rot=ang)).buffer(0)]
                for a_, ln in ((-33.0, 1.42), (-11.0, 1.68), (11.0, 1.74), (33.0, 1.52)):       # bốn ngón dài ngắn khác nhau
                    fd = rot(dirv, a_ * -j["side"])
                    parts.append(Polygon(tube([m + fd * r0 * 0.5, m + fd * r0 * ln], [r0 * 0.27, r0 * 0.23])).buffer(0))
                td = rot(dirv, 70.0 * j["side"])                                               # ngón cái: thấp, phía trong
                parts.append(Polygon(tube([m - dirv * r0 * 0.25 + td * r0 * 0.5, m - dirv * r0 * 0.1 + td * r0 * 1.3],
                                          [r0 * 0.30, r0 * 0.25])).buffer(0))
                g_ = unary_union(parts).buffer(0.012).buffer(-0.012)
                mit = gk.resample(np.asarray(g_.exterior.coords)[:-1], 0.02, closed=True)
                thumb_pts = mit                                                   # đã có ngón cái trong hình
            else:
                mit = gk.ellipse(m[0], m[1], P["hand_r"][0], P["hand_r"][1], n=40, rot=ang)
            pen.shape(mit, hand_col, shade_w=0.07, round_=not KID)
            shaded(mit, hand_col)
            cuff_pts = None
            if sleeves.get("cuff"):
                cw_, cl_ = (P["arm_r"][2] + 0.008, 0.08) if KID else (0.19, 0.16)   # kid: cổ tay áo ôm sát, không phải vòng to
                c0 = w - dirv * (0.05 if KID else 0.10)
                cuff = np.array([c0 - nv * cw_, c0 + nv * cw_, c0 + nv * cw_ + dirv * cl_, c0 - nv * cw_ + dirv * cl_])
                cuff_pts = gk.smooth(cuff, closed=True, step=0.03)
                pen.cast(cuff_pts, mit, GAPS["cuff_mitt"], hand_col)
            if thumb_pts is None:
                ks = P["hand_r"][0] / 0.19
                tb = m + nv * (-0.17 * ks * j["side"]) - dirv * 0.02            # ngón cái, phía trong
                pen.shape(gk.ellipse(tb[0], tb[1], 0.085 * ks, 0.07 * ks, n=20, rot=ang), hand_col, shade_w=0.0, lw=0.8)
            elif not KID:                                                       # nếp gập mặt trong khuỷu
                fx = abs(_wrap(p["arm_" + key][1] - p["arm_" + key][0]))
                if fx > 40.0:
                    inner = unit(unit(j["shoulder"] - e) + unit(w - e))
                    r_ = self.A["arm_up"][2]
                    pen.line_open([e + inner * r_ * 0.25, e + inner * r_ * 0.92], lw=0.7, taper=(0.9, 0.2),
                                  color=L.shade(sleeves.get("colour", "skin") if sleeves.get("length") != "short" else "skin"))
            if cuff_pts is not None:
                ccol = sleeves["colour"] if KID else sleeves["cuff"]      # kid: bo tay cùng màu tay áo, chỉ một nét ngăn
                pen.shape(cuff_pts, ccol, shade_w=0.0 if KID else 0.05)
                shaded(cuff_pts, ccol)
            if KID and under is None and sleeves.get("length") != "short" and sleeves.get("colour") == torso.get("colour", "coat"):
                # Tay áo liền với thân áo: một mảng màu không viền phủ lên chỗ nối, xoá nét viền của gốc tay nằm trong thân,
                # nên vai là một đường dốc liền từ cổ xuống tay chứ không phải một ống tay dán vào thân.
                s_ = j["shoulder"]
                inn = unit(chest((0.0, P["shoulder_y"] - 0.22)) - s_)
                r_ = P["arm_r"][0]
                patch = tube([s_ + inn * r_ * 0.15, s_ + inn * r_ * 1.5], [r_ * 0.80, r_ * 0.95])
                pen.shape(patch, sleeves["colour"], shade=False, line=False)
            return m, dirv

        def far_arm():
            hand, dirv = arm("f", under=tpts if p["front"] < 0.5 and p["far_mid"] < 0.5 else None)
            if p["prop"] == "star":
                c = hand + dirv * 0.30 if p["front"] < 0.5 else (hand + J["n"]["hand"]) / 2 + np.array([0.0, 0.20])
                char.draw_star(pen, c, 0.40, 90 + p["lean"])
            return hand, dirv

        if p["front"] < 0.5 and p["far_mid"] < 0.5:
            hand_f, dir_f = far_arm()

        # ---- chân: đùi và ống chân cứng, gối do IK đặt; rồi tất, giày
        for key in ("f", "n"):                                  # chân xa vẽ trước, chân gần đè lên
            j = J[key]
            leg = limb_prof(j["hip"], j["knee"], j["ankle"], self.A["leg_up"], self.A["leg_fo"]) if self.A and "leg_up" in self.A else \
                limb_soft(j["hip"], j["knee"], j["ankle"], P["leg_r"], self.A["soft"]) if self.A and self.A.get("soft") else \
                limb(j["hip"], j["knee"], j["ankle"], P["leg_r"])
            pen.shape(leg, legs.get("colour", "skin"), shade_w=0.07)
            pen.cast(low_pts, leg, GAPS["coat_legs"], legs.get("colour", "skin"))
            up = unit(j["knee"] - j["ankle"])
            if legs.get("stripes"):                             # tất sọc ngang: sọc nằm trong đường bao, nhận cùng mảng bóng với chân
                dark = [Polygon(q).buffer(0) for q in char.clip_shadow(low_pts, leg, L.cast_offset(GAPS["coat_legs"]))]
                cres = char.crescent(leg, L.dir, 0.07 * (1.0 - L.front) / 0.5, 0.8)
                if cres is not None:
                    dark.append(Polygon(cres).buffer(0))
                dark = unary_union(dark) if dark else None
                for a, b, r0, r1, ts in ((j["hip"], j["knee"], P["leg_r"][0], P["leg_r"][1], (0.55, 0.92)),
                                         (j["knee"], j["ankle"], P["leg_r"][1], P["leg_r"][2], (0.30, 0.66))):
                    e_ = unit(b - a)
                    n_ = np.array([-e_[1], e_[0]])
                    for t_ in ts:
                        c_, r_ = a + (b - a) * t_, (r0 + (r1 - r0) * t_) * 0.90
                        quad = Polygon([c_ - n_ * r_ - e_ * 0.045, c_ + n_ * r_ - e_ * 0.045, c_ + n_ * r_ + e_ * 0.045,
                                        c_ - n_ * r_ + e_ * 0.045])
                        pen.fill(np.asarray(quad.exterior.coords)[:-1], L.lit(legs["stripes"]))
                        if dark is not None and not dark.is_empty:
                            cut = quad.intersection(dark)
                            for g in ([cut] if cut.geom_type == "Polygon" else getattr(cut, "geoms", [])):
                                if g.geom_type == "Polygon" and g.area > 1e-5:
                                    pen.fill(np.asarray(g.exterior.coords)[:-1], L.shade(legs["stripes"]))
            if j["knee_z"] > self.spec.get("knee_line_from", 0.04):                              # gối gập về phía người xem: đùi chồng trước ống chân
                e_ = unit(j["ankle"] - j["hip"])
                n_ = np.array([-e_[1], e_[0]])
                r_ = P["leg_r"][1] * 0.92
                k_ = j["knee"] + e_ * 0.03
                sag = min(j["knee_z"], 0.30) * 0.38
                arc = [k_ - n_ * r_ * 0.80, k_ - n_ * r_ * 0.42 + e_ * sag * 0.8, k_ + e_ * sag, k_ + n_ * r_ * 0.42 + e_ * sag * 0.8,
                       k_ + n_ * r_ * 0.80]
                pen.line_open(gk.smooth(np.array(arc), step=0.02), lw=0.75, taper=(0.7, 0.7),
                              color=L.shade(legs.get("colour", "skin")) if legs.get("stripes") else char.INK)
            if legs.get("sock") and KID:                       # tất ngắn: một dải thẳng rộng bằng ống chân, mép trên phẳng
                r_s = P["leg_r"][2] + 0.004
                nn = np.array([-up[1], up[0]])
                a_, b_ = j["ankle"] - up * 0.16, j["ankle"] + up * 0.10
                pen.shape(np.array([a_ - nn * r_s, a_ + nn * r_s, b_ + nn * r_s, b_ - nn * r_s]), legs["sock"], shade_w=0.0, lw=0.9)
            elif legs.get("sock"):
                pen.shape(tube([j["ankle"] - up * 0.02, j["ankle"] + up * 0.10], [0.175, 0.182]), legs["sock"], shade_w=0.05,
                          lw=0.9)
            base = j["ankle"] + np.array([0.0, 0.34 - P["ankle_h"]])
            piv = np.array([0.0, 0.34])
            if feet.get("type") == "elf":                       # giày yêu tinh: mũi nhọn cong lên, có quả chuông nhỏ
                shoe = np.array([(-0.19, 0.20), (-0.24, 0.06), (-0.10, -0.02), (0.30, -0.02), (0.48, 0.01), (0.60, 0.10),
                                 (0.63, 0.24), (0.56, 0.31), (0.51, 0.22), (0.40, 0.17), (0.22, 0.20), (0.18, 0.24)])
                # nhìn thẳng: hai mũi giày chĩa ra hai bên (giày dài, cùng chĩa một phía thì chồng thành một khối)
                mir = key == "n" and turn < 0.5
                place = (lambda q: rot((np.asarray(q, float) - piv)[::-1] * np.array([-1.0, 1.0]), j["toe"]) + base) if mir else \
                        (lambda q: rot(np.asarray(q, float) - piv, -j["toe"]) + base)
                pen.shape(gk.smooth(place(shoe), closed=True, step=0.03), feet["colour"], shade_w=0.06)
                cf = np.array([(-0.22, 0.17), (0.20, 0.17), (0.21, 0.28), (-0.23, 0.28)])
                pen.shape(gk.smooth(place(cf), closed=True, step=0.03), feet["cuff"], shade_w=0.04, lw=0.9)
                bell = place(np.array([(0.58, 0.345)]))[0]
                pen.shape(gk.ellipse(bell[0], bell[1], 0.06, n=16), feet["bell"], shade_w=0.0, lw=0.8)
            elif feet.get("type") == "shoe" and KID and turn < 0.5:
                # Nhìn thẳng: bàn chân hướng về người xem, mũi hơi chĩa ra ngoài (không phải hai chiếc giày nhìn nghiêng cùng một phía)
                sd = np.array([j["side"], 1.0])
                place = lambda q: rot((np.asarray(q, float) * sd) - piv * [0.0, 1.0], (-j["toe"] - 8.0) * j["side"]) + base   # mũi giày xoè ra ngoài
                shoe = np.array([(-0.165, 0.21), (-0.185, 0.09), (-0.15, 0.0), (0.02, -0.03), (0.20, -0.01), (0.26, 0.07), (0.245, 0.16),
                                 (0.17, 0.21)])
                pen.shape(gk.smooth(place(shoe), closed=True, step=0.03), feet["colour"], shade_w=0.05)
                pen.line_open(gk.smooth(place(np.array([(-0.19, 0.045), (0.02, 0.012), (0.24, 0.04)])), step=0.02), lw=0.7,
                              color=L.shade(feet["colour"]))                                   # đường đế
                pen.line_open(gk.smooth(place(np.array([(-0.17, 0.125), (0.0, 0.155), (0.21, 0.125)])), step=0.02), lw=1.3,
                              taper=(0.8, 0.8))                                                # quai ngang
                bt = place(np.array([(0.15, 0.14)]))[0]
                pen.shape(gk.ellipse(bt[0], bt[1], 0.028, n=12), legs.get("sock", "trim"), shade_w=0.0, lw=0.6)   # cúc quai
            elif feet.get("type") == "shoe":
                shoe = np.array([(-0.19, 0.20), (-0.24, 0.06), (-0.10, -0.02), (0.32, -0.02), (0.45, 0.06), (0.41, 0.17),
                                 (0.22, 0.20), (0.18, 0.24)])
                pen.shape(gk.smooth(rot(shoe - piv, -j["toe"]) + base, closed=True, step=0.03), feet["colour"], shade_w=0.06)
                strap = np.array([(-0.17, 0.22), (0.0, 0.26), (0.19, 0.22)])
                pen.line_open(gk.smooth(rot(strap - piv, -j["toe"]) + base, step=0.02), lw=1.6, taper=(0.8, 0.8),
                              color=L.shade(feet["colour"]))
            else:
                boot = np.array([(-0.20, 0.34), (-0.25, 0.06), (-0.10, -0.02), (0.34, -0.02), (0.47, 0.08), (0.40, 0.22),
                                 (0.20, 0.27), (0.17, 0.36)])
                pen.shape(gk.smooth(rot(boot - piv, -j["toe"]) + base, closed=True, step=0.03), feet.get("colour", "boot"),
                          shade_w=0.08)
                if feet.get("cuff"):
                    cf = np.array([(-0.24, 0.30), (0.22, 0.30), (0.23, 0.44), (-0.25, 0.44)])
                    pen.shape(gk.smooth(rot(cf - piv, -j["toe"]) + base, closed=True, step=0.03), feet["cuff"], shade_w=0.04,
                              lw=0.9)

        if self.A and "neck_r" in self.A:       # cổ: một khối riêng, hẹp hơn cằm, nối ngực với đầu
            nk = tube([chest((0.0, P["neck_y"] - 0.10)), sk["head_c"] - unit(sk["head_c"] - sk["neck"]) * P["head_ry"] * 0.55],
                      [self.A["neck_r"] * 1.08, self.A["neck_r"]])
            pen.shape(nk, "skin", shade_w=0.07)
        # ---- thân: áo khoác chuông / áo len và váy / váy liền; bóng của đầu và tay đổ lên thân
        kind = torso.get("type", "bell_coat")
        col = torso.get("colour", "coat")
        bx = 0.16 * yaw
        if kind == "top_skirt":
            pen.shape(skirt_pts, torso["skirt"], shade_w=0.20, round_=True, flat=0.25)
            for fx_ in (-0.42, -0.14, 0.16, 0.44):                      # nếp váy
                pen.line_open(hem([(fx_ * 0.75, 0.30), (fx_ * 1.25, -0.24)]), lw=0.7, taper=(0.3, 0.5),
                              color=L.shade(torso["skirt"]))
            pen.shape(top_pts, col, shade_w=0.22, rim=0.06, round_=True, flat=0.15)
            rib = gk.smooth(hem([(-0.52, 0.50), (0.0, 0.44), (0.52, 0.50), (0.51, 0.36), (0.0, 0.29), (-0.51, 0.36)]),
                            closed=True, step=0.03)
            pen.shape(rib, torso["rib"], shade_w=0.05, lw=0.9)
        else:
            pen.shape(tpts, col, shade_w=0.24, rim=0.06, round_=True, flat=0.15)
        pen.cast(face, tpts, GAPS["head_body"], col)
        pen.cast(arm_poly["n"], tpts, GAPS["arm_body"], col)
        if p["front"] >= 0.5:
            pen.cast(arm_poly["f"], tpts, GAPS["arm_body"], col)
        if kind == "bell_coat":
            pen.shape(low_pts, torso["trim"], shade_w=0.07)
            pen.line_open(hem([(bx, 1.05), (bx + 0.02, 0.5), (bx + 0.03, -0.05)]), lw=0.7, taper=(0.4, 0.3), color=L.shade(col))
            for by in (0.78, 0.38)[:torso.get("buttons", 2)]:
                b = body((bx + 0.11, by))
                pen.shape(gk.ellipse(b[0], b[1], 0.065, n=20), torso["trim"], shade_w=0.0, lw=0.7)
        elif kind == "dress":
            pen.line_open(gk.smooth(hem([(-0.80, -0.05), (-0.42, -0.15), (0.0, -0.18), (0.42, -0.15), (0.80, -0.05)]), step=0.03),
                          lw=1.5, taper=(0.9, 0.9), color=L.lit(torso["ribbon"]))               # viền gấu váy
            belt = gk.smooth(body([(-0.56, 0.72), (0.0, 0.66), (0.56, 0.72), (0.58, 0.58), (0.0, 0.52), (-0.58, 0.58)]),
                             closed=True, step=0.03)
            pen.shape(belt, torso["ribbon"], shade_w=0.05, lw=0.9)
            if torso.get("buckle"):                                     # khoá thắt lưng vuông
                kx = bx + 0.02
                pen.shape(body(gk.rect(kx - 0.13, 0.51, kx + 0.13, 0.73)), torso["buckle"], shade_w=0.0, lw=0.9)
                pen.shape(body(gk.rect(kx - 0.06, 0.57, kx + 0.06, 0.67)), torso["ribbon"], shade_w=0.0, lw=0.7)
            else:
                kx = bx - 0.30
                for sgn in (-1, 1):                                     # nơ thắt lưng
                    loop = rot(gk.ellipse(sgn * 0.13, 0.0, 0.13, 0.09, n=20), sgn * 18) + np.array([kx, 0.62])
                    pen.shape(body(loop), torso["ribbon"], shade_w=0.03, lw=0.8)
                pen.shape(body(gk.ellipse(kx, 0.62, 0.055, n=14)), torso["ribbon"], shade_w=0.0, lw=0.8)
        if torso.get("collar"):
            for sgn in (-1, 1):
                tri = [(sgn * 0.34 + bx * 0.5, 1.33), (sgn * 0.03 + bx, 1.30), (sgn * 0.17 + bx, 1.10)]
                pen.shape(gk.smooth(chest(tri), closed=True, step=0.03), torso["collar"], shade_w=0.0, lw=0.8)

        if p["far_mid"] >= 0.5 and p["front"] < 0.5:
            hand_f, dir_f = far_arm()
        if p["near_mid"] >= 0.5:
            arm("n")

        # ---- khăn quàng
        if neck.get("type") == "scarf":
            wrap_pts = gk.smooth(chest([(-0.56, 1.30), (-0.44, 1.12), (0.0, 1.04), (0.46, 1.12), (0.58, 1.32), (0.40, 1.50),
                                        (0.0, 1.56), (-0.40, 1.50)]), closed=True)
            pen.cast(wrap_pts, tpts, GAPS["scarf_coat"], col)
            pen.shape(wrap_pts, neck["colour"], shade_w=0.10)
            pen.cast(face, wrap_pts, GAPS["head_body"], neck["colour"])
            for sxp in (-0.22, 0.06, 0.32):
                pen.line_open(chest([(sxp, 1.10), (sxp + 0.03, 1.50)]), lw=2.0, taper=(0.9, 0.9), color=L.lit(neck["stripe"]))
            tail = p["tail"]
            if tail is None:
                k = sk["knot"]
                tail = [k, k + (-0.05, -0.30), k + (-0.08, -0.60), k + (-0.06, -0.88)]
            tail = np.asarray(tail, float)
            pen.shape(tube(tail, [0.12, 0.15, 0.16, 0.17]), neck["colour"], shade_w=0.07)
            e = unit(tail[-1] - tail[-2])
            nrm = np.array([-e[1], e[0]])
            for o in (-0.09, 0.0, 0.09):
                a = tail[-1] + nrm * o + e * 0.12
                pen.line_open([a, a + e * 0.13], lw=0.9, taper=(1.0, 0.3), color=L.shade(neck["colour"]))
            mid = (tail[1] + tail[2]) / 2
            pen.line_open([mid - nrm * 0.11, mid + nrm * 0.11], lw=2.2, taper=(0.9, 0.9), color=L.lit(neck["stripe"]))
            kn = chest([(-0.52, 1.36), (-0.50, 1.16), (-0.30, 1.12), (-0.26, 1.34), (-0.38, 1.44)])
            pen.shape(gk.smooth(kn, closed=True, step=0.03), neck["colour"], shade_w=0.05)

        if neck.get("type") == "zigzag":                                # cổ áo răng cưa của yêu tinh
            zz = chest([(-0.50, 1.36), (-0.30, 1.46), (0.0, 1.49), (0.30, 1.46), (0.50, 1.36), (0.58, 1.10), (0.41, 1.24),
                        (0.29, 1.02), (0.15, 1.20), (bx * 0.5, 0.97), (-0.15, 1.20), (-0.29, 1.02), (-0.41, 1.24), (-0.58, 1.10)])
            pen.cast(zz, tpts, GAPS["scarf_coat"], col)
            pen.shape(zz, neck["colour"], shade_w=0.06)
            pen.cast(face, zz, GAPS["head_body"], neck["colour"])
            for q in ((0.58, 1.10), (0.29, 1.02), (bx * 0.5, 0.97), (-0.29, 1.02), (-0.58, 1.10)):
                b_ = chest(q)
                pen.shape(gk.ellipse(b_[0], b_[1] - 0.03, 0.05, n=12), neck["bell"], shade_w=0.0, lw=0.7)

        # ---- đầu
        pen.shape(face, "skin", shade_w=0.20, round_=True, flat=0.62)
        pen.cast(fringe_pts, face, GAPS["fringe_face"], "skin")
        fx, fy = 0.22 * yaw, 0.05 * pitch
        gzx, gzy = p["gaze"]
        for side in (-1, 1):                                            # má hồng
            bl = gk.ellipse(side * F["blush_x"] + fx * 0.8, F["blush_y"] + fy, F["blush_rx"] * (1 - 0.25 * yaw * side),
                            F["blush_ry"], n=28)
            gk.stroke(pen.d, pen.xf(head(bl)), material=pen.fillmat, cyclic=True, fill_color=L.lit("blush"),
                      fill_opacity=float(np.clip(0.55 * p["blush"], 0, 0.95)))
        key_side = float(np.clip(L.dir[0] * 2.5, -1, 1))
        for side in (-1, 1):                                            # mắt
            ex, ey = side * F["eye_x"] + fx, F["eye_y"] + fy
            wide = 1 + 0.14 * p["eye_wide"]
            rx = F["eye_rx"] * (1 - 0.28 * yaw * side) * (1 + 0.05 * p["eye_wide"])
            ry = F["eye_ry"] * wide
            if p["happy"] > 0.5 or p["eyes"] < 0.15:
                up = 1 if p["happy"] > 0.5 else -1
                arc = [(ex - rx * 1.15, ey - 0.02 * up), (ex, ey + 0.11 * up), (ex + rx * 1.15, ey - 0.02 * up)]
                pen.line_open(gk.smooth(head(arc), step=0.02), lw=1.7, taper=(0.35, 0.35))
            else:
                ry2 = ry * (0.35 + 0.65 * p["eyes"])
                ex2, ey2 = ex + 0.03 * gzx, ey + 0.025 * gzy
                pen.fill(head(gk.ellipse(ex2, ey2, rx, ry2, n=28)), L.lit("eye"))
                px_, py_ = 0.03 * yaw + 0.02 * gzx, 0.05 * pitch + 0.045
                pen.fill(head(gk.ellipse(ex2 + px_ + 0.042 * key_side, ey2 + py_ + 0.03, rx * 0.36, ry2 * 0.30, n=14)), "#ffffff")
                pen.fill(head(gk.ellipse(ex2 - 0.04 * key_side, ey2 - ry2 * 0.42, rx * 0.22, ry2 * 0.16, n=12)), L.lit("#c9a79a"))
                o = side
                lash = [(ex - o * rx * 1.0, ey + ry2 * 0.66), (ex - o * rx * 0.4, ey + ry2 * 1.04), (ex + o * rx * 0.5, ey + ry2 * 1.02),
                        (ex + o * rx * 1.28, ey + ry2 * 0.60)]
                pen.line_open(gk.smooth(head(lash), step=0.02), lw=1.8, taper=(0.3, 0.45), peak=0.6)
        nx = 0.30 * yaw                                                 # mũi và miệng
        pen.line_open(head([(nx + 0.02, F["nose_y"] + fy), (nx + 0.06, F["nose_y"] - 0.03 + fy)]), lw=0.9, taper=(0.5, 0.5),
                      color=L.shade("skin"))
        mx, my = 0.26 * yaw, F["mouth_y"] + fy
        mo, sm_ = p["mouth"], p["smile"]
        if mo < 0.25:
            w_ = 0.15 + 0.1 * mo
            line = [(mx - w_, my + 0.03 * sm_ - 0.01), (mx, my - 0.05 * sm_ - 0.01), (mx + w_, my + 0.04 * sm_ - 0.01)]
            pen.line_open(gk.smooth(head(line), step=0.02), lw=1.3, taper=(0.35, 0.35))
        else:
            w_, h_ = 0.17 + 0.05 * mo, 0.10 + 0.16 * mo
            if sm_ < 0:                                                 # miệng tròn nhỏ khi lo, ngạc nhiên
                w_ *= 0.72
            top = 0.05 if sm_ >= 0 else -0.01
            mouth = [(mx - w_, my + top), (mx, my + 0.02), (mx + w_, my + top), (mx + w_ * 0.72, my - h_ * 0.7), (mx, my - h_),
                     (mx - w_ * 0.72, my - h_ * 0.7)]
            mp = gk.smooth(mouth, closed=True, step=0.02)
            pen.fill(head(mp), L.lit("mouth"))
            pen.fill(head(gk.ellipse(mx, my - h_ * 0.78, w_ * 0.55, h_ * 0.36, n=20)), L.lit("tongue"))
            gk.stroke(pen.d, pen.xf(head(mp)), radius=pen.line * 1.0 * pen.scale, material=pen.inkmat, cyclic=True)

        # ---- tóc mái (kèm chỏm tóc), rồi mày
        pen.shape(fringe_pts, "hair", shade_w=0.06, rim=0.05)
        hat = headwear.get("type")
        if hat in ("beanie", "elf_hat"):
            pen.cast(brim_pts, fringe_pts, GAPS["brim_hair"], "hair", mul=0.82)
            under = [(-0.90, 0.33), (-0.50, 0.27), (0.0, 0.25), (0.50, 0.27), (0.90, 0.33), (0.89, 0.25), (0.50, 0.20), (0.0, 0.18),
                     (-0.50, 0.20), (-0.89, 0.25)]
            pen.fill(gk.smooth(head(under), closed=True, step=0.03), _hex(_rgb(L.shade("hair")) * 0.74))
        else:                                                           # không mũ: vệt sáng trên tóc
            hl = [(-0.50 + 0.1 * yaw, 0.62), (-0.20 + 0.1 * yaw, 0.70), (0.16 + 0.1 * yaw, 0.68)]
            pen.line_open(gk.smooth(head(hl), step=0.02), lw=2.4, taper=(0.9, 0.9), color=_hex(_rgb(L.lit("hair")) * 1.35))
        for side in (-1, 1):
            ex = side * F["eye_x"] + fx
            by = F["brow_y"] + fy + 0.05 * p["brow"]
            bt = p["brow_tilt"]
            inner, outer = -side * F["brow_half"], side * F["brow_half"]
            brow = [(ex + inner, by - 0.012 + 0.055 * bt), (ex, by + 0.025 + 0.01 * abs(bt)), (ex + outer, by - 0.012 - 0.035 * bt)]
            brow.sort()
            pen.line_open(gk.smooth(head(brow), step=0.02), lw=1.15, taper=(0.3, 0.3), color=L.lit("brow"))

        # ---- thứ đội trên đầu
        if hat == "beanie":
            dome = [(-0.90, 0.44), (-0.88, 0.80), (-0.62, 1.06), (-0.20, 1.12), (0.30, 1.06), (0.70, 0.88), (0.90, 0.50), (0.0, 0.40)]
            pen.shape(gk.smooth(head(dome), closed=True), headwear["colour"], shade_w=0.16, rim=0.06, round_=True, flat=0.2)
            pen.shape(brim_pts, headwear["trim"], shade_w=0.07)
            for bxp in np.linspace(-0.72, 0.72, 7):
                pen.line_open(head([(bxp, 0.27), (bxp * 0.98, 0.48)]), lw=0.6, taper=(0.5, 0.5), color=L.shade(headwear["trim"]))
            if headwear.get("pom"):
                pom = np.asarray(sk["tip"] if p["pom"] is None else p["pom"], float)
                a = np.linspace(0, 2 * math.pi, 64, endpoint=False)
                rr = 0.25 * (1 + 0.05 * np.cos(9 * a))
                pen.shape(np.stack([pom[0] + rr * np.cos(a), pom[1] + rr * np.sin(a)], axis=1), headwear["trim"], shade_w=0.09,
                          round_=True)
        elif hat == "elf_hat":                                          # mũ nhọn, chóp rũ sang bên, đầu chóp có chuông
            sw = (np.asarray(p["pom"], float) - sk["tip"]) if p["pom"] is not None else np.zeros(2)
            S_ = lambda x, y, k: head((x, y)) + sw * k
            tip_ = S_(-1.12, 1.34, 1.3)
            hat_pts = gk.smooth([head((-0.90, 0.44)), head((-0.86, 0.84)), head((-0.68, 1.14)), head((-0.52, 1.33)),
                                 S_(-0.66, 1.45, 0.5), S_(-0.90, 1.43, 1.0), tip_, S_(-0.92, 1.57, 1.0), S_(-0.55, 1.73, 0.5),
                                 head((-0.15, 1.72)), head((0.25, 1.50)), head((0.62, 1.12)), head((0.86, 0.78)),
                                 head((0.90, 0.50)), head((0.0, 0.40))], closed=True, step=0.03)
            pen.shape(hat_pts, headwear["colour"], shade_w=0.16, rim=0.06)
            pen.shape(brim_pts, headwear["trim"], shade_w=0.07)
            pen.shape(gk.ellipse(tip_[0] - 0.03, tip_[1] - 0.07, 0.13, n=24), headwear["bell"], shade_w=0.05, round_=True)
            pen.line_open([tip_ + (-0.10, -0.10), tip_ + (0.04, -0.10)], lw=0.8, taper=(0.6, 0.6))
        elif hat == "band":
            band = [(-0.93, 0.34), (-0.66, 0.78), (0.0, 0.99), (0.66, 0.78), (0.93, 0.34), (0.85, 0.28), (0.60, 0.67), (0.0, 0.86),
                    (-0.60, 0.67), (-0.85, 0.28)]
            pen.shape(gk.smooth(head(band), closed=True, step=0.03), headwear["colour"], shade_w=0.04, lw=0.9)
        if hat in ("bow", "band"):
            c = np.array([-0.60, 0.70]) if hat == "bow" else np.array([0.66, 0.76])
            s_ = 1.0 if hat == "bow" else 0.7
            tilt = 28 if hat == "bow" else -40
            for sgn in (-1, 1):
                loop = rot(gk.ellipse(sgn * 0.19 * s_, 0.0, 0.20 * s_, 0.13 * s_, n=24), tilt + sgn * 16) + c
                pen.shape(head(loop), headwear["colour"], shade_w=0.04, lw=0.9)
            pen.shape(head(gk.ellipse(c[0], c[1], 0.075 * s_, n=16)), headwear["colour"], shade_w=0.0, lw=0.9)

        # ---- tay trước thân
        if p["front"] >= 0.5:
            hand_f, dir_f = far_arm()
        if p["near_mid"] < 0.5:
            arm("n")
        pen.xf = old_xf
        return {"hand_f": hand_f + gx, "dir_f": dir_f, "head_c": sk["head_c"] + gx, "skeleton": sk}


def load(char_id, outfit=None):
    spec = read("characters", char_id)
    return Character(spec, read("outfits", outfit or spec["default_outfit"]), read("emotions"))


# Các dáng thử: cùng một bộ xương, chỉ khác góc khớp.
TEST_POSES = {
    "đứng": dict(),
    "nhún": dict(crouch=0.40, lean=5, arm_f=(-62, -48), arm_n=(-118, -132), pitch=0.6),
    "với": dict(y=0.45, lean=-10, arm_f=(48, 62), arm_n=(-128, -108), foot_n=(-0.10, 0.10, 30), foot_f=(0.06, 0.22, 38), pitch=0.8),
    "reo": dict(arm_f=(40, 72), arm_n=(140, 108), yaw=0.2, head_tilt=-4),
    "bước": dict(lean=-4, arm_f=(-112, -128), arm_n=(-66, -40), foot_f=(0.34, 0.0, -14), foot_n=(-0.34, 0.10, 26), knees=1,
                 hip_shift=0.02),
    "ngồi xổm": dict(crouch=0.62, lean=8, arm_f=(-80, -20), arm_n=(-100, -160), pitch=-0.3, spread=0.10),
}


def check(char_id="sao", n=400, seed=0):
    """Độ dài xương trên các dáng thử và n dáng ngẫu nhiên: lệch lớn nhất so với hồ sơ phải gần 0."""
    ch = load(char_id)
    rng = np.random.default_rng(seed)
    poses = [ch.pose(v) for v in TEST_POSES.values()]
    for _ in range(n):
        poses.append(ch.pose(crouch=rng.uniform(0, 0.65), lean=rng.uniform(-15, 15), hip_shift=rng.uniform(-0.1, 0.1),
                             shoulder_tilt=rng.uniform(-6, 6), head_tilt=rng.uniform(-8, 8),
                             arm_f=tuple(rng.uniform(-180, 180, 2)), arm_n=tuple(rng.uniform(-180, 180, 2)),
                             spread=rng.uniform(0, 0.2), foot_f=(rng.uniform(-0.4, 0.4), rng.uniform(0, 0.3), 0.0),
                             foot_n=(rng.uniform(-0.4, 0.4), rng.uniform(0, 0.3), 0.0)))
    P = ch.P
    want = dict(upper_arm=P["upper_arm"], forearm=P["forearm"], thigh=P["thigh"], shin=P["shin"], head_unit=1.0,
                spine=P["chest_y"], chest=P["neck_y"] - P["chest_y"], neck=P["head_up"])
    worst = {k: 0.0 for k in want}
    for p in poses:
        for k, v in ch.measure(p).items():
            base = k.rsplit("_", 1)[0] if k.rsplit("_", 1)[0] in want else k
            worst[base] = max(worst[base], abs(v - want[base]))
    return len(poses), want, worst


def _wrap(a):
    return (a + 180.0) % 360.0 - 180.0


def pose_issues(ch, p, prev=None):
    """Lỗi tay nhìn thấy được ở một dáng, đo trên bộ xương (độ dài xương đúng vẫn có thể vẽ sai). Trả về danh sách chữ.
    Bắt: khuỷu vắt sang bên kia thân; khuỷu lật chiều gập giữa hai khung; nhìn thẳng mà hai tay nằm ở hai lớp khác nhau; bàn tay vẽ đè lên mặt; bàn tay khuất sau thân;
    tay giật quá nhanh giữa hai khung liền nhau (prev = dáng khung trước)."""
    out = []
    P, sk = ch.P, ch.skeleton(p)
    front_view = p.get("turn", 0.0) < 0.5
    layer = {"f": 2 if p["front"] >= 0.5 else (1 if p["far_mid"] >= 0.5 else 0), "n": 1 if p["near_mid"] >= 0.5 else 2}
    if front_view and layer["f"] != layer["n"]:
        out.append(f"nhìn thẳng mà hai tay khác lớp (phải hình {layer['f']}, trái hình {layer['n']})")
    hip, neck = sk["body"]((0.0, 0.0)), sk["neck"]
    ax = (neck - hip) / (np.linalg.norm(neck - hip) + 1e-9)
    for key, sign in (("f", 1.0), ("n", -1.0)):
        a0, a1 = p["arm_" + key]
        bend = _wrap(a1 - a0)
        hand, elbow = sk["limbs"][key]["hand"], sk["limbs"][key]["elbow"]
        ev = elbow - hip
        if front_view and (ax[0] * ev[1] - ax[1] * ev[0]) * sign > 0.05:      # khuỷu ở sai phía của trục thân
            out.append(f"khuỷu tay {key} vắt sang bên kia thân")
        if prev is not None:
            b0 = _wrap(prev["arm_" + key][1] - prev["arm_" + key][0])
            if bend * b0 < 0 and min(abs(bend), abs(b0)) > 25.0:
                out.append(f"khuỷu tay {key} lật chiều gập")
        d = (hand - sk["head_c"]) / np.array([P["head_rx"], P["head_ry"]])
        if layer[key] == 2 and float(np.hypot(*d)) < 0.8:
            out.append(f"bàn tay {key} đè lên mặt")
        t = float(np.dot(hand - hip, ax)) / (np.linalg.norm(neck - hip) + 1e-9)
        hv = hand - hip
        side = abs(float(ax[0] * hv[1] - ax[1] * hv[0]))
        if front_view and layer[key] == 0 and 0.1 < t < 0.95 and side < P["shoulder_half"] * 0.8:
            out.append(f"bàn tay {key} khuất sau thân")
        if prev is not None:
            jump = max(abs(_wrap(u - v)) for u, v in zip(p["arm_" + key], prev["arm_" + key]))
            if jump > 45.0:
                out.append(f"tay {key} giật {jump:.0f} độ trong một khung")
    if ch.A:                               # giới hạn khớp của người: khuỷu gập tối đa 145 độ, cổ tay 60 độ
        for key in ("f", "n"):
            fx = abs(_wrap(p["arm_" + key][1] - p["arm_" + key][0]))
            if fx > 145.0:
                out.append(f"khuỷu tay {key} gập {fx:.0f} độ, quá 145")
            if abs(sk["limbs"][key]["wrist_bend"]) > 60.0:
                out.append(f"cổ tay {key} gập {abs(sk['limbs'][key]['wrist_bend']):.0f} độ, quá 60")
    if ch.spec.get("knee_forward"):        # bản cũ (gối gập ngang) giữ nguyên phim đã duyệt; luật chân áp cho bản mới
        out += leg_issues(ch, p, prev, sk)
    return out


def leg_issues(ch, p, prev=None, sk=None):
    """Lỗi chân nhìn thấy được, đo trên bộ xương. Bắt: nhìn thẳng mà gối bè ra ngoài đường hông - cổ chân (gối phải
    hướng theo mũi bàn chân); hai gối bè lệch nhau; hông không nằm giữa hai bàn chân trụ; bàn chân trụ trượt giữa hai
    khung; gập gối sâu mà chân vẫn rời đất không có lý do (nhún thì gót ở trên đất)."""
    out = []
    P, sk = ch.P, sk or ch.skeleton(p)
    if p.get("turn", 0.0) >= 0.5 or p["knees"] is not None:
        return out
    off = {}
    for key in ("f", "n"):
        j = sk["limbs"][key]
        e = unit(j["ankle"] - j["hip"])
        off[key] = float(e[0] * (j["knee"] - j["hip"])[1] - e[1] * (j["knee"] - j["hip"])[0])     # gối lệch ngang khỏi trục chân
        if abs(off[key]) > 0.5 * P["leg_r"][1]:
            out.append(f"gối {key} bè ngang {abs(off[key]):.2f} khỏi đường hông - cổ chân")
    planted = [k for k in ("f", "n") if p["foot_" + k][1] < 0.02]
    if len(planted) == 2:
        hip_x = float(sk["body"]((0.0, 0.0))[0])
        xs = sorted(float(sk["limbs"][k]["ankle"][0]) for k in planted)
        if not xs[0] - 0.08 <= hip_x <= xs[1] + 0.08:
            out.append("hông nằm ngoài khoảng giữa hai bàn chân trụ")
    if prev is not None:
        for key in planted:
            if prev["foot_" + key][1] < 0.02 and abs(p["foot_" + key][0] - prev["foot_" + key][0]) > 0.06:
                out.append(f"bàn chân trụ {key} trượt {abs(p['foot_' + key][0] - prev['foot_' + key][0]):.2f} trong một khung")
    return out


def proportions(char_id="sao"):
    """Luật tỉ lệ ghi trong hồ sơ, đo trên số của hồ sơ. Trả về [(tên, giá trị, đạt hay không, khoảng cho phép)]."""
    spec = read("characters", char_id)
    P = spec["proportions"]
    heads = spec.get("heads", [2.3, 2.8])                           # khoảng chiều cao tính bằng đầu của bản này
    torso = P["neck_y"]                                             # hông -> gốc cổ
    arm = P["upper_arm"] + P["forearm"] + P["hand_offset"] + P["hand_r"][0]   # vai -> đầu ngón tay
    leg = P["hip_h"] + P["hip_joint_y"]                             # khớp hông -> mặt đất
    shoulder = P["hip_h"] + P["shoulder_y"]
    tip = shoulder - arm                                            # đầu ngón tay khi buông thẳng
    elbow = shoulder - P["upper_arm"]
    hipj, waist = leg, P["hip_h"] + 0.45 * P["neck_y"]
    head = 2 * P["head_ry"]
    total = P["hip_h"] + P["neck_y"] + P["head_up"] + P["head_ry"]
    rows = [
        ("tay / thân", arm / torso, 0.80, 0.98),
        ("chân / thân", leg / torso, 0.80, 1.10),
        ("đầu ngón tay so với khớp hông (phần đùi)", (hipj - tip) / P["thigh"], 0.0, 0.5),
        ("khuỷu so với eo (phần thân)", abs(elbow - waist) / torso, 0.0, 0.15),
        ("chiều cao tính bằng đầu", total / head, heads[0], heads[1]),
        ("xương đủ dài để đứng thẳng", (P["thigh"] + P["shin"]) / (leg - P["ankle_h"]), 1.0, 1.03),
    ]
    return [(n, v, lo <= v <= hi, (lo, hi)) for n, v, lo, hi in rows]


def _to_px(pt, size, frame_width):
    w, h = size
    hw = frame_width / 2
    hh = hw * h / w
    return (pt[0] + hw) / (2 * hw) * w, (hh - pt[1]) / (2 * hh) * h


def sheet(char_id="sao"):
    """Bảng nhân vật: (1) cùng một người trong các bộ trang phục, (2) bảng biểu cảm, (3) các dáng kèm bộ xương."""
    from PIL import Image, ImageDraw, ImageFont
    spec = read("characters", char_id)
    emo = read("emotions")
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 34)
    small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 26)
    tiny = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 19)
    BG = "#f3ead8"
    out = []

    def stage(w, h, fw):
        gk.setup_scene(w, h, frames=(1, 1), frame_width=fw, bg=BG, samples=8)
        return gk.frame(gk.layer(gk.gp_object("cast"), "cast"), 1)

    def place(x, y, s=1.0):
        return lambda q: np.asarray(q, float) * s + np.array([x, y])

    light = char.Light(1.0)

    # (1) trang phục
    W, H, FW = 2160, 1280, 13.5
    d = stage(W, H, FW)
    xs = np.linspace(-4.4, 4.4, len(spec["outfits"]))
    for i, (o, x) in enumerate(zip(spec["outfits"], xs)):
        ch = load(char_id, o)
        ch.draw(ch.pen(d, light, place(x, -2.6), boil_amp=0.0), ch.pose(emotion="neutral"))
    path = paths.out(f"cast_{char_id}_outfits.png")
    gk.render_still(path)
    im = Image.open(path).convert("RGB")
    dr = ImageDraw.Draw(im)
    for o, x in zip(spec["outfits"], xs):
        name = read("outfits", o)["name"]
        px, py = _to_px((x, -2.6), im.size, FW)
        dr.text((px, py + 30), o, fill="#3a2030", font=small, anchor="ma")
        dr.text((px, py + 62), name, fill="#5a4a50", font=tiny, anchor="ma")
    dr.text((W / 2, 40), f"{spec['name']} - một nhân vật, {len(spec['outfits'])} bộ trang phục (cùng bộ xương, cùng khuôn mặt)", fill="#3a2030",
            font=font, anchor="ma")
    im.save(path)
    out.append(path)

    # (2) biểu cảm: vẽ cả người rồi cắt lấy phần đầu vai
    names = list(emo["presets"])
    cols = 5
    rows = (len(names) + cols - 1) // cols
    W, H, FW = 2400, 1100 * rows, 15.0
    hh = FW / 2 * H / W
    d = stage(W, H, FW)
    ch = load(char_id, "daily")
    cells = []
    for i, n_ in enumerate(names):
        cx = (i % cols - (cols - 1) / 2) * 3.0
        cy = hh - 4.9 - (i // cols) * (2 * hh / rows)
        ch.draw(ch.pen(d, light, place(cx, cy), boil_amp=0.0), ch.pose(emotion=n_))
        cells.append((n_, cx, cy))
    path = paths.out(f"cast_{char_id}_emotions_full.png")
    gk.render_still(path)
    full = Image.open(path).convert("RGB")
    cw, chh = 440, 470
    im = Image.new("RGB", (cols * cw, rows * (chh + 60) + 90), BG)
    dr = ImageDraw.Draw(im)
    dr.text((im.size[0] / 2, 24), f"{spec['name']} - bảng biểu cảm (gọi theo tên)", fill="#3a2030", font=font, anchor="ma")
    for i, (n_, cx, cy) in enumerate(cells):
        px, py = _to_px((cx, cy + 3.05), full.size, FW)                 # tâm đầu
        box = (int(px - cw / 2), int(py - chh * 0.52), int(px + cw / 2), int(py + chh * 0.48))
        x0, y0 = (i % cols) * cw, 90 + (i // cols) * (chh + 60)
        im.paste(full.crop(box), (x0, y0))
        dr.text((x0 + cw / 2, y0 + chh + 8), f"{n_} · {emo['presets'][n_]['vi']}", fill="#3a2030", font=small, anchor="ma")
    path = paths.out(f"cast_{char_id}_emotions.png")
    im.save(path)
    out.append(path)

    # (3) dáng và bộ xương: hàng trên là hình vẽ, hàng dưới là cùng dáng đó với bộ xương chồng lên
    W, H, FW = 2700, 1500, 22.5
    d = stage(W, H, FW)
    ch = load(char_id, "winter")
    xs = np.linspace(-9.2, 9.2, len(TEST_POSES))
    marks = []
    for (name, kw), x in zip(TEST_POSES.items(), xs):
        p = ch.pose(kw, emotion="happy")
        for row, y0 in enumerate((0.55, -5.6)):
            info = ch.draw(ch.pen(d, light, place(x, y0), boil_amp=0.0), p)
            if row == 1:
                marks.append((name, x, y0, p, info["skeleton"]))
    path = paths.out(f"cast_{char_id}_poses.png")
    gk.render_still(path)
    im = Image.open(path).convert("RGB")
    dr = ImageDraw.Draw(im, "RGBA")
    for name, x, y0, p, sk in marks:
        off = np.array([x + p["x"], y0 + p["y"]])
        px = lambda q: _to_px(np.asarray(q, float) + off, im.size, FW)
        bones = [(sk["body"]((0, 0)), sk["neck"]), (sk["neck"], sk["head_c"])]
        for j in sk["limbs"].values():
            bones += [(j["shoulder"], j["elbow"]), (j["elbow"], j["wrist"]), (j["hip"], j["knee"]), (j["knee"], j["ankle"])]
        for a, b in bones:
            dr.line([px(a), px(b)], fill=(20, 60, 200, 255), width=7)
        for a, b in bones:
            for q in (a, b):
                cx_, cy_ = px(q)
                dr.ellipse([cx_ - 9, cy_ - 9, cx_ + 9, cy_ + 9], fill=(255, 255, 255, 255), outline=(20, 60, 200, 255), width=4)
        tx, ty = _to_px((x, y0 - 0.25), im.size, FW)
        dr.text((tx, ty), name, fill="#3a2030", font=small, anchor="ma")
    dr.text((W / 2, 30), f"{spec['name']} - sáu dáng, một bộ xương: độ dài xương (vạch xanh) không đổi, chỉ góc khớp đổi",
            fill="#3a2030", font=font, anchor="ma")
    im.save(path)
    out.append(path)
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "list":
        for kind in ("characters", "outfits"):
            for f in sorted((CAST / kind).glob("*.json")):
                x = json.loads(f.read_text())
                print(f"{kind[:-1]:10s} {x['id']:10s} {x['name']}: {x['summary'][:90]}")
        print("emotions   " + ", ".join(read("emotions")["presets"]))
    elif cmd == "sheet":
        for p_ in sheet(sys.argv[2] if len(sys.argv) > 2 else "sao"):
            print(p_)
    elif cmd == "check":
        n, want, worst = check(sys.argv[2] if len(sys.argv) > 2 else "sao")
        print(f"{n} dáng")
        for k in want:
            print(f"  {k:10s} hồ sơ {want[k]:.3f}   lệch lớn nhất {worst[k]:.6f}")
        rows = proportions(sys.argv[2] if len(sys.argv) > 2 else "sao")
        print("luật tỉ lệ")
        for name, v, ok, (lo, hi) in rows:
            print(f"  {'ok ' if ok else 'SAI'} {name:42s} {v:5.2f}   (cho phép {lo}..{hi})")
        sys.exit(1 if max(worst.values()) > 1e-6 or not all(r[2] for r in rows) else 0)
    else:
        print(__doc__)
