"""Phim ngắn "Chiếc khăn ấm" (36 giây, 9:16): Sao gặp một người tuyết đang run và quàng cho nó chiếc khăn của mình.

File này chỉ chứa phần RIÊNG của phim: danh sách cảnh, diễn xuất của Sao và người tuyết theo khung, kế hoạch máy quay,
chữ và bảng phân cảnh. Phần dùng chung nằm ở:
    film.py    quy trình (still, board, review, render, encode, sheet, all) và sân khấu Stage
    sets.py    bối cảnh "winter_night" (nền, ánh sáng, bóng trên tuyết)      hồ sơ: memory/cast/sets/
    props.py   người tuyết, cột đèn, chiếc khăn cầm tay                      hồ sơ: memory/cast/props/
    cast.py    nhân vật Sao, trang phục, biểu cảm                            hồ sơ: memory/cast/
    motion.py  đi, chạy, khoá chân

    python short.py still 300 [--draft]     (hoặc: python film.py short still 300)
    python short.py board | render [--draft] [--range a b] | encode | sheet | all

Kịch bản: short_script.md.
"""
import math
import sys

import numpy as np

from cineweave.animation.character import cast
from cineweave.animation.core import char
from cineweave.animation.film import film
from cineweave.animation.core import gpkit as gk
from cineweave.animation.motion import motion
from cineweave.animation.stage import props
from cineweave.animation.stage import sets
from cineweave.animation.character.acting import FKEYS, bump, face_track, mix_arm, ramp, reach, sparkle_points
from cineweave.animation.stage.props import draw_ribbon, draw_snowman

NAME = "short"
TITLE = "CHIẾC KHĂN ẤM"
FPS = 24
SHOTS = [("s1", 1, 108), ("s2", 109, 216), ("s3", 217, 276), ("s4", 277, 360), ("s5", 361, 420), ("s6", 421, 540),
         ("s7", 541, 612), ("s8", 613, 744), ("s9", 745, 864)]
END = SHOTS[-1][2]
SNOW_X, SNOW_Y = 3.3, 0.10            # người tuyết
LAMP_X, LAMP_Y = 5.0, 0.45            # cột đèn, đứng lùi sau người tuyết
SAO_X = 1.55                          # chỗ Sao đứng cạnh người tuyết
WALK_V = motion.speed("walk")
PROP = props.SNOWMAN
_s = motion._smooth

SET = sets.load("winter_night", lamp=(LAMP_X, LAMP_Y))
SceneLight = SET.light                # ánh sáng tại một chỗ: SceneLight(x, y)
shadow_on_snow = SET.shadow_on_snow


def ground_y(f):
    """Sao đứng trên vạch y = 0; ở cảnh 8 cô bước chéo ra phía máy quay để chạy vòng trước mặt người tuyết."""
    name, t, _ = shot_at(f)
    return -0.42 * ramp(t, 42, 60) if name == "s8" else 0.0


def shot_at(f):
    return film.shot_at(SHOTS, f)



# ------------------------------------------------------------------ diễn xuất của Sao
SCARF_OFF = 361 + 36                  # khung Sao kéo khăn ra khỏi cổ: từ đây cô mặc bộ không khăn
CHEST_N, CHEST_F = (0.42, 2.05), (0.62, 2.18)      # hai bàn tay chụm trước ngực (so với chỗ đứng), nhìn 3/4
NECK_GRIP = (0.38, 2.36)                           # bàn tay nắm vòng khăn ở trước cổ


