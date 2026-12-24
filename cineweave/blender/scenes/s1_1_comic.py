"""Cảnh s1-1 dựng kiểu truyện tranh động: phông nền và nhân vật cùng một nét vẽ (art/comic), mỗi dáng là một bản vẽ riêng.

Nhân vật không bị bẻ khớp: đổi dáng bằng cách đổi bản vẽ, cộng với di chuyển, nhún thở và máy quay.
Lúc nói, miệng nhép theo giọng đọc bằng ba khẩu hình khép/hé/mở (tools/comic_mouths.py ghép vào từng bản vẽ có thoại).
Khung hình 12 fps. sh1 1-84 | sh2 85-216 | sh3 217-324 | sh4 325-468 | sh5 469-708 | sh6 709-900 | sh7 901-1056 |
sh8 1057-1224 | sh9 1225-1428 | sh10 1429-1728.
"""
import json
from pathlib import Path

from cwb import flat

NAME = "s1-1"
OUT = "s1-1-comic"
FPS = 12
CRF = 23
ART = Path(__file__).resolve().parents[1] / "art" / "comic"
# ánh lửa bập bùng ở sh10
GRADE = [(1428, (1, 1, 1))] + [(f, ((1.03, 0.99, 0.95), (0.96, 0.93, 0.90), (1.0, 0.96, 0.92))[(f // 5) % 3]) for f in range(1429, 1729, 5)]
DUSK, FIRE = (1.0, 0.70, 0.55), (0.88, 0.68, 0.54)


def build():
    voice = json.loads((ART.parents[1] / "audio" / f"{NAME}.json").read_text())
    said = {(ln["shot"][5:], ln["who"]): ln for ln in voice["lines"]}
    span = lambda ln: (int(ln["start"] * FPS) + 1, int(ln["end"] * FPS) + 1)
    sc = flat.new_scene(fps=FPS)
    yard = flat.Plate("yard", ART / "bg" / "yard.jpg")
    dusk = flat.Plate("yard_dusk", ART / "bg" / "yard_dusk.jpg", x0=2.0)
    door = flat.Plate("door", ART / "bg" / "door.jpg", x0=4.0)
    room = flat.Plate("room", ART / "bg" / "room.jpg", x0=6.0)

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

    cam = lambda f, plate, u, v, w: flat.camera(sc, f, plate, u, v, w)

    # hình xếp từ xa tới gần: tạo sau thì nằm trước
    g_stand, g_look, g_talk = C("gerwin_stand", 0.185), C("gerwin_look", 0.180), C("gerwin_talk", 0.183)
    f_stand, f_lie = C("fell_stand", 0.072), C("fell_lie", 0.036)
    e_walk, e_beckon, e_kneel = C("ermyn_walk_cup", 0.162), C("ermyn_beckon", 0.172), C("ermyn_kneel", 0.095)
    e_cup, e_weak, e_look = C("ermyn_sit_cup", 0.122), C("ermyn_weak", 0.116), C("ermyn_sit_look", 0.128)
    w_carry, w_child, w_joy, w_thanks = C("wife_carry", 0.158), C("wife_kneel_child", 0.112), C("wife_kneel_joy", 0.112), C("wife_thanks", 0.157)
    child = C("child_stand", 0.098)
    SEAT, MUM, KID, KNT, DOG = (0.360, 0.955), (0.480, 0.965), (0.545, 0.972), (0.235, 0.905), (0.275, 0.990)

    # sh1 (7s): toàn cảnh sân nhà, máy hạ chậm xuống; chưa có ai
    cam(1, yard, 0.50, 0.40, 0.80)
    cam(84, yard, 0.50, 0.60, 0.80)

    # sh2 (11s): Gerwin và Fell bên giếng; người mẹ bế con đi tới từ mép phải
    cam(85, yard, 0.60, 0.69, 0.62)
    cam(216, yard, 0.62, 0.70, 0.58)
    hold(g_stand, 85, 145, 0.455, 0.905)
    hold(g_look, 146, 216, 0.455, 0.905, flip=True)                      # Gerwin ngoảnh nhìn ra đường
    hold(f_stand, 85, 216, 0.395, 0.925)
    w_carry.show(85).walk(85, 216, (0.99, 0.975), (0.74, 0.955), step=5, bob=0.003, rock=0.8)
    w_carry.show(217, False)

    # sh3 (9s): Ermyn từ cửa nhà bước ra, giơ tay gọi người mẹ ("Give him here, goodwife..."), rồi cầm Chén đi tới
    cam(217, yard, 0.36, 0.72, 0.50)
    cam(324, yard, 0.37, 0.74, 0.46)
    a, b, n = (0.300, 0.745), (0.360, 0.940), 248                        # khung 248: quãng nghỉ giữa câu, hạ tay xuống
    t = (n - 217) / (324 - 217)
    mid, smid = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), 0.50 + 0.5 * t
    e_beckon.show(217).walk(217, n, a, mid, scale=(0.50, smid), step=4, bob=0.003, rock=0.8, flip=True)
    e_beckon.show(n, False)
    e_walk.show(n).walk(n, 324, mid, b, scale=(smid, 1.0), step=4, bob=0.003, rock=0.8)
    e_walk.show(325, False)
    e_beckon.lipsync(voice, said["sh3", "Ermyn"], f1=n - 1, flap=True)
    e_walk.lipsync(voice, said["sh3", "Ermyn"], f0=n, flap=True)

    # sh4 (12s): cận cảnh. Người mẹ quỳ ôm con; Ermyn quỳ bên cạnh, cúi xuống với Chén
    cam(325, yard, 0.435, 0.855, 0.29)
    cam(468, yard, 0.435, 0.860, 0.26)
    hold(e_kneel, 325, 468, 0.370, 0.962, flip=True, talk=[said["sh4", "Ermyn"]], sway=0.15)
    hold(w_child, 325, 468, 0.495, 0.968, sway=0.2)

    # sh5 (20s): Ermyn ngồi ghế đá, đưa Chén cho đứa bé; cơn sốt chuyển sang cô
    cam(469, yard, 0.40, 0.795, 0.41)
    cam(708, yard, 0.405, 0.800, 0.40)
    FEVER, JOY = 590, 622
    hold(g_stand, 469, 900, *KNT, scale=0.85)
    hold(f_lie, 469, 1056, *DOG)
    hold(e_cup, 469, FEVER - 1, *SEAT, sway=0.15)
    hold(e_weak, FEVER, 708, *SEAT, shiver=True)
    hold(w_child, 469, JOY - 1, *MUM, sway=0.2)
    hold(w_joy, JOY, 708, MUM[0] + 0.008, MUM[1])                        # đứa bé khỏi bệnh: người mẹ mừng rỡ, con đứng bên
    hold(child, JOY, 1056, *KID)

    # sh6 (16s): người mẹ đứng dậy tạ ơn; Ermyn nói giá phải trả
    cam(709, yard, 0.395, 0.800, 0.40)
    cam(900, yard, 0.40, 0.805, 0.39)
    hold(e_look, 709, 900, *SEAT, talk=[said["sh6", "Ermyn"]], sway=0.15)
    hold(w_thanks, 709, 1056, MUM[0] + 0.005, MUM[1])

    # sh7 (13s): Gerwin hỏi, Ermyn quay sang trả lời
    cam(901, yard, 0.375, 0.795, 0.41)
    cam(1056, yard, 0.375, 0.800, 0.40)
    LISTEN = span(said["sh7", "Ermyn"])[0] + 2                           # hỏi xong, Gerwin hạ tay, ngoảnh nhìn Ermyn mà nghe
    hold(g_talk, 901, LISTEN - 1, KNT[0], KNT[1], scale=0.85, flip=True, talk=[said["sh7", "Gerwin"]])
    hold(g_look, LISTEN, 1056, KNT[0], KNT[1], scale=0.85, flip=True)
    hold(e_look, 901, 1056, *SEAT, flip=True, talk=[said["sh7", "Ermyn"]], sway=0.15)

    # sh8 (14s): Gerwin khắc ba mươi vạch lên cột cửa và thề
    carve = C("gerwin_carve", 0.36, door)
    cam(1057, door, 0.45, 0.58, 0.80)
    cam(1224, door, 0.43, 0.56, 0.66)
    hold(carve, 1057, 1224, 0.462, 0.960, talk=[said["sh8", "Gerwin"]])
    for i in range(30):                                                   # mỗi nhát dao hiện thêm một vạch
        flat.mark(door, 0.356, 0.345 + i * 0.0125, 0.030, 0.0032, (0.20, 0.13, 0.07), 1062 + i * 3, name=f"notch{i}")

    # sh9 (17s): hoàng hôn; người mẹ dắt con đi xa dần; Ermyn run, nhìn về phía đông
    D = lambda name, h: C(name, h, dusk, DUSK)
    dg, df, de, away = D("gerwin_look", 0.180), D("fell_lie", 0.036), D("ermyn_sit_look", 0.128), D("wife_away", 0.150)
    cam(1225, dusk, 0.46, 0.70, 0.60)
    cam(1325, dusk, 0.465, 0.705, 0.58)
    hold(dg, 1225, 1325, KNT[0], KNT[1], scale=0.85, flip=True)
    hold(df, 1225, 1325, *DOG)
    hold(de, 1225, 1428, *SEAT, shiver=True)
    away.show(1225).walk(1225, 1325, (0.50, 0.965), (0.735, 0.940), scale=(1.0, 0.80), step=5, bob=0.003, rock=0.7)
    away.show(1326, False)
    cam(1326, dusk, 0.40, 0.825, 0.35)
    cam(1428, dusk, 0.41, 0.830, 0.33)

    # sh10 (25s): trong nhà bên bếp lửa. Gerwin bế Ermyn vào; cô nằm sốt, gượng dậy nói với anh
    R = lambda name, h: C(name, h, room, FIRE)
    rg, carry, bed = R("gerwin_stand", 0.30), R("carry", 0.30), R("ermyn_bed", 0.17)
    CUT = 1512
    cam(1429, room, 0.50, 0.50, 1.00)
    cam(CUT - 1, room, 0.47, 0.56, 0.86)
    carry.show(1429).walk(1429, CUT - 1, (0.06, 0.975), (0.50, 0.965), step=5, bob=0.004, rock=0.7)
    carry.show(CUT, False)
    cam(CUT, room, 0.69, 0.68, 0.62)
    cam(1728, room, 0.71, 0.70, 0.56)
    hold(rg, CUT, 1728, 0.560, 0.975)
    hold(bed, CUT, 1728, 0.810, 0.905, talk=[said["sh10", "Ermyn"]], sway=0.0, nod=0)
    sc.frame_start, sc.frame_end = 1, 1728
    return sc
