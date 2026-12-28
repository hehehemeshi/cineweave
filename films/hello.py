"""Đoạn thử chuyển động cho các em nhỏ "Xin chào Sao" (12 giây, 9:16, lặp vòng): Sao (bản gốc đã duyệt) chào, thu
người rồi bật "ú oà", nhảy đếm 1-2-3, lắc tay cười, về lại dáng đầu.

Mục tiêu là chuyển động mượt và dễ đọc: mỗi hành động có lấy đà, có giữ dáng, có co giãn khi bật và chạm đất, tóc và
váy đi trễ theo thân. Dáng tính theo giây nên 30 và 60 hình/giây cho cùng một chuyển động.

    python films/hello.py check
    python films/hello.py render [--fps 30] [--full] [--jobs 4]
"""
import math
import os
import subprocess
import sys

import numpy as np

from cineweave.animation import paths
from cineweave.animation.character import acting, cast
from cineweave.animation.character.acting import bump, mix_arm
from cineweave.animation.core import char
from cineweave.animation.core import gpkit as gk
from cineweave.animation.motion import motion

sys.path.insert(0, str(paths.FILMS))
from dance_idea import FRONT, HIPS, POINT, SHAKE, mirror  # noqa: E402

NAME, T, SIM = "hello", 12.0, 30          # dài 12 giây; phần mềm (tóc, váy) mô phỏng 30 mẫu/giây
OUTFIT = "daily"
OFF = np.array([0.0, -2.75])                 # mặt đất trong khung
FW = 4.5                                    # bề ngang khung (đơn vị thế giới)
HOPS = [(6.0, 0.38, "1"), (7.0, 0.52, "2"), (8.0, 0.78, "3")]   # (giây rời đất, độ cao, chữ số)
BOO = 4.0                                   # giây bật "ú oà"
AIR = 0.50                                  # giây trên không của một cú nhảy

BASE = dict(FRONT, x=0.0, y=0.0, crouch=0.0, lean=0.0, hip_shift=0.0, shoulder_tilt=0.0, head_tilt=0.0, spread=0.0,
            arm_f=(-70.0, -95.0), arm_n=(-110.0, -80.0), foot_f=(0.0, 0.0, 0.0), foot_n=(0.0, 0.0, 0.0), pitch=0.0)


def K(kw=None, **over):
    """Dáng đủ tham số; góc tay về khoảng cố định để nội suy không vắt tay qua thân (như phim nhảy)."""
    d = dict(BASE, **dict(kw or {}, **over))
    d.pop("bounce", None)
    d["arm_f"] = tuple((v + 180.0) % 360.0 - 180.0 for v in d["arm_f"])
    d["arm_n"] = tuple(v % 360.0 for v in d["arm_n"])
    return d


REST = K()
HI = K(arm_f=(22.0, 72.0), head_tilt=6, lean=-3, hip_shift=0.04)                     # giơ tay chào
TUCK = K(arm_f=(-60.0, 70.0), arm_n=(-120.0, 110.0), crouch=0.24, pitch=-0.4)        # thu người lấy đà
STAR = K(arm_f=(38.0, 58.0), arm_n=(142.0, 122.0), spread=0.22)                      # dang tay chân
READY = K(arm_f=(-40.0, 40.0), arm_n=(-140.0, 140.0))
UP_R, UP_L = K(POINT, crouch=0.0, foot_n=(0.0, 0.0, 0.0)), K(mirror(POINT), crouch=0.0, foot_f=(0.0, 0.0, 0.0))
UP_2 = K(arm_f=(38.0, 58.0), arm_n=(142.0, 122.0))
SH_A, SH_B = K(SHAKE), K(mirror(SHAKE))
HIP_A = K(HIPS, crouch=0.04)
BYE = K(arm_f=(-24.0, -12.0), arm_n=(-156.0, -168.0))

