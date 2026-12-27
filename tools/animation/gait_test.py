"""Clip thử bước đi và bước chạy của diễn viên trong cast.py.

    python gait_test.py keys            bảng dáng chính (chạm, xuống, qua, lên) của đi và chạy -> out/gait_keys.png
    python gait_test.py [--draft]       clip: hàng trên đi, hàng dưới chạy, máy quay đi theo -> out/gait_test.mp4
    python gait_test.py scene [--draft] cảnh thử: đứng, đi, chạy, dừng, vẫy tay -> out/scene_test.mp4

Máy quay đi theo nhân vật nên nhân vật đứng giữa khung, còn vạch trên mặt đất trôi về sau: bàn chân trụ phải trôi
cùng tốc độ với vạch, nếu không là chân đang trượt.
"""
import math
import os
import sys

import numpy as np

from cineweave.animation.character import cast
from cineweave.animation.core import char
from cineweave.animation.core import gpkit as gk
from cineweave.animation.motion import motion
from cineweave.animation import paths

BG, GROUND_COL, TICK = "#f3ead8", "#e3d6bd", "#c9b996"
FW = 6.6                                    # bề ngang khung tính bằng đơn vị nhân vật
ROWS = (("walk", "winter", 0.75, "ĐI · 12 khung mỗi bước"), ("run", "daily", -5.05, "CHẠY · 6 khung mỗi bước"))
KEY_NAMES = {"walk": ("chạm", "xuống", "qua", "lên"), "run": ("chạm", "nén", "đạp", "bay")}
END = 96


def ground(d, mat, y, shift):
    """Dải đất và các vạch cách nhau 1 đơn vị, trôi theo `shift` (quãng nhân vật đã đi)."""
    hw = FW / 2 + 0.5
    gk.stroke(d, [(-hw, y), (hw, y), (hw, y - 0.9), (-hw, y - 0.9)], material=mat, cyclic=True, fill_color=GROUND_COL)
    for k in range(-5, 6):
        x = k - (shift % 1.0)
        gk.stroke(d, [(x - 0.03, y), (x + 0.03, y), (x + 0.03, y - 0.22), (x - 0.03, y - 0.22)], material=mat, cyclic=True,
                  fill_color=TICK)
    for k in range(-6, 7):                  # sỏi rải không đều: dễ thấy bàn chân trụ đi cùng mặt đất
        x = k * 0.83 + 0.31 - (shift % 0.83)
        gk.stroke(d, gk.ellipse(x, y - 0.42 - 0.18 * ((k * 7) % 3) / 2, 0.07, 0.035, n=12), material=mat, cyclic=True,
                  fill_color=TICK)


def cycle(ch, kind, frames):
    poses, infos = [], []
    for f in frames:
        kw, info = motion.gait(kind, f)
        poses.append(ch.pose(kw, emotion="happy" if kind == "walk" else "laugh", x=info["x"]))
        infos.append(info)
    return motion.soften(ch, poses), infos


