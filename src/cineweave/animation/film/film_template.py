"""Khung mẫu cho một phim mới (5 giây, 9:16): Sao đi vào trong đêm tuyết, dừng dưới cột đèn và vẫy chào.

Tạo phim mới:  python film.py new <tên>   rồi sửa file <tên>.py theo kịch bản:
    1. SHOTS: tên cảnh, khung đầu, khung cuối (24 khung một giây; cảnh nối liền nhau, bắt đầu từ khung 1).
    2. tracks(): dáng của nhân vật ở từng khung (đi và chạy lấy từ motion.travel, tay và mặt chỉnh bằng acting).
    3. camera(): (tâm x, tâm y, chiều cao khung) cho từng khung.
    4. build(): đặt bối cảnh, đạo cụ, nhân vật lên film.Stage.
    5. TEXTS và BOARD: chữ trên phim và các khung của bảng phân cảnh.
Chạy:  python film.py <tên> all --draft   (kiểm tra -> bảng phân cảnh -> bản nháp -> bảng khung để tự soát)

Nhân vật, trang phục, biểu cảm, bối cảnh và đạo cụ gọi theo tên từ memory/cast; không vẽ lại trong file phim.
"""
import math
import sys

from cineweave.animation.character import acting
from cineweave.animation.character import cast
from cineweave.animation.film import film
from cineweave.animation.motion import motion
from cineweave.animation.stage import sets
from cineweave.animation.character.acting import bump, ramp

NAME = "film_template"
TITLE = "PHIM MẪU"
FPS = 24
SHOTS = [("s1", 1, 72), ("s2", 73, 120)]
END = SHOTS[-1][2]
LAMP = (2.6, 0.45)
STOP_X = 0.4                                   # chỗ Sao dừng lại
SET = sets.load("winter_night", lamp=LAMP)
CHARACTER, OUTFIT = "sao", "winter"

# (chữ, khung đầu, khung cuối, vị trí dọc 0..1, cỡ chữ, vị trí ngang 0..1)
TEXTS = [("Hello!", 84, 120, 0.20, 90, 0.40)]
# Lời đăng phim, viết sau khi người dùng duyệt bản nét; `python film.py <tên> post` soát và ghi ra out/<tên>_post.md.
# title <= 60 ký tự, hook <= 80 ký tự (một câu, khác dòng đầu của description), 3 đến 8 thẻ.
POST = dict(title="", hook="", description="", tags=[])
# (khung, tiêu đề, lời tả) cho bảng phân cảnh
BOARD = [(40, "1 · Toàn cảnh (3 s)", "Sao đi vào từ bên trái."),
         (104, "2 · Trung cảnh (2 s)", "Dừng dưới cột đèn,\nvẫy tay chào.")]


def tracks():
    """{khung: dáng} của Sao và danh sách dấu chân. Chạy đà `pre` khung trước khung 1 để phần mềm (tóc, khăn) đã ổn."""
    ch = cast.load(CHARACTER, OUTFIT)
    pre = 48
    kws, infos = motion.travel(pre + END, lambda f: (0.0, 1.0 - ramp(f - pre, 46, 60)))     # (mức chạy, mức đi)
    dx = STOP_X - kws[-1]["x"]
    for i, kw in enumerate(kws):
        t = i - pre
        kw["x"] += dx
        w = ramp(t, 74, 82)                                                              # giơ tay xa lên vẫy
        wave = (4.0 + 6.0 * bump((t - 78) / 8), 36.0 + 18.0 * math.sin(2 * math.pi * (t - 80) / 10.0) * ramp(t, 78, 84))
        kw["arm_f"] = acting.mix_arm(kw["arm_f"], wave, w)
        kw["shoulder_tilt"] += 4.0 * w
        kw["crouch"] += 0.05 * bump((t - 62) / 10)                                       # lắng xuống khi dừng
        kw["gaze"] = (0.3 + 0.4 * w, 0.4 - 0.4 * w)
        kw["near_mid"] = 1.0
    faces = acting.face_track([(0, 0, acting.face(ch, "happy")), (78, 4, acting.face(ch, "laugh"))], blinks=(34, 70))
    poses = motion.soften(ch, [ch.pose(kw, **faces(i - pre)) for i, kw in enumerate(kws)])
    return {1 + t: poses[pre + t] for t in range(END)}, acting.footprints(poses, infos, 1, pre)


def camera(f, sao):
    """Khung rộng w đơn vị, mặt đất nằm ở gv chiều cao khung tính từ dưới lên."""
    name, t, n = film.shot_at(SHOTS, f)
    u = t / (n - 1.0)
    w, gv = (10.0, 0.30) if name == "s1" else (7.0 - 0.4 * motion._smooth(u), 0.28)
    h = w * 16.0 / 9.0
    cx = -1.6 + 0.8 * u if name == "s1" else STOP_X + 0.7
    return cx, (0.5 - gv) * h, h


def build(frames, res=(1080, 1920), samples=8, tight=False):
    frames = list(frames)
    sao, prints = tracks()
    ch = cast.load(CHARACTER, OUTFIT)
    st = film.Stage(SET, frames, res, samples, FPS)
    for f in frames:
        cam = (sao[f]["x"] + 0.45, 2.3, 5.6) if tight else camera(f, sao)
        st.begin(f, cam)
        st.footprints(prints)
        st.actor(ch, sao[f])


def check():
    sao, _ = tracks()
    return [f"thiếu dáng ở khung {f}" for f in range(1, END + 1) if f not in sao][:3]


if __name__ == "__main__":
    film.main(sys.modules[__name__], sys.argv[1:])
