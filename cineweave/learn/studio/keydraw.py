"""keydraw: khung khoá VẼ TAY cho cảnh vẫy tay (khung 96): mỗi hình là một đường viền đặt điểm bằng mắt, không do bộ khung sinh ra.

Quy ước nét và ánh sáng quan sát từ phim hoạt hình chiếu rạp (chỉ học cách làm, không chép nhân vật nào):
- tóc là MỘT mảng một tông, vài nét sợi ngắn, 5-7 vệt sáng nhỏ; mái là vài mảng to nhỏ không đều;
- ngược sáng lúc chiều tối: cả người ở tông bóng, chỉ mép quay về đèn có một mảng sáng mỏng được thiết kế thành hình;
- ống tay là các đoạn gần thẳng gãy ở nếp vải, khuỷu nhọn, mỗi ống 2-4 nét nếp;
- nét mảnh, gần đều, màu tối của chính chất liệu.
Mắt, lông mày, miệng và khuôn mặt lấy nguyên từ bộ khung (phần người dùng đã duyệt).

    python keydraw.py out.png [--flat]
Toạ độ là điểm ảnh của khung 1080x1920."""
import pathlib
import pickle
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import Polygon
from shapely.ops import unary_union

import anime as an
import finish
import greet

W, H, SS = 1080, 1920, 3
F = 96

# màu: [tông bóng = tông nền của người, tông sáng ở mép đèn, nét]
COL = dict(hair=("#5f3a30", "#dc9a5a", "#25130f"), skin=("#dcb3a0", "#ffe6c2", "#6e3340"), coat=("#a22a36", "#ea6448", "#3c0c1c"),
           coat_in=("#7a1c30", "#7a1c30", "#3c0c1c"), scarf=("#2b7665", "#7cc48c", "#0f3436"), band=("#1d5a5e", "#5fae8c", "#0f3436"),
           mitt=("#2b7665", "#7cc48c", "#0f3436"), trim=("#b7aed2", "#fff1d8", "#5a4c78"), belt=("#8a2032", "#e05c42", "#3c0c1c"),
           dark=("#3a1a24", "#8a4a40", "#1c0a12"), button=("#b7aed2", "#fff1d8", "#4a3a62"))


def pose_warp(q):
    """Dáng: sườn phía tay giơ giãn dài, sườn kia gập; hông đẩy nhẹ sang phía tay giơ; đai nghiêng ngược đường vai."""
    x, y = q[:, 0], q[:, 1]
    sm = lambda u: np.clip(u, 0, 1) ** 2 * (3 - 2 * np.clip(u, 0, 1))
    k = sm((y - 940) / 400)
    dx = 24 * k - 20 * sm((y - 1420) / 500)
    dy = (x - 430) * 0.085 * k * (1 - 0.5 * sm((y - 1500) / 420))
    return np.stack([x + dx * (np.abs(x - 430) < 700), y + dy * (x < 640) + (210 * 0.085 * k) * (x >= 640)], 1)


def turn(s, piv, deg):
    """Xoay một chuỗi điểm quanh piv (độ, thuận chiều kim đồng hồ trên khung)."""
    c, n = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    out = []
    for t in s.split():
        e = "!" if t.endswith("!") else ""
        x, y = [float(v) for v in t.rstrip("!").split(",")]
        x, y = x - piv[0], y - piv[1]
        out.append(f"{piv[0] + x * c - y * n:.1f},{piv[1] + x * n + y * c:.1f}{e}")
    return " ".join(out)


def path(s, closed=True, n=14):
    """'x,y x,y! ...' -> đường cong mượt qua các điểm; dấu ! là góc nhọn (vải gãy, ngọn tóc)."""
    q, cor = [], []
    for t in s.split():
        cor.append(t.endswith("!"))
        q.append([float(v) for v in t.rstrip("!").split(",")])
    q = pose_warp(np.array(q))
    m = len(q)
    out = []
    for i in range(m if closed else m - 1):
        a, b = q[i], q[(i + 1) % m]
        d = np.linalg.norm(b - a)

        def tan(j, sgn):
            if cor[j] or (not closed and j in (0, m - 1)):
                return (b - a) / max(d, 1e-6)
            v = q[(j + 1) % m] - q[j - 1]
            return v / max(np.linalg.norm(v), 1e-6)
        t0, t1 = tan(i, 1), tan((i + 1) % m, -1)
        u = np.linspace(0, 1, n, endpoint=False)[:, None]
        c0, c1 = a + t0 * d / 3, b - t1 * d / 3
        out.append((1 - u) ** 3 * a + 3 * (1 - u) ** 2 * u * c0 + 3 * (1 - u) * u * u * c1 + u ** 3 * b)
    out = np.vstack(out)
    return out if closed else np.vstack([out, q[-1:]])


