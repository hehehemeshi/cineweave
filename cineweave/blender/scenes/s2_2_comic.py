"""Cảnh s2-2 (Ermyn bị đưa về thành Greyhallow; buồng trên tháp; nàng nhận ra Wulfric bị đầu độc), truyện tranh động 9:16.

Cùng cách dựng với s2_1_comic. Trong buồng tháp có hai hướng máy: phông bower (cửa sổ, lò than, giường ở bên phải) và phông
bowerdoor (cửa buồng, cầu thang). Bản vẽ Wulfric trên giường quay đầu giường sang trái: hướng bower thì lật ngang (đầu giường
bên phải như trên phông), hướng bowerdoor để nguyên.

Cỡ người: mỗi chỗ một cỡ "một người đứng" (U), đo theo cảnh vật trên phông; mỗi bản vẽ một hệ số TALL đo trên chính bản vẽ
(khoảng mắt-cằm, chiều cao đứng). Cảnh trò chuyện thì chân người ở dưới mép khung, để mặt nằm giữa phông.
Khung hình 12 fps. sh1 1-96 | sh2 97-276 | sh3 277-600 | sh4 601-732 | sh5 733-912 | sh6 913-1080 | sh7 1081-1380 |
sh8 1381-1620 | sh9 1621-2004 | sh10 2005-2100.
"""
from cwb import flat, post
from cwb.comic import ART, Stage

NAME = "s2-2"
OUT = "s2-2-comic"
FPS = 12
RES = (1080, 1920)
CRF = 27
END = 2100
# nhân màu hình cắt (ánh sáng tuyến tính): chập tối ngoài sân; ánh than trong buồng; ánh đèn sừng; khuya; cầu thang
DUSK, COAL, LAMP, NIGHT, STAIR = (0.60, 0.54, 0.60), (0.74, 0.58, 0.52), (0.84, 0.70, 0.56), (0.62, 0.42, 0.36), (0.66, 0.60, 0.54)
# chiều cao hình cắt tính theo một người đứng thẳng (gerwin_guard = 1.00, như các cảnh trước)
TALL = {"ermyn_walk": 0.90, "ermyn_cold": 0.93, "ermyn_tell": 0.95, "ermyn_stool": 0.83, "ermyn_smell": 0.86, "ermyn_touch": 0.70,
        "ermyn_know": 0.80, "ragnald": 1.07, "ragnald_bag": 1.07, "ragnald_hope": 1.07, "ragnald_order": 1.075, "ragnald_ride": 1.55,
        "soldier_ride": 1.55, "rider_ermyn": 1.48, "odric_mule": 1.04, "odric_lamp": 0.91, "odric_offer": 0.87, "odric_stair": 0.99,
        "odric_proud": 0.97, "wulfric_bed": 0.565, "wulfric_sleep": 0.42, }
LANTERN = {"odric_lamp": (0.103, 0.240), "odric_stair": (0.117, 0.221)}    # tâm cái đèn trong hình cắt (phần rộng, phần cao tính từ trên)
SUB = {"odric_proud": "odric_offer", "ermyn_know": "ermyn_smell"}