# (giây tới nơi, giây chuyển, dáng): dáng giữ cho tới khi dáng kế bắt đầu chuyển
KEYS = [(0.0, 0.5, REST), (0.75, 0.45, HI), (2.75, 0.45, REST), (3.55, 0.55, TUCK), (BOO + 0.10, 0.22, STAR),
        (5.35, 0.45, READY), (6.05, 0.22, UP_R), (6.80, 0.30, READY), (7.05, 0.22, UP_L), (7.80, 0.30, READY),
        (8.08, 0.22, UP_2), (9.05, 0.40, SH_A), (9.45, 0.30, SH_B), (9.85, 0.30, SH_A), (10.25, 0.30, SH_B),
        (10.75, 0.40, HIP_A), (11.35, 0.40, BYE), (12.0, 0.45, REST)]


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


def jump(t, t0, height):
    """Một cú nhảy rời đất lúc t0: (độ cao, hạ hông, co giãn dọc). Lấy đà 0,22 giây, bay AIR giây, nhún đáp 0,30 giây."""
    u = t - t0
    if u < -0.22 or u > AIR + 0.30:
        return 0.0, 0.0, 0.0
    if u < 0:                                              # lấy đà: hạ hông, người bẹt xuống
        k = bump((u + 0.22) / 0.44)                        # nửa đầu của bump: 0 -> 1
        return 0.0, 0.16 * k, -0.07 * k
    if u <= AIR:                                           # bay: parabol, người dài ra lúc rời và sắp chạm đất
        v = u / AIR
        return height * 4 * v * (1 - v), 0.0, 0.07 * abs(1 - 2 * v) ** 1.5
    k = (u - AIR) / 0.30                                   # đáp: bẹt xuống rồi nảy về
    return 0.0, 0.14 * math.sin(math.pi * k) * (1 - 0.3 * k), -0.09 * math.sin(math.pi * min(k * 1.4, 1.0))


def body(t):
    """Dáng thân (chưa có mặt, chưa có phần mềm) và độ co giãn tại giây t của vòng lặp."""
    t %= T
    cur = dict(KEYS[0][2])
    for arrive, dur, tgt in KEYS[1:]:
        w = motion._smooth(min(max((t - (arrive - dur)) / dur, 0.0), 1.0))
        if w > 0:
            cur = mix_pose(cur, tgt, w)
    cur["crouch"] += 0.022 * (1 - math.cos(2 * math.pi * t / 1.0)) * 0.5            # thở / nhún nhẹ, mỗi giây một nhịp
    if 0.9 < t < 2.5:                                                              # vẫy: cẳng tay đưa qua lại
        a = bump((t - 0.9) / 0.5) if t < 1.15 else bump((2.5 - t) / 0.5) if t > 2.25 else 1.0
        sw = 24.0 * a * math.sin(2 * math.pi * 2.2 * (t - 0.9))
        cur["arm_f"] = (cur["arm_f"][0] + 0.25 * sw, cur["arm_f"][1] + sw)
        cur["head_tilt"] += 0.08 * sw
    if 3.55 < t < BOO - 0.2:                                                       # đang trốn: lắc lư hồi hộp
        cur["head_tilt"] += 3.0 * math.sin(2 * math.pi * 5.0 * (t - 3.55))
    y = c = s = 0.0
    for t0, h, _ in [(BOO, 0.70, "")] + HOPS:
        ya, ca, sa = jump(t, t0, h)
        y, c, s = y + ya, c + ca, s + sa
    cur["y"] = y
    cur["crouch"] += c
    return cur, s


