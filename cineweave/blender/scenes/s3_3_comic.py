"""Cảnh s3-3 (chiều muộn bảy ngày sau: cả đoàn đưa Ermyn về giếng; Ragnald quỳ xin tha thứ; Gerwin gọt hết vạch; hoàng hôn), truyện
tranh động 9:16.

Phông sân nhà yard_gold (nắng chiều vàng) và yard_dusk (hoàng hôn đỏ), cửa nhà door_gold, trong nhà room. Đoàn người từ đường cái
đi vào bên phải khung, nhìn sang trái; Ashild từ nhà bước ra bên trái. Bên giếng: Ermyn, Gerwin nhìn sang phải, Ragnald nhìn sang trái.
Khung hình 12 fps.
sh1 1-84 | sh2 85-252 | sh3 253-420 | sh4 421-588 | sh5 589-852 | sh6 853-1236 | sh7 1237-1476 | sh8 1477-1644 | sh9 1645-1764 |
sh10 1765-1932.
"""
import json

from cwb import flat, post
from cwb.comic import ART, Stage

NAME = "s3-3"
OUT = "s3-3-comic"
FPS = 12
RES = (1080, 1920)
CRF = 27
END = 1932
# nhân màu hình cắt (ánh sáng tuyến tính): nắng chiều vàng; hoàng hôn đỏ; ánh bếp trong nhà
GOLD, DUSK, FIRE = (1.0, 0.88, 0.70), (1.0, 0.70, 0.55), (0.88, 0.68, 0.54)
# chiều cao hình cắt tính theo một người đứng thẳng (gerwin_guard = 1.00, như các cảnh trước)
TALL = {"ride_home": 1.55, "ragnald_boy": 1.55, "soldier_ride": 1.62, "ragnald_talk": 1.07, "ragnald_tell": 1.07, "ragnald_sword": 1.07,
        "ragnald_kneel": 0.78, "ragnald_bow": 0.70, "gerwin_sling": 1.0, "gerwin_glad": 1.0, "gerwin_pare": 1.0, "ashild": 0.95,
        "ashild_embrace": 0.96, "ermyn_home": 0.92, "ermyn_listen": 0.92, "ermyn_pardon": 0.90, "ermyn_niche": 1.05, "wulfric_well": 0.66,
        "fell_drink": 0.46, "fell_sit": 0.40, "fell_leap": 0.36, "fell_stand": 0.40, "clasp": 1.07, "home_pair": 1.0, "cup": 0.075}
SUB = {"ride_home": "ragnald_ride", "ragnald_boy": "ragnald_ride", "ragnald_sword": "ragnald_order",
       "ragnald_kneel": "ragnald_talk", "ragnald_bow": "ragnald_talk", "gerwin_sling": "gerwin_talk", "gerwin_glad": "gerwin_defy",
       "gerwin_pare": "gerwin_notch", "ashild": "wife_thanks", "ashild_embrace": "embrace", "ermyn_home": "ermyn_walk_cup",
       "ermyn_listen": "ermyn_walk_cup", "ermyn_pardon": "ermyn_beckon", "ermyn_niche": "ermyn_beckon", "wulfric_well": "child_stand",
       "fell_drink": "fell_stand", "clasp": "embrace", "home_pair": "embrace"}


