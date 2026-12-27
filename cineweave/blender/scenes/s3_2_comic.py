"""Cảnh s3-2 (sáng thứ ba mươi, đại sảnh Greyhallow: Ermyn vạch mặt Odric trước cả nhà; Odric bắt cậu bé làm con tin, Gerwin tay còn bị
trói chặn cửa và bị đâm; buổi chiều Chén đầy, Ermyn chọn chữa cho cậu bé), truyện tranh động 9:16.

Phông hall: cửa hẹp ra sân ở bên trái, lò sưởi giữa vách trong, đệm rơm của Wulfric bên phải (hình cắt lật ngang, đầu bên phải).
Phông dais: chiếc bàn của lãnh chúa. Ermyn, Gerwin nhìn sang phải; Ragnald, Odric nhìn sang trái. Khung hình 12 fps.
sh1 1-144 | sh2 145-252 | sh3 253-420 | sh4 421-708 | sh5 709-900 | sh6 901-1140 | sh7 1141-1308 | sh8 1309-1644 | sh9 1645-1956 |
sh10 1957-2148 | sh11 2149-2292.
"""
from cwb import flat, post
from cwb.comic import ART, Stage

NAME = "s3-2"
OUT = "s3-2-comic"
FPS = 12
RES = (1080, 1920)
CRF = 27
END = 2292
# nhân màu hình cắt (ánh sáng tuyến tính): nắng sớm trong sảnh; người đứng sát vách, tối hơn; buổi chiều sáng trắng; đêm
SUN, BACK, NOON, NIGHT, DAWN = (0.92, 0.80, 0.66), (0.50, 0.43, 0.38), (0.96, 0.90, 0.80), (0.42, 0.34, 0.34), (0.66, 0.62, 0.62)
# chiều cao hình cắt tính theo một người đứng thẳng (gerwin_guard = 1.00, như các cảnh trước)
TALL = {"ermyn_kneel_cup": 0.66, "ermyn_palm": 0.64, "ermyn_give": 0.66, "ermyn_call": 0.94, "ermyn_sink": 0.52, "ermyn_accuse": 0.93,
        "ermyn_tell": 0.93, "ermyn_grief": 0.93, "ermyn_cold": 0.93, "ragnald_talk": 1.07, "ragnald_torn": 1.06, "ragnald_box": 1.30,
        "ragnald_bind": 0.76, "ragnald_weep": 0.66, "odric_murmur": 0.90, "odric_slack": 0.91, "odric_seize": 0.93, "odric_strike": 1.02,
        "odric_pinned": 0.60, "odric_rage": 0.80, "odric": 0.91, "odric_mule": 1.04, "gerwin_bound": 1.0, "gerwin_block": 0.97,
        "gerwin_lunge": 0.86, "gerwin_hurt": 0.60, "gerwin_give": 0.60, "wulfric_pallet": 0.33, "wulfric_pallet": 0.33, "wulfric_bread": 0.44,
        "wulfric_fall": 0.38, "soldier_rest": 1.05, "soldier_rest_k": 1.05, "soldier_c": 1.127, "soldier_c_n": 1.127, "soldier_grip": 1.0,
        "folk_old": 0.90, "folk_man": 0.99, "decoy": 0.93, "hanging": 1.55, "cup": 0.075}
SUB = {"ermyn_kneel_cup": "ermyn_kneel", "ermyn_palm": "ermyn_touch", "ermyn_give": "ermyn_kneel", "ermyn_call": "ermyn_cold", "ermyn_sink": "ermyn_kneel",
       "ermyn_accuse": "ermyn_beg", "ragnald_box": "ragnald_order", "ragnald_bind": "ragnald_give", "ragnald_weep": "ragnald_give", "odric_slack": "odric",
       "odric_seize": "odric_murmur", "odric_strike": "odric_cry", "odric_pinned": "odric_cry", "odric_rage": "odric_cry", "gerwin_bound": "gerwin_held",
       "gerwin_block": "gerwin_held", "gerwin_lunge": "gerwin_strike", "gerwin_hurt": "gerwin_wake", "gerwin_give": "gerwin_wake",
       "wulfric_pallet": "wulfric_sleep", "wulfric_pallet": "wulfric_weak", "wulfric_bread": "wulfric_bed", "wulfric_fall": "child_stand",
       "soldier_rest": "soldier_c", "soldier_rest_k": "soldier_c_n", "folk_old": "wife_stand", "folk_man": "gateward"}


