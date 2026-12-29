"""Cảnh s2-3 (nửa đêm Greyhallow: Gerwin lẻn vào buồng tháp cứu Ermyn, nàng không chịu bỏ đứa bé, Gerwin bị bắt), truyện tranh động 9:16.

Cùng cách dựng với s2_2_comic: phông bowerdoor (cửa buồng ở bên phải) cho mọi cảnh trong buồng, Ermyn luôn ở bên trái nhìn sang
phải, người từ cửa vào ở bên phải nhìn sang trái. Cỡ người: mỗi chỗ một cỡ "một người đứng" (U), mỗi bản vẽ một hệ số TALL.
Khung hình 12 fps. sh1 1-84 | sh2 85-240 | sh3 241-360 | sh4 361-516 | sh5 517-648 | sh6 649-1032 | sh7 1033-1200 |
sh8 1201-1344 | sh9 1345-1560 | sh10 1561-2016.
"""
from cwb import flat, post
from cwb.comic import ART, Stage

NAME = "s2-3"
OUT = "s2-3-comic"
FPS = 12
RES = (1080, 1920)
CRF = 27
END = 2016
# nhân màu hình cắt (ánh sáng tuyến tính): đêm không trăng; ánh than; ánh đèn sừng; ánh đuốc; khuya; bóng người ngoài cổng
MURK, COAL, LAMP, TORCH, NIGHT, SHADE = (0.20, 0.20, 0.30), (0.74, 0.58, 0.52), (0.84, 0.70, 0.56), (0.92, 0.70, 0.50), (0.62, 0.42, 0.36), (0.13, 0.14, 0.21)
# chiều cao hình cắt tính theo một người đứng thẳng (gerwin_guard = 1.00, như các cảnh trước)
TALL = {"fell_sit": 0.37, "gerwin_urge": 1.0, "gerwin_bitter": 1.0, "gerwin_baffled": 0.99, "gerwin_crouch": 0.72, "gerwin_bow": 0.97, "gerwin_climb": 1.0,
        "gerwin_freeze": 1.0, "gerwin_hold": 0.98, "gerwin_laydown": 0.62, "gerwin_held": 1.0, "gerwin_axe_walk": 1.0, "embrace": 1.0,
        "ermyn_glad": 0.90, "ermyn_beg": 0.92, "ermyn_grief": 0.95, "ermyn_tell": 0.95, "ermyn_stool": 0.83, "ermyn_touch": 0.70,
        "odric_cry": 0.99, "odric_murmur": 0.96, "odric_lamp": 0.91, "odric_stair": 0.99, "ragnald_bag": 1.07, "ragnald_order": 1.075, "gateward": 0.86,
        "soldier": 1.011, "soldier_b": 1.02, "soldier_d": 1.012, "soldier_k": 1.011, "soldier_g": 1.011, "soldier_b_y": 1.02, "soldier_c": 1.127, "soldier_c_n": 1.127,
        "soldier_grip": 0.97, "wulfric_cry": 0.565, "wulfric_sleep": 0.42, "wulfric_bed": 0.565}
LANTERN = {"odric_lamp": (0.103, 0.240), "odric_stair": (0.117, 0.221), "odric_cry": (0.095, 0.142)}   # tâm cái đèn trong hình cắt (phần rộng, phần cao từ trên)
FLAME = {"soldier": (0.10, 0.09), "soldier_b": (0.10, 0.09), "soldier_d": (0.10, 0.09)}
SUB = {"gerwin_urge": "gerwin_gone", "gerwin_bitter": "gerwin_gone", "gerwin_baffled": "gerwin_gone", "gerwin_crouch": "gerwin_kneel", "gerwin_bow": "gerwin_axe_walk",
       "gerwin_climb": "gerwin_axe_walk", "gerwin_freeze": "gerwin_axe_walk", "gerwin_hold": "gerwin_axe_walk", "gerwin_laydown": "gerwin_kneel",
       "gerwin_held": "gerwin_gone", "embrace": "ermyn_tell", "ermyn_glad": "ermyn_walk", "ermyn_beg": "ermyn_tell", "ermyn_grief": "ermyn_cold",
       "odric_cry": "odric_stair", "odric_murmur": "odric_offer", "gateward": "odric", "soldier_grip": "soldier_c",
       "wulfric_cry": "wulfric_bed"}


