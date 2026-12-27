"""Bảng ý tưởng cho phim nhảy lặp vòng "Jingle Loop": 8 dáng chính của một vòng 8 ô nhịp (điệp khúc Jingle Bells,
32 phách = 320 khung = 13,3 giây). Dáng 8 nối về dáng 1 nên phim lặp không thấy mối nối.

    python dance_idea.py        -> out/dance_idea.jpg (và in lỗi tay nếu có)
"""
import numpy as np

from cineweave.animation.character import cast
from cineweave.animation.core import char
from cineweave.animation.core import gpkit as gk
from cineweave.animation import paths

FRONT = dict(turn=0.0, yaw=0.0, far_mid=1.0, near_mid=1.0)
HIP_F, HIP_N = (-22.0, -118.0), (-158.0, -62.0)            # tay chống hông
SHAKE_F, SHAKE_N = (-48.0, 78.0), (-132.0, 102.0)          # nắm tay ngang vai (lắc chuông)


def mirror(kw):
    """Dáng soi gương trái-phải (nhìn thẳng)."""
    m = dict(kw)
    flip = lambda a: tuple(180.0 - v if v >= 0 else -180.0 - v for v in a)
    m["arm_f"], m["arm_n"] = flip(kw.get("arm_n", cast.POSE["arm_n"])), flip(kw.get("arm_f", cast.POSE["arm_f"]))
    ff, fn = kw.get("foot_f", (0, 0, 0)), kw.get("foot_n", (0, 0, 0))
    m["foot_f"], m["foot_n"] = (-fn[0], fn[1], fn[2]), (-ff[0], ff[1], ff[2])
    for k in ("lean", "hip_shift", "head_tilt", "shoulder_tilt"):
        if k in kw:
            m[k] = -kw[k]
    return m


SHAKE = dict(FRONT, arm_f=SHAKE_F, arm_n=SHAKE_N, lean=6, hip_shift=-0.07, head_tilt=-7, crouch=0.08)
POINT = dict(FRONT, arm_f=(34.0, 40.0), arm_n=HIP_N, lean=-5, hip_shift=0.05, head_tilt=5,
             foot_n=(-0.26, 0.0, -24.0), crouch=0.05)
WAVE = dict(FRONT, arm_f=SHAKE_F, arm_n=(176.0, 170.0), lean=-8, hip_shift=0.06, head_tilt=6, foot_n=(-0.34, 0.22, -22.0))
STAR = dict(FRONT, y=0.5, arm_f=(38.0, 58.0), arm_n=(142.0, 122.0), spread=0.22, foot_f=(0.0, 0.0, 30.0), foot_n=(0.0, 0.0, 30.0))
HIPS = dict(FRONT, arm_f=HIP_F, arm_n=HIP_N, crouch=0.12, head_tilt=8, hip_shift=0.05, lean=-3)

KEYS = [("1 · Lắc chuông", "ô 1 · phách 1-4", "Hai nắm tay lắc ngang vai,\nhông đưa sang trái", SHAKE, "happy"),
        ("2 · Lắc chuông", "ô 2 · phách 5-8", "Đổi bên, mỗi phách\nmột nhịp nhún", mirror(SHAKE), "happy"),
        ("3 · Vung tay", "ô 3 · phách 9-12", "Một tay vung cao, tay kia\nchống hông, gõ gót", POINT, "laugh"),
        ("4 · Vung tay", "ô 4 · phách 13-16", "Đổi bên", mirror(POINT), "laugh"),
        ("5 · Đá chân", "ô 5 · phách 17-20", "Một tay duỗi ngang, đá chân\nsang bên theo phách", WAVE, "happy"),
        ("6 · Đá chân", "ô 6 · phách 21-24", "Đổi bên", mirror(WAVE), "happy"),
        ("7 · Bật sao", "ô 7 · phách 25-28", "Bật lên hai lần,\ntay chân dang hình sao", STAR, "laugh"),
        ("8 · Chống hông", "ô 8 · phách 29-32", "Nhún chống hông, nghiêng đầu,\nrồi về lại dáng 1 (lặp)", HIPS, "happy")]


def main(outfit="elf", path=paths.out("dance_idea")):
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
    mid = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
    small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 26)
    W, H, FW = 2400, 2700, 15.0
    hh = FW / 2 * H / W
    gk.setup_scene(W, H, frames=(1, 1), frame_width=FW, bg="#f3ead8", samples=8)
    d = gk.frame(gk.layer(gk.gp_object("cast"), "cast"), 1)
    ch = cast.load("sao", outfit)
    light = char.Light(1.0)
    cells, bad = [], []
    for i, (name, count, note, kw, emo) in enumerate(KEYS):
        x = (i % 4 - 1.5) * 3.6
        y = hh - 6.6 - (i // 4) * 7.6
        p = ch.pose(kw, emotion=emo)
        bad += [f"{name}: {m}" for m in cast.pose_issues(ch, p)]
        ch.draw(ch.pen(d, light, lambda q, x=x, y=y: np.asarray(q, float) + np.array([x, y]), boil_amp=0.0), p)
        cells.append((name, count, note, x, y))
    gk.render_still(path + ".png")
    im = Image.open(path + ".png").convert("RGB")
    dr = ImageDraw.Draw(im)
    dr.text((W / 2, 40), "Jingle Loop · điệu nhảy Giáng Sinh lặp vòng (8 ô nhịp = 13,3 giây)", fill="#3a2030", font=font, anchor="ma")
    dr.text((W / 2, 104), "Nhạc: điệp khúc Jingle Bells, 144 phách/phút. Dáng 8 nối về dáng 1.", fill="#5a4a50", font=small, anchor="ma")
    for name, count, note, x, y in cells:
        px, py = cast._to_px((x, y - 0.35), im.size, FW)
        dr.text((px, py), name, fill="#3a2030", font=mid, anchor="ma")
        dr.text((px, py + 42), count, fill="#b0303a", font=small, anchor="ma")
        dr.multiline_text((px, py + 80), note, fill="#5a4a50", font=small, anchor="ma", align="center")
    im.save(path + ".jpg", quality=92)
    for b in bad:
        print("LỖI", b)
    print(path + ".jpg")


if __name__ == "__main__":
    main()
