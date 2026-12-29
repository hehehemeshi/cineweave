"""greet: cảnh 10 giây "vẫy tay chào" của Sao tỉ lệ anime, chiều tối dưới ánh đèn ấm.

    python greet.py prev 1 240 12 [--close]     dải khung xem nhanh bằng PIL                 -> out/greet_prev.png
    python greet.py still 120 --pass refine     một khung render bằng Grease Pencil          -> out/greet_refine_0120.png
    python greet.py render --pass refine --jobs 4 --force                                    -> out/greet_refine.mp4

Cảnh dùng lại toàn bộ máy của turn.py (mô phỏng tóc và khăn, xuất Grease Pencil, khâu ghép finish.py): tệp này nạp một
BẢN RIÊNG của turn.py rồi thay phần diễn (T, pose_at, gust, ONES), hướng sáng, bộ màu theo cảnh và phông chiều tối.
Cảnh turn không bị đụng tới.

Diễn: (1) Sao đứng chờ, nhìn ra xa bên trái khung; (2) mắt liếc trước, đầu quay theo: nhận ra người quen; (3) lấy đà
(nhún nhẹ) rồi tay bên gần vung từ sau lưng vòng ra bên hông lên cao, vượt quá đích rồi lắng; (4) vẫy năm nhịp, bàn tay
đi sau cẳng tay, đầu nghiêng, mắt cười; (5) nhịp vẫy chậm lại, tay hạ một chút, mắt mở nhìn máy quay.
"""
import importlib.util
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def _load_base():
    spec = importlib.util.spec_from_file_location("greet_base", os.path.join(HERE, "turn.py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules["greet_base"] = m
    spec.loader.exec_module(m)
    return m


B = _load_base()
an, track, FPS, END = B.an, B.track, B.FPS, B.END
import finish                                                                                # noqa: E402

RAISE = (84, 100)                                 # tay vung lên
WAVE0, WAVE1, PERIOD = 100, 180, 16               # vẫy: năm nhịp, mỗi nhịp 16 khung
SIDE = 1                                          # tay vẫy: tay trái của nhân vật (bên phải khung, bên gần máy quay)
LIGHT = np.array([0.52, 0.58, 0.63])              # đèn chính ở phía phải, trước mặt: cùng hướng với cảnh turn đã duyệt
LIGHT = LIGHT / np.linalg.norm(LIGHT)

T = dict(
    head_yaw=track([(1, -46, "io"), (40, -50, "io"), (60, -48, "io"), (72, 9, "io"), (80, 4, "io"), (100, 6, "io"),
                    (186, 8, "io"), (240, 5, "io")]),
    head_pitch=track([(1, 6, "io"), (40, 9, "io"), (60, 7, "io"), (66, -3, "io"), (74, 2, "io"), (84, -3, "io"),
                      (96, 4, "io"), (106, 1, "io"), (240, 1, "io")]),
    head_roll=track([(1, -2, "io"), (60, -2, "io"), (72, 3, "io"), (84, 0, "io"), (100, 6, "io"), (112, 9, "io"),
                     (176, 8, "io"), (200, 4, "io"), (240, 4, "io")]),
    body_yaw=track([(1, -32, "io"), (64, -32, "io"), (82, 6, "io"), (94, 16, "io"), (104, 13, "io"), (240, 13, "io")]),
    twist=track([(1, -6, "io"), (60, -6, "io"), (74, 10, "io"), (92, -2, "io"), (104, -4, "io"), (240, -4, "io")]),
    lean=track([(1, 1.5, "io"), (78, 1.5, "io"), (86, 4, "io"), (96, -1, "io"), (106, 1, "io"), (240, 1, "io")]),
    shrug=track([(1, 0, "io"), (80, 0, "io"), (86, -0.02, "io"), (96, 0.06, "io"), (108, 0.035, "io"), (184, 0.035, "io"),
                 (204, 0.015, "io"), (240, 0.015, "io")]),
    # Thân phản ứng với tay giơ: lồng ngực ngả khỏi tay vẫy, vai bên tay giơ cao hơn, đường khuy và đai lưng nghiêng theo
    # (thân đứng thẳng đối xứng trong khi một tay giơ quá đầu thì là hình nộm).
    roll=track([(1, -1.2, "io"), (70, -1.2, "io"), (84, 0.5, "io"), (96, 4.2, "io"), (110, 3.4, "io"), (240, 3.4, "io")]),
    bounce=track([(1, 0, "io"), (80, 0, "io"), (86, -0.035, "io"), (95, 0.045, "io"), (102, 0, "io"), (240, 0, "io")]),
    # mặt
    eye=track([(1, 1, "io"), (28, 1, "lin"), (30, 0, "lin"), (32, 0, "lin"), (35, 1, "io"), (104, 1, "lin"),
               (107, 0, "lin"), (150, 0, "lin"), (154, 1, "io"), (206, 1, "lin"), (208, 0, "lin"), (210, 0, "lin"),
               (213, 1, "io"), (240, 1, "io")]),
    joy=track([(1, 0, "io"), (103, 0, "lin"), (107, 1, "io"), (150, 1, "lin"), (154, 0, "io"), (240, 0, "io")]),
    wide=track([(1, 0, "io"), (62, 0, "out"), (68, 1.0, "io"), (84, 0.6, "io"), (100, 0, "io"), (240, 0, "io")]),
    squint=track([(1, 0, "io"), (90, 0, "io"), (104, 0.5, "io"), (154, 0.5, "io"), (170, 0.35, "io"), (240, 0.35, "io")]),
    smile=track([(1, 0.05, "io"), (72, 0.05, "io"), (90, 0.85, "io"), (240, 0.9, "io")]),
    mouth=track([(1, 0, "io"), (66, 0, "out"), (71, 0.32, "io"), (80, 0.25, "io"), (92, 0.7, "io"), (176, 0.72, "io"),
                 (196, 0.3, "io"), (240, 0.25, "io")]),
    # mày lúc cười: thả lỏng, đầu mày hơi nhấc (đầu mày thấp + đuôi mày cao đọc thành nghiêm hay kênh kiệu)
    brow_tilt=track([(1, 0, "io"), (72, 0, "io"), (92, 0.45, "io"), (240, 0.45, "io")]),
    brow=track([(1, 0, "io"), (60, 0, "out"), (67, 0.9, "io"), (100, 0.55, "io"), (240, 0.45, "io")]),
    # mắt liếc về phía máy quay TRƯỚC khi đầu quay (mắt dẫn đầu), rồi nhìn thẳng máy quay
    gaze=track([(1, (0.0, 0.05), "io"), (54, (0.0, 0.05), "out"), (59, (0.7, 0.0), "io"), (66, (0.5, 0.0), "io"),
                (74, (-0.08, 0.0), "io"), (240, (-0.08, 0.0), "io")]),
    cam=track([(1, (0.31, 4.54, 2.62), "io"), (100, (0.31, 4.54, 2.62), "io"), (240, (0.37, 4.62, 2.48), "io")]),
)

# ---- tay vẫy: cổ tay, hướng khuỷu và hướng bàn tay theo toạ độ thân
_REST_W = (SIDE * 0.07, an.POSE["hand_y"], an.POSE["hand_z"])
_W = track([(1, _REST_W, "io"), (RAISE[0], _REST_W, "in"), (88, (SIDE * 0.66, 3.16, -0.22), "lin"),
            (92, (SIDE * 1.06, 3.66, 0.14), "out"), (96, (SIDE * 1.15, 4.95, 0.20), "io"), (RAISE[1], (SIDE * 1.10, 4.78, 0.20), "io"),
            (WAVE1, (SIDE * 1.10, 4.78, 0.20), "io"), (204, (SIDE * 1.06, 4.64, 0.20), "io"), (240, (SIDE * 1.06, 4.62, 0.20), "io")])
_HINT = track([(1, (SIDE * 1.0, -0.15, -0.50), "io"), (RAISE[0], (SIDE * 1.0, -0.15, -0.50), "io"),
               (94, (SIDE * 1.0, -0.90, 0.02), "io"), (240, (SIDE * 1.0, -0.90, 0.02), "io")])
_UP = track([(1, 0.0, "io"), (85, 0.0, "io"), (90, 1.0, "io"), (240, 1.0, "io")])            # 0 = dáng tay chắp, 1 = theo cẳng tay
TOP_FROM = 90                                     # từ khung này cả tay vẽ trước thân, khăn và đầu


def _swing(f):
    """Góc vẫy của cẳng tay (rad) ở khung f: năm nhịp, biên độ vào dần, cuối đoạn tắt dần còn một nhịp nhỏ."""
    if f < WAVE0 - 2:
        return 0.0
    env = B._ease((f - (WAVE0 - 2)) / 8.0, "io") * (1.0 - 0.82 * B._ease((f - (WAVE1 - 14)) / 34.0, "io"))
    return math.radians(21.0) * env * math.sin(2 * math.pi * (f - WAVE0) / PERIOD)


def arm_at(f):
    """Tay vẫy ở khung f. Cổ tay đi theo cung quanh khuỷu; bàn tay đi sau cẳng tay ba khung và gập thêm ở cổ tay."""
    w = np.array(_W(f), float)
    th = _swing(f)
    w = w + np.array([SIDE * 0.72 * math.sin(th), -0.72 * (1 - math.cos(th)), 0.0])
    lag = _swing(f - 3)
    # cổ tay gập: bàn tay nghiêng 1,75 lần góc vẫy của ba khung trước (đi sau và văng quá cẳng tay); lúc vung lên bàn tay
    # rủ theo sau cẳng tay rồi bật thẳng khi tay tới đỉnh
    droop = 26.0 * B._ease((f - 86) / 5.0, "io") * (1 - B._ease((f - 93) / 6.0, "io"))
    flop = -SIDE * (math.degrees(1.75 * lag - th) + 4.0) + SIDE * droop
    return dict(w=tuple(w), hint=_HINT(f), flop=flop, hd_mix=_UP(f), top=f >= TOP_FROM, palm=1.0 if f >= TOP_FROM else 0.0)


LEAN0 = 10.0    # thân hơi ngả về máy quay: các vòng ngang (đai, gấu áo, khăn) thành cung, hết thẳng như thước kẻ


def pose_at(f):
    breath = 0.008 * math.sin(2 * math.pi * f / 76.0)
    sway = 0.5 * math.sin(2 * math.pi * f / 130.0 + 0.6)
    th = _swing(f - 2)                                                       # thân đáp lại tay vẫy, trễ hai khung
    by = T["body_yaw"](f)
    p = dict(an.POSE, pos=(0.012 * T["roll"](f), T["bounce"](f) + 0.010 * abs(math.sin(th * 4.3))), body_yaw=by, lean=T["lean"](f) + LEAN0,
             body_roll=sway - math.degrees(th) * 0.045 + T["roll"](f), shrug=T["shrug"](f) + breath,
             head_yaw=T["head_yaw"](f), head_pitch=T["head_pitch"](f), twist=T["twist"](f),
             skirt_lag=T["body_yaw"](max(f - 3, 1)) - by,
             head_roll=T["head_roll"](f) + sway * 0.6 + math.degrees(th) * 0.10,
             arms={SIDE: arm_at(f)})
    e = dict(an.EXPR, open=T["eye"](f), joy=T["joy"](f), wide=T["wide"](f), squint=T["squint"](f), smile=T["smile"](f),
             mouth=T["mouth"](f), brow=T["brow"](f) + 0.6 * T["joy"](f), brow_tilt=T["brow_tilt"](f), gaze=T["gaze"](f))
    return p, e


def gust(f):
    """Gió chiều nhẹ hơn cảnh turn; một cơn nhỏ lúc cô bé đứng chờ, một cơn lúc vẫy."""
    t = f / FPS
    # Chiều lặng gió: gió nền gần bằng không để đuôi khăn và tóc RỦ THEO TRỌNG LỰC. Gió nền 0,26 thổi ngang giữ đuôi khăn
    # nằm chéo 30-38 độ ở mọi khung, đọc thành khăn cứng không biết rơi. Chỉ còn hai cơn nhẹ cho tóc và khăn có nhịp.
    g = 0.045 + 0.02 * math.sin(2 * math.pi * t / 3.7 + 0.4) + 0.012 * math.sin(2 * math.pi * t / 1.31 + 1.1)
    g += 0.045 * math.exp(-((f - 34) / 15.0) ** 2) + 0.05 * math.exp(-((f - 150) / 26.0) ** 2)
    return min(max(g, 0.02), 0.80)


# ---- gắn phần riêng của cảnh vào bản riêng của turn.py
POST = dict(
    title="She Spots You Across the Snow | 10 Second Anime Wave",
    hook="Watch her eyes find you a beat before she turns.",
    description=(
        "Dusk, falling snow, warm lamps. Sao is waiting, looking the other way. Her eyes catch someone she knows, her "
        "head follows, and her hand comes out from behind her back into a big mitten wave.\n\n"
        "2D animation made in Blender with Grease Pencil, every frame drawn by code, 60 fps."),
    tags=["#anime", "#animation", "#2danimation", "#blender", "#greasepencil", "#winter", "#cozy", "#shorts"])
B.NAME, B.SCRIPT, B.POST = "greet", os.path.abspath(__file__), POST
B.T, B.pose_at, B.gust, B.LIGHT = T, pose_at, gust, LIGHT
# gió thổi về bên phải khung: lúc cô bé nhìn sang trái tóc bay ra sau gáy (gió ngược chiều mặt), không vắt ngang mặt
B.WIND = np.array([1.0, 0.05, 0.12]) / np.linalg.norm([1.0, 0.05, 0.12])
B.ONES = ((56, 104),)                             # nhận ra, quay đầu, vung tay: vẽ từng khung
B.PREV_BG = "#3b4677"
# Nhân vật của cảnh này: Sao tỉ lệ phim (khoảng 7 đầu); GREET_CHAR=sao_anime để dựng lại bản 6 đầu cũ
CHAR = os.environ.get("GREET_CHAR", "sao_film")
B._C = an.Character(CHAR)
# Ba cách chiếu sáng của cảnh (đổi bằng biến môi trường GREET_LOOK): hướng đèn chính của hình vẽ, màu khâu ghép, bộ màu
LOOKS = dict(
    front=dict(light=(0.52, 0.58, 0.63), look=finish.DUSK, set=finish.DUSK_SET),              # bản đầu: đèn từ phía máy quay
    lamp=dict(light=(-0.52, 0.66, 0.54), look=finish.DUSK_LAMP, set=finish.DUSK_SET),          # đèn lồng gần, trên bên trái
    back=dict(light=(0.74, 0.40, -0.54), look=finish.DUSK_BACK, set=finish.DUSK_BACK_SET))     # ngược sáng theo đèn sau lưng
LOOK_NAME = os.environ.get("GREET_LOOK", "lamp")
_LK = LOOKS[LOOK_NAME]
LIGHT = np.array(_LK["light"]) / np.linalg.norm(_LK["light"])
B.LIGHT = LIGHT
B.LOOK = dict(_LK["look"])
B.PAL_LOOK = lambda pal: finish.scene_palette(pal, _LK["set"])
art_at, held, palette, sim, character = B.art_at, B.held, B.palette, B.sim, B.character


if __name__ == "__main__":
    B.main()
