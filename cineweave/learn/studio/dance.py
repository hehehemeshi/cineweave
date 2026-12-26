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

import acting
import cast
import film
import gpkit as gk
import motion
import music
import props
import sets
from acting import bump, mix_arm, sparkle_points
from dance_idea import FRONT, HIPS, POINT, SHAKE, SHAKE_F, SHAKE_N, STAR, WAVE, mirror

NAME = "dance"
TITLE = "JINGLE LOOP"
FPS = 24
BEAT, BAR = 10, 40
SHOTS = [("loop", 1, 320)]
END = 320
SAO_X = 0.0
LAMP = (2.05, 0.45)
GIFT_X, GIFT_Y = -1.92, 0.35               # hộp quà đứng sau Sao, bên trái hình
SET = sets.load("winter_night", lamp=LAMP)
CAM = (0.0, 2.75, 5.0 * 16.0 / 9.0)         # máy đứng yên: (tâm x, tâm y, chiều cao khung)
TEXTS = []
BOARD = [(1 + 40 * i, f"Ô {i + 1}", t) for i, t in enumerate(
    ("Lắc chuông, hông trái", "Lắc chuông, hông phải", "Vung tay, gõ gót", "Vung tay, đổi bên", "Đá chân sang bên",
     "Đá chân, đổi bên", "Bật sao hai lần", "Chống hông, về dáng đầu"))]

BASE = dict(FRONT, x=SAO_X, y=0.0, crouch=0.0, lean=0.0, hip_shift=0.0, shoulder_tilt=0.0, head_tilt=0.0, spread=0.0,
            arm_f=(-70.0, -95.0), arm_n=(-110.0, -80.0), foot_f=(0.0, 0.0, 0.0), foot_n=(0.0, 0.0, 0.0))
READY = dict(FRONT, arm_f=(-40.0, 40.0), arm_n=(-140.0, 140.0))


def K(kw, **over):
    """Dáng đủ tham số. Góc tay đưa về một khoảng cố định để nội suy thẳng không bao giờ vắt tay qua thân: tay phải
    hình trong [-180, 180) (không đi qua hướng chĩa sang trái), tay trái hình trong [0, 360) (không đi qua hướng phải)."""
    d = dict(BASE, **dict(kw, **over))
    d["arm_f"] = tuple((v + 180.0) % 360.0 - 180.0 for v in d["arm_f"])
    d["arm_n"] = tuple(v % 360.0 for v in d["arm_n"])
    return d


def beat_keys():
    """32 dáng chính, mỗi phách một dáng."""
    low = lambda kw: dict(kw, arm_f=(kw["arm_f"][0] - 8.0, kw["arm_f"][1] - 26.0), arm_n=(kw["arm_n"][0] + 8.0, kw["arm_n"][1] + 26.0),
                          head_tilt=-0.4 * kw.get("head_tilt", 0.0), hip_shift=0.4 * kw.get("hip_shift", 0.0))
    def point_low(kw, key):                                      # tay vung hạ xuống ngang vai, chân thu về
        arm = (10.0, 22.0) if key == "arm_f" else (170.0, 158.0)
        return dict(kw, **{key: arm}, foot_f=(0.0, 0.0, 0.0), foot_n=(0.0, 0.0, 0.0), lean=0.0, hip_shift=0.0, head_tilt=0.0)
    together = dict(FRONT, arm_f=SHAKE_F, arm_n=SHAKE_N, crouch=0.06)
    hips2 = dict(HIPS, head_tilt=-8, hip_shift=-0.05, lean=3)
    star = {k: v for k, v in STAR.items() if k != "y"}
    bars = [[SHAKE, low(SHAKE), SHAKE, low(SHAKE)],
            [mirror(SHAKE), low(mirror(SHAKE)), mirror(SHAKE), low(mirror(SHAKE))],
            [POINT, point_low(POINT, "arm_f"), POINT, point_low(POINT, "arm_f")],
            [mirror(POINT), point_low(mirror(POINT), "arm_n"), mirror(POINT), point_low(mirror(POINT), "arm_n")],
            [WAVE, together, WAVE, together],
            [mirror(WAVE), together, mirror(WAVE), together],
            [READY, star, READY, star],
            [HIPS, hips2, HIPS, hips2]]
    return [K(kw) for bar in bars for kw in bar]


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
    return sum(np.roll(a, h - i, axis=0) * w for i, w in enumerate(kernel))