def tracks(fps):
    """{khung: (dáng, co giãn)} cho một vòng. Dáng làm mượt bằng nhân Gauss (tuần hoàn), phần mềm chạy ba vòng lấy vòng cuối."""
    fine = 120
    n = int(T * fine)
    raw = [body(i / fine) for i in range(n)]
    g = np.exp(-0.5 * (np.arange(-12, 13) / 3.2) ** 2)                              # rộng khoảng 1/40 giây
    g /= g.sum()
    sm = lambda vals: sum(np.roll(np.asarray(vals, float), 12 - i, axis=0) * w for i, w in enumerate(g))
    kws = [dict(k) for k, _ in raw]
    for key in ("arm_f", "arm_n", "foot_f", "foot_n"):
        for kw, v in zip(kws, sm([k[key] for k in kws])):
            kw[key] = tuple(float(x) for x in v)
    for key in ("lean", "hip_shift", "head_tilt", "crouch", "shoulder_tilt", "spread", "pitch"):
        for kw, v in zip(kws, sm([k[key] for k in kws])):
            kw[key] = float(v)
    sq = sm([s for _, s in raw])
    ch = cast.load("sao", OUTFIT)
    F = lambda name, **o: acting.face(ch, name, **o)
    calm, happy, laugh, awe = F("happy", mouth=0.15, smile=0.8), F("happy"), F("laugh"), F("awe", smile=0.5)
    hide = dict(F("happy", mouth=0.05, smile=0.9), eyes=0.06)
    S = float(SIM)
    faces = acting.face_track([(0, 0, calm), (0.5 * S, 5, happy), (2.8 * S, 6, calm), (3.3 * S, 4, hide), ((BOO - 0.08) * S, 3, laugh),
                               (5.2 * S, 6, happy), (5.9 * S, 4, awe), (6.3 * S, 4, happy), (6.95 * S, 4, awe), (7.3 * S, 4, happy),
                               (7.95 * S, 3, laugh), (10.7 * S, 8, happy), (11.5 * S, 10, calm)],
                              blinks=(0.3 * S, 2.6 * S, 5.6 * S, 9.0 * S, 11.2 * S))
    pose_at = lambda t: ch.pose(kws[int(round(t * fine)) % n], **faces((t % T) * S))
    sim = [pose_at(i / S) for i in range(int(T * S))]
    soft = motion.soften(ch, sim * 3)[2 * len(sim):]
    cat = lambda key, u: _catmull([q[key] for q in soft], u)
    out = {}
    for f in range(1, int(round(T * fps)) + 1):
        t = (f - 1) / float(fps)
        p = pose_at(t)
        u = t * S
        p["tail"], p["pom"] = cat("tail", u), cat("pom", u)
        p["drag_hair"], p["drag_hem"] = tuple(cat("drag_hair", u)), tuple(cat("drag_hem", u))
        out[f] = (p, float(sq[int(round(t * fine)) % n]))
    return ch, out


def _catmull(arr, u):
    n = len(arr)
    i = int(math.floor(u))
    t = u - i
    p0, p1, p2, p3 = (np.asarray(arr[(i + k) % n], float) for k in (-1, 0, 1, 2))
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)


def blob(cx, cy, rx, ry, n=40):
    return gk.ellipse(cx, cy, rx, ry, n=n) + OFF


def draw_bg(d, mat, t):
    """Sân chơi ban ngày, hình phẳng lớn: trời, mặt trời quay tia, mây trôi, đồi, hoa đung đưa. Mọi thứ lặp sau T giây."""
    fill = lambda pts, col, op=1.0: gk.stroke(d, pts, material=mat, cyclic=True, fill_color=col, fill_opacity=op, opacity=0.0)
    gk.gradient_rect(d, -4.0, -2.0 + OFF[1], 4.0, 10.5 + OFF[1], ["#bfe9ff", "#7fd0f7"], name="sky")
    sun = np.array([1.35, 5.95])
    rot = 2 * math.pi * t / T / 8.0                                      # 1/8 vòng mỗi lượt: 8 tia nên vẫn lặp
    for i in range(8):
        a = rot + i * math.pi / 4
        tip = sun + 0.98 * np.array([math.cos(a), math.sin(a)])
        side = 0.13 * np.array([-math.sin(a), math.cos(a)])
        base = sun + 0.66 * np.array([math.cos(a), math.sin(a)])
        fill(np.array([base - side, tip, base + side]) + OFF, "#ffd95a")
    fill(blob(sun[0], sun[1], 0.56 + 0.02 * math.sin(2 * math.pi * t), 0.56 + 0.02 * math.sin(2 * math.pi * t)), "#ffe680")
    for x0, y0, sc, laps in ((-1.9, 6.4, 0.9, 1), (1.2, 5.0, 0.6, 1)):   # mây trôi ngang, đi hết một vòng khung mỗi lượt
        x = (x0 + 8.0 * laps * t / T + 4.0) % 8.0 - 4.0
        for dx, dy, r in ((0, 0, 0.42), (0.45, 0.08, 0.34), (-0.42, 0.02, 0.30), (0.1, 0.22, 0.34)):
            fill(blob(x + dx * sc, y0 + dy * sc, r * sc * 1.25, r * sc), "#ffffff", 0.95)
    fill(blob(-2.0, -1.2, 4.4, 2.3, 60), "#9bdc7a")                      # đồi xa
    fill(blob(1.8, -2.2, 5.2, 3.0, 60), "#84cf63")                       # đồi gần = mặt đất
    fill(gk.rect(-4.0, -3.5, 4.0, 0.25) + OFF, "#84cf63")
    for i, (x, y, col) in enumerate(((-2.2, 0.55, "#ff7aa8"), (-1.45, 0.2, "#ffd24a"), (1.6, 0.6, "#ffffff"), (2.3, 0.25, "#ff9a5a"),
                                     (-2.45, -0.75, "#ffffff"), (2.0, -0.9, "#ff7aa8"))):
        sway = 0.06 * math.sin(2 * math.pi * (t / 2.0 + i * 0.17))
        top = np.array([x * 0.82 + sway, y + 0.55])
        gk.stroke(d, np.array([[x * 0.82, y], [x * 0.82 + sway * 0.5, y + 0.27], top]) + OFF, radius=0.03, color="#4f9a3c")
        for k in range(5):
            a = 2 * math.pi * k / 5 + sway * 2
            fill(blob(top[0] + 0.15 * math.cos(a), top[1] + 0.15 * math.sin(a), 0.11, 0.11, 14), col)
        fill(blob(top[0], top[1], 0.085, 0.085, 12), "#ffb020" if col != "#ffd24a" else "#ff8a3a")