def sao_tracks():
    """Mọi dáng của Sao theo khung: {khung: (dáng đã có phần mềm bám theo, tên trang phục)}, và danh sách dấu chân.

    Quy ước tay ở góc nhìn 3/4 (quay mặt sang phải hình): tay xa luôn vẽ SAU thân, chỉ ló ra ngoài mép thân; tay gần
    vẽ trước thân nhưng sau đầu (near_mid), trừ lúc bàn tay cầm khăn trước cổ. Dáng tay đặt bằng điểm đích của bàn
    tay, khuỷu chúc xuống; tay giơ cao thì dang ra ngoài để bàn tay nằm ngoài vành tóc."""
    ch = cast.load("sao", "winter")
    E = ch.emotions["presets"]

    def face(name, **kw):
        d = {k: float(E[name][k]) for k in FKEYS}
        d.update(kw)
        return d

    happy, worried, laugh = face("happy"), face("worried"), face("laugh")
    oh = face("awe", smile=0.25, mouth=0.36)
    kind = face("determined", eyes=1.0, mouth=0.12, smile=0.8, brow=0.25, brow_tilt=-0.25, blush=1.1)
    out, prints = {}, []

    def emit(name, kws, infos, faces, pre, outfit="winter", post=None):
        start = dict((s[0], s[1]) for s in SHOTS)[name]
        poses = motion.soften(ch, [ch.pose(kw, **faces(i - pre)) for i, kw in enumerate(kws)])
        for key, side in (("n", -1), ("f", 1)):            # dấu chân: chỗ mỗi bàn chân đặt xuống
            was = True
            for i, (p, info) in enumerate(zip(poses, infos)):
                on = info["stance_" + key]
                if on and not was and info["v"] > 0.01:
                    fr = start + max(i - pre, 0)
                    prints.append((fr, p["x"] + p["foot_" + key][0] + side * 0.076, ground_y(fr)))
                was = on
        for i in range(pre, len(poses)):
            t, p = i - pre, poses[i]
            if post:
                p = post(t, p)
            out[start + t] = (p, outfit(t) if callable(outfit) else outfit)
        return poses[-1]

    def shifted(kws, x_at, index):
        dx = x_at - kws[index]["x"]
        for kw in kws:
            kw["x"] += dx
        return kws

    def hand(kw, key, dx, dy, bend="down"):
        return reach(ch, kw, key, (kw["x"] + dx, kw.get("y", 0.0) + dy), bend)

    def look_down(kw, w):
        kw["head_tilt"] += -3.0 * w
        kw["pitch"] = -0.45 * w
        kw["gaze"] = (0.8, -0.3 - 0.5 * w)

    def standing(n_, pre_=24):
        ks, inf = motion.travel(pre_ + n_, lambda f: (0.0, 0.0))
        shifted(ks, SAO_X, 0)
        return ks, inf, pre_

    # ---- cảnh 1: đi vào khung, vui vẻ
    pre, n = 48, 108
    kws, infos = motion.travel(pre + n, lambda f: (0.0, 1.0))
    shifted(kws, -11.0, pre)
    for kw in kws:
        kw.update(gaze=(0.3, 0.5), head_tilt=kw["head_tilt"] - 2.0, near_mid=1.0)
    end1 = emit("s1", kws, infos, face_track([(0, 0, happy)], blinks=(50,)), pre)

    # ---- cảnh 2: đi tiếp, chậm lại, đứng sững vì thấy người tuyết
    n = 108
    kws, infos = motion.travel(pre + n, lambda f: (0.0, 1.0 - ramp(f - pre, 40, 54)), phase=0.5)
    shifted(kws, end1["x"] + WALK_V, pre)
    for i, kw in enumerate(kws):
        t = i - pre
        pop = ramp(t, 63, 68)
        kw["crouch"] += 0.07 * bump((t - 57) / 9)                       # lấy đà: nhún xuống, chớp mắt
        kw["head_tilt"] += 4.0 * bump((t - 57) / 8) - 3.0 * pop
        kw["lean"] += -3.5 * pop + 1.5 * bump((t - 66) / 10)            # bật lên, vươn về phía trước, rồi lắng
        up = pop * (1 - 0.3 * ramp(t, 84, 96))
        if up > 0:                                                      # hai tay co lên trước ngực
            kw["arm_n"] = mix_arm(kw["arm_n"], hand(kw, "n", *CHEST_N), up * _s((t - 64) / 5))
            kw["arm_f"] = mix_arm(kw["arm_f"], hand(kw, "f", *CHEST_F), up)
        kw["gaze"] = (0.3 + 0.7 * pop, 0.5 - 1.0 * pop)
        kw["near_mid"] = 1.0
    emit("s2", kws, infos, face_track([(0, 0, happy), (63, 3, oh), (86, 8, worried)], blinks=(60, 84)), pre)

    # ---- cảnh 4: bước lại gần, lo lắng; bàn tay gần đưa lên nắm vòng khăn trước cổ
    n = 84
    kws, infos = motion.travel(pre + n, lambda f: (0.0, 1.0 - ramp(f - pre, 38, 52)))
    shifted(kws, SAO_X, len(kws) - 1)
    for i, kw in enumerate(kws):
        t = i - pre
        look_down(kw, ramp(t, 54, 66))
        w = ramp(t, 66, 80)
        kw["near_mid"] = 0.0 if t >= 64 else 1.0
        if w > 0:
            kw["arm_n"] = mix_arm(kw["arm_n"], hand(kw, "n", *NECK_GRIP), w)
    emit("s4", kws, infos, face_track([(0, 0, worried)], blinks=(30, 70)), pre)

    # ---- cảnh 5: cận mặt; nghĩ một nhịp, quyết định, kéo khăn khỏi cổ và chìa về phía người tuyết
    kws, infos, pre5 = standing(60)
    for i, kw in enumerate(kws):
        t = i - pre5
        look_down(kw, 1.0 - 0.6 * ramp(t, 14, 22))
        kw["pitch"] = kw["pitch"] - 0.5 * bump((t - 24) / 10)           # gật đầu
        kw["head_tilt"] += 3.0 * bump((t - 24) / 10)
        pull = ramp(t, 34, 46)
        kw["lean"] += 2.0 * bump((t - 31) / 8) - 5.0 * pull             # ngả nhẹ ra sau lấy đà rồi đưa người tới
        kw["arm_n"] = hand(kw, "n", NECK_GRIP[0] + 0.46 * pull, NECK_GRIP[1] - 0.14 * pull + 0.10 * bump(pull))
        kw["near_mid"] = 0.0
    rope = {}

    def scarf_in_hand(t, p):
        """Từ lúc khăn rời cổ: chiếc khăn là một dải mềm bị bàn tay kéo đi (mỗi đốt giữ nguyên độ dài, có quán tính)."""
        if t < SCARF_OFF - 361:
            return p
        g = np.array([p["x"], p["y"]])
        sk = ch.skeleton(p)
        h = sk["limbs"]["n"]["hand"] + g
        if not rope:
            k = sk["knot"] + g
            pts = np.array([h, g + (0.05, 2.34), g + (-0.30, 2.40), k, k + (-0.05, -0.30), k + (-0.08, -0.60), k + (-0.06, -0.88)])
            rope.update(pts=pts, prev=pts.copy(), seg=np.linalg.norm(np.diff(pts, axis=0), axis=1))
        pts, prev = rope["pts"], rope["prev"]
        new = pts + (pts - prev) * 0.55 + np.array([0.0, -0.035])
        for _ in range(3):
            new[0] = h
            for i in range(1, len(new)):
                new[i] = new[i - 1] + cast.unit(new[i] - new[i - 1]) * rope["seg"][i - 1]
        rope["prev"], rope["pts"] = pts, new
        return dict(p, ribbon=new.copy())

    emit("s5", kws, infos, face_track([(0, 0, worried), (15, 5, kind)], blinks=(13,)), pre5,
         outfit=lambda t: "winter" if t < SCARF_OFF - 361 else "winter_noscarf", post=scarf_in_hand)

    # ---- cảnh 6: thắt khăn cho người tuyết, lùi tay, chụm tay nhìn nó cười
    kws, infos, pre6 = standing(120)
    neck = np.array([SNOW_X, SNOW_Y + PROP["proportions"]["neck_y"]])
    for i, kw in enumerate(kws):
        t = i - pre6
        tie = 1.0 - ramp(t, 20, 34)                                     # 1: đang cúi thắt khăn
        kw["lean"] += -15.0 * tie + 2.5 * bump((t - 30) / 14)
        kw["crouch"] += 0.14 * tie + 0.05 * bump((t - 84) / 8)
        look_down(kw, 0.4 + 0.6 * tie)
        kw["y"] = 0.04 * bump((t - 88) / 10)                            # nhún một cái khi bật cười
        tug = 0.05 * math.sin(2 * math.pi * t / 8.0) * (1 - ramp(t, 14, 20))
        a_n = reach(ch, kw, "n", neck + (-0.90, -0.10 + tug))             # tay gần kéo đuôi khăn
        a_f = reach(ch, kw, "f", neck + (-0.64, 0.10 - tug))              # tay xa giữ nút khăn
        clasp = ramp(t, 24, 40)
        kw["arm_n"] = mix_arm(a_n, hand(kw, "n", *CHEST_N), clasp)
        kw["arm_f"] = mix_arm(a_f, hand(kw, "f", *CHEST_F), clasp)
        kw["near_mid"] = 1.0
    emit("s6", kws, infos, face_track([(0, 0, kind), (24, 6, happy), (60, 3, oh), (88, 4, laugh)], blinks=(22, 58)), pre6,
         outfit="winter_noscarf")

    # ---- cảnh 7: nhảy lên reo, hai tay dang ra ngoài
    kws, infos, pre7 = standing(72)
    for i, kw in enumerate(kws):
        t = i - pre7
        u = (t - 8) / 12.0
        air = 4 * u * (1 - u) if 0 < u < 1 else 0.0
        kw["y"] = 0.75 * air
        kw["crouch"] += 0.28 * ramp(t, 0, 6) * (1 - ramp(t, 7, 10)) + 0.24 * ramp(t, 19, 22) * (1 - ramp(t, 22, 31))
        kw["crouch"] += 0.03 * (1 - math.cos(2 * math.pi * t / 14.0)) * ramp(t, 40, 46)
        kw["lean"] += 4.0 * bump((t - 3) / 8) - 3.0 * air
        kw["head_tilt"] += 3.0 * math.sin(2 * math.pi * t / 14.0) * ramp(t, 38, 46)
        kw["foot_n"] = (0.0, 0.0, 26.0 * air)
        kw["foot_f"] = (0.0, 0.0, 30.0 * air)
        up = ramp(t, 5, 13) * (1 - ramp(t, 26, 40))
        down = bump(t / 8.0) * 0.8
        wob = 6.0 * math.sin(2 * math.pi * (t - 13) / 9.0) * ramp(t, 13, 16)       # tay rung nhẹ khi đang giơ
        kw["arm_n"] = mix_arm(mix_arm(hand(kw, "n", *CHEST_N), (-128.0, -112.0), down), (160.0 - wob, 150.0 - wob), up)
        kw["arm_f"] = mix_arm(mix_arm(hand(kw, "f", *CHEST_F), (-58.0, -70.0), down), (20.0 + wob, 30.0 + wob), up)
        kw["gaze"] = (0.6, -0.2)
        kw["near_mid"] = 1.0
    emit("s7", kws, infos, face_track([(0, 0, laugh)]), pre7, outfit="winter_noscarf")

    # ---- cảnh 8: vẫy chào người tuyết bằng tay xa, lấy đà rồi chạy về nhà
    pre8, n = 24, 132
    kws, infos = motion.travel(pre8 + n, lambda f: (ramp(f - pre8, 40, 46), ramp(f - pre8, 46, 56)))
    shifted(kws, SAO_X, 0)
    for i, kw in enumerate(kws):
        t = i - pre8
        w = ramp(t, 2, 10) * (1 - ramp(t, 32, 42))
        wave = (4.0 + 6.0 * bump((t - 6) / 8), 36.0 + 18.0 * math.sin(2 * math.pi * (t - 8) / 10.0) * ramp(t, 6, 12))
        kw["arm_f"] = mix_arm(kw["arm_f"], wave, w)
        kw["shoulder_tilt"] += 4.0 * w
        kw["crouch"] += 0.16 * bump((t - 37) / 11)                      # lấy đà trước khi chạy
        kw["lean"] += 3.5 * bump((t - 36) / 9)
        kw["gaze"] = (0.8, -0.4 * (1 - ramp(t, 40, 46)))
        kw["near_mid"] = 1.0
    emit("s8", kws, infos, face_track([(0, 0, happy), (42, 4, laugh)], blinks=(36,)), pre8, outfit="winter_noscarf")
    return out, prints