def tracks():
    """{khung: dáng} cho 320 khung, tuần hoàn."""
    elf = cast.load("sao", "elf")
    keys = beat_keys()
    kws = []
    for t in range(END):
        b, tb = divmod(t, BEAT)
        a, c = keys[b], keys[(b + 1) % 32]
        far = max(abs(u - v) for k in ("arm_f", "arm_n") for u, v in zip(a[k], c[k]))
        dur = 5.0 if far < 110.0 else 8.0                            # giữ dáng rồi chuyển nhanh; tay đi xa thì khởi động sớm hơn
        w = motion._smooth(min(max((tb - (BEAT - dur)) / dur, 0.0), 1.0))
        kw = mix_pose(a, c, w)
        bar = t // BAR
        ph = (t % BEAT) / float(BEAT)
        if bar != 6:
            kw["crouch"] += 0.045 * (1 + math.cos(2 * math.pi * ph)) * 0.5 + 0.02      # nhún xuống đúng phách
        for key in ("foot_f", "foot_n"):                             # bàn chân đổi chỗ thì nhấc lên, không trượt trên đất
            dx = abs(c[key][0] - a[key][0])
            fx, fy, fr = kw[key]
            kw[key] = (fx, fy + 0.5 * dx * math.sin(math.pi * w), fr)
        tj = (t - 6 * BAR) % END                                     # ô 7: hai cú bật, đỉnh rơi vào phách 2 và 4 của ô
        y0, c0 = jump(tj, 0, 20)
        y1, c1 = jump(tj, 20, 20)
        kw["y"] = y0 + y1
        kw["crouch"] += c0 + c1
        kws.append(kw)
    for key in ("arm_f", "arm_n"):                                   # góc tay: gỡ vòng rồi làm mượt tuần hoàn
        sm = circular_smooth([kw[key] for kw in kws])
        for kw, v in zip(kws, sm):
            kw[key] = (float(v[0]), float(v[1]))
    F = lambda name, **o: acting.face(elf, name, **o)
    happy, laugh = F("happy"), F("laugh")
    faces = acting.face_track([(0, 0, happy), (78, 5, laugh), (158, 6, happy), (238, 4, laugh), (300, 8, happy)], blinks=(30, 120, 200, 308))
    one = [elf.pose(kw, **faces(t)) for t, kw in enumerate(kws)]
    soft = motion.soften(elf, one * 3)[2 * END:]                     # phần mềm: chạy ba vòng, lấy vòng cuối (đã tuần hoàn)
    return {t + 1: p for t, p in enumerate(soft)}


def audio(path):
    return music.jingle_loop(path, FPS, BEAT)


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
    """Lấp lánh theo nhịp ở hai bên Sao: mỗi hai phách một cặp, cùng chỗ ở mỗi vòng lặp."""
    t = f - 1
    beat_i, tb = divmod(t, BEAT)
    if beat_i % 2 == 0 and tb < 8:
        r = np.random.default_rng(100 + beat_i)
        for side in (-1.0, 1.0):
            c = (SAO_X + side * r.uniform(1.25, 2.1), r.uniform(1.4, 4.8))
            gk.stroke(st.fx, sparkle_points(c, r.uniform(0.10, 0.18) * bump(tb / 8.0), rot_deg=20.0 * tb), material=st.mat, cyclic=True,
                      fill_color="#fff3c4", fill_opacity=1.0)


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
        st.actor(ch, sao[f])
        draw_fx(st, f)


def check():
    sao = tracks()
    ch = cast.load("sao", "elf")
    errs, seen = [], {}
    for f in range(1, END + 1):                                  # lỗi tay trên bộ xương ở mọi khung, kể cả chỗ nối 320 -> 1
        prev = sao[f - 1] if f > 1 else sao[END]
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
