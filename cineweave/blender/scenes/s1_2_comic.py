"""Cảnh s1-2 (nửa đêm: lãnh chúa Ragnald tới bắt người giữ giếng và cướp Chén), truyện tranh động khung dọc 9:16.

Cùng cách dựng với s1_1_comic: phông nền và nhân vật một nét vẽ (art/comic), mỗi dáng một bản vẽ, miệng nhép theo giọng.
Phông đêm là chính các phông của s1-1 nhuộm ánh trăng (tools/comic_plates.py). Thêm cho cảnh đêm: quầng sáng đuốc bập bùng
(flat.Glow), hình cắt nhuộm màu ánh đuốc, và xử lý sau render (cwb/post.py) cho đoạn Gerwin bị đánh ngất: chớp sáng, hình
nhoè, tối viền, tối dần.

Ba chỗ đặt máy ngoài trời: CỬA (phông door_night, Gerwin đứng trên ngưỡng cửa, nhìn sang phải); ĐOÀN (phông yard_night, đoàn
Greyhallow đứng trước giếng, nhìn sang trái, máy nhìn từ phía cửa ra); TOÀN (phông yard_night, toàn cảnh ngôi nhà và cả hai
bên). Khung hình 12 fps. sh1 1-96 | sh2 97-240 | sh3 241-408 | sh4 409-552 | sh5 553-804 | sh6 805-1200 | sh7 1201-1320 |
sh8 1321-1392 | sh9 1393-1500 | sh10 1501-1632 | sh11 1633-1776.
"""
import json
import math
import random

from PIL import Image

from cwb import flat, post
from cwb.comic import ART, Stage

NAME = "s1-2"
OUT = "s1-2-comic"
FPS = 12
RES = (1080, 1920)
CRF = 27
END = 1776
# nhân màu hình cắt (ánh sáng tuyến tính): bên bếp lửa, dưới ánh đuốc, dưới trăng
FIRE, TORCH, MOON = (0.88, 0.68, 0.54), (0.86, 0.60, 0.38), (0.26, 0.30, 0.42)
FIGHT, HIT1, HIT2, BLOW = 1233, 1250, 1286, 1337                         # sh7-sh8: xông vào, nhát gươm, Fell bị đánh, Gerwin bị đánh
GO = 1561                                                                 # sh10: đoàn người quay đi

_rnd = random.Random(12)
_flick = [(f, tuple(c * (1 + _rnd.uniform(-0.035, 0.035)) for c in (1.0, 0.97, 0.93))) for f in range(97, 1633, 4)]
GRADE = [(1, (1, 1, 1)), (96, (1, 1, 1))] + _flick + [(1633, (1, 1, 1))]   # lửa bếp và đuốc bập bùng từ sh2 tới sh10

# ngọn lửa đuốc trong từng bản vẽ lính: (lệch ngang tính từ giữa hình, theo bề rộng hình; độ cao theo chiều cao hình)
# (soldier_k, soldier_g, soldier_b_y, soldier_c_n: cùng bản vẽ, khác màu râu tóc; xem bảng TONE trong tools/comic_cutouts.py)
FLAME = {n: (-0.415, 0.895) for n in ("soldier", "soldier_k", "soldier_g", "soldier_b", "soldier_b_y")}
# phần chiều cao hình cắt mà thân người chiếm (từ gót tới đỉnh đầu): bản vẽ lính còn ngọn đuốc, mũi giáo cao quá đầu
BODY = {"soldier": 0.950, "soldier_k": 0.950, "soldier_g": 0.950, "soldier_b": 0.941, "soldier_b_y": 0.941,
        "soldier_c": 0.886, "soldier_c_n": 0.886}


def lying(name, length):
    """Chiều cao của một hình nằm dài length (theo bề ngang phông)."""
    w, h = Image.open(ART / "ch" / f"{name}.png").size
    return length * h / w