def build():
    st = Stage(NAME, fps=FPS, res=RES, samples=4, layers=40)
    sc, L = st.sc, st.lines
    hold, eye, span = st.hold, st.eye, st.span
    have = lambda n: n if (ART / "ch" / f"{n}.png").exists() else SUB[n]
    plate = lambda n, sub: st.plate(n if (ART / "bg" / f"{n}.jpg").exists() else sub)

    def fig(pl, U, tint):
        """-> hàm tạo hình cắt cho một chỗ: người đứng cao U trên phông pl, ánh sáng tint."""
        return lambda name, k=1.0, **kw: st.C(have(name), U * k * TALL[name], pl, tint, **{"key": name, **kw})

    def shine(c, spot, pl, f0, f1, u, v, r, s=0.34, core=0.9, color=(1.0, 0.72, 0.30)):
        """Quầng sáng ở điểm spot (phần rộng, phần cao từ trên) của hình cắt c đứng yên tại (u, v)."""
        x, y = u + (spot[0] - 0.5) * c.w, v - (1 - spot[1]) * c.h / pl.H
        for rr, k in ((r, s), (r * 0.26, core)):
            flat.Glow(pl, x, y, rr, color=color, strength=k, name="lamp").show(f0).flicker(f0, f1, seed=f0 + int(u * 100), step=3, depth=0.16).show(f1 + 1, False)

    # ================= sh1 (7s): nửa đêm, Greyhallow, hai ô cửa sổ đỏ
    gate = st.plate("gate_night")
    eye(1, gate, 0.500, 0.500, 0.960)
    eye(14, gate, 0.500, 0.500, 0.960)
    eye(84, gate, 0.480, 0.360, 0.660)

    # ================= sh2 (13s): Gerwin nép ở bìa rừng, dặn con Fell
    wood = st.plate("wood_night")
    K = fig(wood, 0.40, MURK)
    G2 = (0.590, 0.940)
    a1, b1 = span(L[1])
    eye(85, wood, 0.640, 0.640, 0.440, soft=0.0)
    eye(a1 - 4, wood, 0.645, 0.660, 0.380, soft=0.0)
    eye(a1 - 3, wood, 0.690, 0.606, 0.205, soft=0.5)
    eye(b1 + 6, wood, 0.690, 0.602, 0.185, soft=0.5)
    eye(b1 + 7, wood, 0.645, 0.660, 0.380, soft=0.0)
    eye(240, wood, 0.640, 0.650, 0.420, soft=0.0)
    hold(K("gerwin_crouch"), 85, 240, *G2, talk=[L[1]], sway=0.12)
    hold(K("fell_sit"), 85, 240, 0.785, 0.952, flip=True, sway=0.10, beat=9)

    # ================= sh3 (10s): ông lão gác cổng mở cửa con cho Gerwin
    post_ = plate("postern", "gate_night")
    Q = fig(post_, 0.62, SHADE)
    hold(Q("gateward"), 241, 360, 0.690, 0.900, sway=0.15, beat=13)
    hold(Q("gerwin_bow"), 241, 360, 0.330, 0.925, sway=0.12)
    eye(241, post_, 0.500, 0.550, 0.900)
    eye(290, post_, 0.500, 0.595, 0.800)
    eye(291, post_, 0.520, 0.640, 0.560, soft=0.3)
    eye(360, post_, 0.520, 0.635, 0.480, soft=0.3)

    # ================= sh4 (13s): qua sân, lên cầu thang xoáy, bóng đổ lớn trên tường
    Y = fig(gate, 0.30, SHADE)
    Y("gerwin_axe_walk").show(361).walk(361, 420, (0.150, 0.865), (0.620, 0.760), scale=(1.0, 0.72), step=5, bob=0.003, rock=1.2).show(421, False)
    eye(361, gate, 0.400, 0.600, 0.780)
    eye(420, gate, 0.470, 0.560, 0.700)
    stair = plate("stair_torch", "stair")
    T = fig(stair, 0.60, TORCH)
    sh = st.C(have("gerwin_climb"), 0.96, stair, (0.0, 0.0, 0.0), key="climb_shadow")
    sh.show(421).walk(421, 516, (0.500, 0.850), (0.640, 0.740), step=7, bob=0.004, rock=0.8).fade(421, 0.42).show(517, False)
    T("gerwin_climb").show(421).walk(421, 516, (0.560, 0.930), (0.740, 0.800), step=7, bob=0.004, rock=1.0).show(517, False)
    eye(421, stair, 0.520, 0.550, 0.900)
    eye(516, stair, 0.650, 0.520, 0.700)

    # ================= BUỒNG THÁP, hướng cửa (phông bowerdoor)
    door = st.plate("bowerdoor")
    W = fig(door, 0.74, COAL)
    BD = (0.420, 0.955)
    for f0, f1 in ((517, 810), (865, 1200), (1236, 2016)):
        flat.Glow(door, 0.02, 0.70, 0.50, color=(1.0, 0.36, 0.10), strength=0.10, name="coals").show(f0).flicker(f0, f1, seed=f0, step=3, depth=0.3).show(f1 + 1, False)
    E, R = (0.270, 0.850), (0.735, 0.830)

    # sh5 (11s): Ermyn ngẩng lên từ ghế, chạy tới ôm Gerwin
    eye(517, door, 0.500, 0.520, 0.920)
    eye(546, door, 0.500, 0.530, 0.880)
    hold(W("ermyn_stool"), 517, 546, 0.230, 0.880, sway=0.10)
    hold(W("gerwin_baffled", key="g5"), 517, 566, R[0] + 0.03, R[1], sway=0.12)
    W("ermyn_glad").show(547).walk(547, 566, (0.280, 0.870), (0.520, 0.860), step=4, bob=0.006, rock=1.4).show(567, False)
    eye(547, door, 0.500, 0.530, 0.880)
    eye(566, door, 0.560, 0.530, 0.800)
    eye(567, door, 0.620, 0.520, 0.460, soft=0.4)
    eye(648, door, 0.620, 0.490, 0.340, soft=0.4)
    hold(W("embrace"), 567, 648, 0.620, 0.850, sway=0.15, beat=14)

    # sh6 (32s): "Come, Ermyn" - "I cannot, Gerwin"
    (a4, b4), (a5, b5), (a6, b6) = (span(L[i]) for i in (4, 5, 6))
    GC, EC = (R[0] - 0.040, 0.470), (E[0] + 0.035, 0.535)                  # tâm cận cảnh của hai người
    def close_g(f0, f1, w0=0.40, w1=0.35):
        eye(f0, door, GC[0], GC[1], w0, soft=0.4)
        eye(f1, door, GC[0], GC[1] - 0.004, w1, soft=0.4)
    def close_e(f0, f1, w0=0.38, w1=0.33):
        eye(f0, door, EC[0], EC[1], w0, soft=0.5)
        eye(f1, door, EC[0], EC[1] - 0.008, w1, soft=0.5)
    def both(f0, f1, w0=0.90, w1=0.84):
        eye(f0, door, 0.500, 0.525, w0, soft=0.0)
        eye(f1, door, 0.500, 0.525, w1, soft=0.0)
    m4 = a4 + 46
    both(649, a4 + 12)
    close_g(a4 + 13, m4 + 20)
    both(m4 + 21, b4 + 5, 0.84, 0.80)
    close_e(b4 + 6, 810)
    dark = st.plate("bower_night")                                         # đứa bé ngủ trong giường, chỉ còn ánh than
    N = fig(dark, 0.52, NIGHT)
    hold(N("wulfric_sleep"), 811, b5 + 2, 0.640, 1.030, flip=True, sway=0.0, nod=0, breathe=0.004, beat=14)
    flat.Glow(dark, 0.450, 0.655, 0.20, color=(1.0, 0.22, 0.06), strength=0.32, name="coals3").show(811).flicker(811, b5 + 2, seed=8, step=3, depth=0.3).show(b5 + 3, False)
    eye(811, dark, 0.690, 0.720, 0.360, soft=0.3)
    eye(b5 + 2, dark, 0.700, 0.735, 0.300, soft=0.3)
    close_e(b5 + 3, a6 + 50, 0.36, 0.32)
    both(a6 + 51, b6 + 4, 0.86, 0.82)
    close_g(b6 + 5, 1032, 0.38, 0.32)
    hold(W("gerwin_urge"), 649, b4 + 5, *R, talk=[L[4]], sway=0.15)
    hold(W("gerwin_baffled", key="g6"), b4 + 6, 1032, *R, sway=0.12)
    hold(W("ermyn_tell"), 649, 1200, *E, talk=[L[5], L[6], L[8]], sway=0.15)

    # sh7 (14s): "Greyhallow killed thy mother" - "The child did not."
    (a7, b7), (a8, b8) = span(L[7]), span(L[8])
    close_g(1033, b7 + 7, 0.34, 0.28)
    close_e(b7 + 8, b8 + 14, 0.30, 0.25)
    both(b8 + 15, 1200, 0.80, 0.88)
    hold(W("gerwin_bitter"), 1033, b7 + 7, *R, talk=[L[7]], sway=0.12)
    hold(W("gerwin_baffled", key="g7"), b7 + 8, 1200, *R, sway=0.10)

    # ================= sh8 (12s): Odric xách đèn bưng chén lên, thấy Gerwin; chén rơi; lão tri hô
    S8 = fig(stair, 0.60, LAMP)
    od = S8("odric_lamp", key="climb8")
    od.show(1201).walk(1201, 1232, (0.560, 0.925), (0.690, 0.840), step=6, bob=0.004, rock=0.8, flip=True)   # đi lên.show(1233, False)
    eye(1201, stair, 0.580, 0.570, 0.740)
    eye(1232, stair, 0.640, 0.540, 0.680)
    OD, G8 = (0.760, 0.820), (0.350, 0.850)
    D = fig(door, 0.74, LAMP)
    hold(W("gerwin_freeze"), 1233, 1344, *G8, sway=0.08)
    hold(D("wulfric_sleep", key="bed8"), 1233, 1344, 0.420, 0.990, sway=0.0, nod=0, breathe=0.003)
    o1, o2 = D("odric_lamp", key="in8"), D("odric_cry")
    o1.show(1233).walk(1233, 1250, (0.880, 0.815), OD, step=6, bob=0.004, rock=0.8)
    hold(o1, 1251, 1266, *OD, sway=0.1)
    shine(o1, LANTERN["odric_lamp"], door, 1251, 1266, *OD, r=0.20)
    hold(o2, 1267, 1344, *OD, shiver=True)
    shine(o2, LANTERN["odric_cry"], door, 1267, 1344, *OD, r=0.20)
    if (ART / "ch" / "cup.png").exists():
        cup = st.C("cup", 0.062, door, LAMP, key="cup")
        cup.show(1267)
        x0, y0, y1 = OD[0] - 0.150, 0.590, 0.830
        for i in range(9):                                                 # rơi nhanh dần, xoay, nảy một cái rồi lăn
            t = i / 8
            cup.at(1267 + i, x0 - 0.03 * t, y0 + (y1 - y0) * t * t, tilt=-150 * t)
        for f, u, v, a in ((1277, x0 - 0.045, y1 - 0.016, -200), (1279, x0 - 0.06, y1, -262), (1284, x0 - 0.085, y1 + 0.002, -275), (1290, x0 - 0.09, y1 + 0.002, -268)):
            cup.at(f, u, v, tilt=a)
        cup.show(1345, False)
    eye(1233, door, 0.520, 0.540, 0.920, soft=0.0)
    eye(1266, door, 0.530, 0.560, 0.860, soft=0.0)
    eye(1267, door, 0.640, 0.640, 0.560, soft=0.2)
    eye(1288, door, 0.640, 0.660, 0.540, soft=0.2)
    eye(1289, door, G8[0] + 0.012, 0.485, 0.340, soft=0.5)
    eye(1312, door, G8[0] + 0.012, 0.480, 0.310, soft=0.5)
    eye(1313, door, OD[0] - 0.050, 0.480, 0.420, soft=0.4)
    eye(1344, door, OD[0] - 0.050, 0.472, 0.360, soft=0.4)

    # ================= sh9 (18s): lính cầm đuốc chen kín cửa; Gerwin chắn ngang rìu; "Gerwin, lay it down!"
    a9, b9 = span(L[9])
    F = fig(door, 0.70, TORCH)
    band = (("soldier_c_n", 0.700, 0.775, 13), ("soldier_b_y", 0.930, 0.775, 9), ("soldier_c", 0.990, 0.800, 12), ("soldier_k", 0.815, 0.790, 11), ("soldier_d", 0.960, 0.840, 14), ("soldier", 0.760, 0.835, 10))
    def crowd(f0, f1, names=band):
        for n, u, v, beat in names:
            base = {"soldier_k": "soldier", "soldier_b_y": "soldier_b"}.get(n, n)
            c = F(n, key=f"{n}{f0}")
            hold(c, f0, f1, u, v, sway=0.3, beat=beat)
            if base in FLAME:
                shine(c, FLAME[base], door, f0, f1, u, v, r=0.17, s=0.26, core=0.5, color=(1.0, 0.55, 0.18))
    G9 = (0.400, 0.850)
    crowd(1345, 1515)
    H = fig(door, 0.74, TORCH)
    hold(H("gerwin_hold"), 1345, b9 + 3, *G9, sway=0.15, beat=8)
    hold(H("ermyn_beg", key="beg_w"), 1345, 1385, 0.150, 0.850, sway=0.15)
    eye(1345, door, 0.470, 0.520, 0.920, soft=0.0)
    eye(1385, door, 0.470, 0.510, 0.840, soft=0.0)
    hold(H("wulfric_cry"), 1386, a9 - 4, BD[0], BD[1], shiver=True)
    eye(1386, door, 0.300, 0.760, 0.480, soft=0.4)
    eye(a9 - 4, door, 0.290, 0.775, 0.400, soft=0.4)
    hold(H("ermyn_beg"), a9 - 3, b9 + 3, 0.200, 0.850, talk=[L[9]], sway=0.2)
    eye(a9 - 3, door, 0.212, 0.545, 0.420, soft=0.4)
    eye(b9 + 3, door, 0.205, 0.535, 0.360, soft=0.4)
    hold(H("gerwin_laydown"), b9 + 4, 1515, G9[0], G9[1] + 0.02, sway=0.08)
    eye(b9 + 4, door, 0.480, 0.620, 0.760, soft=0.0)
    eye(1515, door, 0.470, 0.680, 0.620, soft=0.0)

    # Gerwin giữa hai người lính, tay bị giữ; Ermyn bên trái; Ragnald, Odric bên phải
    def seized(f0, f1, u, v, dx=0.185):
        hold(H("soldier_grip", key=f"gripR{f0}"), f0, f1, u + dx, v - 0.008, sway=0.15, beat=12)
        hold(H("soldier_grip", key=f"gripL{f0}"), f0, f1, u - dx, v - 0.008, flip=True, sway=0.15, beat=10)
        hold(H("gerwin_held", key=f"held{f0}"), f0, f1, u, v, sway=0.25, beat=9)
    crowd(1516, 1560, band[:4])
    seized(1516, 1560, 0.440, 0.860)
    eye(1516, door, 0.470, 0.530, 0.860, soft=0.0)
    eye(1560, door, 0.460, 0.505, 0.620, soft=0.0)

    # ================= sh10 (38s): bản án của Ragnald
    (a10, b10), (a11, b11), (a12, b12) = (span(L[i]) for i in (10, 11, 12))
    OUTF = b11 + 8                                                         # hết lời Ragnald: lính lôi Gerwin ra
    RG, OG = (0.715, 0.850), (0.908, 0.835)
    hold(H("odric_murmur"), 1561, OUTF, *OG, talk=[L[10]], sway=0.15)
    hold(H("ragnald_bag", key="rag_a"), 1561, a10 - 3, *RG, sway=0.12)   # lúc cận cảnh Odric thì Ragnald (đứng trước) tránh ra
    hold(H("ragnald_bag"), b10 + 6, a11 + 84, *RG, talk=[L[11]], sway=0.12)
    hold(H("ragnald_order"), a11 + 85, OUTF, *RG, talk=[L[11]], sway=0.12)   # "this foundling hangs...": giơ tay chỉ
    seized(1561, a11 + 84, 0.365, 0.850, dx=0.150)
    seized(a11 + 85, OUTF, 0.320, 0.850, dx=0.130)                         # lùi khỏi chỗ tay Ragnald giơ ra
    hold(H("ermyn_grief", key="grief_w"), 1561, OUTF, 0.095, 0.870, sway=0.12)
    wide = lambda f0, f1, w0=0.96, w1=0.92: (eye(f0, door, 0.498, 0.520, w0, soft=0.0), eye(f1, door, 0.498, 0.520, w1, soft=0.0))
    wide(1561, a10 - 3)
    eye(a10 - 2, door, 0.834, 0.500, 0.330, soft=0.4)
    eye(b10 + 5, door, 0.852, 0.495, 0.290, soft=0.4)
    c1, c2 = a11 + 34, a11 + 84
    eye(b10 + 6, door, RG[0] - 0.060, 0.460, 0.420, soft=0.4)
    eye(c1, door, RG[0] - 0.060, 0.455, 0.370, soft=0.4)
    wide(c1 + 1, c2)
    eye(c2 + 1, door, RG[0] - 0.060, 0.450, 0.360, soft=0.4)
    eye(OUTF, door, RG[0] - 0.056, 0.444, 0.325, soft=0.4)

    # lính lôi Gerwin ra cửa; Ermyn đứng lại; một người lính đứng gác cửa
    g1, g2 = OUTF + 70, OUTF + 118
    for name, dx, fl, key in (("soldier_grip", 0.165, False, "outR"), ("soldier_grip", -0.165, True, "outL"), ("gerwin_held", 0.0, False, "outG")):
        H(name, key=key).show(OUTF + 1).walk(OUTF + 1, g1, (0.500 + dx, 0.850), (0.830 + dx, 0.800), scale=(1.0, 0.93), step=6, bob=0.004, rock=1.0, flip=fl).show(g1 + 1, False)
    hold(H("ermyn_grief", key="grief_o"), OUTF + 1, g1, 0.170, 0.870, sway=0.12)
    eye(OUTF + 1, door, 0.500, 0.525, 0.920, soft=0.0)
    eye(g1, door, 0.530, 0.520, 0.860, soft=0.0)
    hold(W("ermyn_grief", key="grief_c"), g1 + 1, g2, *E, sway=0.12)
    eye(g1 + 1, door, EC[0], EC[1], 0.360, soft=0.5)
    eye(g2, door, EC[0], EC[1] - 0.008, 0.310, soft=0.5)
    hold(W("soldier_c", key="guard"), g2 + 1, END, 0.800, 0.815, sway=0.10, beat=15)
    hold(W("ermyn_stool", key="stool_e"), g2 + 1, END, 0.220, 0.880, sway=0.08, beat=14)
    eye(g2 + 1, door, 0.560, 0.520, 0.800, soft=0.0)
    eye(END, door, 0.500, 0.520, 0.940, soft=0.0)

    sc.frame_start, sc.frame_end = 1, END
    return sc


def POST(f, im):
    """Xử lý sau render: đầu cảnh sáng dần từ đen, cuối cảnh tối dần."""
    if f <= 16:
        im = post.fade(im, post.ramp(f, 1, 16, 0.0, 1.0))
    if f >= END - 16:
        im = post.fade(im, post.ramp(f, END - 16, END - 1, 1.0, 0.0))
    return im
