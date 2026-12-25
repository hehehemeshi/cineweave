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
TALL = {"gerwin_down_hurt": 0.313, "fell_stand": 0.40, "fell_sit": 0.37, "fell_lie": 0.163, "fell_down": 0.163}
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

    # sh2 (11s): Gerwin nằm sấp trên ngưỡng cửa, tóc bết máu khô; Fell khập khiễng tới liếm mặt chủ; anh gượng ngồi dậy tựa cột cửa
    g_down, f_nose = D("gerwin_down_hurt"), D("fell_stand", key="f_nose")
    cam(73, door, 0.520, 0.985, 0.400, at=0.70)
    cam(130, door, 0.535, 0.985, 0.370, at=0.70)
    hold(g_down, 73, 130, G[0] - 0.055, 0.972, sway=0.0, breathe=0.004, beat=14)
    hold(f_nose, 73, 130, G[0] + 0.215, 0.990, flip=True, sway=0.6, beat=5)

    # ================= sh5 (7s): khung chèn, nhìn chếch xuống nền sương: vệt máu khô của Gerwin, dấu vó ngựa giẫm qua sương
    # dẫn đi xa; máy ngước dần theo lối ngựa đi (phông tracks vẽ bằng mã: tools/comic_ground.py)
    tracks = st.plate("tracks")
    eye(493, tracks, 0.450, 0.640, 0.90)
    eye(576, tracks, 0.550, 0.365, 0.90)

    # ================= sh7 (14s): Gerwin quỳ vạch đường đi lên sương. Hai khung chèn nhìn thẳng xuống tấm bản đồ (phông map):
    # lúc lời dẫn nói đường cái vòng quanh rừng mất hai ngày ngựa, que vạch con đường vòng; sau câu "We go through the wood"
    # que vạch một nét thẳng xuyên rừng tới toà tháp.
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
        stick = stick or C("map_stick", props["map_stick"]["h"], mp)       # tạo sau các nét của đường vòng: nằm trên chúng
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
