"""Đạo cụ dùng lại được. Mỗi đạo cụ có hồ sơ ở memory/cast/props/<id>.json (tỷ lệ, màu, trạng thái, quy tắc) và một
hàm vẽ ở đây. Hàm vẽ nhận một cây bút (char.Pen) đã đặt sẵn vị trí và ánh sáng, nên cùng một đạo cụ dùng được ở mọi
bối cảnh.

    snowman   draw_snowman(pen, snowman_state(mood=1, scarf=1), f)
    lamp      draw_lamp(d, d_glow, x, y, mat, ink)      (bối cảnh winter_night tự gọi)
    ribbon    draw_ribbon(pen, pts, palette)            chiếc khăn cầm trong tay
    gift      draw_gift(pen, gift_state(open=1, glow=1))   hộp quà mở được

    python props.py                                     # liệt kê các đạo cụ đã có
"""
import numpy as np

from cineweave.animation.character import cast
from cineweave.animation.core import char
from cineweave.animation.core import gpkit as gk

SNOWMAN = cast.read("props", "snowman")
LAMP = cast.read("props", "street_lamp")
GIFT = cast.read("props", "gift")


def snowman_state(**kw):
    """Trạng thái mặc định của người tuyết (buồn, run, chưa có khăn); đổi bằng tham số có tên."""
    st = dict(mood=-1.0, shiver=1.0, scarf=0.0, arms=0.0, wave_l=0.0, wave_r=0.0, blink=0.0, bounce=0.0, blush=0.0,
              gust=0.0, tilt=0.0)
    st.update(kw)
    return st


