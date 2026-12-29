"""Cảnh s2-1 (rạng đông hôm sau: Gerwin tỉnh dậy trên ngưỡng cửa, nhà trống, lên đường vào rừng), truyện tranh động 9:16.

Cùng cách dựng với s1_2_comic. Phông sương giá là chính các phông của s1-1 phủ sương muối và nhuộm ánh rạng đông hay nắng
sớm (tools/comic_plates.py: yard_dawn, yard_sun, door_dawn); hơi nước bốc trên miệng giếng là đạo cụ mist_1..3
(tools/comic_props.py) cho bay lên rồi tan (flat.Cutout.fade).

Cỡ người: như s1_2_comic, mỗi chỗ một cỡ "một người đứng" đo theo cảnh vật trên phông, mỗi bản vẽ một hệ số TALL đo trên
chính bản vẽ.
Khung hình 12 fps. sh1 1-72 | sh2 73-204 | sh3 205-372 | sh4 373-492 | sh5 493-576 | sh6 577-732 | sh7 733-900 |
sh8 901-984 | sh9 985-1116 | sh10 1117-1212.
"""
import json
import math

from cwb import flat, post
from cwb.comic import ART, Stage

NAME = "s2-1"
OUT = "s2-1-comic"
FPS = 12
RES = (1080, 1920)
CRF = 27
END = 1212
# nhân màu hình cắt (ánh sáng tuyến tính): rạng đông lạnh trước lúc mặt trời mọc, nắng sớm
DAWN, SUN = (0.72, 0.80, 0.90), (1.04, 0.96, 0.86)
COLD = (0.46, 0.56, 0.74)                                                  # trong căn nhà tắt bếp
# chiều cao hình cắt tính theo một Gerwin đứng thẳng (gerwin_guard = 1.00); đo trên từng bản vẽ: mắt-cằm, đầu, giáp vai, bàn chân
TALL = {"gerwin_down_hurt": 0.313, "fell_stand": 0.40, "fell_sit": 0.37, "fell_lie": 0.163, "fell_down": 0.163,
        "gerwin_wake": 0.57, "gerwin_gone": 1.00, "gerwin_notch": 1.00, "gerwin_kneel": 0.60, "gerwin_pat": 0.69,
        "gerwin_plan": 0.76, "gerwin_axe_walk": 1.01, "gerwin_axe": 0.98, "fell_nuzzle": 0.285, "fell_limp": 0.285}
WELL = (0.595, 0.772)                                                     # giữa miệng giếng trên phông sân