def clip(draft=False):
    w, h = (540, 960) if draft else (1080, 1920)
    gk.setup_scene(w, h, frames=(1, END), frame_width=FW, bg=BG, samples=2 if draft else 8)
    lay = gk.layer(gk.gp_object("stage"), "stage")
    mat = gk.material("flat", stroke=None, fill="#ffffff")
    light = char.Light(1.0)
    data = []
    for kind, outfit, y, _ in ROWS:
        ch = cast.load("sao", outfit)
        warm = motion.GAITS[kind]["T"] * 2                      # chạy trước hai vòng cho khăn và quả bông vào nhịp
        poses, infos = cycle(ch, kind, range(-warm, END + 1))
        data.append((ch, kind, y, poses[warm:], infos[warm:]))
    for f in range(1, END + 1):
        d = gk.frame(lay, f)
        for ch, kind, y, poses, infos in data:
            p, info = poses[f], infos[f]
            ground(d, mat, y, info["x"])
            sk = ch.skeleton(p)
            for key, on in (("f", info["stance_f"]), ("n", info["stance_n"])):      # bóng tiếp xúc dưới chân trụ
                a = sk["limbs"][key]["ankle"]
                if on:
                    gk.stroke(d, gk.ellipse(a[0] + 0.10, y - 0.01, 0.36, 0.06, n=20), material=mat, cyclic=True,
                              fill_color="#b9a988")
            up = max(0.0, min(sk["limbs"]["n"]["ankle"][1], sk["limbs"]["f"]["ankle"][1]) - ch.P["ankle_h"])
            gk.stroke(d, gk.ellipse(0.05, y - 0.03, 0.80 - 0.5 * up, 0.085 - 0.05 * up, n=28), material=mat, cyclic=True,
                      fill_color="#cdbd9c")                      # bóng chung: nhỏ lại khi cả người rời đất
            pose = dict(p, x=0.0)                                # máy quay đi theo: nhân vật ở giữa khung
            ch.draw(ch.pen(d, light, lambda q, y=y: np.asarray(q, float) + np.array([0.0, y]), seed=f), pose)
    tag = "_draft" if draft else ""
    frames_dir = paths.out(f"gait{tag}_frames")
    os.makedirs(frames_dir, exist_ok=True)
    gk.render_animation(paths.out(f"gait_raw{tag}.mp4"), frames_dir=frames_dir, start=1, end=END, keep_frames=True)
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(30 * w / 1080))
    hh = FW / 2 * h / w
    for f in range(1, END + 1):                                  # chữ ghi chú đặt bằng PIL lên từng khung
        path = f"{frames_dir}/f{f:04d}.png"
        im = Image.open(path).convert("RGB")
        dr = ImageDraw.Draw(im)
        for _, _, y, label in ROWS:
            py = (hh - (y - 0.62)) / (2 * hh) * h
            dr.text((w / 2, py), label, fill="#6b5a3c", font=font, anchor="ma")
        im.save(path)
    return gk.encode_frames(frames_dir, paths.out(f"gait_test{tag}.mp4"), 24, 1, END)


def keys():
    """Bốn dáng chính của một bước (chạm, xuống, qua, lên) cho đi và chạy, kèm bộ xương."""
    from PIL import Image, ImageDraw, ImageFont
    W, H, fw = 2400, 1800, 20.0
    gk.setup_scene(W, H, frames=(1, 1), frame_width=fw, bg=BG, samples=8)
    d = gk.frame(gk.layer(gk.gp_object("keys"), "keys"), 1)
    mat = gk.material("flat", stroke=None, fill="#ffffff")
    light = char.Light(1.0)
    xs = np.linspace(-7.2, 7.2, 4)
    marks = []
    for (kind, outfit, _, label), y in zip(ROWS, (1.2, -6.3)):
        ch = cast.load("sao", outfit)
        T = motion.GAITS[kind]["T"]
        gk.stroke(d, [(-10, y), (10, y), (10, y - 0.25), (-10, y - 0.25)], material=mat, cyclic=True, fill_color=GROUND_COL)
        for name, x, psi in zip(KEY_NAMES[kind], xs, (0.0, 0.25, 0.5, 0.75)):
            frames = np.arange(-2 * T, psi * T / 2 + 1e-6, 1.0) if psi else np.arange(-2 * T, 1.0, 1.0)
            frames = list(frames[:-1]) + [psi * T / 2]
            poses, infos = cycle(ch, kind, frames)
            p = dict(poses[-1], x=0.0)
            info = ch.draw(ch.pen(d, light, lambda q, x=x, y=y: np.asarray(q, float) + np.array([x, y]), boil_amp=0.0), p)
            marks.append((f"{name} (khung {psi * T / 2 + 1:g})", x, y, info["skeleton"], label))
    path = paths.out("gait_keys.png")
    gk.render_still(path)
    im = Image.open(path).convert("RGB")
    dr = ImageDraw.Draw(im, "RGBA")
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 30)
    big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
    seen = set()
    for name, x, y, sk, label in marks:
        px = lambda q: cast._to_px(np.asarray(q, float) + np.array([x, y]), im.size, fw)
        for j in sk["limbs"].values():
            for a, b in ((j["hip"], j["knee"]), (j["knee"], j["ankle"]), (j["shoulder"], j["elbow"]), (j["elbow"], j["wrist"])):
                dr.line([px(a), px(b)], fill=(20, 60, 200, 230), width=6)
                for q in (a, b):
                    cx, cy = px(q)
                    dr.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(255, 255, 255, 255), outline=(20, 60, 200, 255), width=3)
        tx, ty = cast._to_px((x, y - 0.45), im.size, fw)
        dr.text((tx, ty), name, fill="#3a2030", font=font, anchor="ma")
        if label not in seen:
            seen.add(label)
            lx, ly = cast._to_px((0, y + 5.6), im.size, fw)
            dr.text((lx, ly), label, fill="#3a2030", font=big, anchor="ma")
    im.save(path)
    return path


