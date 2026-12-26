"""Cảnh s1-2 (nửa đêm: lãnh chúa Ragnald tới bắt người giữ giếng và cướp Chén), truyện tranh động khung dọc 9:16.

Cùng cách dựng với s1_1_comic: phông nền và nhân vật một nét vẽ (art/comic), mỗi dáng một bản vẽ, miệng nhép theo giọng.
Phông đêm là chính các phông của s1-1 nhuộm ánh trăng (tools/comic_plates.py). Thêm cho cảnh đêm: quầng sáng đuốc bập bùng
(flat.Glow), hình cắt nhuộm màu ánh đuốc, và xử lý sau render (cwb/post.py) cho đoạn Gerwin bị đánh ngất: chớp sáng, hình
nhoè, tối viền, tối dần.

Hai chỗ đặt máy ngoài trời: CỬA (phông door_night, Gerwin đứng trước ngưỡng cửa, nhìn sang phải) và SÂN (phông yard_night:
đoàn Greyhallow đứng trước giếng, nhìn sang trái về phía ngôi nhà; toàn cảnh là chính chỗ đứng ấy nhìn rộng ra, thấy cả ngôi
nhà ở xa với Gerwin nhỏ bé trong khung cửa).

Cỡ người: mỗi chỗ có một cỡ "một người đứng" đo theo cảnh vật trên phông (cửa nhà, giường, bếp); mỗi bản vẽ có hệ số TALL đo
trên chính bản vẽ, để đầu và mặt của cùng một nhân vật to như nhau ở mọi dáng. Đừng đặt cỡ hình cắt bằng số rời.
Khung hình 12 fps. sh1 1-96 | sh2 97-240 | sh3 241-408 | sh4 409-552 | sh5 553-804 | sh6 805-1200 | sh7 1201-1320 |
sh8 1321-1392 | sh9 1393-1500 | sh10 1501-1632 | sh11 1633-1776.
"""
import json
import math
import random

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
FLAME = {n: (-0.415, 0.895) for n in ("soldier", "soldier_k", "soldier_g", "soldier_b", "soldier_b_y", "soldier_d")}
# Chiều cao của từng bản vẽ (cả hình cắt), tính theo "một người đứng" = Gerwin đứng thẳng. Đo trên bản vẽ (đỉnh đầu tới
# cằm, mắt tới mũi, bề ngang mũ sắt) rồi quy về cùng một cỡ đầu: Gerwin lao tới vẽ nhỏ hơn Gerwin đứng 13%, người lính
# trúng gươm vẽ to hơn lính đứng, Fell nằm vẽ to hơn Fell đứng 22%... Bản vẽ lính còn ngọn đuốc, mũi giáo, cây gậy cao quá
# đầu nên hệ số lớn hơn 1 dù người lính thấp hơn Gerwin 4% (bản vẽ lính đầu to so với thân: cho cao bằng Gerwin thì cái đầu
# đội mũ sắt to quá khổ). Ragnald cao hơn Gerwin 7%; người đàn bà thấp bé; Odric tính cả con la, người chở Ermyn cả con ngựa.
TALL = {"gerwin_guard": 1.00, "gerwin_defy": 1.00, "gerwin_strike": 1.10, "gerwin_sit": 0.855, "gerwin_down": 0.313,
        "ragnald": 1.07, "ragnald_talk": 1.066, "ragnald_order": 1.075, "ragnald_cup": 1.09,
        "soldier": 1.011, "soldier_b": 1.020, "soldier_c": 1.127, "soldier_d": 1.012, "soldier_hit": 0.785, "soldier_club": 1.013,
        "decoy": 0.83, "odric_mule": 1.04, "rider_ermyn": 1.48,
        "fell_stand": 0.40, "fell_leap": 0.26, "fell_sit": 0.37, "fell_lie": 0.163, "fell_down": 0.163,
        "ermyn_bed_sleep2": 0.408, "ermyn_bed_plead": 0.519}
# cùng bản vẽ, khác màu râu tóc
TALL.update({f"{n}_{x}": TALL[n] for n, xs in (("soldier", "kg"), ("soldier_b", "y"), ("soldier_c", "n"), ("soldier_club", "kg"))
             for x in xs})
