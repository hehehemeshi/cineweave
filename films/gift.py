"""Phim ngắn "Món quà Giáng Sinh" (30 giây, 9:16, có nhạc): Sao thấy một hộp quà dưới cột đèn, mở ra, và bộ áo khoác đỏ
biến thành bộ yêu tinh Giáng Sinh; cô nhảy theo điệp khúc Jingle Bells.

Nhịp: 1 phách = 10 khung (144 phách/phút), 1 ô nhịp = 40 khung. Nhạc ở music.jingle_bells:
    ô 1-8  (khung 1-320)    hộp nhạc nhẹ; biến hình ở khung 300 (2 phách trước ô 9)
    ô 9-16 (khung 321-640)  điệp khúc: nhảy, mỗi phách một nhịp nhún
    ô 17-18 (khung 641-720) hợp âm kết: tạo dáng, vẫy chào
Trang phục: "winter" trước khung 300, "elf" từ khung 300 (đổi ngay đỉnh chớp sáng). Kịch bản: gift_script.md.

    python gift.py all --draft      (hoặc: python film.py gift all --draft)
"""
import math
import sys

import numpy as np

from cineweave.animation.character import acting
from cineweave.animation.character import cast
from cineweave.animation.film import film
from cineweave.animation.core import gpkit as gk
from cineweave.animation.motion import motion
from cineweave.animation.audio import music
from cineweave.animation.stage import props
from cineweave.animation.stage import sets
from cineweave.animation.character.acting import bump, mix_arm, ramp, sparkle_points

NAME = "gift"
TITLE = "MÓN QUÀ GIÁNG SINH"
FPS = 24
BEAT, BAR = 10, 40
SHOTS = [("s1", 1, 80), ("s2", 81, 160), ("s3", 161, 240), ("s4", 241, 280), ("s5", 281, 320), ("s6", 321, 400),
         ("s7", 401, 560), ("s8", 561, 640), ("s9", 641, 720)]
END = SHOTS[-1][2]
SWAP = 300                                 # khung đổi trang phục
LAMP = (5.0, 0.45)
GIFT_X, GIFT_Y = 3.25, -0.12               # hộp quà đứng hơi gần máy quay hơn Sao
SAO_X = 2.15                               # chỗ Sao đứng cạnh hộp quà
SET = sets.load("winter_night", lamp=LAMP)
_s = motion._smooth

TEXTS = [("The Christmas Gift", 10, 72, 0.31, 84, 0.5), ("Merry Christmas", 664, 720, 0.16, 66, 0.37)]
BOARD = [(50, "1 · Toàn cảnh (3,3 s)", "Đêm Giáng Sinh. Sao đi về\ntrong tuyết."),
         (150, "2 · Trung cảnh (3,3 s)", "Cô đứng sững: dưới cột đèn\ncó một hộp quà."),
         (236, "3 · Hai nhân vật (3,3 s)", "Sao lại gần, cúi xuống\nchạm vào chiếc nơ."),
         (268, "4 · Cận hộp quà (1,7 s)", "Nắp bật lên,\nánh sáng tràn ra."),
         (296, "5a · Biến hình (1,7 s)", "Ánh sáng xoáy quanh Sao..."),
         (316, "5b · Bộ đồ mới", "...và bộ áo khoác biến thành\nbộ yêu tinh Giáng Sinh."),
         (352, "6a · Ngắm mình (3,3 s)", "Sao nhìn tay áo, nhìn giày."),
         (378, "6b · Reo mừng", "Rồi nhảy lên reo."),
         (424, "7a · Nhảy (6,7 s)", "Điệp khúc: lắc lư, tay đưa\nlên xuống theo phách."),
         (464, "7b · Bật nhảy", "Hai cú bật nhảy,\nhai tay giơ cao."),
         (596, "8 · Cận (3,3 s)", "Vỗ tay theo nhịp,\nchuông trên mũ đung đưa."),
         (700, "9 · Kết (3,3 s)", "Tạo dáng, vẫy chào.\nChữ: Merry Christmas.")]