SCENE_END = 192
SKY, HILL, TREE, TRUNK, PATH = "#cfe6f5", "#b5d8c4", "#8fc3a2", "#a88a6a", "#ecdcc0"
BEATS = ((1, "đứng"), (13, "vào bước"), (24, "đi"), (71, "tăng tốc"), (84, "chạy"), (125, "hãm lại"), (146, "dừng"),
         (158, "vẫy tay"))


def scene_plan(f):
    s = motion._smooth
    return s((f - 70) / 10) * (1 - s((f - 124) / 14)), s((f - 12) / 10) * (1 - s((f - 130) / 14))


def bump(u):
    """0 -> 1 -> 0 trên u trong 0..1."""
    return math.sin(math.pi * min(max(u, 0.0), 1.0)) ** 2


def scene_poses(ch):
    """Đứng, lấy đà, đi, tăng tốc thành chạy, hãm, dừng có nhún, quay mặt ra vẫy tay. Trả về (dáng, thông tin)."""
    s = motion._smooth
    kws, infos = motion.travel(SCENE_END + 1, scene_plan)
    poses = []
    for f, kw in enumerate(kws):
        kw = dict(kw)
        kw["crouch"] += 0.07 * bump((f - 6) / 10) + 0.09 * bump((f - 141) / 14)     # lấy đà trước khi đi; nhún khi dừng
        kw["lean"] += 3.0 * bump((f - 5) / 9) - 2.5 * bump((f - 150) / 16)
        w = s((f - 152) / 9)                                                        # tay gần giơ lên vòng ra phía sau
        if w > 0:
            over = 1 + 0.12 * bump((f - 159) / 8)                                   # vung quá đà một chút rồi về
            a0 = kw["arm_n"][0] + (-202.0 - kw["arm_n"][0]) * w * over
            fl = s((f - 154) / 9)                                                   # cẳng tay đi sau cánh tay 2 khung
            a1 = kw["arm_n"][1] + (-236.0 - kw["arm_n"][1]) * fl + 20.0 * fl * math.sin((f - 160) * 2 * math.pi / 10)
            kw["arm_n"] = (a0, a1)
            kw["yaw"] = -0.5 * s((f - 150) / 7)                                     # đầu quay trước, tay theo sau
            kw["head_tilt"] = kw.get("head_tilt", 0.0) + 5.0 * w + 2.0 * fl * math.sin((f - 162) * 2 * math.pi / 10)
            kw["shoulder_tilt"] = kw.get("shoulder_tilt", 0.0) - 4.0 * w
        poses.append(ch.pose(kw, emotion="happy"))                  # giữ một biểu cảm: đổi mặt giữa chừng trông như giật hình
    return motion.soften(ch, poses), infos