def build():
    st = Stage(NAME, fps=FPS, res=RES, samples=4, layers=30)
    sc, L = st.sc, st.lines
    hold, cam, eye, span = st.hold, st.cam, st.eye, st.span
    have = lambda n: n if (ART / "ch" / f"{n}.png").exists() else SUB[n]

    def fig(plate, U, tint):
        """-> hàm tạo hình cắt cho một chỗ: người đứng cao U trên phông plate, ánh sáng tint."""
        return lambda name, k=1.0, **kw: st.C(have(name), U * k * TALL[name], plate, tint, **{"key": name, **kw})

    def lamp(c, name, plate, f0, f1, u, v, r=0.20, k=1.0):
        """Quầng sáng đèn sừng theo cái đèn trong hình cắt c đứng ở (u, v)."""
        lx, ly = LANTERN[name]
        x, y = u + (lx - 0.5) * c.w * k, v - (1 - ly) * c.h * k / plate.H
        for rr, s in ((r, 0.34), (r * 0.26, 0.9)):
            flat.Glow(plate, x, y, rr, color=(1.0, 0.72, 0.30), strength=s, name="lamp").show(f0).flicker(f0, f1, seed=f0, step=4, depth=0.12).show(f1 + 1, False)

    # ================= sh1 (8s): chập tối, đoàn người về tới Greyhallow: ngọn tháp, lá cờ đen, rồi máy hạ xuống cổng thành
    gate = st.plate("gate")
    afar = lambda v: 1.85 * (v - 0.635)                                   # một người đứng ở độ xa v (đo theo vòm cổng)
    G = fig(gate, afar(0.80), DUSK)
    eye(1, gate, 0.560, 0.400, 0.780)
    eye(22, gate, 0.560, 0.400, 0.780)
    eye(72, gate, 0.470, 0.585, 0.800)
    eye(96, gate, 0.425, 0.590, 0.800)
    for i, (name, a, b, va, vb) in enumerate((("soldier_ride", 0.790, 0.715, 0.704, 0.722), ("odric_mule", 0.775, 0.640, 0.712, 0.745),
                                              ("rider_ermyn", 0.750, 0.540, 0.722, 0.775), ("ragnald_ride", 0.640, 0.330, 0.735, 0.815))):
        c = G(name, key=f"ride{i}")
        c.show(1).cut(1).walk(1, 96, (a, va), (b, vb), scale=(afar(va) / afar(0.80), afar(vb) / afar(0.80)), step=5, bob=0.003, rock=0.6)
        c.show(97, False)

    # ================= BUỒNG THÁP, hướng cửa sổ (phông bower)
    bower = st.plate("bower")
    near = lambda v: 0.90 * (v - 0.575)                                   # một người đứng ở độ xa v trên nền buồng
    glow = lambda plate, f0, f1, s=0.30: flat.Glow(plate, 0.450, 0.655, 0.17, color=(1.0, 0.36, 0.10), strength=s, name="coals").show(f0) \
        .flicker(f0, f1, seed=f0, step=3, depth=0.25).show(f1 + 1, False)
    bower.veil(ART / "bg" / "bower_shade.png")                             # nền buồng chìm dần vào bóng tối ở mép dưới
    glow(bower, 97, 732)
    glow(bower, 913, 1380)

    # sh2 (15s): Ermyn chân trần, lảo đảo bước vào buồng; Ragnald đứng chờ bên giường; rồi thấy cậu bé Wulfric trên giường
    B = fig(bower, near(1.08), COAL)
    eye(97, bower, 0.235, 0.670, 0.415)
    eye(170, bower, 0.395, 0.670, 0.415)
    hold(B("ragnald", key="rag_wait"), 97, 170, 0.540, 1.040, sway=0.12)
    B("ermyn_walk").show(97).cut(97).walk(97, 170, (0.130, 1.080), (0.320, 1.080), step=7, bob=0.004, rock=1.6).show(171, False)

    # Trò chuyện bên giường: người đứng cao U3, chân ở dưới mép khung
    U3, FT = 0.52, 1.10
    M = fig(bower, U3, COAL)
    BED = (0.640, 1.030)                                                  # giữa chân giường
    CHEST = (BED[0] + 0.138 * U3 / 0.56, 0)
    eye(171, bower, 0.645, 0.590, 0.360)
    eye(209, bower, 0.650, 0.585, 0.345)
    eye(210, bower, 0.768, 0.690, 0.205, soft=0.5)                        # cắt gần vào mặt cậu bé, không để khung hình xén mất đầu Ragnald
    eye(276, bower, 0.772, 0.685, 0.178, soft=0.5)
    hold(M("ragnald", k=0.92, key="rag_bed"), 171, 276, 0.555, 1.000, sway=0.12)
    hold(M("wulfric_bed", key="wul2"), 171, 276, *BED, flip=True, sway=0.0, nod=0, breathe=0.003, beat=14)

    # sh3 (27s): Ragnald (phải) và Ermyn (trái)
    RP, EP = (0.585, FT), (0.375, FT)
    (a2, b2), (a3, b3), (a4, b4) = (span(L[i]) for i in (2, 3, 4))
    c23, c34 = (b2 + a3) // 2, (b3 + a4) // 2
    BAG = a3 + 34                                                          # "as your uncle learned": bàn tay Ragnald trên túi da đựng Chén
    eye(277, bower, 0.480, 0.600, 0.365)
    eye(a2 - 4, bower, 0.480, 0.595, 0.355)
    eye(a2 - 3, bower, 0.562, 0.365, 0.190, soft=0.6)
    eye(c23, bower, 0.562, 0.345, 0.168, soft=0.6)
    eye(c23 + 1, bower, 0.395, 0.510, 0.190, soft=0.6)
    eye(BAG - 1, bower, 0.395, 0.505, 0.180, soft=0.6)
    eye(BAG, bower, 0.530, 0.600, 0.150, soft=0.7)
    eye(b3 + 5, bower, 0.528, 0.600, 0.138, soft=0.7)
    eye(b3 + 6, bower, 0.572, 0.365, 0.185, soft=0.6)
    eye(b4 + 6, bower, 0.572, 0.335, 0.158, soft=0.6)
    eye(b4 + 7, bower, 0.480, 0.595, 0.350)
    eye(600, bower, 0.480, 0.600, 0.362)
    hold(M("ragnald_bag"), 277, b3 + 5, *RP, talk=[L[2]], sway=0.12)
    hold(M("ragnald_hope"), b3 + 6, 600, *RP, talk=[L[4]], sway=0.12)
    hold(M("ermyn_cold", key="cold3"), 277, 600, *EP, talk=[L[3]], sway=0.20, beat=9)

    # sh4 (11s): Ermyn ngồi ghế cạnh giường, đặt lòng bàn tay lên ngực cậu bé
    def bedside(F, plate, name, f0, f1, who="ermyn_touch", key="", **kw):
        hold(F(name, key=f"{name}{f0}"), f0, f1, *BED, flip=True, sway=0.0, nod=0, breathe=0.004, beat=14, **kw)
        e = F(who, key=f"{who}{f0}")
        du, dv = (0.118, 0.215) if name == "wulfric_sleep" else (0.152, 0.160)        # chỗ lồng ngực cậu bé trong từng bản vẽ
        hold(e, f0, f1, BED[0] + (du - 0.180) * U3 / 0.56, BED[1] + dv, sway=0.0, breathe=0.003, beat=15)

    bedside(M, bower, "wulfric_bed", 601, 732)
    eye(601, bower, 0.640, 0.640, 0.360)
    eye(664, bower, 0.655, 0.680, 0.320)
    eye(665, bower, 0.675, 0.690, 0.245, soft=0.5)
    eye(732, bower, 0.680, 0.685, 0.220, soft=0.5)

    # ================= BUỒNG THÁP, hướng cửa (phông bowerdoor)
    door = st.plate("bowerdoor")
    U5 = 0.80
    D = fig(door, U5, LAMP)
    BD = (0.420, 0.955)                                                    # giường: đầu giường bên trái, cậu bé nhìn sang phải
    glow2 = lambda f0, f1: flat.Glow(door, 0.02, 0.70, 0.50, color=(1.0, 0.36, 0.10), strength=0.10, name="coals2").show(f0) \
        .flicker(f0, f1, seed=f0, step=3, depth=0.3).show(f1 + 1, False)

    # sh5 (15s): Odric xách đèn sừng, bưng chén sừng vàng bước vào; Wulfric hỏi; Odric dỗ
    (a6, b6), (a7, b7) = span(L[6]), span(L[7])
    glow2(733, 1000)
    od = D("odric_lamp")
    eye(733, door, 0.500, 0.560, 0.880)
    eye(a6 - 4, door, 0.480, 0.580, 0.800)
    od.show(733).cut(733).walk(733, a6 - 4, (0.900, 0.880), (0.730, 0.930), step=6, bob=0.004, rock=0.8)
    hold(od, a6 - 3, a7 - 6, 0.730, 0.930, sway=0.15)
    lamp(od, "odric_lamp", door, a6 - 3, a7 - 6, 0.730, 0.930)
    eye(a6 - 3, door, 0.265, 0.765, 0.400, soft=0.5)
    eye(a7 - 6, door, 0.265, 0.765, 0.360, soft=0.5)
    hold(D("wulfric_bed", key="wul5"), 733, a6 - 4, *BD, sway=0.0, nod=0, breathe=0.003)
    hold(D("wulfric_bed", key="ask5"), a6 - 3, a7 - 6, *BD, talk=[L[6]], sway=0.0, nod=0, breathe=0.003)
    OF = (0.640, 1.010)
    eye(a7 - 5, door, 0.555, 0.680, 0.460, soft=0.4)
    eye(912, door, 0.550, 0.678, 0.410, soft=0.4)
    hold(D("wulfric_bed", key="wul5b"), a7 - 5, 912, *BD, sway=0.0, nod=0, breathe=0.003)
    hold(D("odric_offer", key="off5"), a7 - 5, 912, *OF, talk=[L[7]], sway=0.2)

    # sh6 (14s): Odric kề chén lên môi cậu bé; Ermyn ngửi thấy vị đắng; cận cảnh bàn tay Odric trên hộp sừng đen
    eye(913, door, 0.330, 0.650, 0.560, soft=0.3)
    eye(968, door, 0.300, 0.660, 0.500, soft=0.3)
    hold(D("wulfric_bed", key="wul6"), 913, 968, *BD, sway=0.0, nod=0, breathe=0.003)
    hold(D("odric_offer", key="off6"), 913, 968, 0.478, 1.040, sway=0.15)
    SIT = (0.440, 1.080)
    eye(969, bower, 0.478, 0.560, 0.200, soft=0.6)
    eye(1030, bower, 0.482, 0.550, 0.165, soft=0.6)
    hold(M("ermyn_smell"), 969, 1030, *SIT, sway=0.10, breathe=0.004)
    eye(1031, door, 0.742, 0.790, 0.185, soft=0.5)
    eye(1080, door, 0.745, 0.797, 0.155, soft=0.5)
    hold(D("odric_offer", key="box6"), 1031, 1080, *OF, sway=0.08)

    # sh7 (25s): Odric kể công (phải); Ermyn trên ghế, mặt lạnh lại (trái)
    a9, b9 = span(L[9])
    P7 = (0.620, 0.990)
    CUT7 = a9 + 78                                                         # giữa câu: Ermyn nghe
    eye(1081, door, 0.550, 0.655, 0.500, soft=0.4)
    eye(CUT7 - 1, door, 0.540, 0.646, 0.430, soft=0.4)
    eye(CUT7, bower, 0.478, 0.560, 0.190, soft=0.6)
    eye(CUT7 + 26, bower, 0.480, 0.557, 0.180, soft=0.6)
    eye(CUT7 + 27, door, 0.540, 0.642, 0.420, soft=0.4)
    eye(b9 + 8, door, 0.540, 0.636, 0.390, soft=0.4)
    eye(b9 + 9, bower, 0.478, 0.560, 0.200, soft=0.6)
    eye(1380, bower, 0.482, 0.545, 0.145, soft=0.6)
    hold(D("odric_proud"), 1081, b9 + 8, *P7, talk=[L[9]], sway=0.2)
    hold(M("ermyn_stool", key="ear7"), CUT7, CUT7 + 26, *SIT, sway=0.10, breathe=0.004)
    hold(M("ermyn_stool", key="stool7"), b9 + 9, 1380, *SIT, sway=0.10, breathe=0.004)

    # ================= sh8 (20s): khuya, chỉ còn ánh than (phông bower_night): tay trên ngực cậu bé đang ngủ; nàng hiểu ra
    dark = st.plate("bower_night")
    N = fig(dark, U3, NIGHT)
    flat.Glow(dark, 0.450, 0.655, 0.20, color=(1.0, 0.22, 0.06), strength=0.32, name="coals3").show(1381).flicker(1381, 1620, seed=8, step=3, depth=0.3).show(1621, False)
    LAP = 1453                                                             # hết câu "folded her hands in her lap": tay rời lòng, đặt lên ngực cậu bé
    eye(1381, dark, 0.480, 0.600, 0.280, soft=0.4)
    eye(LAP - 1, dark, 0.480, 0.595, 0.260, soft=0.4)
    hold(N("ermyn_stool", key="lap8"), 1381, LAP - 1, *SIT, sway=0.08, breathe=0.004)
    bedside(N, dark, "wulfric_sleep", LAP, 1530)
    eye(LAP, dark, 0.620, 0.675, 0.400)
    eye(1470, dark, 0.665, 0.690, 0.360)
    eye(1471, dark, 0.695, 0.740, 0.295, soft=0.4)
    eye(1530, dark, 0.700, 0.745, 0.275, soft=0.4)
    eye(1531, dark, 0.480, 0.560, 0.210, soft=0.6)
    eye(1620, dark, 0.484, 0.548, 0.150, soft=0.6)
    hold(N("ermyn_know"), 1531, 1620, *SIT, sway=0.08, breathe=0.004)

    # ================= sh9 (32s): Ermyn nói với Ragnald ở cửa buồng
    (a12, b12), (a13, b13), (a14, b14) = (span(L[i]) for i in (12, 13, 14))
    W = fig(door, 0.74, COAL)
    glow2(1621, 2004)
    E9, R9 = (0.270, 0.850), (0.735, 0.815)
    m1, m2 = (b12 + a13) // 2, (b13 + a14) // 2
    MID = a13 + 52
    eye(1621, door, 0.500, 0.520, 0.920)
    eye(a12 - 4, door, 0.500, 0.530, 0.880)
    eye(a12 - 3, door, 0.310, 0.560, 0.400, soft=0.5)
    eye(m1, door, 0.310, 0.550, 0.360, soft=0.5)
    eye(m1 + 1, door, 0.520, 0.560, 0.780, soft=0.0)
    eye(MID, door, 0.520, 0.560, 0.740, soft=0.0)
    eye(MID + 1, door, 0.310, 0.540, 0.340, soft=0.5)
    eye(m2, door, 0.312, 0.520, 0.290, soft=0.5)
    eye(m2 + 1, door, 0.650, 0.480, 0.440, soft=0.4)
    eye(b14 + 6, door, 0.650, 0.475, 0.410, soft=0.4)
    eye(b14 + 7, door, 0.500, 0.530, 0.880)
    eye(2004, door, 0.500, 0.520, 0.920)
    hold(W("ragnald", key="rag9"), 1621, m2, *R9, sway=0.12)
    hold(W("ragnald_order", key="ord9"), m2 + 1, 2004, R9[0] - 0.03, R9[1], talk=[L[14]], sway=0.15)
    hold(W("ermyn_tell"), 1621, 2004, *E9, talk=[L[12], L[13]], sway=0.15)

    # ================= sh10 (8s): Odric đứng nghe trên cầu thang xoáy, đèn giơ cao
    stair = st.plate("stair")
    T = fig(stair, 0.74, STAIR)
    OS = (0.560, 0.870)
    o = T("odric_stair")
    hold(o, 2005, END, *OS, sway=0.12, beat=14)
    lamp(o, "odric_stair", stair, 2005, END, *OS, r=0.42)
    eye(2005, stair, 0.500, 0.530, 0.920)
    eye(END, stair, 0.470, 0.545, 0.640)

    sc.frame_start, sc.frame_end = 1, END
    return sc


def POST(f, im):
    """Xử lý sau render: đầu cảnh sáng dần từ đen, sang đêm (sh8) thì tối đi rồi sáng lại, cuối cảnh tối dần."""
    if f <= 16:
        im = post.fade(im, post.ramp(f, 1, 16, 0.0, 1.0))
    if 1371 <= f <= 1380:
        im = post.fade(im, post.ramp(f, 1370, 1380, 1.0, 0.0))
    if 1381 <= f <= 1392:
        im = post.fade(im, post.ramp(f, 1380, 1392, 0.0, 1.0))
    if f >= END - 16:
        im = post.fade(im, post.ramp(f, END - 16, END - 1, 1.0, 0.0))
    return im