def build():
    st = Stage(NAME, fps=FPS, res=RES, samples=4, layers=40)
    sc, L = st.sc, st.lines
    hold, span = st.hold, st.span
    # mép trên, mép dưới của từng phông (toạ độ v; tranh ngang được vẽ nối thêm trời và đất)
    EDGE = {"yard_gold": (-0.267, 1.392), "yard_dusk": (-0.214, 1.392), "room": (0.0, 1.356), "door_gold": (0.0, 1.356)}
    names = {}

    def plate(n):
        pl = st.plate(n)
        names[id(pl)] = EDGE.get(n, (0.0, 1.0))
        return pl

    def eye(f, pl, u, v, w, **kw):
        """Đặt máy, không cho khung thò ra ngoài mép trên, mép dưới của phông."""
        lo, hi = names[id(pl)]
        half = w * st.tall / pl.H / 2 + 0.003
        if lo + half > hi - half:                                         # khung cao hơn cả tranh: thu hẹp vừa đúng
            half = (hi - lo) / 2
            w = (half - 0.003) * 2 * pl.H / st.tall
        st.eye(f, pl, u, min(max(v, lo + half), hi - half), w, **kw)

    def cam(f, pl, u, ground, w, at=0.74, **kw):
        eye(f, pl, u, ground - (at - 0.5) * w * st.tall / pl.H, w, **kw)

    have = lambda n: n if (ART / "ch" / f"{n}.png").exists() else SUB[n]
    A = [span(ln) for ln in L]

    def fig(pl, U, tint):
        return lambda name, k=1.0, **kw: st.C(have(name), U * k * TALL[name], pl, tint, **{"key": name, **kw})

    gold = plate("yard_gold")
    U = 0.200                                                             # người đứng ở v = 0.955 (giếng cao ngang hông)
    Y = fig(gold, U, GOLD)

    # ================= sh1 (7s): sân nhà bên giếng, chiều muộn; máy hạ từ ngọn tháp xa xuống mái cỏ và miệng giếng
    eye(1, gold, 0.625, 0.330, 0.340)
    eye(84, gold, 0.500, 0.610, 0.500)

    # ================= sh2 (14s): đoàn người từ đường cái đi lên: Ermyn, Ragnald dắt ngựa chở Gerwin và Wulfric, hai lính theo sau
    H2, G2 = 146, 160
    for i, (a, b, v) in enumerate((((0.985, 0.800), (0.875, 0.812), 0.55), ((1.045, 0.812), (0.950, 0.826), 0.58))):
        Y("soldier_ride", key=f"men{i}").show(85).cut(85).walk(85, 252, a, b, scale=(v, v + 0.02), step=6, bob=0.002, rock=0.5).show(253, False)
    horse = Y("ride_home")
    horse.show(85).cut(85).walk(85, 252, (0.900, 0.930), (0.660, 0.955), scale=(0.90, 1.0), step=6, bob=0.002, rock=0.5).show(253, False)
    lord = Y("ragnald_talk", key="lead")
    lord.show(85).cut(85).walk(85, 252, (0.790, 0.940), (0.550, 0.965), scale=(0.92, 1.0), step=6, bob=0.003, rock=0.7).show(253, False)
    her = Y("ermyn_home")
    her.show(85).cut(85).walk(85, 252, (0.700, 0.955), (0.450, 0.985), scale=(0.95, 1.05), step=6, bob=0.003, rock=0.7).show(253, False)
    cam(85, gold, 0.770, 0.950, 0.360, at=0.72)
    cam(118, gold, 0.735, 0.955, 0.360, at=0.72)
    eu = lambda f: 0.700 - 0.250 * (f - 85) / 167
    cam(119, gold, eu(119) + 0.012, 0.962, 0.160, at=0.80, soft=0.6)
    cam(G2, gold, eu(G2) + 0.012, 0.970, 0.150, at=0.80, soft=0.6)
    hu = lambda f: 0.900 - 0.240 * (f - 85) / 167
    cam(G2 + 1, gold, hu(G2 + 1) - 0.030, 0.915, 0.230, at=0.82, soft=0.3)
    cam(252, gold, hu(252) - 0.030, 0.925, 0.210, at=0.82, soft=0.3)

    # ================= sh3 (14s): bà Ashild đứng ở cửa nhà, chạy ra; hai bàn tay nâng mặt Ermyn
    door = plate("door_gold")
    D = fig(door, 0.385, GOLD)
    CUT3 = 322
    props = json.loads((ART / "ch" / "props.json").read_text())
    NT = props["notches_29"]
    def notches(f0, f1, name="notches_29"):
        n = st.C(name, NT["h"], door, GOLD, key=f"notches{f0}")
        n.show(f0).cut(f0).at(f0, NT["u"], NT["v"])
        n.show(f1 + 1, False)
        return n
    notches(253, CUT3 - 1)
    old = D("ashild")
    hold(old, 253, 288, 0.500, 0.905, scale=0.92, flip=True, off=False)
    old.walk(289, CUT3 - 1, (0.500, 0.905), (0.590, 0.985), scale=(0.92, 1.04), step=5, bob=0.004, rock=0.8, flip=True).show(CUT3, False)
    cam(253, door, 0.460, 0.930, 0.380, at=0.76)
    cam(CUT3 - 1, door, 0.480, 0.950, 0.360, at=0.76)
    hold(Y("ashild_embrace"), CUT3, 420, 0.400, 0.965, flip=True, sway=0.12)
    dog3 = Y("fell_leap")
    dog3.show(CUT3).cut(CUT3).walk(CUT3, CUT3 + 26, (0.540, 0.955), (0.250, 0.905), scale=(1.0, 0.85), step=4, bob=0.004, rock=1.2, flip=True).show(CUT3 + 27, False)
    cam(CUT3, gold, 0.400, 0.965, 0.230, at=0.78)
    cam(420, gold, 0.400, 0.955, 0.165, at=0.86)

    # ================= sh4 (14s): bên miệng giếng: "Is that the well, keeper?"; Gerwin đứng một mình nhớ lại
    (a3, b3) = A[3]
    G4 = b3 + 8
    WELL = (0.520, 0.790)
    hold(Y("fell_drink"), 421, G4 - 1, 0.560, 0.930, scale=0.80, sway=0.3, beat=8)
    hold(Y("wulfric_well"), 421, G4 - 1, 0.405, 0.845, scale=0.88, talk=[L[3]], sway=0.2)
    cam(421, gold, 0.500, 0.900, 0.285, at=0.76)
    cam(a3 - 4, gold, 0.498, 0.900, 0.270, at=0.76)
    cam(a3 - 3, gold, 0.420, 0.840, 0.150, at=0.84, soft=0.4)
    cam(G4 - 1, gold, 0.420, 0.840, 0.140, at=0.84, soft=0.4)
    hold(Y("gerwin_sling", key="gs4"), G4, 588, 0.350, 0.965, sway=0.1)
    X0, X1 = 519, 552
    cam(G4, gold, 0.360, 0.965, 0.230, at=0.78)
    cam(X0 - 1, gold, 0.355, 0.960, 0.200, at=0.80)
    gal = plate("gallows")
    eye(X0, gal, 0.500, 0.480, 0.900)
    eye(X1, gal, 0.500, 0.520, 0.780)
    cam(X1 + 1, gold, 0.353, 0.935, 0.130, at=0.90, soft=0.5)
    cam(588, gold, 0.353, 0.930, 0.118, at=0.90, soft=0.5)

    # ================= sh5 (22s): Ragnald kể về mộ của Wynna; hình ngôi mộ trong sân nhà nguyện
    (a5, b5), (a6, b6) = A[5], A[6]
    EP, RP = (0.405, 0.955), (0.565, 0.955)
    def two(f0, f1, w0, w1, x=0.485):
        cam(f0, gold, x, 0.955, w0, at=0.77)
        cam(f1, gold, x, 0.955, w1, at=0.77)
    def near(f0, f1, who, w0=0.135, w1=0.120, at=0.93):
        u, v = who
        cam(f0, gold, u, v - 0.010, w0, at=at, soft=0.5)
        cam(f1, gold, u, v - 0.014, w1, at=at + 0.02, soft=0.5)
    hold(Y("ermyn_listen", key="el5"), 589, 852, *EP, sway=0.08)
    hold(Y("ragnald_tell"), 589, 852, *RP, talk=[L[5], L[6]], sway=0.12)
    two(589, a5 + 26, 0.300, 0.285)
    near(a5 + 27, b5 + 6, RP, 0.146, 0.134)
    near(b5 + 7, a6 + 10, EP)
    grave = plate("grave" if (ART / "bg" / "grave.jpg").exists() else "gate")
    V0, V1 = a6 + 11, a6 + 64
    eye(V0, grave, 0.500, 0.560, 0.900)
    eye(V1, grave, 0.500, 0.580, 0.640)
    near(V1 + 1, b6 - 14, RP, 0.146, 0.136)
    near(b6 - 13, 852, EP, 0.130, 0.110)

    # ================= sh6 (32s): Ragnald quỳ xuống xin tha thứ; "Rise, Ragnald"
    (a7, b7), (a8, b8) = A[7], A[8]
    KP = (0.575, 0.960)
    hold(Y("ragnald_bow"), 853, a7 - 5, *KP, sway=0.08, breathe=0.004)
    hold(Y("ragnald_kneel"), a7 - 4, b8 + 10, *KP, talk=[L[7]], sway=0.10)
    hold(Y("ermyn_listen", key="el6"), 853, a8 - 6, *EP, sway=0.08)
    hold(Y("ermyn_pardon"), a8 - 5, b8 + 10, *EP, talk=[L[8]], sway=0.10)
    two(853, a7 - 5, 0.300, 0.280)
    m7 = a7 + 66
    KN = lambda f0, f1, w0=0.150, w1=0.135: (cam(f0, gold, KP[0] - 0.004, KP[1], w0, at=0.80, soft=0.4), cam(f1, gold, KP[0] - 0.004, KP[1], w1, at=0.82, soft=0.4))
    KN(a7 - 4, m7)
    two(m7 + 1, m7 + 28, 0.270, 0.265)
    KN(m7 + 29, b7 + 6, 0.140, 0.125)
    near(b7 + 7, a8 + 40, EP, 0.140, 0.125)
    two(a8 + 41, b8 + 10, 0.260, 0.250)
    UP = b8 + 11
    hold(Y("ragnald_tell", key="up"), UP, 1236, RP[0] - 0.005, RP[1], sway=0.12)
    hold(Y("ermyn_home", key="eh6"), UP, 1236, *EP, flip=True, sway=0.1)
    cam(UP, gold, 0.500, 0.955, 0.300, at=0.76)
    cam(1236, gold, 0.520, 0.930, 0.400, at=0.74)

    # ================= sh7 (20s): Ragnald trả gươm; hai người nắm tay trái
    a10, b10 = A[10]
    GP = (0.400, 0.955)
    hold(Y("ragnald_sword"), 1237, b10 + 4, 0.580, 0.955, sway=0.12)
    hold(Y("gerwin_glad"), 1237, b10 + 4, *GP, talk=[L[10]], sway=0.15)
    two(1237, a10 - 5, 0.310, 0.290, 0.490)
    near(a10 - 4, b10 + 4, (GP[0] + 0.004, GP[1]), 0.150, 0.135)
    hold(Y("clasp"), b10 + 5, 1476, 0.480, 0.955, sway=0.12)
    cam(b10 + 5, gold, 0.480, 0.955, 0.250, at=0.78)
    cam(1476, gold, 0.480, 0.940, 0.180, at=0.84)

    # ================= sh8 (14s): Ermyn đặt Chén lên chỗ cũ trên bếp; Gerwin gọt vạch ở cột cửa
    room = plate("room")
    room.veil(ART / "bg" / "room_shade.png")
    P0 = 1544
    flat.Glow(room, 0.270, 0.560, 0.26, color=(1.0, 0.50, 0.14), strength=0.16, name="fire").show(1477).flicker(1477, P0 - 1, seed=8, step=3, depth=0.25).show(P0, False)
    R = fig(room, 0.44, FIRE)
    # kệ gỗ đúng dưới đế Chén (đế nằm ở 0,87 chiều cao hình cắt, lệch phải 0,096)
    shelf = st.C("cup_shelf", 0.047, room, FIRE)
    hold(shelf, 1477, P0 - 1, 0.262, 0.985 - (0.44 * 1.05 * 0.868 - 0.047) / room.H, off=True)
    hold(R("ermyn_niche"), 1477, P0 - 1, 0.160, 0.985, sway=0.1)
    cam(1477, room, 0.250, 0.985, 0.420, at=0.80)
    cam(P0 - 1, room, 0.240, 0.960, 0.340, at=0.86)
    marks = notches(P0, 1644, "notches_1")
    hold(D("gerwin_pare"), P0, 1644, 0.482, 0.965, flip=True, sway=0.5, beat=5)
    cam(P0, door, 0.430, 0.965, 0.400, at=0.77)
    cam(1644, door, 0.420, 0.880, 0.260, at=0.86)

    # ================= sh9 (10s): hoàng hôn: Ragnald đưa con về, cậu bé vẫy tay; Fell ngồi bên giếng nhìn theo
    dusk = plate("yard_dusk")
    Q = fig(dusk, U, DUSK)
    for i, (u, v, k) in enumerate(((0.905, 0.780, 0.46), (0.972, 0.788, 0.48))):
        hold(Q("soldier_ride", key=f"wait{i}"), 1645, 1764, u, v, scale=k, flip=True, sway=0.1)
    away = Q("ragnald_boy")
    away.show(1645).cut(1645).walk(1645, 1764, (0.690, 1.020), (0.900, 0.872), scale=(1.0, 0.70), step=6, bob=0.002, rock=0.5, flip=True).show(1765, False)
    hold(Q("fell_sit", key="fell9"), 1645, 1764, 0.555, 1.030, sway=0.15)
    cam(1645, dusk, 0.660, 1.010, 0.330, at=0.80)
    cam(1764, dusk, 0.735, 0.960, 0.420, at=0.76)

    # ================= sh10 (14s): hai người đứng bên giếng nhìn hoàng hôn tắt dần; máy lùi và nâng lên
    hold(Q("home_pair"), 1765, END, 0.470, 0.955, sway=0.06, breathe=0.003)
    hold(Q("fell_sit", key="fell10"), 1765, END, 0.385, 0.965, sway=0.1)
    cam(1765, dusk, 0.460, 0.950, 0.230, at=0.78)
    eye(END, dusk, 0.500, 0.560, 0.520)

    sc.frame_start, sc.frame_end = 1, END
    return sc


def POST(f, im):
    """Xử lý sau render: đầu cảnh sáng dần từ đen; sang hoàng hôn (sh9) thì tối đi rồi sáng lại; cuối phim tối dần rất chậm."""
    if f <= 16:
        im = post.fade(im, post.ramp(f, 1, 16, 0.0, 1.0))
    if 1635 <= f <= 1644:
        im = post.fade(im, post.ramp(f, 1634, 1644, 1.0, 0.0))
    if 1644 < f <= 1656:
        im = post.fade(im, post.ramp(f, 1644, 1656, 0.0, 1.0))
    if f >= END - 26:
        im = post.fade(im, post.ramp(f, END - 26, END - 1, 1.0, 0.0))
    return im