# ------------------------------------------------------------------ người tuyết
def snowman_state(f):
    name, t, n = shot_at(f)
    st = props.snowman_state()
    if name == "s3":
        st["gust"] = bump((t - 12) / 34)
        st["blink"] = 1.0 if 40 <= t <= 42 else 0.0
        st["tilt"] = -3.0 * st["gust"]
    elif name == "s6":
        st.update(scarf=1.0, shiver=1.0 - ramp(t, 10, 34), blink=1.0 if 44 <= t <= 46 else 0.0)
        st["mood"] = -1.0 + 2.2 * ramp(t, 48, 56) - 0.2 * ramp(t, 56, 62)
        st["arms"] = 1.12 * ramp(t, 54, 62) - 0.12 * ramp(t, 62, 68)
        st["blush"] = ramp(t, 54, 64)
        st["bounce"] = 0.10 * bump((t - 50) / 12)
        st["gust"] = 0.5 * bump(t / 16.0)                               # khăn còn đung đưa sau khi thắt
    elif name == "s7":
        st.update(scarf=1.0, shiver=0.0, mood=1.0, arms=1.0, blush=1.0)
        st["bounce"] = 0.07 * bump((t - 21) / 10) + 0.025 * (1 - math.cos(2 * math.pi * t / 14.0)) * ramp(t, 40, 46)
        st["tilt"] = 2.5 * math.sin(2 * math.pi * t / 28.0)
    elif name == "s8":
        st.update(scarf=1.0, shiver=0.0, mood=1.0, arms=1.0, blush=1.0)
        st["wave_l"] = 20.0 * math.sin(2 * math.pi * (t - 12) / 10.0) * ramp(t, 10, 16) * (1 - ramp(t, 36, 44))
        st["wave_r"] = 22.0 * math.sin(2 * math.pi * (t - 62) / 11.0) * ramp(t, 60, 68)
        st["gust"] = 1.2 * bump((t - 58) / 30)
        st["tilt"] = -2.0 * bump((t - 58) / 30)
        st["blink"] = 1.0 if 100 <= t <= 102 else 0.0
    elif name == "s9":
        st.update(scarf=1.0, shiver=0.0, mood=1.0, arms=1.0, blush=1.0)
        st["tilt"] = 1.5 * math.sin(2 * math.pi * t / 60.0)
        st["blink"] = 1.0 if t in (40, 41, 42, 86, 87) else 0.0
        st["gust"] = 0.25 * math.sin(2 * math.pi * t / 48.0) ** 2
    elif name == "s4":
        st["shiver"] = 0.85
    return st



