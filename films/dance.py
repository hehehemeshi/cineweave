"""Phim nhảy lặp vòng "Jingle Loop" (13,3 giây, 9:16, có nhạc): Sao mặc bộ yêu tinh nhảy theo điệp khúc Jingle Bells.
Một góc máy đứng yên, toàn thân. Khung 320 nối về khung 1: dáng, phần mềm (mũ, tóc, váy), tuyết, lấp lánh và nhạc đều
tuần hoàn theo đúng 320 khung, nên phát lặp không thấy mối nối.

Nhịp: 1 phách = 10 khung (144 phách/phút), 1 ô nhịp = 40 khung, 8 ô nhịp. Mỗi phách một dáng chính (KEYS trong
dance_idea.py là bảng ý tưởng đã duyệt): dáng giữ tới giữa phách rồi chuyển nhanh sang dáng kế, tới nơi đúng phách.

    python dance.py all --draft      (hoặc: python film.py dance all --draft)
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
from cineweave.animation.character.acting import bump, mix_arm, sparkle_points
from dance_idea import FRONT, HIPS, POINT, SHAKE, SHAKE_F, SHAKE_N, STAR, mirror

NAME = "dance"
TITLE = "JINGLE LOOP"
FPS = 60
# (số phách, khung mỗi phách): 4 ô chậm 120 phách/phút, 1 ô trống chuyển 144, 16 ô cao trào 164, 2 ô đi xuống 138 rồi 120, 1 ô kết
SEGS = [(16, 30), (4, 25), (64, 22), (4, 26), (4, 30), (4, 30)]
NB = sum(n for n, _ in SEGS)               # 96 phách
A_END, C0, C1, D_END = 16, 20, 84, 92      # phách hết đoạn chậm, đầu cao trào, hết cao trào, hết đoạn đi xuống
LIFT = C0 + 32                             # phách nhạc nâng lên một cung (nửa sau cao trào)
JUMP_BARS = (6, 11, 14)                    # các ô của cao trào có hai cú bật sao
BEAT_T, SECONDS, END = music.tempo_map(FPS, SEGS)
SHOTS = [("loop", 1, END)]
FINE = 5                                   # lưới tính dáng: 5 mẫu mỗi đơn vị (1 phách = 10 đơn vị)


def beat_frame(b):
    """Khung phim (tính từ 1) của phách b."""
    return 1 + int(round(BEAT_T(b) * FPS))


def unit_at(f):
    """Thời gian âm nhạc của khung f, tính bằng đơn vị (10 đơn vị một phách)."""
    k, b = f - 1, 0
    for n, fpb in SEGS:
        if k < n * fpb:
            return (b + k / float(fpb)) * 10.0
        k -= n * fpb
        b += n
    return NB * 10.0
SAO_X = 0.3
LAMP = (2.2, 0.45)
GIFT_X, GIFT_Y = -1.92, 0.35               # hộp quà đứng sau Sao, bên trái hình
SET = sets.load("winter_night", lamp=LAMP)
CAM = (0.0, 2.75, 5.0 * 16.0 / 9.0)         # máy đứng yên: (tâm x, tâm y, chiều cao khung)
TEXTS = []
LOOP = True
POST = dict(
    title="Jingle Loop | A Tiny Elf's Christmas Dance That Never Ends",
    hook="Wait for the drum fill. Then try not to dance along.",
    description=(
        "Sao the little elf starts slow under the street lamp, the drums kick in, and the whole thing takes off, "
        "then winds down and lands exactly where it began. A 39-second Christmas dance that loops forever.\n\n"
        "Leave it on repeat and see how many rounds you last.\n\n"
        "2D animation made in Blender with Grease Pencil, every frame drawn by code at 60 fps. "
        "Music: Jingle Bells (public domain), arranged and synthesised for this short."),
    tags=["#christmas", "#jinglebells", "#animation", "#blender", "#greasepencil", "#loop", "#chibi", "#shorts"])
BOARD = [(beat_frame(b), title, t) for b, title, t in (
    (0, "Chậm 1-2", "Đung đưa nhẹ, khẽ lắc chuông"), (8, "Chậm 3-4", "Vẫy tay chậm, chống hông"), (17, "Trống chuyển", "Thu người lấy đà"),
    (19.5, "Bật vào cao trào", "Bật lên đúng nhịp vào"), (20, "Cao trào 1-4", "Lắc chuông nhanh, vung tay"),
    (36, "Cao trào 5-8", "Đá chân sang bên, bật sao"), (52, "Cao trào 9-10", "Nâng tông: đá chân đổi bên từng nhịp"),
    (60, "Cao trào 11-12", "Vung tay đổi bên, bật sao"), (68, "Cao trào 13-16", "Lắc chuông, bật sao, chống hông"),
    (84, "Đi xuống", "Chậm dần: chống hông, đung đưa"), (92, "Kết", "Dang tay chào"), (94, "Nhún chào", "Nhún chào, rồi về đầu vòng"))]

BASE = dict(FRONT, x=SAO_X, y=0.0, crouch=0.0, lean=0.0, hip_shift=0.0, shoulder_tilt=0.0, head_tilt=0.0, spread=0.0,
            arm_f=(-70.0, -95.0), arm_n=(-110.0, -80.0), foot_f=(0.0, 0.0, 0.0), foot_n=(0.0, 0.0, 0.0), bounce=1.0, pitch=0.0)
READY = dict(FRONT, arm_f=(-40.0, 40.0), arm_n=(-140.0, 140.0), bounce=0.0)


def K(kw, **over):
    """Dáng đủ tham số. Góc tay đưa về một khoảng cố định để nội suy thẳng không bao giờ vắt tay qua thân: tay phải
    hình trong [-180, 180) (không đi qua hướng chĩa sang trái), tay trái hình trong [0, 360) (không đi qua hướng phải)."""
    d = dict(BASE, **dict(kw, **over))
    d["arm_f"] = tuple((v + 180.0) % 360.0 - 180.0 for v in d["arm_f"])
    d["arm_n"] = tuple(v % 360.0 for v in d["arm_n"])
    return d


def beat_keys(ch=None):
    """96 dáng chính, mỗi phách một dáng: 16 phách chậm, 4 trống chuyển, 64 cao trào, 8 đi xuống, 4 kết."""
    low = lambda kw: dict(kw, arm_f=(kw["arm_f"][0] - 8.0, kw["arm_f"][1] - 26.0), arm_n=(kw["arm_n"][0] + 8.0, kw["arm_n"][1] + 26.0),
                          head_tilt=-0.4 * kw.get("head_tilt", 0.0), hip_shift=0.4 * kw.get("hip_shift", 0.0))
    def point_low(kw, key):                                      # tay vung hạ xuống ngang vai, chân thu về
        arm = (10.0, 22.0) if key == "arm_f" else (170.0, 158.0)
        return dict(kw, **{key: arm}, foot_f=(0.0, 0.0, 0.0), foot_n=(0.0, 0.0, 0.0), lean=0.0, hip_shift=0.0, head_tilt=0.0)
    together = dict(FRONT, arm_f=SHAKE_F, arm_n=SHAKE_N, bounce=0.4)      # chân thu về, gần như đứng thẳng
    hips2 = dict(HIPS, head_tilt=-8, hip_shift=-0.05, lean=3)
    star = {k: v for k, v in STAR.items() if k != "y"}
    ch = ch or cast.load("sao", "elf")
    kick = dict(FRONT, arm_f=SHAKE_F, arm_n=(176.0, 170.0), lean=-6, hip_shift=0.05, head_tilt=5, bounce=0.0)
    kick["foot_n"] = kick_foot(ch, K(kick), "n", 42.0) + (-38.0,)   # chân trụ thẳng, chân đá duỗi thẳng sang bên
    bars = [[SHAKE, low(SHAKE), SHAKE, low(SHAKE)],
            [mirror(SHAKE), low(mirror(SHAKE)), mirror(SHAKE), low(mirror(SHAKE))],
            [POINT, point_low(POINT, "arm_f"), POINT, point_low(POINT, "arm_f")],
            [mirror(POINT), point_low(mirror(POINT), "arm_n"), mirror(POINT), point_low(mirror(POINT), "arm_n")],
            [kick, together, kick, together],
            [mirror(kick), together, mirror(kick), together],
            [READY, star, READY, star],
            [SHAKE, low(mirror(SHAKE)), mirror(SHAKE), low(SHAKE)],
            [kick, together, mirror(kick), together],                # nửa sau (nhạc nâng tông): đổi bên từng nhịp
            [kick, together, mirror(kick), together],
            [POINT, point_low(POINT, "arm_f"), mirror(POINT), point_low(mirror(POINT), "arm_n")],
            [READY, star, READY, star],
            [SHAKE, low(SHAKE), mirror(SHAKE), low(mirror(SHAKE))],
            [mirror(kick), together, kick, together],
            [READY, star, READY, star],
            [HIPS, hips2, HIPS, hips2]]
    calm = dict(FRONT, bounce=0.5)
    sway = dict(calm, lean=4, hip_shift=-0.06, head_tilt=-6, arm_f=(-62.0, -84.0), arm_n=(-128.0, -108.0))
    ring = dict(calm, lean=4, hip_shift=-0.06, head_tilt=-6, arm_f=(-58.0, 40.0), arm_n=(-122.0, 140.0))      # nắm tay thấp, lắc khẽ
    wave = dict(calm, lean=-3, hip_shift=0.04, head_tilt=4, arm_f=(34.0, 40.0), arm_n=(-128.0, -108.0))
    wave2 = dict(wave, arm_f=(44.0, 62.0))
    hip_l, hip_r = dict(HIPS, bounce=0.5, crouch=0.0), dict(hips2, bounce=0.5, crouch=0.0)
    slow = [[sway, mirror(sway), sway, mirror(sway)],
            [ring, mirror(ring), ring, mirror(ring)],
            [wave, wave2, mirror(wave), mirror(wave2)],
            [hip_l, hip_r, hip_l, hip_r]]
    tuck = dict(FRONT, arm_f=(-60.0, 70.0), arm_n=(-120.0, 110.0), bounce=0.0)                                # thu người lấy đà, sâu dần
    fill = [dict(tuck, crouch=0.08), dict(tuck, crouch=0.14, head_tilt=-4), dict(tuck, crouch=0.20, head_tilt=4),
            dict(tuck, crouch=0.10, arm_f=(-40.0, 40.0), arm_n=(-140.0, 140.0))]
    down = [[hip_l, hip_r, hip_l, hip_r], [sway, mirror(sway), sway, mirror(sway)]]
    tada = dict(FRONT, arm_f=(-24.0, -12.0), arm_n=(-156.0, -168.0), bounce=0.0)                               # dang tay chào
    bow = dict(FRONT, arm_f=(-36.0, -28.0), arm_n=(-144.0, -152.0), crouch=0.14, pitch=-0.5, head_tilt=-4, bounce=0.0)
    end = [tada, dict(tada, head_tilt=6), bow, dict(calm, bounce=0.0)]
    return [K(kw) for bar in slow + [fill] + bars + down + [end] for kw in bar]


def mix_pose(a, b, w):
    out = dict(a)
    for k in a:
        if k in ("arm_f", "arm_n"):
            out[k] = mix_arm(a[k], b[k], w, direct=True)
        elif isinstance(a[k], tuple):
            out[k] = tuple(u + (v - u) * w for u, v in zip(a[k], b[k]))
        elif isinstance(a[k], (int, float)) and k not in ("far_mid", "near_mid", "turn"):
            out[k] = a[k] + (b[k] - a[k]) * w
    return out


def jump(tb, t0, dur=20, height=0.5):
    u = (tb - t0) / float(dur)
    if not 0 <= u <= 1.15:
        return 0.0, 0.0
    air = 4 * (u - 0.25) / 0.5 * (1 - (u - 0.25) / 0.5) if 0.25 < u < 0.75 else 0.0
    crouch = 0.12 * bump(u / 0.3) * (u < 0.3) + 0.10 * bump((u - 0.72) / 0.43) * (u >= 0.72)
    return height * air, crouch


def circular_smooth(vals, kernel=(0.1, 0.2, 0.4, 0.2, 0.1)):
    """Làm mượt một dãy tuần hoàn (đầu nối với cuối)."""
    a = np.asarray(vals, float)
    h = len(kernel) // 2
    return sum(np.roll(a, h - i, axis=0) * float(w) for i, w in enumerate(kernel))


def kick_foot(ch, kw, key, angle):
    """Bàn chân (dời ngang, nhấc lên) để chân `key` duỗi gần thẳng, lệch `angle` độ ra ngoài so với phương thẳng đứng."""
    P = ch.P
    kw = {k: v for k, v in kw.items() if k != "bounce"}
    j = ch.skeleton(ch.pose(dict(kw, **{"foot_" + key: (0.0, 0.0, 0.0)})))["limbs"][key]
    side = j["side"]
    L = (P["thigh"] + P["shin"]) * 0.985
    a = math.radians(angle)
    ankle = j["hip"] + L * np.array([side * math.sin(a), -math.cos(a)])
    stance_x = side * (P["stance_half"] + kw.get("spread", 0.0))
    return float(ankle[0] - stance_x), float(ankle[1] - P["ankle_h"])


def catmull(arr, u):
    """Nội suy tuần hoàn Catmull-Rom trên dãy mẫu đều `arr` tại vị trí thực u (đơn vị: mẫu)."""
    n = len(arr)
    i = int(math.floor(u))
    t = u - i
    p0, p1, p2, p3 = (np.asarray(arr[(i + k) % n], float) for k in (-1, 0, 1, 2))
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)


def tracks():
    """{khung: dáng} cho một vòng, tuần hoàn. Dáng được tính trên lưới mịn theo thời gian (không phụ thuộc FPS); phần mềm
    (mũ, tóc, váy) mô phỏng ở 24 hình/giây rồi nội suy, nên 24 và 60 hình/giây cho cùng một chuyển động."""
    elf = cast.load("sao", "elf")
    keys = beat_keys(elf)
    NU = NB * 10
    kws = []
    for i in range(NU * FINE):
        t = i / float(FINE)                                           # thời gian âm nhạc: 10 đơn vị một phách
        b, tb = divmod(t, 10.0)
        b = int(b)
        a, c = keys[b], keys[(b + 1) % NB]
        far = max(abs(u - v) for k in ("arm_f", "arm_n") for u, v in zip(a[k], c[k]))
        dur = 5.0 if far < 110.0 else 8.0                            # giữ dáng rồi chuyển nhanh; tay đi xa thì khởi động sớm hơn
        w = motion._smooth(min(max((tb - (10.0 - dur)) / dur, 0.0), 1.0))
        kw = mix_pose(a, c, w)
        ph = tb / 10.0
        kw["crouch"] += kw.pop("bounce") * (0.045 * (1 + math.cos(2 * math.pi * ph)) * 0.5 + 0.02)   # nhún xuống đúng phách
        for key in ("foot_f", "foot_n"):                             # bàn chân đổi chỗ thì nhấc lên, không trượt trên đất
            dx = abs(c[key][0] - a[key][0])
            fx, fy, fr = kw[key]
            kw[key] = (fx, fy + 0.3 * dx * math.sin(math.pi * w), fr)
        y0 = c0 = y1 = c1 = 0.0
        for bar in JUMP_BARS:                                        # các ô bật sao: hai cú bật, đỉnh rơi vào phách 2 và 4 của ô
            tj = (t - (C0 + bar * 4) * 10.0) % NU
            ya, ca = jump(tj, 0, 20)
            yb, cb = jump(tj, 20, 20)
            y0, c0, y1, c1 = y0 + ya, c0 + ca, y1 + yb, c1 + cb
        y2, c2 = jump((t - (C0 - 1.25) * 10.0) % NU, 0, 20, 0.6)     # cú bật vào cao trào: đáp xuống ngay sau phách đầu
        kw["y"] = y0 + y1 + y2
        kw["crouch"] += c0 + c1 + c2
        if y2 > 0:                                                   # đang bay: hai tay giơ chữ V
            wv = y2 / 0.6
            kw["arm_f"], kw["arm_n"] = mix_arm(kw["arm_f"], (38.0, 58.0), wv, direct=True), mix_arm(kw["arm_n"], (142.0, 122.0), wv, direct=True)
        kws.append(kw)
    g = np.exp(-0.5 * (np.arange(-3 * FINE, 3 * FINE + 1) / (1.0 * FINE)) ** 2)      # làm mượt tuần hoàn, rộng cỡ 1 khung 24
    g /= g.sum()
    for key in ("arm_f", "arm_n", "foot_f", "foot_n"):
        sm = circular_smooth([kw[key] for kw in kws], g)
        for kw, v in zip(kws, sm):
            kw[key] = tuple(float(x) for x in v)
    for key in ("lean", "hip_shift", "head_tilt", "crouch", "shoulder_tilt", "spread"):
        sm = circular_smooth([kw[key] for kw in kws], g)
        for kw, v in zip(kws, sm):
            kw[key] = float(v)
    F = lambda name, **o: acting.face(elf, name, **o)
    calm, happy, laugh, awe = F("happy", mouth=0.15, smile=0.8), F("happy"), F("laugh"), F("awe", smile=0.5)
    U = lambda beat: beat * 10.0
    faces = acting.face_track([(0, 0, calm), (U(16), 6, awe), (U(19.2), 4, laugh), (U(24), 6, happy), (U(28), 5, laugh), (U(36), 6, happy),
                               (U(44), 4, laugh), (U(48), 6, happy), (U(52), 4, laugh), (U(60), 6, happy), (U(64), 4, laugh),
                               (U(68), 6, happy), (U(76), 4, laugh), (U(84), 12, happy), (U(88), 12, calm),
                               (U(92), 5, laugh), (U(94), 6, happy), (U(95), 8, calm)],
                              blinks=(U(3), U(9.5), U(14), U(23), U(34), U(49), U(58), U(71), U(86), U(90.5), U(94.2)))
    pose_at = lambda u: elf.pose(kws[int(round(u * FINE)) % (NU * FINE)], **faces(u % NU))
    sim = [pose_at(unit_at(f)) for f in range(1, END + 1, 2)]        # phần mềm mô phỏng theo thời gian thật, 30 mẫu/giây
    soft = motion.soften(elf, sim * 3)[2 * len(sim):]                # chạy ba vòng, lấy vòng cuối (đã tuần hoàn)
    out = {}
    for f in range(1, END + 1):
        p = pose_at(unit_at(f))
        u = (f - 1) / 2.0
        p["tail"] = catmull([q["tail"] for q in soft], u)
        p["pom"] = catmull([q["pom"] for q in soft], u)
        p["drag_hair"] = tuple(catmull([q["drag_hair"] for q in soft], u))
        p["drag_hem"] = tuple(catmull([q["drag_hem"] for q in soft], u))
        out[f] = p
    return out


def audio(path):
    return music.jingle_build(path, FPS, SEGS)


def loop_snow(d, mat, f, n, size, wraps, seed, opacity=1.0):
    """Tuyết rơi tuần hoàn: sau 320 khung mỗi bông rơi đúng `wraps` lần chiều cao vùng tuyết và lắc đủ số vòng."""
    r = np.random.default_rng(seed)
    cx, cy, h = CAM
    span, tall = 9.0, 14.0
    x0, y0 = r.uniform(0, span, n), r.uniform(0, tall, n)
    ph, sw, sz = r.uniform(0, 6.28, n), r.uniform(0.1, 0.3, n), size * r.uniform(0.6, 1.3, n)
    k = r.integers(1, 4, n)
    u = (f - 1) / float(END)
    y = cy + tall / 2 - ((y0 + wraps * tall * u) % tall)
    x = cx - span / 2 + (x0 + sw * np.sin(ph + 2 * math.pi * k * u)) % span
    for i in range(n):
        if abs(y[i] - cy) < h / 2 + 0.2:
            gk.stroke(d, gk.ellipse(x[i], y[i], sz[i], n=8), material=mat, cyclic=True, fill_color="#f4f7ff", fill_opacity=opacity)


def draw_fx(st, f):
    """Lấp lánh theo nhịp ở hai bên Sao: thưa ở đoạn chậm, dày ở cao trào, và một chùm toả ra đúng nhịp vào cao trào."""
    star = lambda c, r, rot: gk.stroke(st.fx, sparkle_points(c, r, rot_deg=rot), material=st.mat, cyclic=True,
                                       fill_color="#fff3c4", fill_opacity=1.0)
    beat_i, tb = divmod(unit_at(f), 10.0)
    beat_i = int(beat_i)
    every = 2 if C0 <= beat_i < C1 else 4
    if beat_i % every == 0 and tb < 8 and not A_END <= beat_i < C0:
        r = np.random.default_rng(100 + beat_i)
        for side in (-1.0, 1.0):
            c = (SAO_X + side * r.uniform(1.25, 2.0), r.uniform(1.4, 4.8))
            star(c, r.uniform(0.10, 0.18) * bump(tb / 8.0), 20.0 * tb)
    for b0 in (C0, LIFT):                                        # nửa giây đầu cao trào và lúc nâng tông: vòng lấp lánh toả ra
        k = (f - beat_frame(b0)) / 30.0
        if not 0 <= k < 1:
            continue
        for i in range(10):
            a = 2 * math.pi * i / 10.0 + 0.3
            rad = 1.0 + 1.3 * k
            star((SAO_X + rad * math.cos(a), 2.4 + 1.25 * rad * math.sin(a)), 0.20 * bump(k), 40.0 * k + 36.0 * i)


def build(frames, res=(1080, 1920), samples=8, tight=False):
    frames = list(frames)
    sao = tracks()
    st = film.Stage(SET, frames, res, samples, FPS, snowfall=False)
    ch = cast.load("sao", "elf")
    gs = props.gift_state(open=0.0, glow=0.0, wiggle=0.0)
    for f in frames:
        st.begin(f, CAM)
        loop_snow(st.extra("lsnow_far", 14), st.mat, f, 70, 0.035, 1, 5, 0.8)
        loop_snow(st.extra("lsnow_mid", -2), st.mat, f, 44, 0.055, 1, 6)
        loop_snow(st.extra("lsnow_near", -5), st.mat, f, 12, 0.11, 2, 7, 0.9)
        st.prop(GIFT_X, GIFT_Y, lambda pen: props.draw_gift(pen, gs), contact=(0.0, 0.56, 0.09), light_h=0.6)
        real, st.f = st.f, 1 + int((f - 1) * 24.0 / FPS)                # nét run đổi 24 lần/giây dù phim 60 hình/giây
        st.actor(ch, sao[f])
        st.f = real
        draw_fx(st, f)


def check():
    sao = tracks()
    ch = cast.load("sao", "elf")
    errs, seen = [], {}
    for f in range(1, END + 1):                                  # lỗi tay trên bộ xương ở mọi khung, kể cả chỗ nối 320 -> 1
        back = max(1, round(FPS / 24.0))                            # so với dáng cách một khung 24 (ngưỡng giật đo theo 24 hình/giây)
        prev = sao[(f - 1 - back) % END + 1]
        for m in cast.pose_issues(ch, sao[f], prev):
            seen.setdefault(m.split(" độ")[0].rstrip("0123456789. "), []).append(f)
    errs += [f"{k}: {len(v)} khung, từ khung {v[0]}" for k, v in seen.items()]
    a, b = sao[END], sao[1]                                      # mối nối: khung 320 -> 1 không được nhảy hơn một bước thường
    step = lambda p, q: max([abs(p[k] - q[k]) for k in ("x", "y", "crouch", "hip_shift")] +
                            [abs(u - v) / 100.0 for k in ("arm_f", "arm_n") for u, v in zip(p[k], q[k])] +
                            [float(np.abs(np.asarray(p["pom"]) - np.asarray(q["pom"])).max())])
    usual = max(step(sao[f], sao[f + 1]) for f in range(1, END))
    if step(a, b) > usual + 1e-6:
        errs.append(f"mối nối vòng lặp nhảy {step(a, b):.3f}, bước lớn nhất trong phim {usual:.3f}")
    return errs


if __name__ == "__main__":
    film.main(sys.modules[__name__], sys.argv[1:])