def build():
    st = Stage(NAME, fps=FPS, res=RES, samples=4, layers=48)
    sc, L = st.sc, st.lines
    C, hold, cam, eye, span = st.C, st.hold, st.cam, st.eye, st.span
    room, yard, door = st.plate("room"), st.plate("yard_night"), st.plate("door_night")
    room.veil(ART / "bg" / "room_shade.png")                             # nền nhà chìm dần vào bóng tối ở mép dưới
    R = lambda name, h, **kw: C(name, h, room, FIRE, **kw)
    Y = lambda name, h, tint=TORCH, **kw: C(name, h, yard, tint, **kw)
    D = lambda name, h, **kw: C(name, h, door, TORCH, **kw)
    l_g1, l_rag, l_g2, l_odr, l_g3, l_cmd = L[3], L[4], L[5], L[6], L[7], L[8]

    # ================= sh1 (8s): nửa đêm, sương giá: vầng trăng trên ngọn tháp Greyhallow, máy hạ xuống ngôi nhà, khe cửa hắt ánh bếp
    eye(1, yard, 0.600, 0.150, 0.36)
    eye(14, yard, 0.600, 0.150, 0.36)
    eye(84, yard, 0.400, 0.620, 0.44)
    eye(96, yard, 0.400, 0.625, 0.44)
    shut = json.loads((ART / "ch" / "props.json").read_text())["door_shut"]         # cánh cửa còn đóng, ánh bếp hắt qua khe cửa
    DOORWAY = (shut["u"], 0.738)                                              # ngưỡng cửa ngôi nhà trên phông toàn cảnh
    hold(C("door_shut", shut["h"], yard), 1, 96, shut["u"], shut["v"], sway=0.0, nod=0, breathe=0.0)
    chink = flat.Glow(yard, shut["u"] + 0.004, shut["v"] - 0.006, 0.022, color=(1.0, 0.42, 0.12), strength=0.30, depth=-0.02, name="chink")
    chink.show(1).flicker(1, 96, seed=3).show(97, False)
    # cửa mở (từ sh4): ánh bếp trong ô cửa đã có sẵn trên phông, thêm vệt sáng bập bùng hắt ra ngưỡng cửa
    doorglow = flat.Glow(yard, shut["u"], shut["v"] + 0.004, 0.050, color=(1.0, 0.45, 0.14), strength=0.22, name="doorglow")
    doorglow.flicker(409, END, seed=1, step=4, depth=0.2)

    # ================= trong nhà (sh2, sh3, sh9): bếp bên trái, giường bên phải, cửa ở ngoài mép trái
    BED, SIT, DOG = (0.665, 0.905), (0.375, 0.955), (0.140, 0.965)
    asleep, plead = R("ermyn_bed_sleep", 0.218), R("ermyn_bed_plead", 0.218)
    f_lie, f_sit = R("fell_lie", 0.066), R("fell_sit", 0.128)
    g_sit, g_up = R("gerwin_sit", 0.250), R("gerwin_guard", 0.334)
    SAY = L[1]
    a, b = span(SAY)

    # sh2 (12s): máy lia từ giường (Ermyn sốt, ngủ mê) sang bếp lửa: Gerwin ngồi canh, gươm đặt ngang gối; Fell nằm phía cửa
    cam(97, room, 0.665, 0.985, 0.40)
    cam(124, room, 0.665, 0.985, 0.40)
    cam(214, room, 0.258, 0.985, 0.40)
    cam(240, room, 0.255, 0.985, 0.39)
    hold(asleep, 97, a - 3, *BED, sway=0.0, nod=0, breathe=0.0)
    hold(g_sit, 97, b + 12, *SIT, sway=0.12)
    hold(f_lie, 97, 248, *DOG, flip=True, sway=0.0)

    # sh3 (14s): có tiếng kêu ngoài cửa: Fell ngóc đầu, Gerwin nhìn ra; Ermyn gượng dậy bảo mở cửa; Gerwin cầm gươm đứng lên
    cam(241, room, 0.255, 0.985, 0.33)
    cam(a - 3, room, 0.250, 0.985, 0.31)
    hold(f_sit, 249, 408, DOG[0], DOG[1], flip=True, sway=0.1)
    cam(a - 2, room, 0.600, 0.905, 0.275, at=0.80)                       # Ermyn chống tay ngồi dậy, nói với Gerwin
    cam(b + 12, room, 0.600, 0.905, 0.262, at=0.80)
    hold(plead, a - 2, 408, *BED, talk=[SAY], sway=0.0, nod=0, breathe=0.0)
    UP = b + 13
    cam(UP, room, 0.262, 0.985, 0.40)
    cam(408, room, 0.240, 0.985, 0.40)
    g_up.show(UP).cut(UP)
    g_up.at(UP, 0.360, 0.960, flip=True).at(UP + 18, 0.360, 0.960, flip=True)
    g_up.walk(UP + 18, 408, (0.360, 0.960), (0.150, 0.965), step=5, bob=0.004, rock=0.7, flip=True)
    g_up.show(409, False)

    # sh9 (9s): mắt Gerwin nằm trên ngưỡng cửa nhìn vào nhà, hình nhoè và nghiêng: Ragnald lấy Chén trong hốc tường, giơ lên xem
    cupman = R("ragnald_cup", 0.360)
    eye(1393, room, 0.700, 0.560, 0.330, roll=-11, soft=0.35)
    eye(1446, room, 0.715, 0.520, 0.300, roll=-8, soft=0.35)
    eye(1500, room, 0.725, 0.500, 0.280, roll=-12, soft=0.35)
    hold(cupman, 1393, 1500, 0.690, 0.945, flip=True, sway=0.5)

    # ================= CỬA (phông door_night): Gerwin trên ngưỡng cửa, Fell bên chân; kẻ tấn công tới từ bên phải
    G, GH = (0.500, 0.935), 0.360                                         # chân Gerwin, chiều cao một người đứng ở cửa
    club3 = D("soldier_club_g", GH * 1.12)                                # kẻ vòng ra sau lưng (sh8)
    g_guard, g_defy, g_strike = D("gerwin_guard", GH), D("gerwin_defy", GH), D("gerwin_strike", GH * 1.04)
    g_down = D("gerwin_down", lying("gerwin_down", GH * 1.10))
    hurt, club1, club2 = D("soldier_hit", GH * 0.95), D("soldier_club", GH * 1.12), D("soldier_club_k", GH * 1.12)
    f_stand, f_leap = D("fell_stand", GH * 0.40), D("fell_leap", GH * 0.26)
    f_down = D("fell_down", GH * 0.20)                                    # cùng hình Fell nằm, mắt nhắm
    FELL = (G[0] - 0.105, G[1] + 0.022)
    a3 = span(l_g3)[0]
    hold(g_guard, 409, a3 - 3, *G, talk=[l_g1, l_g2], sway=0.15)
    hold(g_defy, a3 - 2, FIGHT + 9, *G, talk=[l_g3], sway=0.15)
    hold(f_stand, 409, HIT1 + 11, *FELL, sway=0.3, beat=7)

    # ================= ĐOÀN và TOÀN (phông yard_night)
    A, H = (0.600, 0.965), 0.187                                          # chân Ragnald ở chỗ ĐOÀN; chiều cao một người đứng ở đó
    k1 = lambda v: (0.090 + (v - 0.748) * 0.4455) / H                     # cỡ người ở chỗ TOÀN, theo độ xa (v)
    torches = []

    class Man:
        """Một người trong đoàn: chỗ đứng ở ĐOÀN (lệch so với Ragnald, cỡ) và ở TOÀN (u, v)."""

        def __init__(self, key, name, tall, off, k2, far, beat, talk=()):
            self.c, self.key, self.beat, self.talk = Y(name, H * tall / BODY.get(name, 1.0), key=key), key, beat, list(talk)
            self.l2, self.k2, self.l1 = (A[0] + off[0], A[1] + off[1]), k2, far
            self.flame = FLAME.get(name)
            self.glows = []
            if self.flame:
                n = len(torches)
                # quầng rộng hắt lên cỏ (sát phông, sau mọi người) và quầng nhỏ ngay trước ngọn lửa (trước người cầm, sau người đứng trước)
                self.glows = [flat.Glow(yard, 0, 0, 0.11, strength=0.26, name="pool").flicker(409, END, seed=n),
                              flat.Glow(yard, 0, 0, 0.024, color=(1.0, 0.78, 0.38), strength=1.0, depth=self.c.depth - 0.002, name="halo")
                              .flicker(409, END, seed=20 + n, step=2, depth=0.35)]
                torches.append(self)

        def light(self, f, u, v, k, flip=False, cut=False):
            """Đặt quầng sáng theo ngọn đuốc khi người đứng ở (u, v), cỡ k."""
            if self.glows:
                fu = u + (-1 if flip else 1) * self.flame[0] * self.c.w * k
                fv = v - self.flame[1] * self.c.h * k / yard.H
                for g, dv in zip(self.glows, (0.10 * k, 0.0)):
                    if cut:
                        g.cut(f)
                    g.at(f, fu, fv + dv, k)

        def stand(self, f0, f1, where, talk=True):
            (u, v), k = (self.l2, self.k2) if where == "doan" else (self.l1, k1(self.l1[1]))
            hold(self.c, f0, f1, u, v, scale=k, talk=self.talk if talk else (), sway=0.25, beat=self.beat)
            self.light(f0, u, v, k, cut=True)
            for g in self.glows:
                g.show(f0).show(f1 + 1, False)

    # hàng sau tạo trước (nằm sau). Tám người lính: bảy người đứng trong hàng, người thứ tám vòng ra sau nhà (sh8).
    # Ở TOÀN, đoàn người đứng thành một dải chéo từ sát tường nhà (xa, nhỏ) ra trước giếng (gần, to), chừa khoảng trống trước cửa.
    host = [Man("s1", "soldier", 1.00, (-0.150, -0.045), 0.92, (0.366, 0.752), 13),
            Man("s2", "soldier_b", 1.02, (-0.045, -0.050), 0.92, (0.404, 0.757), 9),
            Man("s3", "soldier_c", 0.98, (0.060, -0.050), 0.92, (0.440, 0.766), 12),
            # sau lưng Odric để trống: đuốc hay mũi giáo ở đó sẽ mọc ngay trên đầu ông
            Man("s4", "soldier_c_n", 1.03, (-0.236, -0.040), 0.92, (0.436, 0.812), 10),
            Man("decoy", "decoy", 0.91, (-0.105, -0.012), 0.96, (0.418, 0.790), 10)]
    # Ragnald: đứng im (nhìn thẳng, miệng khép), lúc nói, lúc ra lệnh
    rag_still = Man("rag_still", "ragnald", 1.07, (0.0, 0.0), 1.0, (0.386, 0.806), 13)
    rag_talk = Man("rag_talk", "ragnald_talk", 1.07, (0.0, 0.0), 1.0, (0.386, 0.806), 13, talk=[l_rag])
    rag_order = Man("rag_order", "ragnald_order", 1.02, (0.0, 0.0), 1.0, (0.386, 0.806), 13, talk=[l_cmd])
    odric = Man("odric", "odric_mule", 1.18, (0.110, 0.004), 1.0, (0.404, 0.872), 12, talk=[l_odr])
    host += [odric,
             Man("s5", "soldier_b_y", 0.99, (0.258, -0.004), 1.0, (0.470, 0.912), 11),
             Man("s6", "soldier_g", 1.02, (-0.190, -0.002), 1.0, (0.530, 0.928), 14),
             Man("s7", "soldier_k", 1.01, (0.345, 0.004), 1.0, (0.592, 0.940), 12)]
    rider = Y("rider_ermyn", H * 1.40)
    g_far, f_far = Y("gerwin_guard", H, key="g_far"), Y("fell_stand", H * 0.40, key="f_far")
    lain = Y("gerwin_down", lying("gerwin_down", H * 0.98), tint=MOON, key="lain")
    dog = Y("fell_down", H * 0.20, tint=MOON, key="dog")

    def everyone(f0, f1, where, lord=rag_still):
        for m in host + [lord]:
            m.stand(f0, f1, where)

    def tableau(f0, f1):
        """TOÀN: ngôi nhà, Gerwin nhỏ bé trong khung cửa sáng, đoàn người cầm đuốc trước cửa."""
        everyone(f0, f1, "toan")
        kd = k1(DOORWAY[1])
        hold(g_far, f0, f1, *DOORWAY, scale=kd, sway=0.1)
        hold(f_far, f0, f1, DOORWAY[0] - 0.016, DOORWAY[1] + 0.006, scale=kd, sway=0.2, beat=7)


    # sh4 (12s): Gerwin mở cửa, gươm trong tay; trước mặt anh: Ragnald, Odric cưỡi la, những người lính cầm đuốc đứng thành
    # nửa vòng, người đàn bà vừa kêu cứu đứng lẫn trong đó
    cam(409, door, G[0], 0.940, 0.34, at=0.73)
    cam(456, door, G[0], 0.940, 0.30, at=0.73)
    a, b = span(l_rag)
    TAB = b + 5                                                            # sau câu trả lời của Ragnald: hai bên đứng im nhìn nhau
    everyone(409, a - 3, "doan")
    everyone(a - 2, TAB - 1, "doan", lord=rag_talk)
    cam(457, yard, A[0] + 0.004, 0.975, 0.215, at=0.74)
    cam(476, yard, A[0] + 0.004, 0.975, 0.215, at=0.74)
    cam(532, yard, 0.640, 0.975, 0.42, at=0.74)
    cam(552, yard, 0.640, 0.975, 0.415, at=0.74)

    # sh5 (21s): Gerwin hỏi; Ragnald trả lời; rồi cả hai bên đứng im nhìn nhau trước ngôi nhà
    eye(553, door, G[0] + 0.012, 0.500, 0.200)
    eye(span(l_g1)[1] + 2, door, G[0] + 0.012, 0.490, 0.185)
    eye(a - 2, yard, A[0] - 0.004, 0.715, 0.170)
    eye(TAB - 1, yard, A[0] - 0.004, 0.705, 0.150)
    tableau(TAB, 804)
    doorglow.show(TAB).show(805, False)
    cam(TAB, yard, 0.412, 0.845, 0.335, at=0.70)
    cam(804, yard, 0.408, 0.845, 0.315, at=0.70)

    # sh6 (33s): Gerwin: Chén vừa dùng hôm nay; Odric nói ngọt; Gerwin: người giữ giếng không thuộc lãnh chúa nào; Ragnald lặng im
    everyone(805, 1200, "doan")
    a, b = span(l_g2)
    eye(805, door, G[0] + 0.012, 0.470, 0.165)
    eye(b + 2, door, G[0] + 0.012, 0.460, 0.155)
    a, b = span(l_odr)
    MID = (a + b) // 2
    OD = odric.l2
    cam(a - 2, yard, OD[0] - 0.005, 0.977, 0.265, at=0.75)
    cam(MID, yard, OD[0] - 0.005, 0.977, 0.250, at=0.75)
    eye(MID + 1, yard, OD[0] - 0.010, 0.600, 0.135)                        # gần hơn: gương mặt hiền từ của Odric
    eye(b + 1, yard, OD[0] - 0.010, 0.595, 0.125)
    a, b = span(l_g3)
    NO = a + (b - a) // 4
    cam(a - 2, door, G[0] + 0.010, 0.940, 0.315, at=0.74)
    cam(NO, door, G[0] + 0.010, 0.940, 0.305, at=0.74)
    eye(NO + 1, door, G[0] + 0.012, 0.470, 0.170)
    eye(b + 6, door, G[0] + 0.012, 0.460, 0.155)
    eye(b + 7, yard, A[0] - 0.004, 0.700, 0.140)                           # Ragnald lặng im, mặt như đá
    eye(1160, yard, A[0] - 0.004, 0.680, 0.112)
    cam(1161, yard, 0.640, 0.975, 0.42, at=0.74)                           # cả đoàn người, đuốc bập bùng
    cam(1200, yard, 0.640, 0.975, 0.40, at=0.74)

    # sh7 (10s): "Bắt lấy người giữ giếng và Chén." Một người lính xông vào, Gerwin chém trúng tay; Fell chồm lên, bị đánh gục
    everyone(1201, 1392, "doan", lord=rag_order)
    cam(1201, yard, A[0] - 0.030, 0.975, 0.225, at=0.75)
    cam(FIGHT - 1, yard, A[0] - 0.030, 0.975, 0.210, at=0.75)
    cam(FIGHT, door, 0.530, 0.945, 0.400, at=0.70)
    cam(HIT2 + 5, door, 0.535, 0.945, 0.385, at=0.70)
    X1 = G[0] + 0.150                                                      # chỗ người lính thứ nhất bị chém
    club1.show(FIGHT).cut(FIGHT)
    club1.walk(FIGHT, HIT1 - 2, (0.800, 0.955), (X1, 0.955), step=3, bob=0.006, rock=2.0)
    club1.show(HIT1, False)
    g_strike.show(FIGHT + 10).cut(FIGHT + 10)
    g_strike.at(FIGHT + 10, G[0] - 0.012, G[1], tilt=3).at(HIT1 - 1, G[0] + 0.020, G[1], tilt=-3)
    g_strike.at(HIT1 + 6, G[0] + 0.008, G[1], tilt=-1).at(HIT1 + 13, G[0] + 0.008, G[1])
    g_strike.show(HIT1 + 14, False)
    hold(g_guard, HIT1 + 14, HIT2 - 1, G[0] + 0.004, G[1], sway=0.15)       # thu gươm về thế thủ
    hold(g_defy, HIT2, BLOW - 1, G[0] + 0.004, G[1], sway=0.2, beat=5)      # Fell bị đánh: Gerwin thét lên
    g_defy.face(HIT2, None)
    hurt.show(HIT1).cut(HIT1)
    hurt.at(HIT1, X1 + 0.015, 0.955, tilt=-4).at(HIT1 + 8, X1 + 0.075, 0.960, tilt=-9).at(HIT1 + 26, X1 + 0.200, 0.965, tilt=-6)
    hurt.show(HIT1 + 27, False)
    f_leap.show(HIT1 + 12).cut(HIT1 + 12)                                   # Fell chồm vào người lính thứ hai
    f_leap.at(HIT1 + 12, FELL[0] + 0.02, FELL[1], tilt=10).at(HIT1 + 24, G[0] + 0.090, 0.950, lift=0.085, tilt=4)
    f_leap.at(HIT2 - 1, G[0] + 0.150, 0.955, lift=0.100, tilt=-6).show(HIT2, False)
    club2.show(HIT1 + 14).cut(HIT1 + 14)
    club2.walk(HIT1 + 14, HIT2 - 2, (0.840, 0.965), (G[0] + 0.215, 0.965), step=3, bob=0.006, rock=2.0)
    club2.at(HIT2, G[0] + 0.205, 0.965, tilt=8).at(HIT2 + 10, G[0] + 0.215, 0.965, tilt=0).at(1320, G[0] + 0.215, 0.965)
    club2.show(1321, False)
    DOWN = (G[0] + 0.215, 0.988)                                           # Fell nằm gục bên ngưỡng cửa, đầu quay về phía chủ
    hold(f_down, HIT2, 1392, *DOWN, flip=True, sway=0.0, breathe=0.0)
    cam(HIT2 + 6, door, G[0] + 0.085, 0.960, 0.360, at=0.74)                # Gerwin và Fell nằm gục dưới chân
    cam(1320, door, G[0] + 0.090, 0.960, 0.340, at=0.74)

    # sh8 (6s): một người lính vòng ra sau lưng, giáng gậy vào đầu Gerwin; anh ngã sấp xuống ngưỡng cửa bên cạnh Fell
    cam(1321, door, G[0] - 0.040, 0.945, 0.330, at=0.73)
    cam(BLOW - 1, door, G[0] - 0.034, 0.945, 0.315, at=0.73)
    club3.show(1321).cut(1321)
    club3.at(1321, G[0] - 0.330, 0.962, flip=True, tilt=-4).at(BLOW - 4, G[0] - 0.160, 0.958, flip=True, tilt=-6)
    club3.at(BLOW, G[0] - 0.135, 0.958, flip=True, tilt=9).at(BLOW + 10, G[0] - 0.145, 0.958, flip=True, tilt=2)
    club3.at(1392, G[0] - 0.145, 0.958, flip=True).show(1393, False)
    hold(g_down, BLOW, 1392, G[0] - 0.055, 0.972, sway=0.0, breathe=0.0)   # ngã sấp, tay vươn về phía Fell
    cam(BLOW, door, G[0] + 0.020, 0.975, 0.420, at=0.72)
    cam(1392, door, G[0] + 0.040, 0.975, 0.360, at=0.675)

    # sh10 (11s): vẫn mắt Gerwin, nhìn ra sân: Ermyn quấn áo choàng xám của Odric, bị đặt lên ngựa trước một người lính;
    # cô ngoái lại nhìn về phía cửa; đoàn người quay đi, hình tối dần
    RID = (A[0] - 0.070, 0.990)
    for m in host:
        m.stand(1501, GO - 1, "doan", talk=False)
    hold(rider, 1501, GO - 1, *RID, flip=True, sway=0.25, beat=9)              # bản vẽ: ngựa quay sang trái
    HEAD = RID[1] - rider.h * 0.90 / yard.H
    FACE = RID[0] - 0.05 * rider.w                                         # gương mặt Ermyn (ngồi sau người lính)
    eye(1501, yard, FACE + 0.010, HEAD, 0.200, roll=9, soft=0.3)
    eye(GO - 1, yard, FACE + 0.016, HEAD - 0.01, 0.172, roll=6, soft=0.3)
    eye(GO, yard, FACE + 0.070, HEAD + 0.05, 0.260, roll=8, soft=0.3)
    eye(1632, yard, FACE + 0.110, HEAD + 0.05, 0.275, roll=11, soft=0.3)
    rider.show(GO).walk(GO, 1632, RID, (RID[0] + 0.30, RID[1] - 0.006), step=5, bob=0.004, rock=0.8, flip=True)
    rider.show(1633, False)
    for i, m in enumerate(host):
        (u0, v0), k = m.l2, m.k2
        m.c.show(GO)
        for g in m.glows:
            g.show(GO)
        n = 0
        for f in list(range(GO, 1632, 4 + i % 3)) + [1632]:
            u = u0 + 0.26 * (f - GO) / (1632 - GO)
            m.c.at(f, u, v0 - 0.004, k, tilt=0.7 * (-1) ** n, lift=0.003 * (n % 2), flip=True)
            m.light(f, u, v0 - 0.004, k, flip=True, cut=f == GO)
            n += 1
        m.c.show(1633, False)
        for g in m.glows:
            g.show(1633, False)

    # ================= sh11 (12s): đoàn đuốc đi xa dần về phía rừng; Gerwin nằm bất động ở cửa bên Fell; máy nâng lên trời sao
    kd = k1(DOORWAY[1])
    hold(lain, 1633, END, DOORWAY[0] + 0.018, DOORWAY[1] + 0.010, scale=kd, sway=0.0, breathe=0.0)
    hold(dog, 1633, END, DOORWAY[0] + 0.052, DOORWAY[1] + 0.018, scale=kd, sway=0.0, breathe=0.0)
    doorglow.show(1633)
    path = [(0.385, 0.775), (0.470, 0.728), (0.600, 0.706), (0.760, 0.692), (0.920, 0.682), (1.100, 0.676)]

    def along(s):
        s = min(max(s, 0.0), len(path) - 1.001)
        i, t = int(s), s - int(s)
        return path[i][0] + (path[i + 1][0] - path[i][0]) * t, path[i][1] + (path[i + 1][1] - path[i][1]) * t

    by_key = {m.key: m for m in host + [rag_talk]}
    line = [by_key[k] for k in ("s5", "s3", "rag_talk", "odric", "s2", "decoy", "s1", "s6", "s4", "s7")]
    line.insert(4, None)                                                  # chỗ của người lính chở Ermyn
    for i, m in enumerate(line):
        c = m.c if m else rider
        lead = 2.5 - i * 0.25                                             # đi hàng một; người đi đầu ở xa nhất
        c.show(1633).cut(1633)
        for g in (m.glows if m else []):
            g.show(1633)
        n = 0
        for f in list(range(1633, END, 6)) + [END]:
            s = lead + (f - 1633) / (END - 1633) * 3.4
            u, v = along(s)
            k = k1(v) * (m.k2 if m else 1.0)
            up = (n + i) % 2
            c.at(f, u, v, k, tilt=0.8 if up else -0.8, lift=0.0015 * up, flip=True)
            if m:
                m.light(f, u, v, k, flip=True, cut=f == 1633)
            n += 1
    eye(1633, yard, 0.500, 0.500, 0.56)
    eye(1690, yard, 0.505, 0.490, 0.56)
    eye(1764, yard, 0.550, -0.205, 0.56)
    eye(END, yard, 0.552, -0.215, 0.56)

    sc.frame_start, sc.frame_end = 1, END
    return sc