# ------------------------------------------------------------------ máy quay
def camera_plan(sao):
    """(tâm x, tâm y, chiều cao khung) cho mọi khung; cảnh 2 đi theo Sao nên cần vị trí của cô."""
    def frame(w, gv):
        hgt = w * 16.0 / 9.0
        return (0.5 - gv) * hgt, hgt

    cams = {}
    xs2 = [sao[f][0]["x"] for f in range(109, 217)]
    k = 13
    pad = [xs2[0] - WALK_V * i for i in range(k, 0, -1)] + xs2 + [xs2[-1]] * k
    sm2 = np.convolve(pad, np.ones(2 * k + 1) / (2 * k + 1), mode="valid")
    for f in range(1, END + 1):
        name, t, n = shot_at(f)
        u = t / (n - 1.0)
        if name == "s1":                                  # toàn cảnh, máy trôi chậm theo hướng đi
            cy, h = frame(11.0, 0.30)
            cx = -8.4 + 1.9 * u
        elif name == "s2":                                # trung cảnh đi theo, tiến nhẹ vào lúc sững người
            w = 7.0 - 0.7 * ramp(t, 62, 86)
            cy, h = frame(w, 0.27)
            cx = sm2[t] + 0.9 - 0.5 * ramp(t, 62, 86)
        elif name == "s3":                                # người tuyết dưới cột đèn
            cy, h = frame(6.0, 0.30)
            cx = SNOW_X + 0.25 - 0.15 * u
        elif name == "s4":                                # hai nhân vật
            cy, h = frame(8.5, 0.28)
            cx = 1.75
        elif name == "s5":                                # cận mặt Sao
            h = 3.0 * 16.0 / 9.0 - 0.3 * ramp(t, 14, 40)
            cx, cy = SAO_X + 0.15, 3.12
        elif name == "s6":
            w = 6.4 - 0.4 * ramp(t, 44, 70)
            cy, h = frame(w, 0.30)
            cx = 2.55 + 0.15 * ramp(t, 44, 70)
        elif name == "s7":
            cy, h = frame(7.6, 0.28)
            cx = 2.4
        elif name == "s8":
            cy, h = frame(10.0, 0.30)
            cx = 3.3 + 0.5 * ramp(t, 44, 110)
        else:                                             # cảnh cuối: tiến chậm vào người tuyết
            cy, h = frame(7.0 - 1.4 * _s(u), 0.30)
            cx = 3.7 - 0.3 * _s(u)
        cams[f] = (cx, cy, h)
    return cams