def draw_fx(d, mat, t):
    """Ngôi sao toả ra đúng lúc "ú oà" và ở mỗi cú chạm đất."""
    star = lambda c, r, rot: gk.stroke(d, acting.sparkle_points(c, r, rot_deg=rot) + OFF, material=mat, cyclic=True,
                                       fill_color="#fff6c0", fill_opacity=1.0, color="#f2b632", radius=0.012)
    k = (t - BOO) / 0.6
    if 0 <= k < 1:
        for i in range(10):
            a = 2 * math.pi * i / 10 + 0.3
            rad = 1.2 + 1.2 * k
            star((rad * math.cos(a), 2.5 + 1.2 * rad * math.sin(a)), 0.30 * bump(k), 50 * k + 36 * i)
    for t0, h, _ in HOPS:
        k = (t - t0 - AIR) / 0.35                                        # chạm đất: bụi sao hai bên chân
        if 0 <= k < 1:
            for side in (-1, 1):
                for j in range(3):
                    star((side * (0.55 + (0.5 + 0.2 * j) * k), 0.10 + (0.25 + 0.18 * j) * math.sin(math.pi * k) * (1 - 0.2 * j)),
                         0.16 * bump(k), 90 * k + 40 * j)


def build(frames, fps, res, samples):
    frames = list(frames)
    ch, tr = tracks(fps)
    gk.setup_scene(res[0], res[1], fps=fps, frames=(frames[0], frames[-1]), frame_width=FW, bg="#7fd0f7", samples=samples)
    bg, sh = gk.layer(gk.gp_object("bg", 10), "bg"), gk.layer(gk.gp_object("shadow", 3), "shadow")
    fx, act = gk.layer(gk.gp_object("fx", 1.5), "fx"), gk.layer(gk.gp_object("cast", 0), "cast")
    mat = gk.material("flat", stroke="#4f9a3c", fill="#ffffff")
    light = char.Light(1.0)
    for f in frames:
        t = (f - 1) / float(fps)
        p, s = tr[f]
        draw_bg(gk.frame(bg, f), mat, t)
        k = 1.0 / (1.0 + 0.9 * p["y"])
        gk.stroke(gk.frame(sh, f), blob(0.04, -0.03, 0.62 * k * (1 - s), 0.10 * k, 24), material=mat, cyclic=True,
                  fill_color="#3f8f3a", fill_opacity=0.45 * k, opacity=0.0)
        draw_fx(gk.frame(fx, f), mat, t)
        foot = np.array([p["x"], 0.0])                                   # co giãn quanh điểm chạm đất, giữ thể tích
        sx, sy = 1.0 - 0.6 * s, 1.0 + s
        xf = lambda q, sx=sx, sy=sy, y=p["y"]: (np.asarray(q, float) - foot - [0.0, y]) * [sx, sy] + foot + [0.0, y] + OFF
        ch.draw(ch.pen(gk.frame(act, f), light, xf, seed=1 + int((f - 1) * 24.0 / fps)), p)