def POST(f, im):
    """Xử lý sau render: nhát gươm và cú đánh (chớp sáng, rung máy), rồi mắt Gerwin: hình nhoè, hình đôi, tối viền, chớp mắt,
    tối dần; cuối cảnh tối dần."""
    for hit, power in ((HIT1, 0.55), (HIT2, 0.4), (BLOW, 1.0)):
        if hit <= f < hit + 4:
            k = (1.0, 0.65, 0.3, 0.1)[f - hit] * power
            im = post.flash(post.shake(im, 14 * k, -9 * k), k * (1.0 if hit == BLOW else 0.6))
    if BLOW + 4 <= f <= 1392:                                             # ngã xuống: tối dần từ viền vào
        im = post.vignette(im, post.ramp(f, BLOW + 4, 1392, 0.0, 0.7), inner=0.25)
    if 1393 <= f <= 1632:                                                 # sh9-sh10: nhìn bằng mắt người sắp ngất
        t = (f - 1393) / 12.0
        im = post.blur(im, 2.0 + 1.4 * math.sin(t * 1.9) + 0.9 * math.sin(t * 0.7 + 1))
        im = post.ghost(im, 7 * math.sin(t * 1.3), 3 * math.cos(t * 0.9), alpha=0.28)
        im = post.vignette(im, 0.72, inner=0.20, outer=0.85)
        k = 1.0
        if f <= 1400:
            k = post.ramp(f, 1393, 1400, 0.0, 1.0)                        # mở mắt
        if abs(f - 1452) <= 4:
            k = min(k, 0.2 + 0.8 * abs(f - 1452) / 4.0)                   # chớp mắt
        if 1492 <= f <= 1500:
            k = min(k, post.ramp(f, 1492, 1500, 1.0, 0.0))                # nhắm lại
        if 1501 <= f <= 1508:
            k = min(k, post.ramp(f, 1501, 1508, 0.0, 1.0))                # mở ra, nhìn ra sân
        if f >= 1590:
            k = min(k, post.ramp(f, 1590, 1630, 1.0, 0.0))                # ngất hẳn
        im = post.fade(im, k)
    if f >= END - 14:
        im = post.fade(im, post.ramp(f, END - 14, END - 1, 1.0, 0.0))
    return im