def scene(draft=False):
    """Một cảnh thử: máy quay đi theo, nhân vật tự di chuyển trên mặt đất có vật mốc."""
    w, h = (540, 960) if draft else (1080, 1920)
    fw = 5.6
    gk.setup_scene(w, h, frames=(1, SCENE_END), frame_width=fw, bg=SKY, samples=2 if draft else 8)
    lay = gk.layer(gk.gp_object("stage"), "stage")
    mat = gk.material("flat", stroke=None, fill="#ffffff")
    light = char.Light(1.0)
    ch = cast.load("sao", "daily")
    poses, infos = scene_poses(ch)
    gy, hw, hh = -2.1, fw / 2 + 0.6, fw / 2 * h / w
    rng = np.random.default_rng(3)
    pebbles = [(x, gy - 0.35 - 2.0 * rng.random(), 0.05 + 0.05 * rng.random()) for x in np.arange(-6, 40, 0.37)]
    cam = 0.0

    def fill(d, pts, col):
        gk.stroke(d, pts, material=mat, cyclic=True, fill_color=col)

    for f in range(1, SCENE_END + 1):
        d = gk.frame(lay, f)
        p, info = poses[f], infos[f]
        cam += (p["x"] + info["v"] * 6 - cam) * 0.14                # máy quay đi theo, hơi nhìn về phía trước
        for k in range(-2, 16):                                      # đồi xa trôi chậm, cây trôi vừa: thấy được chiều sâu
            x = k * 4.2 - cam * 0.25
            if abs(x) < hw + 3:
                fill(d, gk.ellipse(x, gy + 0.2, 3.0, 1.5 + 0.4 * (k % 3), n=40), HILL)
        for k in range(-2, 24):
            x = k * 2.6 + 0.8 - cam * 0.55
            if abs(x) < hw + 1:
                fill(d, [(x - 0.07, gy), (x + 0.07, gy), (x + 0.07, gy + 1.5), (x - 0.07, gy + 1.5)], TRUNK)
                fill(d, gk.ellipse(x, gy + 2.2 + 0.2 * (k % 2), 0.75, 1.0, n=28), TREE)
        fill(d, [(-hw, gy), (hw, gy), (hw, -hh - 0.2), (-hw, -hh - 0.2)], PATH)
        for k in range(-8, 44):                                     # cọc mốc cách nhau 1 đơn vị, cùng mặt phẳng với chân
            x = k - cam
            if abs(x) < hw:
                fill(d, [(x - 0.035, gy), (x + 0.035, gy), (x + 0.035, gy - 0.26), (x - 0.035, gy - 0.26)], TICK)
        for px, py, pr in pebbles:
            if abs(px - cam) < hw:
                fill(d, gk.ellipse(px - cam, py, pr * 1.6, pr * 0.7, n=10), TICK)
        sk = ch.skeleton(p)
        sx = p["x"] - cam
        for key in ("f", "n"):
            if info["stance_" + key]:
                fill(d, gk.ellipse(sx + sk["limbs"][key]["ankle"][0] + 0.10, gy - 0.01, 0.36, 0.06, n=20), "#cdbb97")
        up = max(0.0, min(sk["limbs"]["n"]["ankle"][1], sk["limbs"]["f"]["ankle"][1]) - ch.P["ankle_h"])
        fill(d, gk.ellipse(sx + 0.05, gy - 0.03, 0.80 - 0.5 * up, 0.085 - 0.05 * up, n=28), "#d9c8a6")
        ch.draw(ch.pen(d, light, lambda q: np.asarray(q, float) + np.array([-cam, gy]), seed=f), p)
    tag = "_draft" if draft else ""
    frames_dir = paths.out(f"scene{tag}_frames")
    os.makedirs(frames_dir, exist_ok=True)
    gk.render_animation(paths.out(f"scene_raw{tag}.mp4"), frames_dir=frames_dir, start=1, end=SCENE_END, keep_frames=True)
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(40 * w / 1080))
    for f in range(1, SCENE_END + 1):
        path = f"{frames_dir}/f{f:04d}.png"
        im = Image.open(path).convert("RGB")
        label = [name for start, name in BEATS if f >= start][-1]
        ImageDraw.Draw(im).text((w / 2, h * 0.09), label, fill="#3f5f78", font=font, anchor="ma")
        im.save(path)
    return gk.encode_frames(frames_dir, paths.out(f"scene_test{tag}.mp4"), 24, 1, SCENE_END)


if __name__ == "__main__":
    draft = "--draft" in sys.argv
    print(keys() if "keys" in sys.argv else scene(draft) if "scene" in sys.argv else clip(draft))