def steam(st, plate, f0, f1, tint, at=WELL, h=0.17, n=4, period=72, spread=0.040, drift=0.014):
    """Hơi nước bốc lên từ miệng giếng trong các khung f0..f1: n làn so le nhau, mỗi làn mọc dần từ miệng giếng lên (gốc
    đứng yên, hình lớn dần), dạt nhẹ sang phải, đậm lên rồi tan; hết một vòng period khung thì mọc lại."""
    for i in range(n):
        c = st.C(f"mist_{i % 3 + 1}", h * (0.85 + 0.1 * (i % 3)), plate, tint, key=f"mist{i}_{f0}")
        u = at[0] + spread * ((i * 0.618) % 1.0 * 2 - 1)
        c.show(f0).show(f1 + 1, False)
        fs = f0 - (i * period) // n - period // 3
        while fs <= f1:
            fe = fs + period - 1
            c.at(fs, u, at[1], 0.50, tilt=-3 if i % 2 else 2).at(fe, u + drift, at[1], 1.05, tilt=4 if i % 2 else -3)
            c.fade(fs, 0.0).fade(fs + period * 3 // 10, 0.85).fade(fs + period * 6 // 10, 0.6).fade(fe, 0.0)
            fs += period


def build():
    st = Stage(NAME, fps=FPS, res=RES, samples=4, layers=24)
    sc, L = st.sc, st.lines
    C, hold, cam, eye, span = st.C, st.hold, st.cam, st.eye, st.span
    yard, sun = st.plate("yard_dawn"), st.plate("yard_sun")
    H = 0.187                                                             # một người đứng trước giếng (như s1-2)
    far = lambda v: (0.0755 + (v - 0.728) * 0.4705) / H                   # cỡ người đứng ở độ xa v trên phông sân, so với H
    props = json.loads((ART / "ch" / "props.json").read_text())
    DOORWAY = (props["door_shut"]["u"], 0.728)                            # ngưỡng cửa ngôi nhà trên phông sân
    KD = far(DOORWAY[1])

    # ================= sh1 (6s): rạng đông, sương muối trắng cỏ; cái giếng bốc hơi; xa xa Gerwin vẫn nằm trên ngưỡng cửa bên
    # Fell, đúng chỗ anh ngã xuống đêm qua (khung cuối của s1-2)
    eye(1, yard, 0.500, 0.558, 0.520)
    eye(72, yard, 0.512, 0.580, 0.480)
    lain = C("gerwin_down_hurt", H * TALL["gerwin_down_hurt"], yard, DAWN, key="lain")
    dog = C("fell_down", H * TALL["fell_down"], yard, DAWN, key="dog")
    hold(lain, 1, 72, DOORWAY[0] + 0.022, DOORWAY[1] + 0.012, scale=KD, sway=0.0, breathe=0.0)
    hold(dog, 1, 72, DOORWAY[0] + 0.062, DOORWAY[1] + 0.020, scale=KD, flip=True, sway=0.0, breathe=0.0)
    steam(st, yard, 1, 72, DAWN)

    # ================= CỬA (phông door_dawn): ngưỡng cửa phủ sương; chỗ đứng và cỡ người như s1-2
    door = st.plate("door_dawn")
    GH = 0.34                                                             # một người đứng trước cửa
    G = (0.500, 0.935)                                                    # chỗ Gerwin đứng đêm qua
    D = lambda name, **kw: C(name, GH * TALL[name], door, DAWN, **kw)

    # cột vết khía trên cột cửa bên trái (ba mươi vết của s1-1); ở sh4 Gerwin gọt đi một vết (PARE)
    PARE = 398
    n30, n29 = (C(k, props[k]["h"], door, DAWN) for k in ("notches_30", "notches_29"))
    for c in (n30, n29):
        c.at(1, props["notches_30"]["u"], props["notches_30"]["v"])
    n30.show(73).show(PARE, False)
    n29.show(PARE).show(493, False)

    # sh2 (11s): Gerwin nằm sấp trên ngưỡng cửa, tóc bết máu khô; Fell khập khiễng tới liếm mặt chủ; anh gượng ngồi dậy tựa
    # cột cửa, tay ôm đầu
    NOSE = (0.672, 0.968)                                                 # chó đứng bên phải, mõm chạm tóc chủ
    g_down, f_nose = D("gerwin_down_hurt"), D("fell_nuzzle", key="f_nose")
    cam(73, door, 0.548, 0.985, 0.418, at=0.742)
    cam(100, door, 0.549, 0.985, 0.410, at=0.742)
    cam(101, door, 0.570, 0.985, 0.235, at=0.70, soft=0.4)                # vào gần: mõm chó dụi vào mái tóc bết máu
    cam(130, door, 0.572, 0.985, 0.222, at=0.70, soft=0.4)
    hold(g_down, 73, 130, G[0] - 0.055, 0.972, sway=0.0, breathe=0.004, beat=14)
    hold(f_nose, 73, 130, NOSE[0], NOSE[1], flip=True, sway=0.7, beat=5)
    g_wake, f_wait = D("gerwin_wake"), D("fell_sit", key="f_wait")
    cam(131, door, 0.530, 0.985, 0.310, at=0.72)
    cam(168, door, 0.535, 0.985, 0.298, at=0.72)
    eye(169, door, 0.561, 0.690, 0.165, soft=0.5)                         # cận cảnh: mặt nhăn vì đau, tay ôm đầu
    eye(204, door, 0.563, 0.680, 0.152, soft=0.5)
    hold(g_wake, 131, 204, 0.572, 0.955, sway=0.35, breathe=0.006, beat=9)
    hold(f_wait, 131, 168, 0.428, 0.972, sway=0.4, beat=7)

    # ================= sh3 (14s), TRONG NHÀ (phông room_cold): giường trống, bếp nguội; Gerwin đứng giữa nhà, tay buông ra,
    # nói với Fell
    room = st.plate("room_cold")
    RH = 0.42                                                             # một người đứng trong nhà (như s1-2)
    R = lambda name, **kw: C(name, RH * TALL[name], room, COLD, **kw)
    eye(205, room, 0.360, 0.605, 0.380)                                   # căn nhà không người: bếp tàn rồi tới cái giường trống
    eye(242, room, 0.560, 0.605, 0.380)
    cam(243, room, 0.500, 1.010, 0.400, at=0.74)
    cam(286, room, 0.505, 1.010, 0.375, at=0.74)
    eye(287, room, 0.545, 0.390, 0.185, soft=0.7)                         # câu thoại
    eye(372, room, 0.545, 0.380, 0.168, soft=0.7)
    hold(R("gerwin_gone"), 243, 372, 0.570, 1.010, talk=[L[1]], sway=0.15)
    hold(R("fell_sit", key="f_room"), 243, 286, 0.395, 1.030, sway=0.4, beat=7)

    # sh4 (10s): trở ra cửa, Gerwin lấy dao gọt đi một vết khía: còn hai mươi chín. Mũi dao đặt đúng vào vết bị gọt
    # (props.json: pared_v): trên bản vẽ, mũi dao cao hơn bàn chân 0.714 chiều cao hình và lệch trái 0.291 chiều cao hình
    g_notch = D("gerwin_notch")
    NU = props["notches_29"]["u"] + 0.012 + 0.2908 * GH                   # mũi dao chạm đầu bên phải của vết khía
    NV = props["notches_29"]["pared_v"] + 0.7137 * GH / door.H
    cam(373, door, 0.445, NV, 0.300, at=0.74)
    cam(406, door, 0.443, NV, 0.288, at=0.74)
    eye(407, door, 0.420, 0.490, 0.196, soft=0.35)                        # vào gần cho câu thoại: cột khía, con dao, mặt Gerwin
    eye(492, door, 0.417, 0.480, 0.182, soft=0.35)
    hold(g_notch, 373, 492, NU, NV, talk=[L[2]], sway=0.12, breathe=0.004)
    g_notch.at(PARE - 5, NU + 0.004, NV, tilt=0.5).at(PARE - 1, NU + 0.005, NV, tilt=0.7)   # lấy đà
    g_notch.at(PARE + 1, NU - 0.004, NV, tilt=-0.6).at(PARE + 6, NU, NV)                  # đẩy lưỡi dao qua vết khía

    # ================= SÂN (phông yard_dawn), quãng trống giữa nhà và giếng: Gerwin quỳ xem dấu vết, Fell ngồi cạnh
    KY = (0.430, 0.930)                                                   # chỗ Gerwin quỳ
    FY = (0.516, 0.932)                                                   # chỗ Fell ngồi
    Y = lambda name, **kw: C(name, H * TALL[name], yard, DAWN, **kw)

    def fell(f0, f1, u=FY[0], v=FY[1], **kw):
        c = Y("fell_sit", key=f"fell{f0}")
        return hold(c, f0, f1, u, v, scale=far(v), flip=True, **{"sway": 0.4, "beat": 7, **kw})

    # sh5, đoạn đầu (2.5s): Gerwin quỳ một gối, chạm tay xuống nền sương (bản vẽ lật ngang: giáp vai về đúng vai trái)
    g_kneel = Y("gerwin_kneel")
    cam(493, yard, 0.455, KY[1], 0.250, at=0.72, soft=0.45)
    cam(522, yard, 0.450, KY[1], 0.235, at=0.72, soft=0.45)
    hold(g_kneel, 493, 522, KY[0], KY[1], scale=far(KY[1]), flip=True, sway=0.15)
    fell(493, 522)

    # ================= sh5 (7s): khung chèn, nhìn chếch xuống nền sương: vệt máu khô của Gerwin, dấu vó ngựa giẫm qua sương
    # dẫn đi xa; máy ngước dần theo lối ngựa đi (phông tracks vẽ bằng mã: tools/comic_ground.py)
    tracks = st.plate("tracks")
    eye(523, tracks, 0.450, 0.640, 0.90)
    eye(576, tracks, 0.550, 0.365, 0.90)

    # ================= sh6 (13s): Gerwin quay sang Fell, chìa tay vuốt nó: lời dẫn (Ragnald là kẻ cứng rắn nhưng không dối trá),
    # rồi anh nói với con chó về lão Odric
    g_pat = Y("gerwin_pat")
    cam(577, yard, 0.468, KY[1], 0.215, at=0.72, soft=0.45)
    cam(630, yard, 0.470, KY[1], 0.206, at=0.72, soft=0.45)
    eye(631, yard, 0.464, 0.812, 0.138, soft=0.6)                         # vào gần cho câu thoại: Gerwin và con chó
    eye(732, yard, 0.466, 0.806, 0.126, soft=0.6)
    hold(g_pat, 577, 732, KY[0], KY[1], scale=far(KY[1]), talk=[L[4]], sway=0.15)
    fell(577, 732, u=0.5025, v=0.913, sway=0.7, beat=6)                  # dụi đầu vào bàn tay chủ (đầu chó che các đầu ngón tay)

    # ================= sh7 (14s): Gerwin quỳ vạch đường đi lên sương. Hai khung chèn nhìn thẳng xuống tấm bản đồ (phông map):
    # lúc lời dẫn nói đường cái vòng quanh rừng mất hai ngày ngựa, que vạch con đường vòng; sau câu "We go through the wood"
    # que vạch một nét thẳng xuyên rừng tới toà tháp.
    cam(733, yard, 0.415, KY[1], 0.240, at=0.72, soft=0.45)
    cam(758, yard, 0.413, KY[1], 0.232, at=0.72, soft=0.45)
    eye(801, yard, 0.404, 0.815, 0.168, soft=0.6)                         # câu thoại: vào gần, Gerwin nói với con chó
    eye(860, yard, 0.406, 0.810, 0.160, soft=0.6)
    for f0, f1, talk in ((733, 758, ()), (801, 860, (L[6],))):
        hold(Y("fell_sit", key=f"fell{f0}"), f0, f1, 0.350, 0.945, scale=far(0.945), sway=0.4, beat=7)   # ngồi trước cây que, nhìn chủ
        hold(Y("gerwin_plan", key=f"plan{f0}"), f0, f1, 0.440, KY[1], scale=far(KY[1]), talk=talk, sway=0.15)
    mp = st.plate("map")
    ROAD, WAY = (762, 792), (866, 888)                                    # que vạch con đường vòng; vạch lối xuyên rừng
    MAPS = ((759, 800), (861, 900))                                       # hai lần máy nhìn xuống tấm bản đồ
    eye(759, mp, 0.500, 0.500, 1.00)
    eye(800, mp, 0.500, 0.485, 0.95)
    eye(861, mp, 0.505, 0.480, 0.94)
    eye(900, mp, 0.510, 0.455, 0.88)

    def scratch(name, f0, f1):
        """Nét vạch name (các đoạn rời name_1..n) hiện dần từ f0 tới f1: đầu que đi hết đoạn nào thì đoạn ấy hiện ra.
        -> [(khung, (u, v) của đầu que lúc ấy)]."""
        m = props[name]
        when = [f0 + round(i * (f1 - f0) / m["n"]) for i in range(m["n"] + 1)]
        for i in range(m["n"]):
            q = props[f"{name}_{i + 1}"]
            c = C(f"{name}_{i + 1}", q["h"], mp)
            c.at(1, q["u"], q["v"])
            for a, b in MAPS:
                if b >= when[i + 1]:
                    c.show(max(a, when[i + 1])).show(b + 1, False)
        return list(zip(when, [m["start"]] + m["ends"]))

    stick = None
    for name, (f0, f1) in (("map_road", ROAD), ("map_way", WAY)):
        tips = scratch(name, f0, f1)
        stick = stick or C("map_stick", props["map_stick"]["h"], mp, (0.42, 0.36, 0.34))       # tạo sau các nét của đường vòng: nằm trên chúng
        a, b = next(m for m in MAPS if m[0] <= f0 <= m[1])
        hand = (1.22, 1.10)                                               # bàn tay cầm que: ngoài khung, góc dưới bên phải
        lean = lambda u, v: math.degrees(math.atan2(hand[0] - u, (v - hand[1]) * mp.H))
        u0, v0 = tips[0][1]
        stick.show(a).cut(a)
        stick.at(a, u0 + 0.30, v0 + 0.16, tilt=lean(u0 + 0.30, v0 + 0.16))  # que đưa vào từ góc dưới bên phải
        for f, (u, v) in tips:
            stick.at(f, u, v, tilt=lean(u, v))
        u1, v1 = tips[-1][1]
        stick.at(f1 + 3, u1, v1, tilt=lean(u1, v1))
        stick.at(min(b, f1 + 10), u1 + 0.20, v1 + 0.10, tilt=lean(u1 + 0.20, v1 + 0.10))   # nhấc que ra
        stick.show(b + 1, False)

    # ================= sh8 (7s), CHUỒNG BÒ sau nhà (phông byre): Gerwin lấy cây rìu bổ củi, cân thử trên tay, rồi vác lên vai
    # đi, Fell khập khiễng theo sau. Đường chân trời ở y = 413/720: chân càng gần máy người càng to (đo theo ô cửa chuồng)
    byre = st.plate("byre")
    tall = lambda v: 1.435 * (v - 0.5736) * byre.H
    B = lambda name, v, **kw: C(name, tall(v) * TALL[name], byre, DAWN, **kw)
    cam(901, byre, 0.345, 0.865, 0.400, at=0.74)
    cam(942, byre, 0.340, 0.865, 0.370, at=0.74)
    hold(B("gerwin_axe", 0.865), 901, 942, 0.310, 0.865, sway=0.3)
    hold(B("fell_sit", 0.880, key="f_byre"), 901, 942, 0.440, 0.880, flip=True, sway=0.4, beat=7)
    cam(943, byre, 0.360, 0.880, 0.390, at=0.74)
    cam(984, byre, 0.560, 0.880, 0.390, at=0.74)
    B("gerwin_axe_walk", 0.880, key="b_walk").show(943).cut(943).walk(943, 984, (0.375, 0.880), (0.605, 0.880), step=5, rock=1.2).show(985, False)
    B("fell_limp", 0.890, key="b_limp").show(943).cut(943).walk(943, 984, (0.235, 0.890), (0.465, 0.890), step=4, bob=0.003, rock=1.8).show(985, False)

    # ================= sh9 (11s), BÌA RỪNG (phông wood): mặt trời vừa lên khỏi rừng; hai chủ chó băng qua bãi sương về phía
    # những thân cây. Đường chân trời ở y = 440/720
    wood = st.plate("wood")
    afar = lambda v: 1.35 * (v - 0.611) * wood.H
    W = lambda name, **kw: C(name, afar(0.860) * TALL[name], wood, SUN, **kw)
    k = lambda v: afar(v) / afar(0.860)
    for n, (f0, f1, a, b, va, vb, c0, c1) in enumerate(((985, 1044, 0.150, 0.400, 0.872, 0.860, 0.185, 0.370),
                                                        (1045, 1116, 0.430, 0.680, 0.866, 0.840, 0.455, 0.610))):
        cam(f0, wood, c0, va, 0.360, at=0.72)
        cam(f1, wood, c1, vb, 0.360, at=0.72)
        W("gerwin_axe_walk", key=f"w_walk{n}").show(f0).cut(f0).walk(f0, f1, (a, va), (b, vb), scale=(k(va), k(vb)), step=5, rock=1.2).show(f1 + 1, False)
        W("fell_limp", key=f"w_limp{n}").show(f0).cut(f0).walk(f0, f1, (a - 0.105, va + 0.008), (b - 0.100, vb + 0.008),
                                                              scale=(k(va + 0.008), k(vb + 0.008)), step=4, bob=0.003, rock=1.8).show(f1 + 1, False)

    # ================= sh10 (8s): cái giếng một mình trong nắng sớm, không còn ai canh
    eye(1117, sun, 0.512, 0.580, 0.480)
    eye(END, sun, 0.500, 0.558, 0.520)
    steam(st, sun, 1117, END, SUN)

    sc.frame_start, sc.frame_end = 1, END
    return sc


def POST(f, im):
    """Xử lý sau render: đầu cảnh sáng dần từ đen, cuối cảnh tối dần."""
    if f <= 16:
        im = post.fade(im, post.ramp(f, 1, 16, 0.0, 1.0))
    if f >= END - 16:
        im = post.fade(im, post.ramp(f, END - 16, END - 1, 1.0, 0.0))
    return im