def build():
    st = Stage(NAME, fps=FPS, res=RES, samples=4, layers=48)
    sc, L = st.sc, st.lines
    hold, span = st.hold, st.span

    def eye(f, pl, u, v, w, **kw):
        """Đặt máy, không cho khung thò ra ngoài mép trên, mép dưới của phông đứng (tranh cao đúng 16:9)."""
        st.eye(f, pl, u, min(max(v, w / 2 + 0.002), 0.998 - w / 2) if pl in (hall, dais) else v, w, **kw)

    have = lambda n: n if (ART / "ch" / f"{n}.png").exists() else SUB[n]
    plate = lambda n, sub: st.plate(n if (ART / "bg" / f"{n}.jpg").exists() else sub)
    A = [span(ln) for ln in L]

    def fig(pl, U, tint):
        return lambda name, k=1.0, **kw: st.C(have(name), U * k * TALL[name], pl, tint, **{"key": name, **kw})

    hall = plate("hall", "bowerdoor")
    dais = plate("dais", "bowerdoor_dawn")
    U = 0.50                                                              # người đứng giữa sàn sảnh (v khoảng 0,86)
    H, B, N = fig(hall, U, SUN), fig(hall, U, BACK), fig(hall, U, NOON)
    BED, KN = (0.690, 0.865), (0.440, 0.890)                              # đệm rơm; chỗ Ermyn quỳ
    DOOR = (0.205, 0.800)                                                 # ngưỡng cửa ra sân

    def fire(f0, f1, s=0.20):
        flat.Glow(hall, 0.520, 0.560, 0.16, color=(1.0, 0.50, 0.14), strength=s, name="hearth").show(f0).flicker(f0, f1, seed=f0, step=3, depth=0.25).show(f1 + 1, False)

    CROWD = (("soldier_rest", 0.330, 0.735, 0.80, False), ("folk_old", 0.420, 0.740, 0.80, False), ("folk_man", 0.640, 0.738, 0.80, True),
             ("decoy", 0.735, 0.742, 0.80, False), ("soldier_rest_k", 0.850, 0.745, 0.82, True), ("soldier_c", 0.945, 0.750, 0.82, False))

    def crowd(f0, f1, skip=(), F=None):
        """Người trong sảnh đứng dọc vách trong, tối hơn người ở giữa sàn; mỗi người thở một nhịp."""
        for i, (n, u, v, k, fl) in enumerate(CROWD):
            if n not in skip:
                hold((F or B)(n, key=f"{n}_{f0}"), f0, f1, u, v, scale=k, flip=fl, sway=0.10, beat=11 + i)

    def boy(F, name, f0, f1, talk=()):
        hold(F(name, key=f"{name}{f0}"), f0, f1, *BED, flip=True, sway=0.0, nod=0, breathe=0.003, beat=14, talk=talk)

    # ================= sh1 (12s): mặt trời mọc: đại sảnh đầy người; Wulfric nằm trên đệm rơm, Ermyn quỳ bên cạnh ôm Chén
    fire(1, 252)
    crowd(1, 252)
    boy(H, "wulfric_pallet", 1, 252)
    hold(H("ermyn_kneel_cup"), 1, 252, *KN, sway=0.06, breathe=0.004)
    eye(1, hall, 0.480, 0.400, 0.900)
    eye(88, hall, 0.500, 0.600, 0.860)
    eye(89, hall, 0.580, 0.738, 0.560)
    eye(144, hall, 0.600, 0.748, 0.480)

    # ================= sh2 (9s): hai lính giải Gerwin vào; ngoài cửa là giá treo cổ
    G0, G1 = 186, 222
    for n, a, b, k, fl in (("soldier_c", (0.030, 0.800), (0.200, 0.840), 0.95, True), ("gerwin_bound", (0.120, 0.820), (0.320, 0.860), 0.98, False)):
        c = H(n, key=f"{n}w")
        c.show(145).cut(145).walk(145, G0 - 1, a, b, scale=(k * 0.96, k), step=6, bob=0.004, rock=0.8, flip=fl).show(G0, False)
    eye(145, hall, 0.440, 0.590, 0.820)
    eye(G0 - 1, hall, 0.450, 0.600, 0.780)
    gal = plate("gallows_dawn", "gallows")
    eye(G0, gal, 0.500, 0.480, 0.900)
    eye(G1, gal, 0.500, 0.530, 0.740)
    hold(H("gerwin_bound", key="gb2"), G1 + 1, 252, 0.320, 0.860, scale=0.98, sway=0.10)
    hold(H("soldier_c", key="sc2"), G1 + 1, 252, 0.200, 0.840, scale=0.95, flip=True, sway=0.10)
    eye(G1 + 1, hall, 0.322, 0.660, 0.300, soft=0.4)
    eye(252, hall, 0.322, 0.655, 0.270, soft=0.4)

    # ================= sh3 (14s): "Keeper, the Cup can heal" - "only at the hour it was spent"; cái chén sừng trên bàn lãnh chúa
    (a2, b2), (a3, b3) = A[2], A[3]
    C3 = b3 + 6
    fire(253, C3)
    crowd(253, C3, skip=("decoy",))
    hold(H("soldier_c", key="sc3"), 253, C3, 0.200, 0.840, scale=0.95, flip=True, sway=0.10)       # tạo sau đám đông để đứng trước họ
    hold(H("gerwin_bound", key="gb3"), 253, C3, 0.320, 0.860, scale=0.98, sway=0.10)
    RG, EG = (0.722, 0.800), (0.450, 0.880)                                 # Ragnald đứng sau tấm đệm rơm, không giẫm lên
    hold(H("ragnald_talk", key="rt3"), 253, C3, *RG, scale=0.95, talk=[L[2]], sway=0.12)
    boy(H, "wulfric_pallet", 253, C3)
    hold(H("ermyn_kneel_cup", key="ek3"), 253, a3 - 6, *KN, sway=0.06, breathe=0.004)
    hold(H("ermyn_tell", key="et3"), a3 - 5, C3, *EG, talk=[L[3]], sway=0.12)
    eye(253, hall, 0.560, 0.640, 0.700)
    eye(a2 - 3, hall, 0.570, 0.645, 0.660)
    eye(a2 - 2, hall, RG[0] - 0.01, 0.585, 0.330, soft=0.4)
    eye(b2 + 4, hall, RG[0] - 0.01, 0.578, 0.290, soft=0.4)
    eye(b2 + 5, hall, 0.560, 0.650, 0.640)
    eye(a3 - 5, hall, 0.560, 0.650, 0.620)
    eye(a3 - 4, hall, EG[0] + 0.01, 0.680, 0.330, soft=0.4)
    eye(C3, hall, EG[0] + 0.01, 0.672, 0.290, soft=0.4)

    UD = 0.56
    X, Y = fig(dais, UD, SUN), fig(dais, UD, BACK)
    TOP = (0.480, 0.655)                                                  # chỗ đặt chén trên mặt bàn
    ED, OD, RD = (0.235, 0.880), (0.780, 0.880), (0.640, 0.900)
    def cup(f0, f1):
        c = X("cup", key=f"cup{f0}")
        c.show(f0).cut(f0).at(f0, *TOP)
        c.show(f1 + 1, False)
    cup(C3 + 1, 900)
    hold(X("ermyn_tell", key="ed3"), C3 + 1, 420, *ED, sway=0.10)
    eye(C3 + 1, dais, 0.400, 0.600, 0.560)
    eye(420, dais, 0.480, 0.615, 0.320)

    # ================= sh4 (24s): "Hear me, all of you" - "the keeper lies"
    (a4, b4), (a5, b5) = A[4], A[5]
    P4 = b4 - 28                                                          # "into this cup"
    hold(X("ermyn_accuse"), 421, 708, *ED, talk=[L[4]], sway=0.15)
    hold(X("odric_murmur"), 421, 708, *OD, talk=[L[5]], sway=0.12)
    eye(421, dais, 0.500, 0.600, 0.900)
    eye(a4 + 22, dais, 0.480, 0.600, 0.860)
    eye(a4 + 23, dais, ED[0] + 0.02, 0.600, 0.360, soft=0.4)
    eye(P4, dais, ED[0] + 0.02, 0.590, 0.310, soft=0.4)
    eye(P4 + 1, dais, TOP[0], TOP[1] - 0.010, 0.240, soft=0.3)
    eye(b4 + 6, dais, TOP[0], TOP[1] - 0.010, 0.200, soft=0.3)
    eye(b4 + 7, dais, OD[0] - 0.02, 0.620, 0.360, soft=0.4)
    eye(b5 + 6, dais, OD[0] - 0.02, 0.612, 0.310, soft=0.4)
    W4 = b5 + 7
    fire(W4, W4 + 34)
    crowd(W4, W4 + 34, F=H)
    eye(W4, hall, 0.480, 0.560, 0.500)
    eye(W4 + 34, hall, 0.660, 0.560, 0.480)
    eye(W4 + 35, dais, 0.510, 0.600, 0.880)
    eye(708, dais, 0.510, 0.600, 0.820)

    # ================= sh5 (16s): "I never went out last night, old friend"; hình Ragnald sau tấm rèm đêm qua
    a6, b6 = A[6]
    F0, F1 = a6 + 74, b6 - 14
    hold(X("ragnald_torn"), 709, 900, *RD, talk=[L[6]], sway=0.10)
    hold(X("ermyn_tell", key="ed5"), 709, 900, 0.200, 0.875, sway=0.10)
    hold(X("odric", key="o5"), 709, b6 + 6, 0.900, 0.875, sway=0.10)
    eye(709, dais, 0.540, 0.600, 0.900)
    eye(a6 + 4, dais, 0.560, 0.600, 0.840)
    eye(a6 + 5, dais, RD[0] - 0.02, 0.585, 0.380, soft=0.4)
    eye(F0 - 1, dais, RD[0] - 0.02, 0.570, 0.260, soft=0.5)
    night = st.plate("bowerdoor_shut")
    K = fig(night, 0.74, NIGHT)
    hold(K("ragnald_torn", key="hid"), F0, F1, 0.560, 0.815, sway=0.06)
    dr = fig(night, 0.72, (0.36, 0.34, 0.34))("hanging", key="drape")
    dr.show(F0).cut(F0).at(F0, 0.300, 0.830).show(F1 + 1, False)
    eye(F0, night, 0.520, 0.560, 0.620)
    eye(F1, night, 0.530, 0.540, 0.480)
    eye(F1 + 1, dais, RD[0] - 0.02, 0.570, 0.280, soft=0.5)
    eye(b6 + 6, dais, RD[0] - 0.02, 0.565, 0.240, soft=0.5)
    hold(X("odric_slack", key="os5"), b6 + 7, 900, 0.780, 0.880, sway=0.08)
    eye(b6 + 7, dais, 0.765, 0.610, 0.360, soft=0.4)
    eye(900, dais, 0.765, 0.602, 0.300, soft=0.4)

    # ================= sh6 (20s): Ragnald giật cái hộp sừng, giơ lên cho cả sảnh thấy
    a7, b7 = A[7]
    RB, OB = (0.420, 0.895), (0.800, 0.885)
    hold(X("ragnald_box"), 901, 1140, *RB, talk=[L[7]], sway=0.12)
    hold(X("odric_slack"), 901, 1140, *OB, sway=0.10)
    eye(901, dais, 0.560, 0.540, 0.880)
    eye(a7 + 40, dais, 0.540, 0.540, 0.820)
    eye(a7 + 41, dais, RB[0] - 0.02, 0.520, 0.440, soft=0.4)
    eye(b7 + 6, dais, RB[0] - 0.02, 0.510, 0.380, soft=0.4)
    W6 = b7 + 7
    fire(W6, W6 + 34)
    crowd(W6, W6 + 34, F=H)
    eye(W6, hall, 0.700, 0.560, 0.480)
    eye(W6 + 34, hall, 0.520, 0.560, 0.460)
    eye(W6 + 35, dais, OB[0] - 0.02, 0.610, 0.380, soft=0.4)
    eye(1140, dais, OB[0] - 0.02, 0.600, 0.270, soft=0.5)

    # ================= sh7 (14s): Odric bắt cậu bé, lao ra cửa; Gerwin chặn lại, bị đâm, vẫn quật ngã lão
    S1, S2, S3, S4 = 1192, 1244, 1264, 1286
    fire(1141, 1644)
    crowd(1141, S4 - 1, skip=("soldier_rest",))
    od = H("odric_seize")
    od.show(1141).cut(1141).walk(1141, S1 - 1, (0.760, 0.880), (0.480, 0.875), step=4, bob=0.005, rock=1.2).walk(S1, S2 - 1, (0.480, 0.875), (0.440, 0.870), step=5, bob=0.003, rock=0.8).show(S2, False)
    eye(1141, hall, 0.660, 0.640, 0.640)
    eye(S1 - 1, hall, 0.480, 0.640, 0.600)
    hold(H("gerwin_block"), 1141, S3 - 1, DOOR[0], 0.850, sway=0.10)
    eye(S1, hall, 0.210, 0.650, 0.360, soft=0.3)
    eye(S1 + 28, hall, 0.212, 0.645, 0.320, soft=0.3)
    eye(S1 + 29, hall, 0.330, 0.640, 0.640)
    eye(S2 - 1, hall, 0.325, 0.645, 0.600)
    st7 = H("odric_strike")
    st7.show(S2).cut(S2).at(S2, 0.470, 0.870, tilt=2).at(S2 + 7, 0.400, 0.865, tilt=-3).at(S2 + 12, 0.370, 0.865, tilt=-6).at(S3 - 1, 0.370, 0.865, tilt=-6).show(S3, False)
    eye(S2, hall, 0.320, 0.640, 0.560)
    eye(S3 - 1, hall, 0.315, 0.640, 0.500)
    hold(H("wulfric_fall"), S2, S4 - 1, 0.580, 0.895, sway=0.3, beat=5)
    lu = H("gerwin_lunge")
    lu.show(S3).cut(S3).at(S3, 0.230, 0.860).at(S3 + 8, 0.330, 0.880, tilt=3).at(S4 - 1, 0.390, 0.900, tilt=6).show(S4, False)
    fa = H("odric_strike", key="fall")
    fa.show(S3).cut(S3).at(S3, 0.440, 0.865).at(S3 + 8, 0.500, 0.880, tilt=8).at(S4 - 1, 0.560, 0.940, tilt=34).show(S4, False)
    eye(S3, hall, 0.370, 0.660, 0.580)
    eye(S4 - 1, hall, 0.420, 0.690, 0.560)
    PN = (0.440, 0.875)
    M1, R1 = A[8][0] + 62, A[9][0] + 58                                   # giữa hai mốc này là cận mặt odric_rage
    for i, (f0, f1) in enumerate(((S4, M1), (R1 + 1, 1644))):
        hold(H("odric_pinned", key=f"pin{i}"), f0, f1, *PN, talk=[L[8 + i]], sway=0.25, beat=6)
    crowd(S4, 1644, skip=("soldier_rest", "folk_old"))
    eye(S4, hall, 0.460, 0.680, 0.700)
    eye(1308, hall, 0.450, 0.700, 0.620)

    # ================= sh8 (28s): lời thú tội
    (a8, b8), (a9, b9) = A[8], A[9]
    M0 = a8 + 22                                             # "I counselled you on up to the well that night"
    RAGE = (0.330, 0.930)
    eye(1309, hall, 0.430, 0.680, 0.560)
    eye(M0 - 1, hall, 0.400, 0.705, 0.440, soft=0.2)
    yard = st.plate("yard_night")
    Z = fig(yard, 0.20, (0.40, 0.44, 0.58))
    hold(Z("odric_mule"), M0, M1, 0.590, 0.930, sway=0.12)
    hold(Z("ragnald_talk", key="nr"), M0, M1, 0.450, 0.935, flip=True, sway=0.10)
    st.cam(M0, yard, 0.520, 0.940, 0.330, at=0.74)
    st.cam(M1, yard, 0.530, 0.935, 0.270, at=0.76)
    big = fig(hall, 0.50, SUN)
    hold(big("odric_rage"), M1 + 1, a9 - 6, 0.455, 0.890, talk=[L[8]], sway=0.4, beat=5)
    eye(M1 + 1, hall, 0.400, 0.735, 0.250, soft=1.0)
    eye(a9 - 6, hall, 0.400, 0.735, 0.225, soft=1.0)
    hold(big("odric_rage", key="rage2"), a9 - 5, R1, 0.455, 0.890, talk=[L[9]], sway=0.4, beat=5)
    eye(a9 - 5, hall, 0.400, 0.735, 0.240, soft=1.0)
    eye(R1, hall, 0.400, 0.735, 0.215, soft=1.0)
    hold(H("ermyn_grief"), R1 + 1, 1644, 0.760, 0.880, flip=True, sway=0.10)
    hold(H("ragnald_torn", key="rt8"), R1 + 1, 1644, 0.900, 0.850, sway=0.10)
    eye(R1 + 1, hall, 0.620, 0.690, 0.720)
    eye(b9 + 4, hall, 0.640, 0.680, 0.660)
    eye(b9 + 5, hall, 0.755, 0.650, 0.320, soft=0.4)
    eye(1644, hall, 0.755, 0.640, 0.260, soft=0.5)

    # ================= sh9 (26s): bàn tay trên vai Gerwin, rồi trên ngực cậu bé; Ragnald thả nàng khỏi lời thề; "Give it to the lad"
    a11, b11 = A[11]
    a12, b12 = A[12]
    T1, T2 = 1712, 1790                                                   # "And by sunset, Wulfric would die"
    fire(1645, 1956)
    crowd(1645, 1956)
    GS = (0.500, 0.885)
    hold(H("gerwin_hurt"), 1645, T1 - 1, *GS, flip=True, sway=0.10)
    hold(H("ermyn_palm", key="ep1"), 1645, T1 - 1, 0.270, 0.892, sway=0.08)
    eye(1645, hall, 0.400, 0.678, 0.600)
    eye(T1 - 1, hall, 0.400, 0.698, 0.480)
    boy(H, "wulfric_pallet", T1, 1956)
    hold(H("ermyn_palm", key="ep2"), T1, T2, KN[0] + 0.040, KN[1] + 0.010, sway=0.08)
    eye(T1, hall, 0.590, 0.748, 0.500)
    eye(T2, hall, 0.600, 0.753, 0.400)
    GB, RK = (0.270, 0.890), (0.530, 0.890)
    hold(H("gerwin_give"), T2 + 1, 1956, *GB, talk=[L[12]], sway=0.10)
    hold(H("ragnald_bind"), T2 + 1, 1956, *RK, talk=[L[11]], sway=0.10)
    eye(T2 + 1, hall, 0.400, 0.668, 0.640)
    eye(a11 + 14, hall, 0.400, 0.673, 0.600)
    eye(a11 + 15, hall, RK[0] - 0.01, 0.698, 0.330, soft=0.4)
    eye(b11 + 5, hall, RK[0] - 0.01, 0.693, 0.290, soft=0.4)
    eye(b11 + 6, hall, GB[0] + 0.01, 0.728, 0.330, soft=0.4)
    eye(b12 + 10, hall, GB[0] + 0.01, 0.723, 0.280, soft=0.4)
    hold(H("ermyn_cold", key="ec9"), b12 + 11, 1956, 0.800, 0.890, flip=True, sway=0.10)
    eye(b12 + 11, hall, 0.795, 0.660, 0.330, soft=0.4)
    eye(1956, hall, 0.795, 0.655, 0.280, soft=0.4)

    # ================= sh10 (16s): buổi chiều: Ermyn gọi tên giếng, Chén tự đầy; nàng kề Chén lên môi cậu bé
    CUT10 = 2066
    fire(1957, 2292, s=0.14)
    crowd(1957, 2292)
    boy(N, "wulfric_pallet", 1957, 2148)
    hold(N("ermyn_call"), 1957, CUT10 - 1, 0.360, 0.920, sway=0.08)
    hold(N("gerwin_give", key="gg10"), 1957, 2292, 0.130, 0.885, scale=0.96, sway=0.10)
    eye(1957, hall, 0.480, 0.640, 0.820)
    eye(1995, hall, 0.480, 0.640, 0.780)
    CUPAT = (0.440, 0.640)
    eye(1996, hall, CUPAT[0] - 0.02, 0.655, 0.330, soft=0.4)
    eye(CUT10 - 1, hall, CUPAT[0] - 0.02, 0.650, 0.270, soft=0.5)
    flat.Glow(hall, *CUPAT, 0.10, color=(1.0, 0.86, 0.50), strength=0.0, depth=-0.6, name="fill").show(2004).level(2004, 0.0).show(CUT10, False)
    hold(N("ermyn_give"), CUT10, 2148, KN[0] + 0.020, KN[1], sway=0.06, breathe=0.003)
    eye(CUT10, hall, 0.600, 0.748, 0.480)
    eye(2148, hall, 0.620, 0.758, 0.360)

    # ================= sh11 (12s): thuốc độc sang Ermyn; cậu bé ngồi dậy đòi bánh; Ragnald quỳ, hai tay ôm mặt
    a14, b14 = A[14]
    B11 = a14 - 6
    hold(N("ermyn_sink"), 2149, 2292, KN[0] - 0.060, KN[1], sway=0.08, breathe=0.006, beat=14)
    boy(N, "wulfric_pallet", 2149, B11 - 1)
    boy(N, "wulfric_bread", B11, 2292, talk=[L[14]])
    eye(2149, hall, 0.560, 0.738, 0.560)
    eye(B11 - 1, hall, 0.430, 0.748, 0.360, soft=0.2)
    eye(B11, hall, 0.745, 0.712, 0.500, soft=0.2)
    eye(b14 + 8, hall, 0.750, 0.712, 0.460, soft=0.2)
    hold(N("ragnald_weep"), b14 + 9, 2292, 0.930, 0.890, sway=0.12, beat=7)
    eye(b14 + 9, hall, 0.560, 0.690, 0.860)
    eye(END, hall, 0.520, 0.640, 0.920)

    sc.frame_start, sc.frame_end = 1, END
    return sc


def POST(f, im):
    """Xử lý sau render: đầu cảnh sáng dần từ đen; lúc bị đâm khung hình rung; sang buổi chiều (sh10) thì tối đi rồi sáng lại."""
    if f <= 16:
        im = post.fade(im, post.ramp(f, 1, 16, 0.0, 1.0))
    if 1254 <= f <= 1262:
        k = 9 * (1262 - f) / 8
        im = post.shake(im, k * (1 if int(f * 2) % 2 else -1), k * 0.5)
    if 1947 <= f <= 1956:
        im = post.fade(im, post.ramp(f, 1946, 1956, 1.0, 0.0))
    if 1956 < f <= 1968:
        im = post.fade(im, post.ramp(f, 1956, 1968, 0.0, 1.0))
    if f >= END - 16:
        im = post.fade(im, post.ramp(f, END - 16, END - 1, 1.0, 0.0))
    return im