# thân người lệch khỏi giữa hình (theo bề rộng hình, + = lệch phải): Ragnald ra lệnh vươn tay chỉ sang trái, người đứng lệch phải
SHIFT = {"ragnald_talk": -0.09, "ragnald_order": 0.10}


def build():
    st = Stage(NAME, fps=FPS, res=RES, samples=4, layers=48)
    sc, L = st.sc, st.lines
    C, hold, cam, eye, span = st.C, st.hold, st.cam, st.eye, st.span
    room, yard, door = st.plate("room"), st.plate("yard_night"), st.plate("door_night")
    room.veil(ART / "bg" / "room_shade.png")                             # nền nhà chìm dần vào bóng tối ở mép dưới
    RH, GH, H = 0.42, 0.34, 0.187                                        # một người đứng: trong nhà, trước cửa, trước giếng
    R = lambda name, **kw: C(name, RH * TALL[name], room, FIRE, **kw)
    Y = lambda name, tint=TORCH, **kw: C(name, H * TALL[name], yard, tint, **kw)
    D = lambda name, **kw: C(name, GH * TALL[name], door, TORCH, **kw)
    l_g1, l_rag, l_g2, l_odr, l_g3, l_cmd = L[3], L[4], L[5], L[6], L[7], L[8]

    # ================= sh1 (8s): nửa đêm, sương giá: vầng trăng trên ngọn tháp Greyhallow, máy hạ xuống ngôi nhà, khe cửa hắt ánh bếp
    eye(1, yard, 0.600, 0.150, 0.36)
    eye(14, yard, 0.600, 0.150, 0.36)
    eye(84, yard, 0.400, 0.620, 0.44)
    eye(96, yard, 0.400, 0.625, 0.44)
    props = json.loads((ART / "ch" / "props.json").read_text())          # đạo cụ vẽ bằng mã (tools/comic_props.py)
    shut = props["door_shut"]                                            # cánh cửa còn đóng, ánh bếp hắt qua khe cửa
    DOORWAY = (shut["u"], 0.728)                                              # ngưỡng cửa ngôi nhà trên phông sân
    hold(C("door_shut", shut["h"], yard), 1, 96, shut["u"], shut["v"], sway=0.0, nod=0, breathe=0.0)
    chink = flat.Glow(yard, shut["u"] + 0.004, shut["v"] - 0.006, 0.022, color=(1.0, 0.42, 0.12), strength=0.30, depth=-0.02, name="chink")
    chink.show(1).flicker(1, 96, seed=3).show(97, False)
    # cửa mở (từ sh4): ánh bếp trong ô cửa đã có sẵn trên phông, thêm vệt sáng bập bùng hắt ra ngưỡng cửa
    doorglow = flat.Glow(yard, shut["u"], shut["v"] + 0.004, 0.050, color=(1.0, 0.45, 0.14), strength=0.22, name="doorglow")
    doorglow.flicker(409, END, seed=1, step=4, depth=0.2)

    # ================= trong nhà (sh2, sh3, sh9): bếp bên trái, giường bên phải, cửa ở ngoài mép trái
    # Một người đứng cao RH: Gerwin đứng cao gần tới xà nhà, cái giường dài hơn người một chút, ghế cao ngang đầu gối.
    # Khung hình không rộng quá 0.41 và mép phải không quá u = 0.86 (xem floor_below trong tools/comic_plates.py).
    BED, SIT, DOG = (0.665, 0.905), (0.335, 0.955), (0.200, 0.972)
    # bóng gầm giường loang ra nền nhà trước giường (tạo trước hai hình cắt cái giường nên nằm sau chúng): không có nó thì
    # gầm giường là một thanh đen mép thẳng cắt ngang khung cận cảnh của Ermyn
    under, bed_h = props["bed_shade"], RH * TALL["ermyn_bed_plead"]
    gloom = C("bed_shade", bed_h * under["h"], room, FIRE)
    hold(gloom, 97, 408, BED[0], BED[1] + bed_h * (under["h"] - under["lap"]) / room.H, sway=0.0, nod=0, breathe=0.0)
    asleep, plead = R("ermyn_bed_sleep2"), R("ermyn_bed_plead")
    f_lie, f_sit = R("fell_lie"), R("fell_sit")
    g_sit, g_up = R("gerwin_sit"), R("gerwin_guard")
    SAY = L[1]
    a, b = span(SAY)

    # sh2 (12s): Ermyn sốt, ngủ mê trên giường; máy lia sang bếp lửa: Gerwin ngồi canh, gươm đặt ngang gối; Fell nằm dưới chân
    cam(97, room, 0.615, 0.940, 0.30, at=0.80)
    cam(124, room, 0.615, 0.940, 0.30, at=0.80)
    cam(214, room, 0.290, 0.990, 0.385, at=0.76)
    cam(240, room, 0.288, 0.990, 0.378, at=0.76)
    hold(asleep, 97, a - 3, BED[0] + (asleep.w - plead.w) / 2, BED[1], sway=0.0, nod=0, breathe=0.0)   # hai bản vẽ: đầu giường trùng nhau
    hold(g_sit, 97, b + 12, *SIT, sway=0.12)
    hold(f_lie, 97, 248, *DOG, flip=True, sway=0.0)

    # sh3 (14s): có tiếng kêu ngoài cửa: Fell ngóc đầu, Gerwin nhìn ra; Ermyn gượng dậy bảo mở cửa; Gerwin cầm gươm đứng lên
    cam(a - 3, room, 0.285, 0.990, 0.362, at=0.76)                       # máy vẫn tiến chậm, không cắt
    hold(f_sit, 249, 408, DOG[0], DOG[1], flip=True, sway=0.1)
    cam(a - 2, room, 0.585, 0.910, 0.235, at=0.82)                       # Ermyn chống tay ngồi dậy, nói với Gerwin
    cam(b + 12, room, 0.585, 0.910, 0.220, at=0.82)
    hold(plead, a - 2, 408, *BED, talk=[SAY], sway=0.0, nod=0, breathe=0.0)
    UP = b + 13
    cam(UP, room, 0.300, 0.990, 0.40, at=0.76)
    cam(408, room, 0.265, 0.990, 0.40, at=0.76)
    g_up.show(UP).cut(UP)
    g_up.at(UP, 0.340, 0.960, flip=True).at(UP + 18, 0.340, 0.960, flip=True)
    g_up.walk(UP + 18, 408, (0.340, 0.960), (0.230, 0.965), step=5, bob=0.004, rock=0.7, flip=True)
    g_up.show(409, False)

    # sh9 (9s): mắt Gerwin nằm trên ngưỡng cửa nhìn vào nhà, hình nhoè và nghiêng: Ragnald đứng bên bếp, vừa lấy Chén trong
    # hốc tường phía trên bếp, giơ lên xem trong ánh lửa
    cupman = R("ragnald_cup")
    eye(1393, room, 0.420, 0.530, 0.300, roll=-11, soft=0.35)
    eye(1446, room, 0.428, 0.505, 0.285, roll=-8, soft=0.35)
    eye(1500, room, 0.432, 0.490, 0.270, roll=-12, soft=0.35)
    hold(cupman, 1393, 1500, 0.470, 0.955, sway=0.5)

    # ================= CỬA (phông door_night): Gerwin trước ngưỡng cửa, Fell bên chân; kẻ tấn công tới từ bên phải
    # Một người đứng cao GH: cao hơn ô cửa một chút (cửa nhà tranh thấp, phải cúi đầu mới qua). Phông này chỉ cho khung
    # rộng tới 0.42.
    G = (0.500, 0.935)                                                    # chân Gerwin
    club3 = D("soldier_club_g")                                           # kẻ vòng ra sau lưng (sh8)
    g_guard, g_defy, g_strike, g_down = D("gerwin_guard"), D("gerwin_defy"), D("gerwin_strike"), D("gerwin_down")
    hurt, club1, club2 = D("soldier_hit"), D("soldier_club"), D("soldier_club_k")
    f_stand, f_leap, f_down = D("fell_stand"), D("fell_leap"), D("fell_down")   # f_down: cùng hình Fell nằm, mắt nhắm
    FELL = (G[0] - 0.150, G[1] + 0.020)                                   # đứng lệch hẳn sang trái: cận cảnh Gerwin không dính cái đầu chó
    a3 = span(l_g3)[0]
    hold(g_guard, 409, a3 - 3, *G, talk=[l_g1, l_g2], sway=0.15)
    hold(g_defy, a3 - 2, FIGHT + 9, *G, talk=[l_g3], sway=0.15)
    hold(f_stand, 409, 1200, *FELL, sway=0.3, beat=7)
    FELL2 = (G[0] - 0.085, G[1] + 0.022)                                  # lúc Ragnald ra lệnh (máy đang ở ngoài sân) Fell đã nép sát chân chủ
    hold(f_stand, 1201, HIT1 + 11, *FELL2, sway=0.3, beat=7)
    HEAD_G = G[1] - GH * 0.935 / door.H                                   # ngang mắt Gerwin

    # ================= SÂN (phông yard_night): đoàn Greyhallow đứng trước giếng, cách ngôi nhà một quãng
    # Một người đứng trước giếng cao H. Ở xa hơn thì nhỏ dần theo phối cảnh của bức tranh: cỡ person(v), khớp với ô cửa
    # ngôi nhà (người đứng ở cửa cao hơn ô cửa một chút, như ở chỗ CỬA) và với H ở chỗ đoàn người đứng.
    A = (0.700, 0.965)                                                    # chân Ragnald (giữa hai cây bạch dương: không cây nào mọc trên đầu ông ta)
    TABLEAU = (0.5825, 0.975, 0.645)                                      # khung thấy cả cửa nhà lẫn đoàn người (tới Odric)
    far = lambda v: (0.0755 + (v - 0.728) * 0.4705) / H                   # cỡ người đứng ở độ xa v, so với H
    torches = []

    class Man:
        """Một người trong đoàn: chỗ đứng lệch so với Ragnald (off), cỡ k (hàng sau nhỏ hơn một chút)."""

        def __init__(self, key, name, off, k, beat, talk=(), vary=1.0):
            self.c, self.key, self.beat, self.talk = C(name, H * TALL[name] * vary, yard, TORCH, key=key), key, beat, list(talk)
            self.at, self.k = (A[0] + off[0], A[1] + off[1]), k
            self.dx = SHIFT.get(name, 0.0)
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

        def stand(self, f0, f1, talk=True, move=(0.0, 0.0)):
            u, v, k = self.at[0] + move[0], self.at[1] + move[1], self.k
            hold(self.c, f0, f1, u - self.dx * self.c.w * k, v, scale=k, talk=self.talk if talk else (), sway=0.25, beat=self.beat)
            self.light(f0, u, v, k, cut=True)
            for g in self.glows:
                g.show(f0).show(f1 + 1, False)

    # hàng sau tạo trước (nằm sau). Tám người lính: bảy người đứng trong hàng, người thứ tám vòng ra sau nhà (sh8).
    # Quanh Ragnald để trống: cận cảnh ông ta không dính nửa khuôn mặt ai ở mép khung. Sau lưng Odric cũng để trống: đuốc hay
    # mũi giáo ở đó sẽ mọc ngay trên đầu ông.
    host = [Man("s1", "soldier", (-0.172, -0.045), 0.92, 13),
            Man("s2", "soldier_b", (-0.116, -0.050), 0.92, 9, vary=1.02),
            Man("s3", "soldier_c", (0.073, -0.050), 0.92, 12, vary=0.99),
            Man("s4", "soldier_c_n", (-0.257, -0.040), 0.92, 10, vary=1.02),
            Man("decoy", "decoy", (-0.128, -0.012), 0.96, 10)]
    # Ragnald: đứng im (nhìn thẳng, miệng khép), lúc nói, lúc ra lệnh
    rag_still = Man("rag_still", "ragnald", (0.0, 0.0), 1.0, 13)
    rag_talk = Man("rag_talk", "ragnald_talk", (0.0, 0.0), 1.0, 13, talk=[l_rag])
    rag_order = Man("rag_order", "ragnald_order", (0.0, 0.0), 1.0, 13, talk=[l_cmd])
    odric = Man("odric", "odric_mule", (0.125, 0.004), 1.0, 12, talk=[l_odr])
    host += [odric,
             Man("s5", "soldier_b_y", (0.268, -0.004), 1.0, 11, vary=0.99),
             Man("s6", "soldier_d", (-0.212, -0.002), 1.0, 14, vary=1.02),
             Man("s7", "soldier_k", (0.300, 0.004), 1.0, 12, vary=1.01)]
    rider = Y("rider_ermyn")
    g_far, f_far = Y("gerwin_guard", key="g_far"), Y("fell_stand", key="f_far")
    lain, dog = Y("gerwin_down", tint=MOON, key="lain"), Y("fell_down", tint=MOON, key="dog")
    KD = far(DOORWAY[1])                                                  # cỡ người đứng ở cửa nhà

    def everyone(f0, f1, lord=rag_still, moves=None):
        for m in host + [lord]:
            m.stand(f0, f1, move=(moves or {}).get(m.key, (0.0, 0.0)))

    def at_door(f0, f1):
        """Gerwin và Fell nhỏ bé trong khung cửa sáng của ngôi nhà ở xa (thấy được ở các khung rộng nhìn về phía nhà)."""
        hold(g_far, f0, f1, *DOORWAY, scale=KD, sway=0.1)
        hold(f_far, f0, f1, DOORWAY[0] - 0.014, DOORWAY[1] + 0.004, scale=KD, sway=0.2, beat=7)


    # ---- cỡ khung. Cận cảnh lúc nói: đầu người nói cao cùng một phần của khung hình (PART) dù là Gerwin trước cửa hay
    # Ragnald, Odric ngoài sân, mắt ở 28% chiều cao khung; nếu không thì người này to gấp rưỡi người kia giữa hai nhát cắt.
    near = lambda head, part: head / part / st.tall                     # khung rộng bao nhiêu để cái đầu cao `part` lần khung
    HG, HR = GH * 0.130, H * 0.137                                        # chiều cao đầu: Gerwin (phông cửa); Ragnald, Odric (phông sân)
    EYE_G = G[1] - GH * 0.935 / door.H                                    # đường mắt Gerwin
    EYE_R = A[1] - H * TALL["ragnald"] * 0.94 / yard.H                    # đường mắt Ragnald
    EYE_O = odric.at[1] - H * TALL["odric_mule"] * 0.94 / yard.H          # đường mắt Odric
    HEAD_O = odric.at[0] + 0.085 * odric.c.w                              # đầu Odric nằm lệch phải trong hình (con la ở bên trái)
    # khung chứa trọn đoàn người, từ người lính ngoài cùng bên trái tới Odric; mũi giáo ngoài cùng còn cách mép trái một quãng
    ALL = (A[0] - 0.056, 0.975, 0.50)

    # sh4 (12s): Gerwin mở cửa, gươm trong tay; trước mặt anh: Ragnald, Odric cưỡi la, những người lính cầm đuốc đứng thành
    # nửa vòng, người đàn bà vừa kêu cứu đứng lẫn trong đó
    cam(409, door, G[0] - 0.045, 0.940, 0.345, at=0.73)
    cam(456, door, G[0] - 0.045, 0.940, 0.325, at=0.73)
    a, b = span(l_rag)
    TAB = b + 5                                                            # sau câu trả lời của Ragnald: hai bên đứng im nhìn nhau
    everyone(409, a - 3)
    everyone(a - 2, TAB - 1, lord=rag_talk)
    cam(457, yard, *ALL, at=0.76)
    cam(552, yard, ALL[0] + 0.001, ALL[1], ALL[2] - 0.010, at=0.76)

    # sh5 (21s): Gerwin hỏi; Ragnald trả lời; rồi cả hai bên đứng im nhìn nhau: đoàn người trước giếng, Gerwin trong khung cửa
    cam(553, door, G[0] + 0.010, EYE_G, near(HG, 0.14), at=0.28)
    cam(span(l_g1)[1] + 2, door, G[0] + 0.010, EYE_G, near(HG, 0.16), at=0.28)
    cam(a - 2, yard, A[0] - 0.010, EYE_R, near(HR, 0.14), at=0.28)
    cam(TAB - 1, yard, A[0] - 0.010, EYE_R, near(HR, 0.16), at=0.28)
    everyone(TAB, 804)
    at_door(TAB, 804)
    doorglow.show(TAB).show(805, False)
    cam(TAB, yard, *TABLEAU, at=0.80)
    cam(804, yard, TABLEAU[0] + 0.003, TABLEAU[1], TABLEAU[2] - 0.012, at=0.80)

    # sh6 (33s): Gerwin: Chén vừa dùng hôm nay; Odric nói ngọt; Gerwin: người giữ giếng không thuộc lãnh chúa nào; Ragnald lặng im
    a, b = span(l_g2)
    cam(805, door, G[0] + 0.010, EYE_G, near(HG, 0.15), at=0.28)
    cam(b + 2, door, G[0] + 0.010, EYE_G, near(HG, 0.165), at=0.28)
    a, b = span(l_odr)
    MID = (a + b) // 2
    # cận cảnh Odric: ông nhìn sang trái nên đứng lệch phải trong khung (khoảng trống ở phía ông nhìn tới); người lính cầm
    # giáo đứng cạnh con la lùi ra sau lưng Ragnald trong lúc đó, kẻo nửa cái mũ sắt của anh ta dính vào mép khung
    everyone(805, MID)
    everyone(MID + 1, b + 1, moves={"s3": (-0.036, 0.0)})
    everyone(b + 2, 1200)
    cam(a - 2, yard, A[0] + 0.065, 0.975, 0.25, at=0.76)                   # Ragnald đứng im, Odric trên lưng la cất lời
    cam(MID, yard, A[0] + 0.068, 0.975, 0.24, at=0.76)
    cam(MID + 1, yard, HEAD_O - 0.008, EYE_O, near(HR, 0.14), at=0.28)     # gần hơn: gương mặt hiền từ của Odric
    cam(b + 1, yard, HEAD_O - 0.008, EYE_O, near(HR, 0.16), at=0.28)
    a, b = span(l_g3)
    NO = a + (b - a) // 4
    cam(a - 2, door, G[0] - 0.060, 0.940, 0.345, at=0.74)
    cam(NO, door, G[0] - 0.060, 0.940, 0.335, at=0.74)
    cam(NO + 1, door, G[0] + 0.010, EYE_G, near(HG, 0.15), at=0.28)
    cam(b + 6, door, G[0] + 0.010, EYE_G, near(HG, 0.17), at=0.28)
    cam(b + 7, yard, A[0] - 0.002, EYE_R, near(HR, 0.16), at=0.29)         # Ragnald lặng im, mặt như đá
    cam(1160, yard, A[0] - 0.002, EYE_R, near(HR, 0.20), at=0.30)
    cam(1161, yard, *ALL, at=0.76)                                         # cả đoàn người, đuốc bập bùng
    cam(1200, yard, ALL[0] + 0.001, ALL[1], ALL[2] - 0.010, at=0.76)

    # sh7 (10s): "Bắt lấy người giữ giếng và Chén." Một người lính xông vào, Gerwin chém trúng tay; Fell chồm lên, bị đánh gục
    everyone(1201, 1392, lord=rag_order)
    cam(1201, yard, A[0] - 0.063, 0.975, 0.214, at=0.76)                   # từ người đàn bà tới lưng áo Ragnald
    cam(FIGHT - 1, yard, A[0] - 0.062, 0.975, 0.208, at=0.76)
    cam(FIGHT, door, 0.530, 0.945, 0.400, at=0.70)
    cam(HIT1 + 8, door, 0.535, 0.945, 0.395, at=0.70)
    cam(HIT1 + 16, door, 0.598, 0.945, 0.418, at=0.70)                     # máy lia theo Fell sang người lính thứ hai
    cam(1320, door, 0.600, 0.945, 0.400, at=0.70)
    X1 = G[0] + 0.205                                                      # chỗ người lính thứ nhất bị chém
    club1.show(FIGHT).cut(FIGHT)
    club1.walk(FIGHT, HIT1 - 2, (0.800, 0.955), (X1, 0.955), step=3, bob=0.006, rock=2.0)
    club1.show(HIT1, False)
    g_strike.show(FIGHT + 10).cut(FIGHT + 10)
    g_strike.at(FIGHT + 10, G[0] - 0.012, G[1], tilt=3).at(HIT1 - 1, G[0] + 0.020, G[1], tilt=-3)
    g_strike.at(HIT1 + 6, G[0] + 0.008, G[1], tilt=-1).at(HIT1 + 13, G[0] + 0.008, G[1])
    g_strike.show(HIT1 + 14, False)
    hold(g_guard, HIT1 + 14, HIT2 - 1, G[0] + 0.004, G[1], sway=0.15)       # thu gươm về thế thủ
    hold(g_defy, HIT2, BLOW - 1, G[0] + 0.004, G[1], sway=0.2, beat=5)      # Fell bị đánh: Gerwin thét lên một tiếng
    g_defy.face(HIT2, None).face(HIT2 + 8, "half").face(HIT2 + 12, "shut")
    hurt.show(HIT1).cut(HIT1)
    hurt.at(HIT1, X1 + 0.030, 0.955, tilt=-4).at(HIT1 + 8, X1 + 0.075, 0.960, tilt=-9).at(HIT1 + 26, X1 + 0.200, 0.965, tilt=-6)
    hurt.show(HIT1 + 27, False)
    f_leap.show(HIT1 + 12).cut(HIT1 + 12)                                   # Fell chồm vào người lính thứ hai
    f_leap.at(HIT1 + 12, FELL2[0] + 0.02, FELL2[1], tilt=10).at(HIT1 + 24, G[0] + 0.070, 0.950, lift=0.085, tilt=4)
    f_leap.at(HIT2 - 1, G[0] + 0.125, 0.955, lift=0.100, tilt=-6).show(HIT2, False)
    club2.show(HIT1 + 14).cut(HIT1 + 14)
    club2.walk(HIT1 + 14, HIT2 - 2, (0.900, 0.965), (G[0] + 0.200, 0.965), step=3, bob=0.006, rock=2.0)
    club2.at(HIT2, G[0] + 0.190, 0.965, tilt=8).at(HIT2 + 10, G[0] + 0.200, 0.965, tilt=0).at(1320, G[0] + 0.200, 0.965)
    club2.show(1321, False)
    DOWN = (G[0] + 0.165, 0.988)                                           # Fell nằm gục trước ngưỡng cửa, đầu quay về phía chủ
    hold(f_down, HIT2, 1392, *DOWN, flip=True, sway=0.0, breathe=0.0)

    # sh8 (6s): một người lính vòng ra sau lưng, giáng gậy vào đầu Gerwin; anh ngã sấp xuống ngưỡng cửa bên cạnh Fell
    cam(1321, door, G[0] - 0.090, 0.945, 0.385, at=0.73)
    cam(BLOW - 1, door, G[0] - 0.088, 0.945, 0.378, at=0.73)
    club3.show(1321).cut(1321)
    club3.at(1321, G[0] - 0.360, 0.962, flip=True, tilt=-4).at(BLOW - 4, G[0] - 0.200, 0.958, flip=True, tilt=-6)
    club3.at(BLOW, G[0] - 0.180, 0.958, flip=True, tilt=9).at(BLOW + 10, G[0] - 0.190, 0.958, flip=True, tilt=2)
    club3.at(1392, G[0] - 0.190, 0.958, flip=True).show(1393, False)
    hold(g_down, BLOW, 1392, G[0] - 0.055, 0.972, sway=0.0, breathe=0.0)   # ngã sấp, tay vươn về phía Fell
    cam(BLOW, door, G[0] + 0.020, 0.975, 0.420, at=0.72)
    cam(1392, door, G[0] + 0.040, 0.975, 0.360, at=0.675)

    # sh10 (11s): vẫn mắt Gerwin, nhìn ra sân: Ermyn quấn áo choàng xám của Odric, ngồi trên ngựa với một người lính;
    # cô ngoái lại nhìn về phía cửa; đoàn người quay đi, hình tối dần
    RID = (A[0] - 0.070, 0.990)
    crowd = [m for m in host if m.key != "decoy"]                         # váy của cô gái giả lộ ra giữa bốn chân ngựa
    # cận cảnh (tới GO) không cho lính đứng sau: chỉ lọt vào khung vài bàn tay ở mép, trông như tay thừa
    hold(rider, 1501, GO - 1, *RID, flip=True, sway=0.25, beat=9)          # bản vẽ: ngựa quay sang trái
    HEAD = RID[1] - rider.h * 0.90 / yard.H
    FACE = RID[0] - 0.105 * rider.w                                       # gương mặt Ermyn (ngồi sau người lính)
    eye(1501, yard, FACE + 0.012, HEAD + 0.060, 0.150, roll=9, soft=0.5)
    eye(GO - 1, yard, FACE + 0.016, HEAD + 0.050, 0.132, roll=6, soft=0.5)
    eye(GO, yard, FACE + 0.070, HEAD + 0.110, 0.260, roll=8, soft=0.3)
    eye(1632, yard, FACE + 0.110, HEAD + 0.110, 0.275, roll=11, soft=0.3)
    rider.show(GO).walk(GO, 1632, RID, (RID[0] + 0.30, RID[1] - 0.006), step=5, bob=0.004, rock=0.8, flip=True)
    rider.show(1633, False)
    for i, m in enumerate(crowd):
        (u0, v0), k = m.at, m.k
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

    # ================= sh11 (12s): đoàn đuốc vòng qua bên phải giếng, leo lên triền đồi về phía tháp Greyhallow, nhỏ dần rồi
    # khuất sau đỉnh dốc; Gerwin nằm bất động ở cửa bên Fell; máy nâng lên trời sao
    hold(lain, 1633, END, DOORWAY[0] + 0.022, DOORWAY[1] + 0.012, scale=KD, sway=0.0, breathe=0.0)
    hold(dog, 1633, END, DOORWAY[0] + 0.062, DOORWAY[1] + 0.020, scale=KD, flip=True, sway=0.0, breathe=0.0)
    doorglow.show(1633)
    path = [(0.800, 0.850), (0.790, 0.795), (0.770, 0.752), (0.728, 0.720), (0.672, 0.700), (0.615, 0.684), (0.565, 0.672)]
    OVER = len(path) - 1.3                                                # tới đây là khuất sau đỉnh dốc

    def along(s):
        s = min(max(s, 0.0), len(path) - 1.001)
        i, t = int(s), s - int(s)
        return path[i][0] + (path[i + 1][0] - path[i][0]) * t, path[i][1] + (path[i + 1][1] - path[i][1]) * t

    by_key = {m.key: m for m in host + [rag_talk]}
    line = [by_key[k] for k in ("s5", "s3", "rag_talk", "odric", "s2", "decoy", "s1", "s6", "s4", "s7")]
    line.insert(4, None)                                                  # chỗ của người lính chở Ermyn
    for i, m in enumerate(line):
        c = m.c if m else rider
        c.depth = -0.004 * (120 + i)                                      # đi hàng một, người đi đầu ở xa nhất: người sau che người trước
        if m and m.glows:
            m.glows[1].depth = c.depth - 0.002
        lead = 4.6 - i * 0.42
        gone = None
        n = 0
        for f in list(range(1633, END, 6)) + [END]:
            s = lead + (f - 1633) / (END - 1633) * 2.2
            if s >= OVER:
                gone = gone or f
                break
            if not n:
                c.show(f).cut(f)
                for g in (m.glows if m else []):
                    g.show(f)
            u, v = along(s)
            k = far(v) * (m.k if m else 1.0)
            up = (n + i) % 2
            c.at(f, u, v, k, tilt=0.8 if up else -0.8, lift=0.0015 * up)
            if m:
                m.light(f, u, v, k, cut=not n)
            n += 1
        if gone:
            c.show(gone, False)
            for g in (m.glows if m else []):
                g.show(gone, False)
    eye(1633, yard, 0.530, 0.400, 0.56)
    eye(1690, yard, 0.535, 0.390, 0.56)
    eye(1764, yard, 0.570, -0.205, 0.56)
    eye(END, yard, 0.572, -0.215, 0.56)

    sc.frame_start, sc.frame_end = 1, END
    return sc


def POST(f, im):
    """Xử lý sau render: nhát gươm và cú đánh (chớp sáng, rung máy), rồi mắt Gerwin: hình nhoè (không chồng hình đôi: thành ra người nào cũng thừa tay), tối viền, chớp mắt,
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