DOWN_F, DOWN_N = (-70.0, -95.0), (-110.0, -80.0)          # hai tay buông (nhìn thẳng)
UP_F, UP_N = (38.0, 58.0), (142.0, 122.0)                 # hai tay giơ chữ V
OUT_F, OUT_N = (-28.0, -18.0), (-152.0, -162.0)           # hai tay dang ngang, hơi chúc xuống


def shot_at(f):
    return film.shot_at(SHOTS, f)


def audio(path):
    return music.jingle_bells(path, FPS, BEAT)


def reach_bent(ch, kw, key, target):
    """Góc tay để cổ tay tới target, luôn chọn nghiệm khuỷu gập đúng chiều (khuỷu chĩa ra ngoài, không lật qua lại)."""
    P = ch.P
    s_ = ch.skeleton(ch.pose(kw))["limbs"][key]["shoulder"]
    v = np.asarray(target, float) - np.array([kw.get("x", 0.0), kw.get("y", 0.0)]) - s_      # bộ xương ở toạ độ riêng của nhân vật
    l1, l2 = P["upper_arm"], P["forearm"]
    d = float(np.clip(np.linalg.norm(v), abs(l1 - l2) + 1e-3, (l1 + l2) * 0.999))
    base = math.degrees(math.atan2(v[1], v[0]))
    a = math.degrees(math.acos((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))
    b = math.degrees(math.acos((l1 * l1 + l2 * l2 - d * d) / (2 * l1 * l2)))
    sg = 1.0 if key == "f" else -1.0                       # khuỷu nằm phía ngoài thân: tay phải hình lệch ngược chiều kim đồng hồ
    a0 = base + sg * a - kw.get("lean", 0.0)
    return a0, a0 - sg * (180.0 - b)


def jump(t, t0, dur=20, height=0.55):
    """Một cú bật nhảy bắt đầu ở t0: (độ cao, độ nhún). Nhún lấy đà 1/4 đầu, bay 1/2 giữa, tiếp đất và lắng 1/4 cuối."""
    u = (t - t0) / float(dur)
    if not 0 <= u <= 1.15:
        return 0.0, 0.0
    air = 4 * (u - 0.25) / 0.5 * (1 - (u - 0.25) / 0.5) if 0.25 < u < 0.75 else 0.0
    crouch = 0.13 * bump(u / 0.3) * (u < 0.3) + 0.12 * bump((u - 0.72) / 0.43) * (u >= 0.72)
    return height * air, crouch


def tracks():
    """{khung: (dáng, tên trang phục)} và dấu chân. Hai đoạn: A mặc áo khoác (đi tới, cúi mở quà), B mặc bộ yêu tinh (nhảy)."""
    win, elf = cast.load("sao", "winter"), cast.load("sao", "elf")
    F = lambda name, **kw: acting.face(win, name, **kw)
    happy, laugh, awe, worried = F("happy"), F("laugh"), F("awe"), F("worried")
    curious = F("awe", smile=0.3, mouth=0.2, eye_wide=0.6)
    out = {}

    # ---- đoạn A (khung 1..299): đi vào, dừng lại vì thấy hộp quà, lại gần, cúi xuống chạm nơ, giật mình vì ánh sáng
    pre, n = 48, SWAP - 1
    walk = lambda t: (1 - ramp(t, 112, 126)) + ramp(t, 166, 176) * (1 - ramp(t, 194, 208))
    kws, infos = motion.travel(pre + n, lambda f: (0.0, walk(f - pre)))
    dx = SAO_X - kws[-1]["x"]
    for i, kw in enumerate(kws):
        t = i - pre + 1                                             # t = số khung phim
        kw["x"] += dx
        kw["near_mid"] = 1.0
        pop = ramp(t, 133, 138) * (1 - ramp(t, 160, 170))           # sững người: bật thẳng, hai tay co lên ngực
        kw["crouch"] += 0.07 * bump((t - 127) / 9)
        kw["lean"] += -3.5 * pop
        kw["head_tilt"] += 4.0 * bump((t - 127) / 8) - 3.0 * pop
        if pop > 0:
            kw["arm_n"] = mix_arm(kw["arm_n"], acting.reach(win, kw, "n", (kw["x"] + 0.42, 2.05)), pop)
            kw["arm_f"] = mix_arm(kw["arm_f"], acting.reach(win, kw, "f", (kw["x"] + 0.62, 2.18)), pop)
        bend = ramp(t, 208, 224) * (1 - ramp(t, 262, 270))          # cúi xuống hộp quà, rồi bật dậy khi ánh sáng tràn ra
        back = ramp(t, 260, 267)
        kw["lean"] += -13.0 * bend + 5.0 * back * (1 - ramp(t, 284, 294))
        kw["crouch"] += 0.20 * bend
        kw["head_tilt"] += -3.0 * bend
        kw["pitch"] = -0.45 * bend
        kw["gaze"] = (0.5 + 0.4 * ramp(t, 133, 138), 0.3 - 0.9 * ramp(t, 133, 138) + 0.9 * back)
        touch = ramp(t, 216, 232) * (1 - ramp(t, 258, 264))         # bàn tay gần đưa tới chiếc nơ
        if touch > 0:
            kw["arm_n"] = mix_arm(kw["arm_n"], acting.reach(win, kw, "n", (GIFT_X - 0.22, GIFT_Y + 1.12)), touch)
            kw["arm_f"] = mix_arm(kw["arm_f"], acting.reach(win, kw, "f", (kw["x"] + 0.62, 2.0)), touch * 0.8)
        if back > 0:                                                # hai tay giật về, mở ra hai bên
            kw["arm_n"] = mix_arm(kw["arm_n"], (-150.0, 160.0), back)
            kw["arm_f"] = mix_arm(kw["arm_f"], (-30.0, 30.0), back)
    faces = acting.face_track([(0, 0, happy), (133, 3, awe), (156, 8, curious), (228, 6, happy), (258, 3, awe)],
                              blinks=(60, 128, 200, 250))
    poses = motion.soften(win, [win.pose(kw, **faces(i - pre + 1)) for i, kw in enumerate(kws)])
    prints = acting.footprints(poses, infos, 1, pre)
    for t in range(1, SWAP):
        out[t] = (poses[pre + t - 1], "winter")

    # ---- đoạn B (khung 300..720): nhìn thẳng, bộ yêu tinh; mọi động tác đặt theo phách (10 khung)
    kws = []
    for f in range(SWAP, END + 1):
        kw = dict(x=SAO_X, y=0.0, turn=0.0, knees=None, crouch=0.0, lean=0.0, hip_shift=0.0, shoulder_tilt=0.0, head_tilt=0.0,
                  arm_f=DOWN_F, arm_n=DOWN_N, foot_f=(0.0, 0.0, 0.0), foot_n=(0.0, 0.0, 0.0), gaze=(0.0, 0.0), pitch=0.0,
                  far_mid=1.0, near_mid=1.0)                        # nhìn thẳng: hai tay cùng một lớp, trước thân và sau đầu
        name, t, _ = shot_at(f)
        kw["x"] = SAO_X - 0.32 * ramp(f, 371, 383)                  # cú nhảy reo đáp lùi ra xa hộp quà, lấy chỗ để nhảy
        if name == "s5":                                            # vừa biến hình: đứng ngây, hai tay hơi dang
            kw["arm_f"], kw["arm_n"] = mix_arm(DOWN_F, OUT_F, 0.6), mix_arm(DOWN_N, OUT_N, 0.6)
        elif name == "s6":                                          # ngắm tay áo trái, tay áo phải, nhấc chân xem giày; rồi nhảy lên reo
            a = ramp(t, 0, 6) * (1 - ramp(t, 16, 22))               # tay bên trái hình đưa lên ngắm
            b = ramp(t, 16, 22) * (1 - ramp(t, 30, 36))             # tay bên phải hình
            c = ramp(t, 28, 34) * (1 - ramp(t, 40, 46))             # nhấc chân xem giày
            kw["arm_n"] = mix_arm(mix_arm(DOWN_N, OUT_N, 0.6), (-168.0, 148.0), a)   # tay duỗi ra bên, bàn tay ngang vai: ngắm tay áo
            kw["arm_f"] = mix_arm(mix_arm(DOWN_F, OUT_F, 0.6), (-12.0, 32.0), b)
            kw["head_tilt"] = 7.0 * a - 7.0 * b
            kw["gaze"] = (-0.8 * a + 0.8 * b - 0.5 * c, 0.2 * (a + b) - 0.9 * c)
            kw["pitch"] = -0.5 * c
            kw["foot_n"] = (-0.14 * c, 0.26 * c, -18.0 * c)          # nhấc chân phía xa hộp quà
            kw["hip_shift"] = 0.07 * c
            kw["lean"] = -3.0 * c
            y, cr = jump(t, 44, 24, 0.7)
            up = ramp(t, 48, 56) * (1 - ramp(t, 68, 78))
            kw["y"], kw["crouch"] = y, cr
            kw["arm_f"], kw["arm_n"] = mix_arm(kw["arm_f"], UP_F, up), mix_arm(kw["arm_n"], UP_N, up)
            air = y / 0.7
            kw["foot_n"] = (kw["foot_n"][0], kw["foot_n"][1], kw["foot_n"][2] + 24.0 * air)
            kw["foot_f"] = (0.0, 0.0, 24.0 * air)
        elif name == "s7":                                          # điệp khúc: 4 ô nhịp, mỗi ô một kiểu
            bar, tb = divmod(t, BAR)
            ph = tb / float(BEAT)                                   # phách trong ô, 0..4
            dip = 0.05 * (1 + math.cos(2 * math.pi * ph))           # nhún xuống đúng phách
            sway = math.sin(math.pi * ph)                           # sang một bên mỗi hai phách
            if bar in (0, 2):                                       # lắc lư, hai tay thay nhau đưa lên
                k = 1.0 if bar == 0 else -1.0
                kw["crouch"] = dip
                kw["hip_shift"] = 0.09 * sway * k
                kw["lean"] = -3.5 * sway * k
                kw["shoulder_tilt"] = 5.0 * sway * k
                kw["head_tilt"] = 7.0 * sway * k
                w = 0.5 + 0.5 * sway * k
                kw["arm_f"] = mix_arm((-40.0, 40.0), UP_F, w)
                kw["arm_n"] = mix_arm((-140.0, 140.0), UP_N, 1 - w)
                tap = max(0.0, -sway * k)                           # gõ gót chân phía nhẹ
                kw["foot_f" if k > 0 else "foot_n"] = (0.0, 0.10 * tap, -14.0 * tap)
            else:                                                   # hai cú bật nhảy, mỗi cú hai phách
                y0, c0 = jump(tb, 0, 20, 0.55)
                y1, c1 = jump(tb, 20, 20, 0.55)
                kw["y"], kw["crouch"] = y0 + y1, c0 + c1
                air = (y0 + y1) / 0.55
                kw["arm_f"], kw["arm_n"] = mix_arm((-40.0, 40.0), UP_F, 0.35 + 0.65 * air), mix_arm((-140.0, 140.0), UP_N, 0.35 + 0.65 * air)
                kw["foot_f"], kw["foot_n"] = (0.06 * air, 0.0, 26.0 * air), (-0.06 * air, 0.0, 26.0 * air)
                kw["head_tilt"] = (5.0 if tb < 20 else -5.0) * air
        elif name == "s8":                                          # cận: vỗ tay trước ngực theo phách, đầu nghiêng qua lại
            ph = t / float(BEAT)
            clap = 0.5 + 0.5 * math.cos(2 * math.pi * ph)           # 1 = hai tay chạm nhau đúng phách
            kw["crouch"] = 0.04 * clap
            kw["head_tilt"] = 6.0 * math.sin(math.pi * ph)
            kw["shoulder_tilt"] = 3.0 * math.sin(math.pi * ph)
            sep = 0.13 + 0.24 * (1 - clap)
            kw["arm_f"] = reach_bent(elf, kw, "f", (kw["x"] + sep, 1.9))
            kw["arm_n"] = reach_bent(elf, kw, "n", (kw["x"] - sep, 1.9))
            kw["front"], kw["far_mid"], kw["near_mid"] = 1.0, 0.0, 0.0  # hai tay trước ngực, trên cổ áo
        else:                                                       # kết: nhún, bật nhẹ, hai tay giơ cao; tay phải hình vẫy
            y, cr = jump(t, 0, 20, 0.35)
            up = ramp(t, 4, 14)
            wave = ramp(t, 26, 34)
            kw["y"], kw["crouch"] = y, cr + 0.03 * (1 - math.cos(2 * math.pi * t / 20.0)) * ramp(t, 24, 30)
            kw["arm_n"] = mix_arm(DOWN_N, UP_N, up * (1 - 0.75 * wave))
            wv = 14.0 * math.sin(2 * math.pi * (t - 30) / 10.0) * wave
            kw["arm_f"] = mix_arm(DOWN_F, (UP_F[0] - 6.0 + 0.4 * wv, UP_F[1] + wv), up)
            kw["head_tilt"] = 4.0 * wave
            kw["hip_shift"] = -0.05 * wave
        kws.append(kw)
    for i0, i1 in ((0, 561 - SWAP), (561 - SWAP, 641 - SWAP), (641 - SWAP, len(kws))):   # mỗi đoạn giữa hai lần cắt cảnh
        for key in ("arm_f", "arm_n"):                              # làm mượt góc tay qua 5 khung: không giật ở chỗ nối động tác
            a = np.unwrap(np.radians([kw[key] for kw in kws[i0:i1]]), axis=0)
            pad = np.concatenate([a[:1]] * 2 + [a] + [a[-1:]] * 2)
            sm = sum(pad[i:i + len(a)] * w for i, w in enumerate((0.1, 0.2, 0.4, 0.2, 0.1)))
            for kw, v in zip(kws[i0:i1], np.degrees(sm)):
                kw[key] = (float(v[0]), float(v[1]))
    faces = acting.face_track([(0, 0, awe), (24, 6, curious), (64, 4, laugh), (96, 8, happy), (141, 4, laugh), (181, 6, happy),
                               (221, 4, laugh), (262, 6, happy), (300, 4, laugh), (345, 6, happy), (370, 6, laugh)],
                              blinks=(10, 90, 176, 256, 330, 392))
    poses = motion.soften(elf, [elf.pose(kw, **faces(i)) for i, kw in enumerate(kws)])
    for i, p in enumerate(poses):
        out[SWAP + i] = (p, "elf")
    return out, prints


def gift_state(f):
    """Hộp quà: lấp lánh gọi mời, lắc nhẹ khi sắp mở, bật nắp ở khung 254, sáng nhất lúc biến hình rồi dịu dần."""
    op = ramp(f, 254, 262) + ramp(f, 264, 280)
    glow = ramp(f, 254, 264) * (1.0 - 0.55 * ramp(f, 304, 340))
    wig = 5.0 * math.sin(2 * math.pi * f / 6.0) * ramp(f, 236, 244) * (1 - ramp(f, 250, 254))
    return props.gift_state(open=op, glow=glow, wiggle=wig)


def camera_plan(sao):
    def frame(w, gv):
        hgt = w * 16.0 / 9.0
        return (0.5 - gv) * hgt, hgt

    xs = [sao[f][0]["x"] for f in range(81, 161)]
    k = 12
    pad = [xs[0] - motion.speed("walk") * i for i in range(k, 0, -1)] + xs + [xs[-1]] * k
    sm = np.convolve(pad, np.ones(2 * k + 1) / (2 * k + 1), mode="valid")
    cams = {}
    for f in range(1, END + 1):
        name, t, n = shot_at(f)
        u = t / (n - 1.0)
        if name == "s1":                                  # toàn cảnh, máy trôi theo hướng đi
            cy, h = frame(11.0, 0.30)
            cx = sao[1][0]["x"] + 2.6 + 1.6 * u
        elif name == "s2":                                # trung cảnh đi theo; tiến nhẹ lúc sững người
            w = 7.0 - 0.6 * ramp(t, 52, 76)
            cy, h = frame(w, 0.27)
            cx = sm[t] + 0.9
        elif name == "s3":                                # Sao và hộp quà
            cy, h = frame(8.4 - 0.6 * _s(u), 0.28)
            cx = 2.6
        elif name == "s4":                                # cận hộp quà, Sao cúi bên cạnh
            cy, h = frame(4.8 - 0.3 * _s(u), 0.26)
            cx = GIFT_X - 0.55
        elif name == "s5":                                # biến hình
            cy, h = frame(6.6 - 0.5 * ramp(t, 0, 20), 0.26)
            cx = SAO_X + 0.25
        elif name == "s6":
            cy, h = frame(6.8, 0.27)
            cx = SAO_X + 0.3
        elif name == "s7":                                # nhảy: rộng hơn để thấy cả cú bật, tiến chậm
            cy, h = frame(8.4 - 0.8 * _s(u), 0.28)
            cx = SAO_X + 0.2
        elif name == "s8":                                # cận mặt và tay
            h = 3.1 * 16.0 / 9.0
            cx, cy = SAO_X - 0.27, 3.15
        else:                                             # kết: lùi ra toàn cảnh
            cy, h = frame(8.0 + 1.6 * _s(u), 0.29)
            cx = SAO_X + 0.3
        cams[f] = (cx, cy, h)
    return cams


def draw_fx(st, f, sao_p):
    """Hiệu ứng: tia sáng và bụi sáng từ hộp quà, vòng xoáy quanh Sao, chớp sáng lúc đổi đồ, lấp lánh theo nhịp."""
    mat = st.mat
    glowing = dict(color="#ffe9a8", size=0.35, opacity=0.85, samples=8)
    front = st.extra("sparkfront", -0.8, glow=glowing)
    flash = st.extra("flash", -1.0, glow=dict(color="#fff3c4", size=0.8, opacity=0.9, samples=10))
    gs = gift_state(f)
    mouth = np.array([GIFT_X, GIFT_Y + props.GIFT["proportions"]["height"] + 0.05])
    star = lambda d, c, r, rot_=0.0, col="#fff3c4", op=1.0: gk.stroke(d, sparkle_points(c, r, rot_deg=rot_), material=mat,
                                                                      cyclic=True, fill_color=col, fill_opacity=op)
    if f < 250 and f > 120:                               # hộp quà lấp lánh gọi mời
        for i, (ox, oy, per) in enumerate(((-0.42, 1.05, 34), (0.48, 0.80, 46), (0.05, 1.35, 40))):
            u = ((f + 13 * i) % per) / 14.0
            if u < 1:
                star(front, (GIFT_X + ox, GIFT_Y + oy), 0.16 * bump(u), 30.0 * u)
    if gs["glow"] > 0.02:                                 # chùm sáng từ miệng hộp
        g = gs["glow"]
        for i, ang in enumerate((58.0, 70.0, 82.0, 94.0, 106.0, 118.0, 130.0)):     # tia mảnh, nhọn dần về phía xa
            ln = (1.3 + 0.5 * math.sin(f * 0.21 + i * 1.7)) * g * (1.5 if f < SWAP + 6 else 1.0)
            d0 = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
            nrm = np.array([-d0[1], d0[0]])
            ray = [mouth - nrm * 0.045, mouth + nrm * 0.045, mouth + d0 * ln]
            gk.stroke(st.fx, ray, material=mat, cyclic=True, fill_color="#fff3c4", fill_opacity=0.55 * g)
        gk.stroke(st.fx, gk.ellipse(mouth[0], mouth[1] + 0.05, 0.50, 0.20, n=24), material=mat, cyclic=True, fill_color="#fff8dc",
                  fill_opacity=0.8 * g)
        for i in range(9):                                # bụi sáng bay lên
            u = ((f * 0.035 + i / 9.0) % 1.0)
            c = mouth + np.array([0.55 * math.sin(i * 2.4 + u * 3.0) * (0.3 + u), 0.2 + 2.4 * u])
            star(st.fx if i % 2 else front, c, (0.07 + 0.05 * (i % 3)) * bump(u) * g, 40.0 * u)
    sw = ramp(f, 272, 292) * (1 - ramp(f, 302, 322))      # vòng xoáy lấp lánh quanh Sao
    if sw > 0.02 and sao_p is not None:
        cx_ = sao_p["x"]
        for i in range(16):
            th = 2 * math.pi * (i / 16.0) * 2 + 0.42 * f
            yy = 0.25 + ((i / 16.0 * 4.3 + 0.10 * (f - 272)) % 4.3)
            rad = 1.05 - 0.10 * math.sin(yy * 1.3)
            c = (cx_ + rad * math.cos(th), yy)
            star(front if math.sin(th) < 0 else st.fx, c, (0.10 + 0.07 * (i % 3)) * sw, 25.0 * i + 6.0 * f)
    a = ramp(f, 288, SWAP) * (1 - ramp(f, SWAP, 320))     # chớp sáng: che kín Sao đúng khung đổi đồ
    if a > 0.01 and sao_p is not None:
        c = (sao_p["x"], 2.5)
        cam = st.cam
        for k_ in (1.5, 1.42, 1.34, 1.26, 1.18, 1.11, 1.04, 0.97, 0.91, 0.85, 0.78, 0.70):       # nhiều vòng mờ dần ra ngoài: mép chớp sáng mềm
            gk.stroke(flash, gk.ellipse(c[0], c[1], 2.0 * k_ * (0.6 + 0.4 * a), 3.5 * k_ * (0.6 + 0.4 * a), n=48), material=mat, cyclic=True,
                      fill_color="#ffe08a" if k_ > 0.8 else "#fffdf2", fill_opacity=min(1.0, (0.12 if k_ > 0.8 else 1.0) * a * 1.25))
    if f > SWAP + 8:                                      # lấp lánh theo nhịp quanh Sao trong điệp khúc và đoạn kết
        beat_i, tb = divmod(f - 321, BEAT)
        if f >= 321 and beat_i % 2 == 0 and tb < 8:
            r = np.random.default_rng(beat_i)
            for _ in range(2):
                c = (SAO_X - 0.32 + r.uniform(-1.9, 1.9), r.uniform(1.2, 4.6))
                if abs(c[0] - SAO_X + 0.32) > 1.0:
                    star(st.fx, c, r.uniform(0.10, 0.18) * bump(tb / 8.0), 20.0 * tb)


def build(frames, res=(1080, 1920), samples=8, tight=False):
    frames = list(frames)
    sao, prints = tracks()
    cams = camera_plan(sao)
    if tight:
        cams = {f: (sao[f][0]["x"] + 0.3, 2.4, 5.8) for f in cams}
    st = film.Stage(SET, frames, res, samples, FPS)
    chars = {o: cast.load("sao", o) for o in ("winter", "elf")}
    for f in frames:
        st.begin(f, cams[f])
        st.footprints(prints)
        p, outfit = sao[f]
        st.actor(chars[outfit], p)
        gs = gift_state(f)
        st.prop(GIFT_X, GIFT_Y, lambda pen: props.draw_gift(pen, gs), contact=(0.0, 0.56, 0.09), light_h=0.6, layer="props_front")
        draw_fx(st, f, p)


def check():
    sao, _ = tracks()
    errs = [f"thiếu dáng ở khung {f}" for f in range(1, END + 1) if f not in sao][:3]
    for f in (SWAP - 1, SWAP):
        if sao[f][1] != ("winter" if f < SWAP else "elf"):
            errs.append(f"trang phục sai ở khung {f}")
    chars = {o: cast.load("sao", o) for o in ("winter", "elf")}
    seen = {}
    for f in range(1, END + 1):                               # lỗi tay đo trên bộ xương, mọi khung
        p, o = sao[f]
        prev = sao[f - 1][0] if f > 1 and f != SWAP and shot_at(f)[1] > 0 else None
        for m in cast.pose_issues(chars[o], p, prev):
            seen.setdefault(m.split(" độ")[0].rstrip("0123456789. "), []).append(f)
    errs += [f"{k}: {len(v)} khung, từ khung {v[0]}" for k, v in seen.items()]
    if abs(sao[SWAP - 1][0]["x"] - sao[SWAP][0]["x"]) > 1e-6:
        errs.append("Sao đổi chỗ đứng ở khung đổi đồ")
    return errs


if __name__ == "__main__":
    film.main(sys.modules[__name__], sys.argv[1:])