def geom(p):
    g = Polygon(p)
    return g if g.is_valid else g.buffer(0)


class Sheet:
    def __init__(self):
        self.im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def poly(self, g, col):
        if isinstance(g, np.ndarray):
            g = geom(g)
        for p in (g.geoms if hasattr(g, "geoms") else [g]):
            if p.is_empty or p.geom_type != "Polygon":
                continue
            if not p.interiors:
                self.d.polygon([(x * SS, y * SS) for x, y in p.exterior.coords], fill=col)
                continue
            m = Image.new("L", self.im.size, 0)
            md = ImageDraw.Draw(m)
            md.polygon([(x * SS, y * SS) for x, y in p.exterior.coords], fill=255)
            for r in p.interiors:
                md.polygon([(x * SS, y * SS) for x, y in r.coords], fill=0)
            self.im.paste(Image.new("RGBA", self.im.size, col), (0, 0), m)

    def stroke(self, p, col, w=2.0, taper=(0.0, 0.0)):
        p = np.asarray(p, float)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        if s[-1] < 1:
            return
        t = np.linspace(0, s[-1], int(s[-1] * SS / max(w * SS * 0.22, 0.9)) + 2)
        x, y = np.interp(t, s, p[:, 0]) * SS, np.interp(t, s, p[:, 1]) * SS
        u = t / s[-1]
        k = np.ones_like(u)
        if taper[0]:
            k *= np.clip(0.25 + 0.75 * u / taper[0], 0, 1)
        if taper[1]:
            k *= np.clip(0.25 + 0.75 * (1 - u) / taper[1], 0, 1)
        r = np.maximum(k * w * SS / 2, 0.8)
        for a, b, c in zip(x, y, r):
            self.d.ellipse([a - c, b - c, a + c, b + c], fill=col)

    def shape(self, s, mat, lit=(), lines=(), w=2.0, outline=True, shade=(), gap=()):
        p = path(s) if isinstance(s, str) else s
        g = geom(p)
        base, light, ink = COL[mat]
        self.poly(g, base)
        for q in shade:
            self.poly(geom(path(q) if isinstance(q, str) else q).intersection(g), _mul(base, (0.80, 0.76, 0.86)))
        for q in lit:
            self.poly(geom(path(q) if isinstance(q, str) else q).intersection(g), light)
        for q in lines:
            self.stroke(path(q, closed=False) if isinstance(q, str) else q, ink, w * 0.86, (0.18, 0.45))
        if outline:
            ring = np.vstack([p, p[:1]])
            keep = np.ones(len(ring), bool)                    # gap: các ô (x0,y0,x1,y1) mà nét bao bị ngắt, để hai mảng liền nhau
            for x0, y0, x1, y1 in gap:
                keep &= ~((ring[:, 0] > x0) & (ring[:, 0] < x1) & (ring[:, 1] > y0) & (ring[:, 1] < y1))
            k = 0
            while k < len(ring):
                if keep[k]:
                    j = k
                    while j < len(ring) and keep[j]:
                        j += 1
                    if j - k > 1:
                        full = j - k == len(ring)
                        self.stroke(ring[k:j], ink, w, (0, 0) if full else (0.03, 0.03))
                    k = j
                k += 1
        return g