def draw_snowman(pen, st, f):
    """Vẽ người tuyết ở gốc toạ độ của bút. st: bộ trạng thái (xem snowman_state); f: số khung (cho nhịp run)."""
    P, C = SNOWMAN["proportions"], SNOWMAN["palette"]
    L = pen.light
    rng = np.random.default_rng(f // 2)
    sh = st["shiver"]
    jit = np.array([0.028 * sh * (1 if (f // 2) % 2 else -1), 0.0])            # run: lắc ngang, đổi bên mỗi 2 khung
    sq = st["bounce"]
    bc, hc = np.array(P["body_c"]), np.array(P["head_c"]) + (0.0, -0.9 * sq)
    tl = st["tilt"]

    def B(pts):
        return np.asarray(pts, float) + jit

    def Hd(pts):                                                               # đầu: nghiêng quanh cổ
        pts = np.atleast_2d(np.asarray(pts, float))
        piv = np.array([0.0, P["neck_y"]])
        return char.rot(pts - piv, tl) + piv + jit * 1.4 + (0.0, -0.9 * sq)

    twig = L.lit(C["twig"])

    def arm(side, wave):                                                       # cành cây: rũ khi buồn, giơ khi vui
        a = st["arms"]
        base = np.array([side * 0.82, P["arm_y"]]) + jit
        down, up = (-132.0, 148.0) if side < 0 else (-48.0, 32.0)
        if side < 0:
            ang = down + ((up - 360.0) - down) * a                             # tay trái hình vòng qua phía ngoài
        else:
            ang = down + (up - down) * a
        ang += wave + 4.0 * sh * (1 if (f // 2) % 2 else -1)
        d = char.d2(ang)
        tip = base + d * P["arm_len"]
        pen.line_open([base, base + d * P["arm_len"] * 0.5 + char.d2(ang + 90) * 0.04, tip], lw=2.6, taper=(0.9, 0.35), color=twig)
        for k, da in ((0.62, 38.0), (0.78, -34.0)):
            q = base + d * P["arm_len"] * k
            pen.line_open([q, q + char.d2(ang + da) * 0.26], lw=1.7, taper=(0.9, 0.2), color=twig)

    arm(1, st["wave_r"])
    arm(-1, st["wave_l"])
    body = gk.ellipse(bc[0], bc[1] - 0.25 * sq, P["body_rx"] * (1 + 0.25 * sq), P["body_ry"] * (1 - 0.3 * sq), n=56)
    pen.shape(B(body), C["snow"], shade_w=0.2, round_=True, flat=0.35)
    for by in (1.16, 0.74):
        pen.shape(B(gk.ellipse(-0.20, by, 0.075, n=14)), C["coal"], shade=False, lw=0.7)
    head = gk.ellipse(hc[0], P["head_c"][1], P["head_r"], n=48)
    head_pts = Hd(head)
    pen.shape(head_pts, C["snow"], shade_w=0.2, round_=True, flat=0.4)
    pen.cast(head_pts, B(body), 0.07, C["snow"])
    fx = P["face_dx"]
    # xô thiếc đội lệch
    bk = char.rot(np.array([(-0.50, 0.0), (0.50, 0.0), (0.38, 0.62), (-0.38, 0.62)]), 10.0) + (0.10, P["head_c"][1] + 0.50)
    pen.shape(Hd(bk), C["bucket"], shade_w=0.10)
    rim = char.rot(np.array([(-0.56, -0.06), (0.56, -0.06), (0.56, 0.07), (-0.56, 0.07)]), 10.0) + (0.10, P["head_c"][1] + 0.50)
    pen.shape(Hd(rim), C["bucket_rim"], shade_w=0.0, lw=0.8)
    if st["blush"] > 0.02:
        for bx in (-0.44, 0.26):
            gk.stroke(pen.d, pen.xf(Hd(gk.ellipse(fx + bx, P["mouth_y"] + 0.14, 0.13, 0.08, n=18))), material=pen.fillmat,
                      cyclic=True, fill_color=L.lit(C["blush"]), fill_opacity=0.75 * st["blush"])
    for ex in (-P["eye_dx"] - 0.05, P["eye_dx"] - 0.02):                       # mắt than
        ry = P["eye_r"] * (0.18 if st["blink"] > 0.5 else 1.0 + 0.15 * max(st["mood"], 0))
        pen.shape(Hd(gk.ellipse(fx + ex, P["eye_y"], P["eye_r"], ry, n=14)), C["coal"], shade=False, lw=0.7)
        if st["mood"] < -0.2 and st["blink"] < 0.5:                            # mày rũ khi buồn
            pen.line_open(Hd([(fx + ex - 0.11, P["eye_y"] + 0.13 + (0.05 if ex > 0 else -0.03)),
                              (fx + ex + 0.11, P["eye_y"] + 0.13 + (-0.03 if ex > 0 else 0.05))]), lw=1.3, color=char.INK)
    m = st["mood"]
    for i in range(5):                                                         # miệng: năm viên than xếp cung
        u = i / 2.0 - 1.0
        mx = fx - 0.12 + u * P["mouth_half"]
        my = P["mouth_y"] + 0.12 * m * (u * u - 0.55)
        pen.shape(Hd(gk.ellipse(mx, my, 0.045, n=10)), C["coal"], shade=False, lw=0.6)
    nb = np.array(P["nose_base"])
    nose = [nb + (0.0, 0.085), nb + (-P["nose_len"], -0.04 + 0.03 * m), nb + (0.0, -0.085)]
    pen.shape(Hd(nose), C["carrot"], shade_w=0.05, lw=0.9)
    if st["scarf"] > 0.5:                                                      # khăn của Sao
        ny = P["neck_y"]
        band = gk.smooth([(-0.66, ny + 0.16), (0.0, ny + 0.06), (0.66, ny + 0.16), (0.70, ny - 0.06), (0.0, ny - 0.20),
                          (-0.70, ny - 0.06)], closed=True, step=0.03)
        sway = -6.0 + 26.0 * st["gust"] + 5.0 * sh * (1 if (f // 2) % 2 else -1)
        k0 = np.array([-0.50, ny - 0.02])
        tail = [k0, k0 + char.d2(-100 - sway * 0.4) * 0.30, k0 + char.d2(-100 - sway * 0.4) * 0.30 + char.d2(-97 - sway) * 0.30,
                k0 + char.d2(-100 - sway * 0.4) * 0.30 + char.d2(-97 - sway) * 0.30 + char.d2(-92 - sway * 1.5) * 0.28]
        tail = np.array(tail)
        pen.shape(B(char.tube(tail, [0.12, 0.15, 0.16, 0.17])), C["scarf"], shade_w=0.07)
        e = cast.unit(tail[-1] - tail[-2])
        nrm = np.array([-e[1], e[0]])
        for o in (-0.10, 0.0, 0.10):
            a = tail[-1] + nrm * o + e * 0.10
            pen.line_open(B([a, a + e * 0.13]), lw=1.5, taper=(0.9, 0.2), color=L.lit(C["scarf"]))
        mid = (tail[2] + tail[3]) / 2
        pen.line_open(B([mid - nrm * 0.14, mid + nrm * 0.14]), lw=2.0, taper=(0.9, 0.9), color=L.lit(C["scarf2"]))
        pen.shape(B(band), C["scarf"], shade_w=0.10)         # khăn quấn ngoài cổ: chỉ có dải bóng ở mép khuất của nó
        for sx in (-0.30, 0.12, 0.44):
            pen.line_open(B([(sx, ny + 0.10 - 0.05 * (1 - abs(sx))), (sx + 0.02, ny - 0.13 - 0.05 * (1 - abs(sx)))]), lw=2.0,
                          taper=(0.9, 0.9), color=L.lit(C["scarf2"]))
        pen.shape(B(gk.ellipse(k0[0], k0[1] + 0.02, 0.15, 0.14, n=18)), C["scarf"], shade_w=0.05)
    if sh > 0.4 and (f // 3) % 2 == 0:                                         # vạch run hai bên
        for side in (-1, 1):
            for k in range(2):
                x0 = side * (1.12 + 0.14 * k)
                y0 = 1.9 - 0.9 * k + 0.1 * rng.random()
                pen.line_open(B([(x0, y0 + 0.16), (x0 + side * 0.05, y0), (x0, y0 - 0.16)]), lw=1.2, color="#c9d5f7")


def draw_lamp(d, dg, x, y, mat, ink):
    """Cột đèn đường có chụp tuyết, chân ở (x, y). d: nét vẽ thân đèn; dg: nét vẽ bóng đèn (lớp có quầng sáng)."""
    def part(pts, col, d_=None):
        gk.stroke(d_ or d, pts, material=mat, cyclic=True, fill_color=col)
        gk.stroke(d_ or d, gk.resample(pts, 0.05, closed=True), radius=0.02, material=ink, cyclic=True, color="#1b2148")

    gk.stroke(d, gk.ellipse(x, y, 0.55, 0.11, n=24), material=mat, cyclic=True, fill_color="#8f9fd6")
    part([(x - 0.20, y), (x + 0.20, y), (x + 0.12, y + 0.5), (x - 0.12, y + 0.5)], "#2f3763")
    part(gk.rect(x - 0.08, y + 0.5, x + 0.08, y + 5.5), "#2f3763")
    part([(x - 0.34, y + 5.5), (x + 0.34, y + 5.5), (x + 0.24, y + 5.68), (x - 0.24, y + 5.68)], "#2f3763")
    part([(x - 0.26, y + 5.68), (x + 0.26, y + 5.68), (x + 0.36, y + 6.42), (x - 0.36, y + 6.42)], "#ffe2a0", dg)
    part([(x - 0.46, y + 6.42), (x + 0.46, y + 6.42), (x + 0.10, y + 6.80), (x - 0.10, y + 6.80)], "#2f3763")
    gk.stroke(d, gk.smooth([(x - 0.48, y + 6.44), (x - 0.20, y + 6.74), (x, y + 6.86), (x + 0.20, y + 6.74), (x + 0.48, y + 6.44),
                            (x, y + 6.56)], closed=True, step=0.03), material=mat, cyclic=True, fill_color="#eef3ff")


def draw_ribbon(pen, pts, pal):
    """Chiếc khăn cầm trong tay: dải mềm có sọc và tua, rồi ngón cái đè lên chỗ nắm."""
    L = pen.light
    pts = np.asarray(pts, float)
    pen.shape(char.tube(pts, [0.10, 0.13, 0.14, 0.15, 0.15, 0.16, 0.17]), pal["scarf"], shade_w=0.08)
    for i in (2, 4):
        e = cast.unit(pts[i + 1] - pts[i - 1])
        nrm = np.array([-e[1], e[0]])
        pen.line_open([pts[i] - nrm * 0.13, pts[i] + nrm * 0.13], lw=2.0, taper=(0.9, 0.9), color=L.lit(pal["scarf2"]))
    e = cast.unit(pts[-1] - pts[-2])
    nrm = np.array([-e[1], e[0]])
    for o in (-0.10, 0.0, 0.10):
        a = pts[-1] + nrm * o + e * 0.10
        pen.line_open([a, a + e * 0.13], lw=1.5, taper=(0.9, 0.2), color=L.lit(pal["scarf"]))
    pen.shape(gk.ellipse(pts[0][0] + 0.02, pts[0][1] + 0.01, 0.12, 0.10, n=20), pal["mitt"], shade_w=0.0, lw=0.8)


def gift_state(**kw):
    st = dict(open=0.0, glow=0.0, wiggle=0.0)
    st.update(kw)
    return st


def draw_gift(pen, st):
    """Hộp quà ở gốc toạ độ của bút. Trả về điểm giữa miệng hộp (toạ độ của bút) để phim đặt hiệu ứng ánh sáng."""
    P, C = GIFT["proportions"], GIFT["palette"]
    L = pen.light
    w, h, lw_, lh, rb = P["half_w"], P["height"], P["lid_half_w"], P["lid_h"], P["ribbon_half_w"]
    W = lambda pts: char.rot(np.asarray(pts, float), st["wiggle"])
    if st["open"] > 0.02:                                      # lòng hộp sáng
        pen.fill(W([(-w * 0.9, h - 0.02), (w * 0.9, h - 0.02), (w * 0.8, h + 0.07), (-w * 0.8, h + 0.07)]),
                 char._hex(char._rgb(L.lit(C["inside"])) * (0.75 + 0.25 * st["glow"])))
    box = gk.rect(-w, 0.0, w, h)
    pen.shape(W(box), C["box"], shade_w=0.10)
    pen.shape(W(gk.rect(-rb, 0.0, rb, h)), C["ribbon"], shade_w=0.0, lw=0.8)
    o = st["open"]
    piv = np.array([w, h])                                     # nắp bật lên và ngả về bên phải hình
    o1, o2 = min(o, 1.0), min(max(o - 1.0, 0.0), 1.0)          # 0..1 bật lên; 1..2 rơi xuống nằm trên tuyết bên phải hộp
    off = np.array([0.10 * o1 + 1.08 * o2, 0.55 * o1 - (0.55 + h - 0.05) * o2 + 0.30 * np.sin(np.pi * o2)])
    lid_xf = lambda pts: W(char.rot(np.asarray(pts, float) - piv, -28.0 * o1 + 22.0 * o2) + piv + off)
    lid = gk.rect(-lw_, h - 0.03, lw_, h - 0.03 + lh)
    if o < 0.02:
        pen.cast(lid_xf(lid), W(box), 0.05, C["box"])
    pen.shape(lid_xf(lid), C["lid"], shade_w=0.06)
    pen.shape(lid_xf(gk.rect(-rb, h - 0.03, rb, h - 0.03 + lh)), C["ribbon"], shade_w=0.0, lw=0.8)
    top = h - 0.03 + lh
    for sgn in (-1, 1):                                        # nơ hai cánh
        loop = char.rot(gk.ellipse(sgn * P["bow_r"], 0.0, P["bow_r"], P["bow_r"] * 0.62, n=24), sgn * 24.0) + np.array([0.0, top + 0.09])
        pen.shape(lid_xf(loop), C["ribbon"], shade_w=0.04, lw=0.9)
    pen.shape(lid_xf(gk.ellipse(0.0, top + 0.07, 0.07, n=16)), C["ribbon"], shade_w=0.0, lw=0.9)
    return W([(0.0, h + 0.05)])[0]


if __name__ == "__main__":
    for p in sorted((cast.CAST / "props").glob("*.json")):
        r = cast.read("props", p.stem)
        print(f"{r['id']}: {r['name']}\n    {r['summary']}")
