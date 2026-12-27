"""Bảng nhân vật: bốn dáng chính, hai kiểu ánh sáng. Chạy: python sheet.py -> out/sheet.png"""
import sys
import numpy as np
from cineweave.animation.core import gpkit as gk
from cineweave.animation.core import char
from cineweave.animation import paths

sc = gk.setup_scene(1080, 1920, frames=(1, 1), bg="#f3ead8" if "--paper" in sys.argv else "#27325c", samples=8)
ob = gk.gp_object("girl")
lay = gk.layer(ob, "girl")
d = gk.frame(lay, 1)

def place(x, y, s):
    return lambda q: np.asarray(q, float) * s + np.array([x, y])

R = char.REST
poses = [   # (dáng, ánh sáng: 0 trăng / 1 đèn ấm, (x, y, cỡ)): bốn dáng chính của đoạn phim
    (dict(R, front=1, arm_f=(-80, 150), arm_n=(-100, 30), pitch=0.6), 0.0, (-2.2, 0.6, 1.0)),                 # ôm sao
    (dict(R, crouch=0.42, sy=0.86, lean=5, arm_f=(-62, -48), arm_n=(-118, -100), pitch=0.9, brow=1, mouth=0.1),
     0.0, (-2.2, -6.2, 1.0)),                                                                                 # lấy đà
    (dict(R, sy=1.10, lean=-13, arm_f=(42, 50), arm_n=(-125, -110), pitch=1.0, toe=40, brow=1, mouth=0.5, y=0.3),
     0.0, (2.0, 0.6, 1.0)),                                                                                   # với
    (dict(R, star=0, happy=1, mouth=1.0, arm_f=(34, 78), arm_n=(148, 100), yaw=0.2, head_tilt=-5, sy=1.04),
     1.0, (2.2, -6.2, 1.0)),                                                                                  # reo mừng
]
for i, (p, w, (x, y, s)) in enumerate(poses):
    pen = char.Pen(d, char.Light(w), place(x, y, s), scale=s, seed=i)
    char.draw_girl(pen, p)
print(gk.render_still(paths.out("sheet.png")))