# ------------------------------------------------------------------ dựng
# (chữ, khung đầu, khung cuối, vị trí dọc, cỡ chữ, vị trí ngang); chữ kết lệch trái để không cắt ngang cột đèn
TEXTS = [("The Warm Scarf", 10, 84, 0.31, 96, 0.5), ("Merry Christmas", 781, 864, 0.17, 66, 0.36)]


def build(frames, res=(1080, 1920), samples=8, tight=False):
    frames = list(frames)
    sao, prints = sao_tracks()
    cams = camera_plan(sao)
    if tight:                                               # bản soát diễn xuất: máy bám sát nhân vật ở mọi khung
        cams = {f: ((sao[f][0]["x"] + 0.45, 2.3 + ground_y(f), 5.6) if f in sao else (SNOW_X - 0.3, 2.0, 5.6)) for f in cams}
    st = film.Stage(SET, frames, res, samples, FPS)
    mat = st.mat
    chars = {o: cast.load("sao", o) for o in ("winter", "winter_noscarf")}
    for f in frames:
        name, t, n = shot_at(f)
        cx, cy, h = cams[f]
        st.begin(f, cams[f])
        hw = st.hw
        st.footprints(prints)
        state = snowman_state(f)
        st.prop(SNOW_X, SNOW_Y, lambda pen: draw_snowman(pen, state, f))
        dm, dfx = st.props, st.fx
        if name == "s3":                                    # gió lạnh: vệt tuyết bay ngang
            for i in range(7):
                u = ((t - 10 - i * 3) / 26.0)
                if 0 < u < 1:
                    y0 = 0.9 + 0.62 * i + 0.3 * math.sin(i * 2.1)
                    x0 = cx - hw - 1 + (2 * hw + 2) * u
                    c = gk.smooth([(x0 - 1.1, y0), (x0 - 0.5, y0 + 0.10 * math.sin(u * 9 + i)), (x0, y0 + 0.03)], step=0.05)
                    gk.stroke(dm, c, radius=0.03, pressure=gk.taper(len(c), 0.05, 0.6), material=gk.material("inkw", stroke="#ffffff",
                              fill=None), color="#e6ecff", opacity=0.75 * bump(u))
        if name == "s6":                                    # lấp lánh ba nhịp khi người tuyết cười
            for i, (ox, oy, t0, r) in enumerate(((-0.95, 2.75, 56, 0.34), (0.95, 2.95, 61, 0.26), (0.25, 3.35, 66, 0.30),
                                                 (-1.15, 1.75, 70, 0.20))):
                u = (t - t0) / 16.0
                if 0 < u < 1:
                    rr = r * (bump(u * 0.8) if u < 0.6 else bump(0.48) * (1 - _s((u - 0.6) / 0.4)))
                    gk.stroke(dfx, sparkle_points((SNOW_X + ox, SNOW_Y + oy), rr, rot_deg=20.0 * u), material=mat, cyclic=True,
                              fill_color="#fff3c4")
        if name == "s9":                                    # một ngôi sao lấp lánh trên trời
            tw = 0.5 + 0.5 * math.sin(2 * math.pi * t / 30.0)
            gk.stroke(dfx, sparkle_points((cx - 1.2, cy + h * 0.26), 0.16 + 0.10 * tw, rot_deg=0.0), material=mat, cyclic=True,
                      fill_color="#fff8dc")
        if f in sao:
            p, outfit = sao[f]
            st.actor(chars[outfit], p, ground_y(f),
                     extra=(lambda pen: draw_ribbon(pen, p["ribbon"], chars[outfit].palette)) if "ribbon" in p else None)
    return cams