def _mul(h, k):
    v = [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join("%02x" % int(max(0, min(255, a * b))) for a, b in zip(v, k))


def rim(g, dx, dy):
    """Mảng sáng ôm mép quay về đèn: phần của hình không bị chính nó che khi dịch ra xa đèn."""
    from shapely import affinity
    return g.difference(affinity.translate(g, dx, dy))


def cached(name, fn):
    """Nền và phần mặt không đổi giữa các lần vẽ: tính một lần rồi lưu ở out/ (không vào kho mã). --fresh để tính lại."""
    q = pathlib.Path(greet.B.OUT) / f"keydraw_{name}_{F}.pkl"
    if q.exists() and "--fresh" not in sys.argv:
        return pickle.loads(q.read_bytes())
    v = fn()
    q.parent.mkdir(parents=True, exist_ok=True)
    q.write_bytes(pickle.dumps(v))
    return v


# ---------------------------------------------------------------- mặt lấy từ bộ khung
FACE_COLS = {"white", "iris", "iris_glow", "iris_ray", "pupil", "glint", "lash", "lash_end", "line_skin", "mouth", "tongue", "teeth"}


def face_items():
    art, _ = greet.art_at(F) if hasattr(greet, "art_at") else greet.B.art_at(F)
    cx, cy, w = greet.B.T["cam"](F)
    k = W / w
    P = lambda p: np.stack([(np.asarray(p, float)[:, 0] - cx) * k + W / 2, H / 2 - (np.asarray(p, float)[:, 1] - cy) * k], 1)
    items = [i for i in art.items if "pts" in i and i["k"] != "guide"]
    skins = [i for i in items if i["k"] == "fill" and i["col"] == "skin"]
    face = max(skins, key=lambda i: Polygon(P(i["pts"])).area)
    a = next(j for j, i in enumerate(items) if i is face)
    feat = []
    for i in items[a:]:
        if i["col"] in FACE_COLS or (i["col"] == "line" and i["k"] == "line" and abs(P(i["pts"])[:, 1].mean() - 736) < 8 and P(i["pts"])[:, 0].max() < 470):
            feat.append((i, P(i["pts"])))
    brows = [P(i["pts"]) for i in items if i["col"] == "brow" and i["k"] == "fill"]
    return P(face["pts"]), feat, brows


# tóc trước: đỉnh đầu, mái thành bốn mảng to nhỏ khác nhau quét về hai bên đường ngôi, ba lọn dài gãy qua vai trái
FRONT = ("334,930 326,990 306,1066 278,1140! 280,1096 270,1062! 262,1086 246,1110! 244,1060 226,1016! 220,1040 206,1056! 192,1010 194,960 208,900 222,840 230,780 "
         "238,716 244,644 252,574 274,508 314,460 362,435 392,424 440,424 488,440 532,476 556,526 570,590 580,660 584,726 566,800! 562,744 552,696 543,634! 534,676! "
         "530,622 512,550! 508,586 480,622! 470,590 446,532! 442,566 424,596! 416,566 408,520! 402,566 380,606 340,634! 350,604 354,574! 336,610 322,650 314,704 322,764 334,820 338,880")


def draw():
    S = Sheet()
    pal = greet.B.palette()
    face, feat, brows = cached("face", face_items)

    # ---- 1. mảng tóc sau gáy (một tông, đậm hơn một chút vì nằm sau cổ)
    back = ("300,560 262,660 244,760 250,860 300,930 420,940 520,930 560,936! 572,912 578,884! 588,908 606,926! 612,892 610,858 606,820 594,772 598,712 594,650 562,560 430,480")
    p = path(back)
    S.poly(p, _mul(COL["hair"][0], (0.80, 0.78, 0.86)))
    S.stroke(np.vstack([p, p[:1]]), COL["hair"][2], 2.0)
    for q in ("566,700 572,766 574,820 566,872", "584,776 592,824 594,872", "520,760 532,820 528,880"):
        S.stroke(path(q, False), COL["hair"][2], 1.7, (0.3, 0.5))

    # ---- 2. tay giấu sau lưng
    S.shape("322,890 262,915 216,938 190,972 170,1040 148,1112 126,1180 116,1232 126,1282 160,1326 210,1370 290,1424 310,1360 262,1322 226,1290 204,1262! 208,1232 222,1170 250,1090 300,960", "coat",
            lit=("262,905 208,930 178,976 152,1056 128,1130 106,1190 100,1250 116,1290 134,1300 138,1262 134,1226 146,1176 166,1110 188,1050 208,996 234,960 280,926",),
            shade=("204,1262 226,1284 262,1316 310,1350 310,1440 262,1410 236,1370 214,1320 196,1290",),
            lines=("206,1244 184,1238 158,1246", "204,1258 186,1268 168,1288", "206,1252 196,1264 192,1284", "228,1068 214,1112 206,1148", "214,1210 196,1206 180,1210"))

    # ---- 3. thân áo: vai xuống nách, eo thắt, chân váy xoè
    S.shape("330,884 268,908 232,936 228,990 242,1062! 256,1120 274,1180 270,1240 262,1276 278,1316 574,1306 584,1270 572,1230 582,1170 606,1100 622,1034! 640,960 610,884 520,868", "coat",
            gap=((520, 850, 660, 1000),), lit=("500,856 560,858 640,860 640,892 600,892 560,892 500,894", "268,900 226,930 220,1000 236,1070 250,1120 266,1180 262,1240 250,1280 268,1316 286,1312 278,1276 288,1236 290,1180 274,1120 256,1052 248,988 262,944 300,922",),
            shade=("640,1000 606,1040 574,1110 548,1190 546,1250 556,1312 640,1312",),
            lines=("478,1010 484,1120 482,1220 478,1304", "618,1044 594,1086 566,1130 548,1186", "612,1040 566,1058 526,1092", "614,1030 580,1026 548,1036", "274,1184 306,1196 336,1190", "272,1214 296,1240 306,1280", "350,1262 346,1304",
                   "540,1236 528,1276 526,1304", "572,1228 556,1262 554,1300"))
    S.shape("276,1368! 252,1430 226,1510 196,1640 164,1800 136,2010! 770,2010! 738,1830 700,1660 662,1520 626,1430 580,1362!", "coat",
            lit=("270,1364 240,1430 212,1510 180,1640 148,1800 120,2010 166,2010 188,1810 216,1660 246,1530 270,1440 296,1370",
                 "340,1420! 318,1540 286,1700 262,1840 244,2010 296,2010 312,1850 330,1700 344,1560"),
            shade=("566,1362 610,1450 634,1560 652,1700 660,1850 662,2010 790,2010 760,1700 650,1400",
                   "410,1384! 414,1480 402,1620 388,1800 378,2010 440,2010 446,1820 440,1640 428,1500"),
            lines=("480,1384 500,1520 524,1720 540,1928", "340,1384 334,1450 316,1560 284,1720 246,1928", "410,1384 414,1480 402,1620 380,1928", "566,1368 606,1450 636,1570 662,1928",
                   "296,1376 284,1430 262,1500", "372,1386 370,1430 360,1480", "446,1386 450,1430", "532,1378 552,1440 566,1520"))
    # thắt lưng ôm eo, hơi cong
    S.shape("274,1308! 340,1319 430,1322 510,1314 578,1300! 584,1366! 510,1382 430,1390 340,1386 272,1375!", "belt",
            lit=("266,1300 266,1382 292,1386 292,1308",), shade=("548,1296 552,1384 610,1380 610,1296",),
            lines=("278,1320 340,1330 430,1333 510,1325 576,1312", "278,1364 340,1375 430,1379 510,1371 578,1356"))
    S.shape("444,1306! 502,1302! 506,1392! 448,1398!", "dark", lit=("440,1300 440,1400 452,1400 452,1312 506,1310 506,1300",), outline=True)
    S.shape("458,1324! 489,1322! 492,1376! 461,1379!", "belt", outline=True)
    S.stroke(path("456,1352 478,1350", False), COL["trim"][0], 5)
    S.shape("312,1310! 336,1313! 336,1391! 312,1388!", "belt", lit=("308,1306 308,1392 318,1392 318,1308",))
    for x, y in pose_warp(np.array([(503, 1100), (503, 1222), (516, 1494)], float)):
        e = np.array([[x + 15 * np.cos(t), y + 16.5 * np.sin(t)] for t in np.linspace(0, 2 * np.pi, 40)[:-1]])
        S.shape(e, "button", lit=(np.array([(x-20, y-20), (x-20, y+14), (x-8, y+9), (x-6, y-4), (x+6, y-11), (x+8, y-22)]),), w=2.0)
        for dx, dy in ((-4, -4), (4, -4), (-4, 4), (4, 4)):
            S.d.ellipse([(x + dx - 1.6) * SS, (y + dy - 1.6) * SS, (x + dx + 1.6) * SS, (y + dy + 1.6) * SS], fill=COL["button"][2])

    # ---- 4. tay giơ: cầu vai, mỏm vai, ống tay gãy ở nếp, khuỷu nhọn, cẳng tay thuôn về cổ tay
    S.shape("536,866 584,859 626,854 662,868 690,896 736,928 790,952! 834,968 846,962! 840,930 850,886 868,846 878,824! 958,838! 962,890 952,960 938,1022 926,1064 "
            "904,1090 872,1094 832,1080 790,1064! 742,1054 690,1050 652,1046 622,1040! 624,990 600,930", "coat",
            lit=("500,846 556,846 590,842 630,842 672,856 702,886 744,918 792,942 838,956 830,930 838,880 860,830 890,816 884,850 870,890 860,940 868,976 842,990 792,972 736,950 688,920 654,894 622,884 580,887 500,892",),
            shade=("622,1048 660,1026 720,1034 780,1046 836,1062 884,1066 910,1040 922,980 932,900 934,830 990,830 990,1130 620,1130",),
            lines=("846,962 866,980 892,986", "840,930 862,944 886,942", "842,970 832,996 808,1016", "838,970 822,980 798,980", "926,1064 906,1050 890,1028",
                   "626,1040 654,1008 692,990", "626,1034 640,990 642,950", "790,1064 806,1046 830,1038", "600,856 632,874 644,900"),
            gap=((500, 874, 616, 960),))
    # viền lông cổ tay
    piv = (896, 812)
    mv = lambda t, dg: path(turn(t, piv, dg)) + (24, 8)
    mitt = "860,794! 850,772 828,750 802,722 788,700 790,680 808,672 826,682 842,696! 836,656 840,612 860,584 890,574 918,584 938,616 950,664 950,712 944,748 936,780! 900,796"
    S.shape(mv(mitt, -5), "mitt",
            lit=(mv("852,800 816,756 776,712 778,670 808,658 832,674 826,636 832,596 856,570 890,562 912,578 884,590 864,606 856,640 858,690 852,712 832,696 812,686 804,698 820,722 846,748 872,788", -5),),
            shade=(mv("960,640 936,660 930,720 916,760 880,800 960,800", -5),),
            lines=tuple(path(turn(q, piv, -5), False) + (24, 8) for q in ("842,696 856,712 866,738 866,760", "912,600 922,640 922,672", "846,650 852,680 858,700")))
    cuff = "842,792 846,776 862,780 872,768! 886,776 898,766! 912,772 926,760! 938,770 952,776 958,800 948,818! 940,838 922,832! 908,848 892,836! 876,846 862,832! 848,826"
    S.shape(mv(cuff, 11), "trim", lit=(mv("830,756 830,850 858,848 866,820 860,800 880,784 886,756", 11),), lines=(), w=1.9)

    # ---- 5. cổ, bóng cằm
    S.shape("326,874 350,850 420,840 488,846 526,866 500,890 420,900 350,896", "scarf", shade=("300,830 560,830 560,920 300,920",), w=2.0)
    neck = "376,790 378,850 372,900 420,930 470,900 464,850 470,780"
    S.shape(neck, "skin", lit=("366,840 366,910 392,910 392,866 386,826",),
            shade=("360,770 384,822 410,846 440,852 480,836 480,770",))

    # ---- 6. khăn: hai đầu khăn, vòng quấn, nút
    def tail(s, ends, mat="scarf", **kw):
        S.shape(s, mat, **kw)
        ink = COL["scarf"][2]
        a, b, n, L = ends
        a, b = pose_warp(np.array([a, b], float))
        for i in range(n):
            c = a + (b - a) * (i + 0.5) / n
            hw = np.linalg.norm(b - a) / n * 0.40
            ln = L * (0.72 + 0.50 * ((i * 7) % 5) / 4)
            u = (b - a) / np.linalg.norm(b - a)
            q = np.array([c - u * hw, c + u * hw, c + u * hw * 0.7 + (1, ln * 0.7), c + (((i * 5) % 4 - 1.5) * 1.6, ln), c - u * hw * 0.8 + (0, ln * 0.7)])
            S.poly(q, COL["scarf"][1] if i == 0 else COL["scarf"][0])
            S.stroke(np.vstack([q[1:], q[:1]]), ink, 1.7)
    tail("416,952 452,944 474,990 488,1030 496,1062! 462,1078 430,1084! 424,1030", ((430, 1084), (496, 1062), 6, 24),
         lines=("440,966 452,1008 458,1046",))
    S.poly(geom(path("426,1052 460,1046 496,1032 500,1046 462,1060 428,1066")).intersection(geom(path("416,952 452,944 474,990 488,1030 496,1062! 462,1078 430,1084! 424,1030"))), "#a9cfa0")
    long_ = "356,940 414,946 424,1000 424,1080 414,1160 404,1246! 352,1240 306,1226! 320,1150 334,1070 340,1000"
    tail(long_, ((306, 1226), (404, 1246), 9, 30),
         lit=("346,936 326,1000 318,1070 300,1160 290,1230 322,1236 334,1160 350,1080 356,1010 366,946",),
         shade=("424,960 404,1000 408,1080 398,1160 388,1250 420,1250 430,1100",),
         lines=("372,962 366,1010 368,1064", "392,962 396,1020 390,1090", "352,1180 346,1220"))
    G = geom(path(long_))
    for q in ("300,1166 356,1178 420,1186 420,1196 356,1188 300,1176", "296,1196 352,1208 418,1216 418,1226 352,1218 296,1206"):
        S.poly(geom(path(q)).intersection(G), "#a9cfa0")
    S.stroke(np.vstack([path(long_), path(long_)[:1]]), COL["scarf"][2], 2.0)
    # vòng khăn: lớp dưới rồi lớp trên
    S.shape("314,892 334,880 372,890 420,902 476,888 520,872 540,886 544,912 526,946 478,968 420,974 362,964 322,936", "scarf",
            lit=("308,876 308,940 336,952 346,930 334,900 344,880 336,862",),
            shade=("322,926 372,944 430,950 490,936 536,900 550,900 540,960 420,990 330,960",),
            lines=("500,952 512,930 530,914",))
    S.shape("318,886 324,866 344,862 380,880 420,888 466,878 504,858 526,862 536,882 520,910 474,934 420,942 366,934 330,912", "scarf",
            lit=("306,870 326,840 360,840 368,858 346,862 336,882 350,908 380,930 340,926 306,900",),
            shade=("340,850 380,872 420,880 466,870 506,850 512,862 470,886 420,898 376,890 340,870",),
            lines=("346,890 380,908 420,914", "520,864 486,892 446,904", "350,872 366,884"))
    S.shape("346,930 356,914 380,906 408,912 428,926 434,948 424,970 400,982 370,980 352,964", "scarf",
            lit=("336,900 336,980 356,980 358,950 370,926 396,914 400,898",),
            shade=("440,930 420,944 412,966 380,976 380,990 440,990",),
            lines=("362,918 374,940 376,972", "384,908 396,934 392,966", "414,918 416,938 408,956"))

    # ---- 7. mặt (đường viền đã duyệt) + mảng sáng ở má trái, bóng mái
    fg = geom(face)
    base, light, ink = COL["skin"]
    # tai trái thấp thoáng bị tóc che: bỏ
    S.poly(fg, base)
    fringe = geom(path(FRONT))
    from shapely import affinity
    dim = _mul(base, (0.84, 0.76, 0.86))
    S.poly(affinity.translate(fringe, 7, 17).intersection(fg).intersection(geom(np.array([(200, 400), (640, 400), (640, 640), (200, 652)]))), dim)
    S.poly(geom(path("560,560 522,640 520,690 500,740 476,782 444,814 470,840 560,760")).intersection(fg), dim)
    S.poly(geom(path("262,600 262,720 300,770 340,806 372,812! 352,776 330,734 316,692 308,650 300,600")).intersection(fg), light)
    S.stroke(np.vstack([face, face[:1]]), ink, 2.0)
    for it, p in feat:
        c = pal[it["col"]] if it["k"] != "shade" else pal[it["col"]]
        v = c if isinstance(c, str) else c[min(an.TONE[it["tone"]] if it["k"] == "shade" else 0, len(c) - 1)]
        tint = (0.93, 0.86, 0.93) if it["col"] in ("white", "teeth") else (1, 1, 1) if it["col"] in ("glint", "iris", "iris_glow") else (0.95, 0.85, 0.9)
        if it["k"] == "line":
            S.stroke(p, _mul(v, tint), 3.0 * it["lw"] + 0.4, (0.2, 0.2))
        else:
            S.poly(p, _mul(v, tint))
    # má hồng bằng vài nét gạch
    for x0, y0, m in ((338, 698, 4), (486, 688, 3)):
        for j in range(m):
            S.stroke(np.array([[x0 + j * 8 + 7, y0 - 1], [x0 + j * 8, y0 + 13]]), "#c4625c", 1.5, (0.3, 0.3))

    # ---- 8. tóc trước: đỉnh đầu + mái thành vài mảng to nhỏ không đều, lọn dài trước vai trái
    S.shape(FRONT, "hair",
            lit=("204,1070! 184,1010 184,960 198,900 214,840 224,770 232,700 240,580 262,500 308,452 368,420! 330,470 298,516 282,570 276,640 264,716! 266,664 254,740 240,820 232,886! 234,840 218,900 206,958 204,1010 208,1050!",
                 "330,534! 312,584 298,650 292,720! 304,664 316,604", "244,1104! 238,1056 230,1010 240,940 262,870 278,790! 278,860 262,940 252,1010 252,1060!"),
            lines=("408,520 412,490 424,462", "512,550 502,510 480,476", "354,574 360,522 382,480", "300,606 288,680 280,760 256,860 232,940 226,1016", "306,740 310,820 296,900 278,980 270,1062",
                   "543,634 546,590 538,550", "446,532 446,500 440,476", "366,434 344,446 326,466", "318,900 314,960 300,1030"), w=2.1)
    hi = _mul(COL["hair"][0], (1.42, 1.34, 1.2))
    for q in ("362,512! 376,494 388,486! 384,506 374,534! 372,514", "392,484! 402,480 410,480! 404,500 398,516! 396,500", "428,480! 440,482! 442,500 438,512! 434,496",
              "450,484! 466,490 480,500! 484,520 490,540! 474,520 462,518 458,506", "504,516! 516,528 522,548! 512,536"):
        S.poly(path(q), hi)
    # sợi tóc lẻ: vài nét mảnh tách khỏi mảng, để đường bao đỡ kín như mũ
    for q in ("306,860 300,930 288,1000",):
        S.stroke(path(q, False), COL["hair"][2], 1.5, (0.4, 0.6))
    for p in brows:                                       # lông mày thấy xuyên qua mái
        S.poly(p, "#4b2a26")
    return S.im


def compose(ch, flat=False):
    cam = greet.B.T["cam"](F)
    im = ch.resize((W, H), Image.LANCZOS)
    if flat:
        bg = Image.new("RGBA", (W, H), "#cfd3e2")
        bg.alpha_composite(im)
        return bg.convert("RGB")
    bg = cached("bg", lambda: finish.background(cam, cam, (W, H), "dusk_lamp"))
    a = np.asarray(im, np.float32) / 255
    A, C = a[..., 3:4], a[..., :3] / 1.0
    # hoà vào cảnh: ánh trời tím phủ nhẹ, chân người tối dần, quầng sáng ấm rò qua mép
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    C = C * (1 - 0.20 * np.clip((yy - 0.55) / 0.45, 0, 1)) + np.array([0.035, 0.02, 0.06], np.float32)
    out = bg * (1 - A) + C * A
    lum = np.clip(out - 0.80, 0, 1)
    glow = np.stack([np.asarray(Image.fromarray((lum[..., k] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(16)), np.float32) / 255 for k in range(3)], -1)
    return Image.fromarray((np.clip(out + glow * 1.2, 0, 1) * 255).astype(np.uint8))


if __name__ == "__main__":
    compose(draw(), "--flat" in sys.argv).save(sys.argv[1])
