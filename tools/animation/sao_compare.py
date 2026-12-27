"""Bảng so sánh hai bản của một nhân vật: cùng dáng, cùng trang phục, cùng ánh sáng, bản cũ bên trái.

    python sao_compare.py [cũ=sao] [mới=sao3]   -> out/compare_<cũ>_<mới>.jpg

Dùng trước khi cho phim dùng hồ sơ nhân vật mới: người dùng duyệt bảng này (playbook chibi-look-upgrade-pass).
"""
import sys

import numpy as np

from cineweave.animation.character import cast
from cineweave.animation.core import char
from cineweave.animation.core import gpkit as gk
from dance_idea import FRONT
from cineweave.animation import paths

BG = "#27306a"
POSES = [
    ("đứng, tay buông", "elf", dict(FRONT, arm_f=(-78, -84), arm_n=(-102, -96))),
    ("dồn chân trụ, chống hông", "daily", dict(FRONT, weight=1.0, arm_f=(-50, -150), arm_n=(-115, -100))),
    ("giơ hai tay", "party", dict(FRONT, crouch=0.10, arm_f=(35, 75), arm_n=(145, 105))),
    ("vẫy một tay", "winter_noscarf", dict(FRONT, weight=-1.0, arm_f=(-75, -85), arm_n=(150, 60), wrist_n=-25)),
    ("nhún, gập khuỷu", "elf", dict(FRONT, crouch=0.40, arm_f=(-40, 70), arm_n=(-140, 110))),
    ("dang tay ngang", "daily", dict(FRONT, spread=0.18, arm_f=(0, -10), arm_n=(180, 190))),
]


def main(old="sao", new="sao4"):
    from PIL import Image, ImageDraw, ImageFont
    W, H, FW = 3000, 2000, 20.0
    gk.setup_scene(W, H, frames=(1, 1), frame_width=FW, bg=BG, samples=8)
    d = gk.frame(gk.layer(gk.gp_object("cast"), "cast"), 1)
    light = char.Light(1.0)
    xs = np.linspace(-8.1, 8.1, len(POSES))
    rows = {old: 1.2, new: -5.6}
    for cid, y in rows.items():
        for (name, outfit, kw), x in zip(POSES, xs):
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
        px, py = cast._to_px((-9.7, y + 4.6), im.size, FW)
        dr.text((px, py), f"Bản {v} ({cid})", fill="#fff4d6", font=font, anchor="la")
        for (name, outfit, kw), x in zip(POSES, xs):
            ch = cast.load(cid, outfit)
            bad = cast.leg_issues(ch, ch.pose(**kw))
            px, py = cast._to_px((x, y - 0.35), im.size, FW)
            dr.text((px, py), name, fill="#cfd6ff", font=small, anchor="ma")
    out = path.replace(".png", ".jpg")
    im.save(out, quality=92)
    return out


if __name__ == "__main__":
    print(main(*sys.argv[1:3]))