def check():
    """Kiểm tra riêng của phim này: Sao có dáng ở mọi khung cô xuất hiện, và xương không đổi độ dài."""
    _, _, worst = cast.check("sao")
    errs = [f"xương {k} của Sao lệch {v:.4f}" for k, v in worst.items() if v > 1e-6]
    sao, _ = sao_tracks()
    for name, a, b in SHOTS:
        if name not in ("s3", "s9"):
            errs += [f"thiếu dáng của Sao ở khung {f}" for f in range(a, b + 1) if f not in sao][:3]
    return errs


BOARD = [(60, "1 · Toàn cảnh (4,5 s)", "Đêm Giáng Sinh. Sao đi về\ntrong tuyết, vui vẻ."),
         (183, "2 · Trung cảnh (4,5 s)", "Sao đi chậm lại rồi đứng sững:\nphía trước có ai đó."),
         (246, "3 · Người tuyết (2,5 s)", "Một người tuyết nhỏ dưới cột đèn,\nmặt buồn, run trong gió."),
         (356, "4 · Hai nhân vật (3,5 s)", "Sao bước lại gần, lo lắng.\nTay đưa lên chiếc khăn của mình."),
         (410, "5 · Cận mặt (2,5 s)", "Nghĩ một nhịp, mỉm cười,\nrồi tháo khăn."),
         (436, "6a · Thắt khăn (5 s)", "Sao quàng khăn cho người tuyết."),
         (500, "6b · Người tuyết cười", "Hết run. Miệng than cong lên,\nmá hồng, lấp lánh."),
         (554, "7 · Reo mừng (3 s)", "Sao nhảy lên reo."),
         (632, "8a · Vẫy chào (5,5 s)", "Sao vẫy tay chào người tuyết..."),
         (676, "8b · Chạy về nhà", "...rồi chạy về nhà.\nNgười tuyết vẫy theo."),
         (840, "9 · Kết (5 s)", "Người tuyết ấm áp dưới đèn.\nChữ: Merry Christmas.")]


if __name__ == "__main__":
    film.main(sys.modules[__name__], sys.argv[1:])
