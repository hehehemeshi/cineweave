"""Cảnh s1-1 dựng kiểu truyện tranh động, khung dọc 9:16 (1080x1920). Phông nền và nhân vật cùng một nét vẽ (art/comic),
mỗi dáng là một bản vẽ riêng.

Nhân vật không bị bẻ khớp: đổi dáng bằng cách đổi bản vẽ, cộng với di chuyển, nhún thở và máy quay.
Lúc nói, miệng nhép theo giọng đọc bằng ba khẩu hình khép/hé/mở (tools/comic_mouths.py ghép vào từng bản vẽ có thoại).
Khung dọc hẹp bề ngang nên mỗi shot của kịch bản được chia thành vài cỡ cảnh: toàn cảnh cho hành động, trung cảnh cho người nói.
Phông nền được nối thêm trời và nền đất (tools/comic_plates.py); phần đất phía dưới là chỗ đặt phụ đề.
Khung hình 12 fps. sh1 1-84 | sh2 85-216 | sh3 217-324 | sh4 325-468 | sh5 469-708 | sh6 709-900 | sh7 901-1056 |
sh8 1057-1224 | sh9 1225-1428 | sh10 1429-1728.
"""
import json
from pathlib import Path

from cwb import flat

NAME = "s1-1"
OUT = "s1-1-comic"
FPS = 12
RES = (1080, 1920)
CRF = 27
NEARW = 0.18                                                             # khung hẹp hơn mức này là cận cảnh: hậu cảnh mất nét
ART = Path(__file__).resolve().parents[1] / "art" / "comic"
# ánh lửa bập bùng ở sh10
GRADE = [(1428, (1, 1, 1))] + [(f, ((1.03, 0.99, 0.95), (0.96, 0.93, 0.90), (1.0, 0.96, 0.92))[(f // 5) % 3]) for f in range(1429, 1729, 5)]
DUSK, FIRE = (1.0, 0.70, 0.55), (0.88, 0.68, 0.54)


def build():
    voice = json.loads((ART.parents[1] / "audio" / f"{NAME}.json").read_text())
    said = {(ln["shot"][5:], ln["who"]): ln for ln in voice["lines"]}
    span = lambda ln: (int(ln["start"] * FPS) + 1, int(ln["end"] * FPS) + 1)
    sc = flat.new_scene(fps=FPS, res=RES, ortho=True, samples=4)       # 4 tia: 1,3 giây/khung ở 1080x1920, nét như 6 tia
    meta = json.loads((ART / "bg" / "plates.json").read_text())
    plate = lambda name, x0: flat.Plate(name, ART / "bg" / f"{name}.jpg", x0=x0, **meta[name]).blur(ART / "bg" / f"{name}_soft.jpg")
    yard, dusk, door, room = plate("yard", 0.0), plate("yard_dusk", 2.0), plate("door", 4.0), plate("room", 6.0)
    room.veil(ART / "bg" / "room_shade.png")                             # nền nhà chìm dần vào bóng tối ở mép dưới
    tall = RES[1] / RES[0]

    def C(name, h, plate=yard, tint=None):
        c = flat.Cutout(f"{name}@{plate.ob.name}", ART / "ch" / f"{name}.png", plate, h)
        if tint:
            flat.tint(c, tint)
        for key in ("shut", "half", "open"):                             # khẩu hình miệng của bản vẽ có thoại
            if (ART / "ch" / f"{name}__{key}.png").exists():
                c.variant(key, ART / "ch" / f"{name}__{key}.png")
        if "shut" in c.variants:                                         # bản vẽ gốc đang mở miệng: lúc không nói thì khép lại
            c.mouths = ("shut", "half", None)
            c.face(1, "shut")
        return c

    def hold(c, f0, f1, u, v, scale=1.0, flip=False, talk=(), shiver=False, sway=0.25, nod=None):
        """Giữ một dáng từ f0 tới f1: nhún thở chậm; shiver = run. talk = các câu thoại nói trong dáng này:
        miệng nhép theo giọng (nếu bản vẽ có khẩu hình), người đưa nhẹ theo nhịp nói (nod, độ)."""
        c.show(f0).cut(f0)
        spans = [span(ln) for ln in talk]
        nod = (0.4 if c.variants else 0.9) if nod is None else nod
        for ln in talk:
            if c.variants:
                c.lipsync(voice, ln, f0=f0, f1=f1, flap=True)
        f, k = f0, 0
        while f <= f1:
            speaking = any(a <= f <= b for a, b in spans)
            d = (-1) ** k
            if shiver:
                c.at(f, u + 0.0007 * d, v, scale, tilt=0.15 * d, flip=flip)
                f += 2
            elif speaking and nod:
                c.at(f, u, v, scale, tilt=nod * d, flip=flip, squash=1 + 0.004 * (k % 2))
                f += 4 if nod > 0.5 else 6
            else:
                c.at(f, u, v, scale, tilt=sway * d, flip=flip, squash=1 + 0.005 * (k % 2))
                f += 11
            k += 1
        c.at(f1, u, v, scale, flip=flip)
        c.show(f1 + 1, False)
        return c

    def eye(f, plate, u, v, w, pull=False):
        """Máy nhìn thẳng vào điểm (u, v), khung rộng w. Khung hẹp (cận cảnh) thì hậu cảnh mất nét: nét vẽ của phông to
        gấp mấy lần nét nhân vật, phóng lên sẽ thô. pull = từ đây hậu cảnh rõ/mờ dần tới mốc máy kế tiếp."""
        flat.camera(sc, f, plate, u, v, w)
        plate.focus(f, 1.0 if w <= NEARW else 0.0, pull)

    def cam(f, plate, u, ground, w, at=0.74, pull=False):
        """Khung rộng w, tâm ngang u; đường chân đất v = ground nằm ở at lần chiều cao khung tính từ trên xuống
        (phần dưới đường này dành cho phụ đề)."""
        eye(f, plate, u, ground - (at - 0.5) * w * tall / plate.H, w, pull)

    # hình xếp từ xa tới gần: tạo sau thì nằm trước
    g_stand, g_look, g_talk = C("gerwin_stand", 0.186), C("gerwin_look", 0.181), C("gerwin_talk", 0.184)
    f_stand, f_lie = C("fell_stand", 0.073), C("fell_lie", 0.037)
    e_walk, e_beckon, e_kneel = C("ermyn_walk_cup", 0.168), C("ermyn_beckon", 0.180), C("ermyn_kneel", 0.104)
    e_cup, e_weak, e_look = C("ermyn_sit_cup", 0.131), C("ermyn_weak", 0.125), C("ermyn_sit_look", 0.139)
    w_carry, w_child, w_joy, w_thanks = C("wife_carry", 0.168), C("wife_kneel_child", 0.1235), C("wife_kneel_joy", 0.124), C("wife_thanks", 0.176)
    child = C("child_stand", 0.111)
    SEAT, MUM, KID, KNT, DOG = (0.357, 0.967), (0.488, 0.980), (0.564, 0.994), (0.245, 0.906), (0.204, 0.938)

    # sh1 (7s): từ ngọn tháp trên núi, máy lùi và hạ dần xuống sân nhà; chưa có ai
    eye(1, yard, 0.62, 0.33, 0.30)
    eye(84, yard, 0.50, 0.62, 0.46)

    # sh2 (11s): Gerwin và Fell bên giếng, nghe tiếng chân thì ngoảnh nhìn; rồi người mẹ bế con đi tới
    TURN, CUT2 = 122, 151
    cam(85, yard, 0.440, 0.915, 0.30)
    cam(CUT2 - 1, yard, 0.455, 0.915, 0.28)
    hold(g_stand, 85, TURN - 1, 0.455, 0.905)
    hold(g_look, TURN, CUT2 - 1, 0.455, 0.905, flip=True)
    hold(f_stand, 85, CUT2 - 1, 0.395, 0.925)
    cam(CUT2, yard, 0.845, 0.988, 0.26)
    cam(216, yard, 0.715, 0.980, 0.26)
    w_carry.show(CUT2).walk(CUT2, 216, (0.93, 0.990), (0.70, 0.975), step=5, bob=0.003, rock=0.8)
    w_carry.show(217, False)

    # sh3 (9s): Ermyn từ cửa nhà bước ra, giơ tay gọi người mẹ ("Give him here, goodwife..."), rồi cầm Chén đi tới;
    # máy lùi dần theo bước chân cô
    a, b, n = (0.303, 0.748), (0.357, 0.955), 248                        # khung 248: quãng nghỉ giữa câu, hạ tay xuống
    at_f = lambda f: (f - 217) / (324 - 217)
    pos = lambda f: (a[0] + (b[0] - a[0]) * at_f(f), a[1] + (b[1] - a[1]) * at_f(f))
    size = lambda f: 0.50 + 0.50 * at_f(f)
    e_beckon.show(217).walk(217, n, a, pos(n), scale=(0.50, size(n)), step=4, bob=0.003, rock=0.8, flip=True)
    e_beckon.show(n, False)
    e_walk.show(n).walk(n, 324, pos(n), b, scale=(size(n), 1.0), step=4, bob=0.003, rock=0.8)
    e_walk.show(325, False)
    e_beckon.lipsync(voice, said["sh3", "Ermyn"], f1=n - 1, flap=True)
    e_walk.lipsync(voice, said["sh3", "Ermyn"], f0=n, flap=True)
    cam(217, yard, 0.303, 0.748, 0.105, at=0.72)
    cam(269, yard, pos(269)[0] + 0.004, pos(269)[1], 0.17, at=0.73, pull=True)     # lùi ra: sân nhà rõ dần
    cam(324, yard, 0.365, 0.955, 0.29)

    # sh4 (12s): người mẹ quỳ ôm con; Ermyn quỳ bên cạnh, cúi xuống với Chén. Máy tiến dần vào
    cam(325, yard, 0.437, 0.985, 0.245)
    cam(468, yard, 0.440, 0.985, 0.205)
    hold(e_kneel, 325, 468, 0.368, 0.972, flip=True, talk=[said["sh4", "Ermyn"]], sway=0.15)
    hold(w_child, 325, 468, 0.500, 0.985, sway=0.2)

    # sh5 (20s): Ermyn ngồi ghế đá, đưa Chén cho đứa bé; cơn sốt chuyển sang cô; đứa bé khỏi bệnh
    FEVER, JOY, WIDE = 590, 622, 664
    cam(469, yard, 0.428, 0.980, 0.275)
    cam(FEVER - 1, yard, 0.428, 0.980, 0.255)
    cam(FEVER, yard, 0.3595, 0.967, 0.150, at=0.76)                      # cận Ermyn: run, toát mồ hôi; khung lọt giữa áo choàng
    cam(JOY - 1, yard, 0.3595, 0.967, 0.142, at=0.76)                    # của Gerwin (tới 0.280) và tay người mẹ (từ 0.439)
    cam(JOY, yard, 0.520, 0.992, 0.215)                                  # người mẹ mừng rỡ, đứa bé đứng dậy
    cam(WIDE - 1, yard, 0.520, 0.992, 0.205)
    cam(WIDE, yard, 0.375, 0.985, 0.45)                                  # toàn cảnh: Gerwin và Fell đứng xem từ nãy
    cam(708, yard, 0.377, 0.985, 0.436)
    hold(g_stand, 469, 900, *KNT, scale=0.85)
    hold(f_lie, WIDE, 708, *DOG, scale=0.9)                              # chỉ toàn cảnh mới thấy Fell nằm sau lưng chủ
    hold(e_cup, 469, FEVER - 1, *SEAT, sway=0.15)
    hold(e_weak, FEVER, 708, *SEAT, shiver=True)
    hold(w_child, 469, JOY - 1, *MUM, sway=0.2)
    hold(w_joy, JOY, 708, MUM[0] + 0.008, MUM[1])
    hold(child, JOY, 1056, *KID)

    # sh6 (16s): Ermyn nói giá phải trả (trung cảnh); rồi người mẹ đứng tạ ơn, đứa bé bên cạnh
    TWO = 796
    cam(709, yard, 0.362, 0.967, 0.140, at=0.76)
    cam(TWO - 1, yard, 0.362, 0.967, 0.130, at=0.76)
    cam(TWO, yard, 0.447, 0.990, 0.30)
    cam(900, yard, 0.450, 0.990, 0.285)
    hold(e_look, 709, 900, *SEAT, talk=[said["sh6", "Ermyn"]], sway=0.15)
    hold(w_thanks, 709, 1056, MUM[0] + 0.005, MUM[1])

    # sh7 (13s): Gerwin hỏi (trung cảnh), cắt sang Ermyn quay lại trả lời
    ANSWER = span(said["sh7", "Ermyn"])[0] - 2
    cam(901, yard, 0.246, 0.906, 0.138, at=0.75)
    cam(ANSWER - 1, yard, 0.246, 0.906, 0.132, at=0.75)
    cam(ANSWER, yard, 0.360, 0.967, 0.140, at=0.76)
    cam(1056, yard, 0.360, 0.967, 0.125, at=0.76)
    hold(g_talk, 901, ANSWER - 1, KNT[0], KNT[1], scale=0.85, flip=True, talk=[said["sh7", "Gerwin"]])
    hold(g_look, ANSWER, 1056, KNT[0], KNT[1], scale=0.85, flip=True)
    hold(e_look, 901, 1056, *SEAT, flip=True, talk=[said["sh7", "Ermyn"]], sway=0.15)

    # sh8 (14s): Gerwin khắc ba mươi vạch lên cột cửa và thề
    carve = C("gerwin_carve", 0.385, door)
    cam(1057, door, 0.445, 0.965, 0.36, at=0.76)
    cam(1224, door, 0.435, 0.965, 0.32, at=0.76)
    hold(carve, 1057, 1224, 0.462, 0.965, talk=[said["sh8", "Gerwin"]])
    for i in range(30):                                                   # mỗi nhát dao hiện thêm một vạch
        flat.mark(door, 0.356, 0.345 + i * 0.0125, 0.030, 0.0032, (0.20, 0.13, 0.07), 1062 + i * 3, name=f"notch{i}")

    # sh9 (17s): hoàng hôn; người mẹ dắt con đi xa dần, Ermyn ngồi run; rồi máy theo ánh mắt cô lên rừng tối và ngọn núi
    D = lambda name, h: C(name, h, dusk, DUSK)
    de, away = D("ermyn_sit_look", 0.139), D("wife_away", 0.167)
    LOOK = 1291
    cam(1225, dusk, 0.510, 0.985, 0.41)
    cam(LOOK - 1, dusk, 0.510, 0.985, 0.40)
    hold(de, 1225, 1428, *SEAT, shiver=True)
    away.show(1225).walk(1225, LOOK - 1, (0.48, 0.990), (0.655, 0.962), scale=(1.0, 0.82), step=5, bob=0.003, rock=0.7)
    away.show(LOOK, False)
    cam(LOOK, dusk, 0.375, 0.967, 0.17, at=0.76)
    cam(1312, dusk, 0.375, 0.967, 0.17, at=0.76, pull=True)              # theo ánh mắt cô: rừng và núi rõ dần
    eye(1392, dusk, 0.60, 0.40, 0.32)
    eye(1428, dusk, 0.605, 0.39, 0.31)

    # sh10 (25s): trong nhà bên bếp lửa. Gerwin bế Ermyn vào; cô nằm sốt, gượng dậy nói với anh
    R = lambda name, h: C(name, h, room, FIRE)
    rg, carry, bed = R("gerwin_stand", 0.334), R("carry", 0.323), R("ermyn_bed", 0.218)
    CUT, NEAR, BACK = 1512, span(said["sh10", "Ermyn"])[0] - 2, span(said["sh10", "Ermyn"])[1] + 8
    cam(1429, room, 0.26, 0.985, 0.40)
    cam(CUT - 1, room, 0.50, 0.985, 0.40)
    carry.show(1429).walk(1429, CUT - 1, (0.10, 0.990), (0.50, 0.980), step=5, bob=0.004, rock=0.7)
    carry.show(CUT, False)
    cam(CUT, room, 0.665, 0.905, 0.42, at=0.665)
    cam(NEAR - 1, room, 0.665, 0.905, 0.42, at=0.665)
    cam(NEAR, room, 0.585, 0.905, 0.275, at=0.80)                        # gần hơn lúc Ermyn nói; Gerwin đứng sau giường
    cam(BACK - 1, room, 0.585, 0.905, 0.26, at=0.80)
    cam(BACK, room, 0.665, 0.905, 0.42, at=0.665)
    cam(1728, room, 0.665, 0.905, 0.40, at=0.665)
    hold(rg, CUT, 1728, 0.752, 0.860)                                      # đứng phía chân giường: tay anh không chìa ra ngay trên lưng cô
    hold(bed, CUT, 1728, 0.665, 0.905, talk=[said["sh10", "Ermyn"]], sway=0.0, nod=0)
    sc.frame_start, sc.frame_end = 1, 1728
    return sc
