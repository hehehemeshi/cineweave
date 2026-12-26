"""Đoạn mở đầu giới thiệu bối cảnh của s3-1 (đây là đâu, ai là ai, chuyện gì đang xảy ra), truyện tranh động 9:16.

Là một phim ngắn riêng, ghép vào trước phim s3-1 bằng tools/join_intro.py; mỗi câu dẫn một shot, kèm ô chữ ghi tên người, tên nơi.
"""
from cwb import flat, post
from cwb.comic import ART, Stage

NAME = "s3-1-intro"
OUT = "s3-1-intro"
FPS = 12
RES = (1080, 1920)
CRF = 27
MURK, COAL, DUSK = (0.20, 0.20, 0.30), (0.74, 0.58, 0.52), (0.60, 0.54, 0.60)
CUTS, END = [], 0                                                         # khung đầu của từng shot (build() tính từ giọng đọc)
CARDS = [("The Thirtieth Morning", "", 0.17, 0.092, False), ("GREYHALLOW", "the tower of Lord Ragnald", 0.13, 0.062, True),
         ("WULFRIC", "Ragnald’s son", 0.13, 0.062, True), ("ERMYN", "keeper of the Elder Cup", 0.13, 0.062, True),
         ("GERWIN", "the keeper’s man", 0.13, 0.062, True), ("THE TWENTY-NINTH DAY", "one night is left", 0.13, 0.062, True)]


def build():
    global CUTS, END
    st = Stage(NAME, fps=FPS, res=RES, samples=4, layers=40)
    sc, hold, eye = st.sc, st.hold, st.eye
    CUTS = [1] + [int(l["start"] * FPS) - 3 for l in st.lines[1:]]
    END = int(len(st.voice["env"]) / st.voice["env_hz"] * FPS)
    ends = [c - 1 for c in CUTS[1:]] + [END]
    plate = lambda n, sub: st.plate(n if (ART / "bg" / f"{n}.jpg").exists() else sub)
    (d0, d1), (g0, g1), (w0, w1), (e0, e1), (p0, p1), (x0, x1) = zip(CUTS, ends)

    dale = plate("dale", "yard")                                          # thung lũng: từ căn nhà bên giếng ngước lên ngọn tháp xa
    eye(d0, dale, 0.500, 0.585, 0.800)
    eye(d1, dale, 0.500, 0.430, 0.740)
    hall = plate("greyhallow", "gate")
    eye(g0, hall, 0.500, 0.520, 0.940)
    eye(g1, hall, 0.500, 0.480, 0.720)

    def coals(pl, f0, f1):
        flat.Glow(pl, 0.450, 0.655, 0.17, color=(1.0, 0.36, 0.10), strength=0.30, name="coals").show(f0).flicker(f0, f1, seed=f0, step=3, depth=0.25).show(f1 + 1, False)
    bower = st.plate("bower")
    bower.veil(ART / "bg" / "bower_shade.png")
    U = 0.52
    coals(bower, w0, w1)
    hold(st.C("wulfric_sleep", U * 0.42, bower, COAL), w0, w1, 0.660, 1.030, flip=True, sway=0.0, nod=0, breathe=0.003)
    eye(w0, bower, 0.690, 0.690, 0.400, soft=0.3)
    eye(w1, bower, 0.700, 0.700, 0.340, soft=0.3)

    gate = st.plate("gate_night")                                         # đoàn người ngựa chở Ermyn vào cổng ban đêm
    k = lambda v: 1.85 * (v - 0.635)
    r = st.C("rider_ermyn", k(0.86) * 1.55, gate, (0.42, 0.38, 0.44))
    r.show(e0).cut(e0).walk(e0, e1, (0.330, 0.860), (0.480, 0.830), scale=(1.0, k(0.83) / k(0.86)), step=5, bob=0.003, rock=0.6).show(e1 + 1, False)
    eye(e0, gate, 0.420, 0.610, 0.640)
    eye(e1, gate, 0.470, 0.600, 0.560)

    under = st.plate("stair_torch")                                       # Gerwin bị xích, hai lính kèm
    for name, dx, fl in (("soldier_grip", 0.200, False), ("soldier_grip", -0.200, True), ("gerwin_held", 0.0, False)):
        h = {"soldier_grip": 0.97, "gerwin_held": 1.0}[name]
        hold(st.C(name, 0.90 * h, under, (0.80, 0.62, 0.48), key=f"{name}{fl}"), p0, p1, 0.500 + dx, 0.990, flip=fl, sway=0.12)
    eye(p0, under, 0.500, 0.560, 0.800)
    eye(p1, under, 0.500, 0.530, 0.640)

    door = st.plate("bowerdoor")                                          # chén thuốc trên sàn, người lạ đứng khuất
    hold(st.C("wulfric_sleep", 0.74 * 0.42, door, COAL, key="sleep6"), x0, x1, 0.400, 0.965, sway=0.0, nod=0, breathe=0.003)
    hold(st.C("cup", 0.74 * 0.080, door, COAL), x0, x1, 0.800, 0.945, sway=0.0, breathe=0.0)
    eye(x0, door, 0.500, 0.620, 0.760)
    eye(x1, door, 0.740, 0.800, 0.400)

    sc.frame_start, sc.frame_end = 1, END
    return sc


def POST(f, im):
    for (head, sub, y, size, box), a, b in zip(CARDS, CUTS, [c - 1 for c in CUTS[1:]] + [END]):
        if a <= f < b + 1:
            im = post.caption(im, min(post.ramp(f, a + 5, a + 11), post.ramp(f, b - 5, b, 1.0, 0.0)), head, sub, y, size, box)
    if f <= 14:
        im = post.fade(im, post.ramp(f, 1, 14))
    if f >= END - 12:
        im = post.fade(im, post.ramp(f, END - 12, END - 1, 1.0, 0.0))
    return im
