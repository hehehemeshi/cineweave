"""Cảnh s3-1 (chập tối ngày hai mươi chín tới rạng sáng: Ragnald trao Chén, Ermyn van ông canh đêm nay, Odric bỏ thuốc ngay trước mắt
nàng, và có người đứng nấp sau tấm rèm suốt đêm), truyện tranh động 9:16.

Cùng cách dựng với s2_2_comic và s2_3_comic. Hướng cửa sổ (phông bower): giường bên phải, đầu giường bên phải (hình cắt lật ngang).
Hướng cửa (phông bowerdoor): đầu giường bên trái, cửa bên phải, tấm rèm xanh rủ trong góc cạnh cửa. Ermyn luôn nhìn sang phải,
Ragnald và Odric nhìn sang trái. Khung hình 12 fps.
sh1 1-72 | sh2 73-192 | sh3 193-312 | sh4 313-480 | sh5 481-720 | sh6 721-828 | sh7 829-1044 | sh8 1045-1284 | sh9 1285-1524 |
sh10 1525-1644.
"""
from cwb import flat, post
from cwb.comic import ART, Stage

NAME = "s3-1"
OUT = "s3-1-comic"
FPS = 12
RES = (1080, 1920)
CRF = 27
END = 1644
# nhân màu hình cắt (ánh sáng tuyến tính): ánh than chập tối; ánh đèn sừng; khuya; sân thành chập tối; rạng sáng lạnh
COAL, LAMP, NIGHT, DUSK, DAWN = (0.74, 0.58, 0.52), (0.84, 0.70, 0.56), (0.62, 0.42, 0.36), (0.60, 0.54, 0.60), (0.50, 0.55, 0.64)
RUG = (0.42, 0.40, 0.40)                                                  # tấm rèm trong góc tối
# chiều cao hình cắt tính theo một người đứng thẳng (gerwin_guard = 1.00, như các cảnh trước)
TALL = {"ermyn_stool": 0.83, "ermyn_cup": 0.83, "ermyn_doze": 0.775, "ermyn_fright": 0.84, "ermyn_hide": 0.83, "ermyn_verdict": 0.80,
        "ermyn_touch": 0.70, "ermyn_window": 0.93, "ragnald": 1.07, "ragnald_cup": 1.07, "ragnald_give": 0.95, "ragnald_torn": 1.06, "ragnald_go": 1.07,
        "ragnald_ride": 1.55, "odric_mule": 1.04, "odric_lamp": 0.91, "odric_offer": 0.87, "odric_powder": 0.88, "odric_leave": 0.92,
        "soldier_c": 1.127, "wulfric_bed": 0.565, "wulfric_sleep": 0.42, "wulfric_weak": 0.42, "wulfric_sour": 0.565,
        "fell_howl": 0.46, "fell_growl": 0.30, "fell_head": 0.30, "fell_lie": 0.20, "hanging": 1.55, "cup": 0.075, "lantern": 0.20, "hands_powder": 0.6}
LANTERN = {"odric_lamp": (0.103, 0.240), "odric_leave": (0.118, 0.55), "lantern": (0.5, 0.60)}   # tâm cái đèn trong hình cắt (phần rộng, phần cao từ trên)
SUB = {"ermyn_cup": "ermyn_stool", "ermyn_doze": "ermyn_stool", "ermyn_fright": "ermyn_stool", "ermyn_hide": "ermyn_stool", "ermyn_verdict": "ermyn_touch",
       "ermyn_window": "ermyn_tell", "ragnald_give": "ragnald_cup", "ragnald_torn": "ragnald_bag", "ragnald_go": "ragnald", "odric_powder": "odric_offer",
       "odric_leave": "odric_stair", "wulfric_weak": "wulfric_sleep", "wulfric_sour": "wulfric_bed", "fell_howl": "fell_sit", "fell_growl": "fell_lie",
       "fell_head": "fell_lie", "hanging": "notches_30", "lantern": "cup", "hands_powder": "cup"}