def overlay(im, t):
    """Chữ số đếm nảy lên ở mỗi cú nhảy, và "Ú OÀ!" lúc bật ra."""
    from PIL import ImageDraw, ImageFont
    W, H = im.size
    dr = ImageDraw.Draw(im)
    bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    def pop(text, t0, dur, x, y, size, col):
        u = (t - t0) / dur
        if not 0 <= u <= 1:
            return
        sc = min(u / 0.12, 1.0) * (1 + 0.25 * math.exp(-8 * u) * math.cos(22 * u)) * (1.0 if u < 0.85 else (1 - u) / 0.15)
        if sc <= 0.02:
            return
        font = ImageFont.truetype(bold, max(8, int(size * sc * H / 960)))
        dr.text((x * W, y * H), text, font=font, fill=col, anchor="mm", stroke_width=max(2, int(7 * sc * H / 960)), stroke_fill="#ffffff")
    pop("Ú OÀ!", BOO, 1.2, 0.5, 0.13, 92, "#ff5a7a")
    for (t0, _, num), col in zip(HOPS, ("#ff7a3a", "#2fa7e8", "#ff4f8b")):
        pop(num, t0 + 0.12, 0.8, 0.5, 0.13, 170, col)
    return im


def check(fps=30):
    ch, tr = tracks(fps)
    n = len(tr)
    seen = {}
    for f in range(1, n + 1):
        prev = tr[(f - 2 - (fps // 24 - 1)) % n + 1][0]
        for m in cast.pose_issues(ch, tr[f][0], prev):
            seen.setdefault(m.split(" độ")[0].rstrip("0123456789. "), []).append(f)
    return [f"{k}: {len(v)} khung, từ khung {v[0]}" for k, v in seen.items()]


def main(argv):
    arg = lambda name, d: type(d)(argv[argv.index(name) + 1]) if name in argv else d
    fps, jobs, full = arg("--fps", 30), arg("--jobs", 4), "--full" in argv
    res, samples = ((1080, 1920), 8) if full else ((540, 960), 2)
    tag = f"{NAME}_{fps}" + ("" if full else "_draft")
    fdir, n = paths.out(tag + "_frames"), int(round(T * fps))
    if argv[0] == "check":
        errs = check(fps)
        print("\n".join(errs) or "ok")
    elif argv[0] == "range":
        a, b = int(argv[1]), int(argv[2])
        todo = [f for f in range(a, b + 1) if not os.path.exists(os.path.join(fdir, f"f{f:04d}.png"))]
        if todo:
            build(range(todo[0], b + 1), fps, res, samples)
            os.makedirs(fdir, exist_ok=True)
            for f in range(todo[0], b + 1):
                gk.render_still(os.path.join(fdir, f"f{f:04d}.png"), f)
    elif argv[0] == "render":
        step = math.ceil(n / jobs)
        procs = [subprocess.Popen([sys.executable, __file__, "range", str(a), str(min(a + step - 1, n))] + argv[1:],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for a in range(1, n + 1, step)]
        if any(p.wait() for p in procs):
            raise SystemExit("render lỗi")
        from PIL import Image
        fin = fdir + "_final"
        os.makedirs(fin, exist_ok=True)
        for f in range(1, n + 1):
            overlay(Image.open(os.path.join(fdir, f"f{f:04d}.png")).convert("RGB"), (f - 1) / fps).save(os.path.join(fin, f"f{f:04d}.png"))
        print(gk.encode_frames(fin, paths.out(tag + ".mp4"), fps, 1, n))


if __name__ == "__main__":
    main(sys.argv[1:])
