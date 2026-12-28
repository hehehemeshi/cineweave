"""Bảng so sánh hai bản của một nhân vật: cùng dáng, cùng trang phục, cùng ánh sáng, bản cũ bên trái.

    python sao_compare.py [cũ=sao] [mới=sao3]   -> out/compare_<cũ>_<mới>.jpg

Dùng trước khi cho phim dùng hồ sơ nhân vật mới: người dùng duyệt bảng này (playbook chibi-look-upgrade-pass).
"""
import sys

import numpy as np

from cineweave.animation.character import cast
from cineweave.animation.core import char
from cineweave.animation.core import gpkit as gk
from cineweave.animation import paths as _paths

sys.path.insert(0, str(_paths.FILMS))
from dance_idea import FRONT  # noqa: E402
from cineweave.animation import paths

BG = "#27306a"
# (tên, trang phục, dáng của bản cũ, dáng MỞ của bản mới hoặc None): bản mới đưa tay ra khỏi thân và khỏi đầu để nhìn bóng vẫn đọc được
POSES = [
    ("đứng, tay buông", "daily", dict(FRONT, arm_f=(-78, -84), arm_n=(-102, -96)), dict(arm_f=(-66, -80), arm_n=(-114, -100))),
    ("dồn chân trụ, chống hông", "daily", dict(FRONT, weight=1.0, arm_f=(-50, -150), arm_n=(-115, -100)), dict(arm_f=(-55, -118))),
    ("giơ hai tay", "party", dict(FRONT, crouch=0.10, arm_f=(35, 75), arm_n=(145, 105)), dict(arm_f=(28, 48), arm_n=(152, 132))),
    ("vẫy một tay", "daily", dict(FRONT, weight=-1.0, arm_f=(-75, -85), arm_n=(150, 60), wrist_n=-25), dict(arm_n=(168, 132))),
    ("nhún, gập khuỷu", "elf", dict(FRONT, crouch=0.40, arm_f=(-40, 70), arm_n=(-140, 110)), dict(arm_f=(-32, 62), arm_n=(-148, 118))),
    ("ngồi xổm", "party", dict(FRONT, crouch=0.58, arm_f=(-60, -20), arm_n=(-120, -160)), None),
    ("dang tay ngang", "daily", dict(FRONT, spread=0.18, arm_f=(0, -10), arm_n=(180, 190)), None),
]


def main(old="sao", new="sao6", joints=False):
    from PIL import Image, ImageDraw, ImageFont
    W, H, FW = 3300, 2000, 22.0
    gk.setup_scene(W, H, frames=(1, 1), frame_width=FW, bg=BG, samples=8)
    d = gk.frame(gk.layer(gk.gp_object("cast"), "cast"), 1)
    light = char.Light(1.0)
    xs = np.linspace(-9.0, 9.3, len(POSES))
    rows = {old: 1.2, new: -5.6}
    for cid, y in rows.items():
        for (name, outfit, kw, opened), x in zip(POSES, xs):
            kw = dict(kw, **(opened or {})) if cid == new else kw
            ch = cast.load(cid, outfit)
            ch.draw(ch.pen(d, light, lambda q, x=x, y=y: np.asarray(q, float) + np.array([x, y]), boil_amp=0.0),
                    ch.pose(emotion="happy", **kw))
    path = paths.out(f"compare_{old}_{new}.png")
    gk.render_still(path)
    im = Image.open(path).convert("RGB")
    dr = ImageDraw.Draw(im)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
    small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 34)
    for cid, y in rows.items():
        v = cast.read("characters", cid)["version"]
        px, py = cast._to_px((-10.7, y + 4.6), im.size, FW)
        dr.text((px, py), f"Bản {v} ({cid})", fill="#fff4d6", font=font, anchor="la")
        for (name, outfit, kw, opened), x in zip(POSES, xs):
            kw = dict(kw, **(opened or {})) if cid == new else kw
            ch = cast.load(cid, outfit)
            bad = cast.leg_issues(ch, ch.pose(**kw))
            if joints:
                sk = ch.skeleton(ch.pose(**kw))                    # điểm khớp: vai, khuỷu, cổ tay, hông, gối, cổ chân
                for j in sk["limbs"].values():
                    for a, b, c in (("shoulder", "elbow", "wrist"), ("hip", "knee", "ankle")):
                        pts = [cast._to_px(np.asarray(j[n]) + np.array([x, y]) + np.array([kw.get("x", 0), kw.get("y", 0)]), im.size, FW)
                               for n in (a, b, c)]
                        dr.line(pts, fill="#ffffff", width=3)
                        for q in pts:
                            dr.ellipse([q[0] - 7, q[1] - 7, q[0] + 7, q[1] + 7], fill="#35e0ff", outline="#0b2a3a", width=2)
            px, py = cast._to_px((x, y - 0.35), im.size, FW)
            dr.text((px, py), name, fill="#cfd6ff", font=small, anchor="ma")
    out = path.replace(".png", ".jpg")
    im.save(out, quality=92)
    return out


if __name__ == "__main__":
    print(main(*sys.argv[1:3]))