def build():
    st = Stage(NAME, fps=FPS, res=RES, samples=4, layers=40)
    sc, L = st.sc, st.lines
    hold, eye, span = st.hold, st.eye, st.span
    have = lambda n: n if (ART / "ch" / f"{n}.png").exists() else SUB[n]
    plate = lambda n, sub: st.plate(n if (ART / "bg" / f"{n}.jpg").exists() else sub)
    A = [span(ln) for ln in L]                                            # A[i] = (khung đầu, khung cuối) của câu i

    def fig(pl, U, tint):
        """-> hàm tạo hình cắt cho một chỗ: người đứng cao U trên phông pl, ánh sáng tint."""
        return lambda name, k=1.0, **kw: st.C(have(name), U * k * TALL[name], pl, tint, **{"key": name, **kw})

    def shine(c, spot, pl, f0, f1, u, v, r, s=0.34, core=0.9, color=(1.0, 0.72, 0.30)):
        """Quầng sáng ở điểm spot (phần rộng, phần cao từ trên) của hình cắt c đứng yên tại (u, v)."""
        x, y = u + (spot[0] - 0.5) * c.w, v - (1 - spot[1]) * c.h / pl.H
        for rr, k in ((r, s), (r * 0.26, core)):
            flat.Glow(pl, x, y, rr, color=color, strength=k, name="lamp").show(f0).flicker(f0, f1, seed=f0 + int(u * 100), step=3, depth=0.16).show(f1 + 1, False)

    # ================= BUỒNG THÁP, hướng cửa sổ, chập tối
    bower = st.plate("bower")
    bower.veil(ART / "bg" / "bower_shade.png")                            # nền buồng chìm dần vào bóng tối ở mép dưới
    dark = st.plate("bower_night")
    def coals(pl, f0, f1, s=0.30, r=0.17):
        flat.Glow(pl, 0.450, 0.655, r, color=(1.0, 0.36, 0.10), strength=s, name="coals").show(f0).flicker(f0, f1, seed=f0, step=3, depth=0.25).show(f1 + 1, False)
    U3 = 0.52                                                             # người bên giường (chân ở dưới mép khung)
    M, N = fig(bower, U3, COAL), fig(dark, U3, NIGHT)
    BED, SIT = (0.660, 1.030), (0.440, 1.080)
    PAW = (0.520, 0.905)                                                  # chỗ con Fell nằm: chân giường, trên tấm lông

    def bed(F, name, f0, f1, dog="fell_lie", talk=()):
        """Giường với cậu bé (đầu giường bên phải), con Fell nằm vắt ngang chân cậu."""
        hold(F(name, key=f"{name}{f0}"), f0, f1, *BED, flip=True, sway=0.0, nod=0, breathe=0.003, beat=14, talk=talk)
        if dog:
            hold(F(dog, key=f"{dog}{f0}"), f0, f1, *PAW, sway=0.0, breathe=0.010, beat=13)

    # sh1 (6s): căn buồng lúc chập tối: cậu bé trên giường, Fell nằm ngang chân, Ermyn ngồi ghế
    coals(bower, 1, 72)
    bed(M, "wulfric_weak", 1, 72)
    hold(M("ermyn_stool"), 1, 72, 0.330, 1.080, sway=0.08, breathe=0.004)
    eye(1, bower, 0.370, 0.675, 0.420)
    eye(14, bower, 0.380, 0.675, 0.420)
    eye(72, bower, 0.640, 0.690, 0.400)

    # ================= BUỒNG THÁP, hướng cửa
    door = st.plate("bowerdoor")
    shut = plate("bowerdoor_shut", "bowerdoor")
    dawn = plate("bowerdoor_dawn", "bowerdoor")
    dawnshut = plate("bowerdoor_shut_dawn", "bowerdoor")
    def warm(pl, f0, f1, s=0.10):
        flat.Glow(pl, 0.02, 0.70, 0.50, color=(1.0, 0.36, 0.10), strength=s, name="coals2").show(f0).flicker(f0, f1, seed=f0, step=3, depth=0.3).show(f1 + 1, False)
    U5 = 0.74
    W, D, S = fig(door, U5, COAL), fig(door, U5, LAMP), fig(shut, U5, COAL)
    RAIL = (0.480, 0.815)                                                 # chân tấm rèm trong góc cạnh cửa
    def drape(pl, f0, f1, tint=RUG, key=""):
        c = fig(pl, 0.44, tint)("hanging", key=f"drape{f0}{key}")
        c.show(f0).cut(f0).at(f0, *RAIL)
        c.show(f1 + 1, False)
        return c
    E, R = (0.230, 0.880), (0.690, 0.850)
    warm(door, 73, 158)
    warm(door, 313, 780)
    drape(door, 73, 158)
    drape(door, 313, 780)

    # sh2 (10s): Ragnald vào, cúi xuống trao Chén; Ermyn ôm Chén trong lòng, đứng dậy tới bên cửa sổ
    a1, b1 = A[1]
    c = W("ragnald_cup")
    c.show(73).walk(73, 90, (0.830, 0.820), (0.640, 0.850), scale=(0.95, 1.0), step=6, bob=0.004, rock=0.8).show(91, False)
    hold(W("ermyn_stool", key="stool2"), 73, 90, *E, sway=0.08)
    eye(73, door, 0.500, 0.530, 0.900)
    eye(90, door, 0.480, 0.545, 0.800)
    hold(W("ragnald_give"), 91, b1 + 10, 0.560, 0.870, talk=[L[1]], sway=0.12)
    hold(W("ermyn_stool", key="stool2b"), 91, b1 + 10, *E, sway=0.08)
    eye(91, door, 0.440, 0.560, 0.560, soft=0.3)
    eye(b1 + 10, door, 0.430, 0.555, 0.480, soft=0.3)
    WIN = (0.265, 1.060)
    hold(M("ermyn_window"), b1 + 11, 192, *WIN, sway=0.08)
    coals(bower, b1 + 11, 192)
    eye(b1 + 11, bower, 0.330, 0.560, 0.320, soft=0.2)
    eye(192, bower, 0.325, 0.470, 0.240, soft=0.2)

    # ================= sh3 (10s): giá treo cổ dưới sân; Fell tru ngoài cổng; cậu bé với con chó
    gal = plate("gallows", "gate")
    eye(193, gal, 0.500, 0.500, 0.900)
    eye(228, gal, 0.500, 0.560, 0.700)
    gate = st.plate("gate")
    a2, b2 = A[2]
    HB = 279
    Y = fig(gate, 0.62, DUSK)
    hold(Y("fell_howl"), 229, HB, 0.480, 0.830, sway=0.5, beat=7, breathe=0.012)
    eye(229, gate, 0.480, 0.640, 0.640)
    eye(HB, gate, 0.480, 0.660, 0.520)
    coals(bower, HB + 1, 312)
    bed(M, "wulfric_weak", HB + 1, 312)
    eye(HB + 1, bower, 0.650, 0.690, 0.420, soft=0.3)
    eye(312, bower, 0.690, 0.705, 0.350, soft=0.3)

    # ================= sh4 (14s): "Count the days, lord."
    a3, b3 = A[3]
    RIDE0, RIDE1 = a3 + 48, a3 + 72                                       # "the four days Odric rode with you to the well"
    EC = (E[0] + 0.030, 0.580)
    RC = (R[0] - 0.090, 0.440)
    def wide(f0, f1, w0=0.94, w1=0.90):
        eye(f0, door, 0.500, 0.525, w0, soft=0.0)
        eye(f1, door, 0.500, 0.525, w1, soft=0.0)
    def close_e(f0, f1, w0=0.40, w1=0.35):
        eye(f0, door, EC[0], EC[1], w0, soft=0.5)
        eye(f1, door, EC[0], EC[1] - 0.006, w1, soft=0.5)
    def close_r(f0, f1, w0=0.40, w1=0.35):
        eye(f0, door, RC[0], RC[1], w0, soft=0.4)
        eye(f1, door, RC[0], RC[1] - 0.006, w1, soft=0.4)
    wide(313, a3 - 6)
    close_e(a3 - 5, RIDE0 - 1)
    for i, (name, a, b, va, vb) in enumerate((("odric_mule", 0.700, 0.600, 0.745, 0.770), ("ragnald_ride", 0.500, 0.340, 0.780, 0.830))):
        k = lambda v: 1.85 * (v - 0.635)
        r = fig(gate, k(0.80), DUSK)(name, key=f"road{i}")
        r.show(RIDE0).cut(RIDE0).walk(RIDE0, RIDE1, (a, va), (b, vb), scale=(k(va) / k(0.80), k(vb) / k(0.80)), step=5, bob=0.003, rock=0.6).show(RIDE1 + 1, False)
    eye(RIDE0, gate, 0.480, 0.600, 0.760)
    eye(RIDE1, gate, 0.460, 0.610, 0.700)
    close_e(RIDE1 + 1, b3 + 6, 0.37, 0.32)
    close_r(b3 + 7, 480, 0.42, 0.37)
    hold(W("soldier_c", key="guard"), 313, 734, 0.905, 0.790, sway=0.10, beat=15)
    hold(W("ermyn_cup"), 313, 720, *E, talk=[L[3], L[4]], sway=0.12)
    hold(W("ragnald_torn"), 313, 734, *R, talk=[L[5]], sway=0.12)

    # ================= sh5 (20s): "Watch this night with your own eyes" - "Thou shalt have this one night alone with him"
    (a4, b4), (a5, b5) = A[4], A[5]
    m4 = a4 + 30                                                          # hết câu "the boy sank"
    wide(481, m4, 0.88, 0.82)
    close_e(m4 + 1, b4 + 7, 0.36, 0.31)
    m5 = a5 + 45                                                          # "But the Cup is in thy hands"
    close_r(b4 + 8, m5)
    wide(m5 + 1, m5 + 26, 0.82, 0.80)
    close_r(m5 + 27, b5 + 8, 0.36, 0.31)
    close_e(b5 + 9, 720, 0.36, 0.30)

    # ================= sh6 (9s): lính gác xuống thang; Ragnald đi về phía góc tối; Ermyn cúi trên cậu bé; cửa đóng
    G0 = 780
    wide(721, G0, 0.90, 0.84)
    W("soldier_c", key="guard_go").show(735).cut(735).walk(735, 764, (0.905, 0.790), (0.850, 0.730), scale=(1.0, 0.88), step=6, bob=0.004, rock=0.8, flip=True).fade(752, 1.0).fade(764, 0.0).show(765, False)
    g = W("ragnald_go")
    g.show(735).cut(735).walk(735, 772, R, (0.560, 0.800), scale=(1.0, 0.93), step=6, bob=0.004, rock=0.6, flip=True).at(G0, 0.560, 0.800, 0.93, flip=True).show(G0 + 1, False)
    hold(W("ermyn_stool", key="stool6"), 721, G0, *E, sway=0.08)
    coals(bower, G0 + 1, 804)
    bed(M, "wulfric_weak", G0 + 1, 804, dog="fell_head")
    def palm(F, f0, f1, who="ermyn_touch", talk=()):
        """Ermyn ngồi ghế, bàn tay phải đặt trên ngực cậu bé (bản vẽ cậu bé nằm)."""
        hold(F(who, key=f"{who}{f0}"), f0, f1, BED[0] + (0.118 - 0.180) * U3 / 0.56 - (0.052 if who == "ermyn_verdict" else 0), BED[1] + 0.215, sway=0.0, breathe=0.003, beat=15, talk=talk)
    palm(M, G0 + 1, 804)
    eye(G0 + 1, bower, 0.640, 0.680, 0.420)
    eye(804, bower, 0.660, 0.690, 0.380)
    drape(shut, 805, 828)
    warm(shut, 805, 828)
    eye(805, shut, 0.560, 0.500, 0.800)
    eye(828, shut, 0.545, 0.500, 0.700)

    # ================= sh7 (18s): Odric xách đèn bưng chén vào; quay lưng về giường, dốc hộp sừng; Ermyn nhìn qua hàng mi
    a7, b7 = A[7]
    drape(door, 829, 1044, key="n")
    warm(door, 829, 1284)
    od = D("odric_lamp", key="in7")
    od.show(829).cut(829).walk(829, 856, (0.850, 0.800), (0.690, 0.840), scale=(0.95, 1.0), step=6, bob=0.004, rock=0.8)
    hold(od, 857, a7 - 4, 0.690, 0.840, sway=0.12)
    shine(od, LANTERN["odric_lamp"], door, 857, a7 - 4, 0.690, 0.840, r=0.20)
    BD = (0.400, 0.965)                                                   # giường ở hướng cửa: đầu giường bên trái
    PD = (0.610, 0.800)
    def bedd(F, name, f0, f1, dog="fell_growl", talk=(), at=PD, shiver=False):
        hold(F(name, key=f"{name}d{f0}"), f0, f1, *BD, sway=0.0, nod=0, breathe=0.003, talk=talk)
        if dog:
            hold(F(dog, key=f"{dog}d{f0}"), f0, f1, *at, sway=0.2, breathe=0.010, beat=9, shiver=shiver)
    bedd(D, "wulfric_weak", 829, a7 - 4, at=(0.500, 0.850), shiver=True)
    eye(829, door, 0.500, 0.545, 0.900)
    eye(a7 - 4, door, 0.540, 0.600, 0.700)
    H0, H1 = a7 + 40, a7 + 92                                             # "so that the death might look like a wasting sickness"
    coals(dark, a7 - 3, 1044)
    P = fig(dark, U3, LAMP)
    PO = (0.325, 1.060)
    hold(P("odric_powder"), a7 - 3, H0 - 1, *PO, sway=0.25, beat=7)
    hold(N("ermyn_doze"), a7 - 3, 1044, 0.545, 1.080, sway=0.06, breathe=0.004)
    eye(a7 - 3, dark, 0.365, 0.675, 0.420)
    eye(H0 - 1, dark, 0.300, 0.560, 0.280, soft=0.3)
    hold(P("hands_powder"), H0, H1, 0.200, 0.780, sway=0.5, beat=4)
    eye(H0, dark, 0.200, 0.560, 0.300, soft=0.8)
    eye(H1, dark, 0.200, 0.565, 0.270, soft=0.8)
    hold(P("odric_powder", key="powder2"), H1 + 1, 1044, *PO, sway=0.25, beat=7)
    eye(H1 + 1, dark, 0.575, 0.560, 0.300, soft=0.5)
    eye(1044, dark, 0.590, 0.535, 0.170, soft=0.7)

    # ================= sh8 (20s): Odric kề chén; Fell húc tay lão; "It is bitter"; lão đặt chén xuống sàn rồi đi
    (a8, b8), (a9, b9) = A[8], A[9]
    KNOCK = 1078
    drape(door, 1045, 1284, key="m")
    OF = (0.560, 1.010)
    hold(D("odric_offer", key="off8"), 1045, a9 - 5, OF[0] - 0.050, OF[1] + 0.02, sway=0.15)
    bedd(D, "wulfric_bed", 1045, KNOCK, dog=None)
    f = D("fell_growl", key="nudge")
    f.show(1045).cut(1045).at(1045, 0.765, 0.835, flip=True).at(KNOCK - 6, 0.760, 0.835, flip=True).at(KNOCK, 0.700, 0.832, tilt=3, flip=True).at(KNOCK + 6, 0.725, 0.835, flip=True).at(a9 - 5, 0.730, 0.835, flip=True).show(a9 - 4, False)
    eye(1045, door, 0.470, 0.660, 0.620, soft=0.3)
    eye(KNOCK, door, 0.475, 0.660, 0.580, soft=0.3)
    bedd(D, "wulfric_sour", KNOCK + 1, 1232, dog=None, talk=[L[8]])
    eye(KNOCK + 1, door, 0.475, 0.660, 0.580, soft=0.3)
    eye(a8 - 5, door, 0.420, 0.670, 0.540, soft=0.3)
    eye(a8 - 4, door, 0.226, 0.740, 0.380, soft=0.5)
    eye(a9 - 5, door, 0.226, 0.735, 0.330, soft=0.5)
    hold(D("odric_offer", key="talk8"), a9 - 4, b9 + 8, *OF, talk=[L[9]], sway=0.2)
    eye(a9 - 4, door, 0.500, 0.640, 0.460, soft=0.4)
    eye(b9 + 8, door, 0.495, 0.625, 0.400, soft=0.4)
    FL = b9 + 9                                                           # chén còn nửa đặt dưới sàn, cạnh giường
    hold(D("cup", key="floor"), FL, 1284, 0.800, 0.945, sway=0.0, breathe=0.0)
    bedd(D, "wulfric_weak", max(FL, 1233), 1284, dog="fell_head", at=(0.500, 0.840))
    eye(FL, door, 0.740, 0.815, 0.360, soft=0.2)
    eye(1240, door, 0.745, 0.825, 0.330, soft=0.2)
    lv = D("odric_leave")
    lv.show(1241).cut(1241).walk(1241, 1284, (0.660, 0.840), (0.850, 0.760), scale=(1.0, 0.90), step=6, bob=0.004, rock=0.8, flip=True).show(1285, False)
    eye(1241, door, 0.500, 0.545, 0.900, soft=0.0)
    eye(1284, door, 0.520, 0.550, 0.860, soft=0.0)

    # ================= sh9 (20s): Ermyn giấu chén dưới áo; kể chuyện cho cậu ngủ; bàn tay phán quyết
    (a10, b10), (a11, b11) = A[10], A[11]
    coals(dark, 1285, 1524, s=0.26)
    hold(N("ermyn_hide"), 1285, 1324, 0.440, 1.080, sway=0.08, breathe=0.004)
    eye(1285, dark, 0.470, 0.640, 0.360, soft=0.4)
    eye(1324, dark, 0.470, 0.620, 0.310, soft=0.4)
    bed(N, "wulfric_weak", 1325, a10 + 20)
    bed(N, "wulfric_sleep", a10 + 21, 1524)
    palm(N, 1325, a11 - 4)
    eye(1325, dark, 0.620, 0.675, 0.420)
    eye(a10 + 20, dark, 0.640, 0.685, 0.380)
    eye(a10 + 21, dark, 0.700, 0.740, 0.300, soft=0.4)
    eye(a11 - 4, dark, 0.705, 0.745, 0.270, soft=0.4)
    palm(N, a11 - 3, 1524, who="ermyn_verdict", talk=[L[11]])
    m11 = a11 + 44                                                        # "With the half thou kept from him"
    eye(a11 - 3, dark, 0.560, 0.590, 0.300, soft=0.5)
    eye(m11, dark, 0.560, 0.585, 0.260, soft=0.5)
    eye(m11 + 1, dark, 0.625, 0.675, 0.420)
    eye(m11 + 30, dark, 0.630, 0.675, 0.405)
    eye(m11 + 31, dark, 0.560, 0.585, 0.240, soft=0.6)
    eye(1524, dark, 0.560, 0.575, 0.190, soft=0.6)

    # ================= sh10 (10s): rạng sáng: tấm rèm lay dù không có gió; cánh cửa khép lại; Ermyn sững người
    a12, b12 = A[12]
    CL = a12 + 22                                                         # "heard the door close softly"
    X, Z = fig(dawn, U5, DAWN), fig(dawnshut, U5, DAWN)
    for pl, F, f0, f1 in ((dawn, X, 1525, CL - 1), (dawnshut, Z, CL, END)):
        dr = fig(pl, 0.44, (0.34, 0.38, 0.42))("hanging", key=f"dr{f0}")
        dr.show(f0).cut(f0).at(f0, *RAIL)
        if f0 == 1525:                                                    # rèm phồng nhẹ hai nhịp rồi lặng
            for t, d in ((1538, 0.0), (1544, 1.1), (1551, -0.7), (1558, 0.8), (1566, -0.3), (1574, 0.0)):
                dr.at(t, *RAIL, tilt=d, squash=1 + abs(d) * 0.006)
        dr.show(f1 + 1, False)
        hold(F("ermyn_fright", key=f"er{f0}"), f0, f1, 0.200, 0.850, sway=0.0, breathe=0.003)
        bd = F("wulfric_sleep", key=f"bed{f0}")
        hold(bd, f0, f1, *BD, sway=0.0, nod=0, breathe=0.003)
        hold(F("fell_head", key=f"dog{f0}"), f0, f1, 0.500, 0.850, sway=0.35, beat=6, breathe=0.008)
    eye(1525, dawn, 0.500, 0.545, 0.900)
    eye(1543, dawn, 0.500, 0.540, 0.840)
    eye(1544, dawn, 0.565, 0.560, 0.440, soft=0.0)
    eye(CL - 1, dawn, 0.560, 0.560, 0.410, soft=0.0)
    eye(CL, dawnshut, 0.695, 0.520, 0.590, soft=0.0)
    eye(CL + 18, dawnshut, 0.700, 0.520, 0.560, soft=0.0)
    eye(CL + 19, dawnshut, 0.240, 0.560, 0.360, soft=0.5)
    eye(1624, dawnshut, 0.240, 0.548, 0.290, soft=0.5)
    eye(1625, dawnshut, 0.500, 0.540, 0.860, soft=0.0)
    eye(END, dawnshut, 0.500, 0.540, 0.900, soft=0.0)

    sc.frame_start, sc.frame_end = 1, END
    return sc


def POST(f, im):
    """Xử lý sau render: đầu cảnh sáng dần từ đen; sang đêm (sh7) và sang rạng sáng (sh10) thì tối đi rồi sáng lại; cuối cảnh tối dần."""
    if f <= 16:
        im = post.fade(im, post.ramp(f, 1, 16, 0.0, 1.0))
    for cut in (828, 1524):
        if cut - 9 <= f <= cut:
            im = post.fade(im, post.ramp(f, cut - 10, cut, 1.0, 0.0))
        if cut < f <= cut + 12:
            im = post.fade(im, post.ramp(f, cut, cut + 12, 0.0, 1.0))
    if f >= END - 16:
        im = post.fade(im, post.ramp(f, END - 16, END - 1, 1.0, 0.0))
    return im
