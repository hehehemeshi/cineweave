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
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from shapely.affinity import translate
from shapely.geometry import Polygon
from shapely.ops import unary_union

import anime as an
import finish
import greet

W, H, SS = 1080, 1920, 3
F = 96

# màu: [tông bóng = tông nền của người, tông sáng ở mép đèn, nét]
COL = dict(hair=("#5f3a30", "#dc9a5a", "#25130f"), skin=("#dbb1a1", "#ffe6c2", "#6e3340"), coat=("#a22a36", "#ea6448", "#3c0c1c"),
           coat_in=("#7a1c30", "#7a1c30", "#3c0c1c"), scarf=("#2b7665", "#7cc48c", "#0f3436"), band=("#1d5a5e", "#5fae8c", "#0f3436"),
           mitt=("#2b7665", "#7cc48c", "#0f3436"), trim=("#b7aed2", "#fff1d8", "#5a4c78"), belt=("#8a2032", "#e05c42", "#3c0c1c"),
           dark=("#3a1a24", "#8a4a40", "#1c0a12"), button=("#b7aed2", "#fff1d8", "#4a3a62"))


def pose_warp(q):
    """Dáng (contrapposto): tay phải khung giơ nên sườn phải giãn, sườn trái gập; lồng ngực đẩy sang phải, hông trụ bên trái
    nhô ra trái và cao hơn, nên đai dốc xuống phải, ngược với đường vai."""
    x, y = q[:, 0], q[:, 1]
    sm = lambda u: np.clip(u, 0, 1) ** 2 * (3 - 2 * np.clip(u, 0, 1))
    dx = 26 * sm((y - 930) / 210) - 30 * sm((y - 1160) / 190) - 20 * sm((y - 1340) / 200) + 10 * sm((y - 1560) / 360)
    k = sm((y - 940) / 380)
    dy = np.minimum(x - 430, 210) * 0.12 * k * (1 - 0.6 * sm((y - 1480) / 440))
    return np.stack([x + dx, y + dy], 1)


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

    def cast(self, src, on, dx, dy, k=(0.62, 0.56, 0.74)):
        """Bóng tiếp xúc: hình src đổ bóng lệch (dx, dy) lên mảng on (đã vẽ), nhân tối ngay trên màu có sẵn."""
        g = translate(src, dx, dy).intersection(on)
        m = Image.new("L", self.im.size, 0)
        md = ImageDraw.Draw(m)
        for p in getattr(g, "geoms", [g]):
            if p.geom_type == "Polygon" and not p.is_empty:
                md.polygon([(x * SS, y * SS) for x, y in p.exterior.coords], fill=255)
        box = m.getbbox()
        if box is None:
            return
        part = self.im.crop(box)
        dark = ImageChops.multiply(part, Image.new("RGBA", part.size, tuple(int(255 * v) for v in k) + (255,)))
        self.im.paste(dark, box[:2], m.crop(box))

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


# hình dùng lại nhiều chỗ (vẽ và đổ bóng): vòng khăn dưới, hai đầu khăn
LOOP_LOW = "314,892 334,880 372,890 420,902 476,888 520,872 540,886 544,912 526,946 478,968 420,974 362,964 322,936"
LONG = "356,940 414,946 424,1000 424,1080 414,1160 404,1246! 352,1240 306,1226! 320,1150 334,1070 340,1000"
SHORT = "416,952 452,944 474,990 488,1030 496,1062! 462,1078 430,1084! 424,1030"
# tóc trước: đỉnh đầu, mái thành bốn mảng to nhỏ khác nhau quét về hai bên đường ngôi, ba lọn dài gãy qua vai trái
FRONT = ("340,890 344,950 346,1016 334,1090 308,1146 280,1180! 292,1126 290,1072 274,1030! 266,1064 246,1092 216,1106! 230,1064 226,1024 212,996! 204,1016 184,1032 160,1036! 176,1006 180,970 190,932 208,890 224,846 232,790 "
         "238,716 244,644 252,574 274,508 312,460 356,434 386,424 405,429! 428,420 464,424 500,440 534,474 556,524 572,590 584,660 592,730 598,800 608,858 606,912 586,954! 586,906 576,856 564,800 556,744 550,696 543,634! 534,676! "
         "530,622 512,550! 508,586 480,622! 470,590 446,532! 442,566 424,596! 416,566 408,520! 402,566 380,606 340,634! 350,604 354,574! 336,610 322,650 314,704 322,764 332,820")


def draw():
    S = Sheet()
    pal = greet.B.palette()
    face, feat, brows = cached("face", face_items)

    # ---- 1. mảng tóc sau gáy (một tông, đậm hơn một chút vì nằm sau cổ)
    back = ("300,560 262,660 244,760 250,860 300,930 420,940 520,930 560,936! 572,912 578,884! 588,908 606,926! 612,892 610,858 606,820 596,772 600,716 594,656 578,604 552,540 430,480")
    p = path(back)
    S.poly(p, _mul(COL["hair"][0], (0.80, 0.78, 0.86)))
    S.stroke(np.vstack([p, p[:1]]), COL["hair"][2], 2.0)
    for q in ("566,700 572,766 574,820 566,872", "584,776 592,824 594,872", "520,760 532,820 528,880"):
        S.stroke(path(q, False), COL["hair"][2], 1.7, (0.3, 0.5))

    # ---- 2. tay giấu sau lưng
    arm_l = S.shape("322,890 262,915 216,938 190,972 172,1034 150,1100 130,1160 120,1206 130,1250 160,1282 206,1300 262,1308 320,1310 320,1244 262,1240 222,1222 206,1196! 214,1150 230,1086 254,1030 300,960", "coat",
            lit=("262,905 208,930 178,976 156,1040 130,1110 108,1170 100,1220 112,1262 128,1262 134,1230 134,1200 146,1160 168,1096 194,1030 214,986 240,956 280,926",),
            shade=("206,1196 224,1222 262,1240 330,1244 330,1320 252,1318 222,1290 206,1256 196,1222",),
            lines=("208,1184 184,1176 158,1184", "206,1194 186,1204 166,1226", "210,1204 200,1222 200,1246", "236,1050 218,1096 212,1130", "120,1206 142,1212"))

    # ---- 3. thân áo: vai xuống nách, eo thắt, chân váy xoè
    torso = S.shape("330,884 268,908 232,936 228,990 240,1056! 254,1104 269,1146 267,1180 276,1212 266,1246 262,1280 274,1334 578,1326 584,1272 576,1236 594,1176 612,1108 620,1042! 632,970 610,876 520,866", "coat",
            gap=((520, 850, 660, 990),), lit=("500,836 560,836 610,836 606,892 576,898 548,908 520,890", "268,900 226,930 220,1000 236,1070 250,1110 266,1148 278,1150 262,1104 254,1052 252,990 268,944 300,922",
                 "258,1180 274,1212 262,1246 252,1284 268,1318 292,1312 282,1280 290,1244 292,1214 276,1182"),
            shade=("640,1040 618,1072 602,1120 580,1150 556,1210 548,1260 552,1312 640,1312",),
            lines=("478,1010 486,1100 486,1200 478,1304", "620,1056 606,1112 574,1176 540,1222", "616,1046 582,1058 550,1090", "612,1034 584,1016 554,1016", "268,1150 300,1172 346,1172", "274,1210 310,1224 350,1216", "540,1250 530,1280 528,1304", "578,1240 566,1266 562,1300", "330,1272 326,1304"))
    # chân váy: chân trụ bên trái (hông nhô), chân nghỉ bên phải đẩy đùi và gối ra trước; nếp kéo từ hông trụ sang gối
    skirt = S.shape("276,1368! 250,1414 232,1480 212,1570 196,1700 176,1840 156,2010! 772,2010! 752,1860 736,1740 708,1620 664,1500 620,1412 580,1362!", "coat",
            lit=("262,1350 226,1410 204,1480 190,1580 170,1700 130,2010 170,2010 196,1840 214,1700 234,1590 262,1500 284,1430 306,1372",
                 ),
            shade=("356,1386! 360,1480 350,1620 334,1780 320,2010 408,2010 412,1840 404,1700 390,1580 370,1470",
                   "574,1362 620,1450 660,1560 682,1680 684,1810 678,2010 800,2010 780,1700 660,1400"),
            lines=("482,1384 516,1480 558,1610 580,1750 584,1928", "356,1386 362,1480 352,1620 336,1780 322,1928", "300,1386 318,1440 344,1490", "284,1400 300,1470 322,1530", "404,1400 420,1500 442,1590",
                   "250,1480 246,1590 232,1740 216,1928", "366,1450 390,1580 405,1700 412,1840 410,1928", "578,1376 626,1460 662,1560 684,1690 682,1928", "404,1390 412,1430 434,1480", "540,1378 566,1436", "446,1388 456,1420"))
    # thắt lưng ôm eo, hơi cong
    belt = S.shape("268,1296! 266,1330 272,1372! 340,1388 430,1392 510,1383 556,1372 582,1360! 588,1326 580,1290! 556,1302 510,1314 430,1322 340,1317", "belt", gap=((240, 1282, 262, 1348), (584, 1316, 620, 1376)),
            lit=("266,1300 266,1382 292,1386 292,1308",), shade=("548,1296 552,1384 610,1380 610,1296",),
            lines=("266,1308 340,1329 430,1334 510,1325 586,1302", "270,1361 340,1376 430,1380 510,1371 586,1350"))
    S.cast(belt, skirt.difference(belt), 5, 13)
    S.cast(torso, belt, 0, 9, (0.72, 0.68, 0.80))
    S.shape("444,1306! 502,1302! 506,1392! 448,1398!", "dark", lit=("440,1300 440,1400 452,1400 452,1312 506,1310 506,1300",), outline=True)
    S.shape("458,1324! 489,1322! 492,1376! 461,1379!", "belt", outline=True)
    S.stroke(path("447,1352 482,1350", False), COL["trim"][0], 5)
    S.shape("312,1310! 336,1313! 336,1391! 312,1388!", "belt", lit=("308,1306 308,1392 318,1392 318,1308",))
    for x, y in pose_warp(np.array([(506, 1100), (506, 1222), (546, 1494)], float)):
        e = np.array([[x + 15 * np.cos(t), y + 16.5 * np.sin(t)] for t in np.linspace(0, 2 * np.pi, 40)[:-1]])
        S.shape(e, "button", lit=(np.array([(x-20, y-20), (x-20, y+14), (x-8, y+9), (x-6, y-4), (x+6, y-11), (x+8, y-22)]),), w=2.0)
        for dx, dy in ((-4, -4), (4, -4), (-4, 4), (4, 4)):
            S.d.ellipse([(x + dx - 1.6) * SS, (y + dy - 1.6) * SS, (x + dx + 1.6) * SS, (y + dy + 1.6) * SS], fill=COL["button"][2])

    # ---- 4. tay giơ: cầu vai, mỏm vai, ống tay gãy ở nếp, khuỷu nhọn, cẳng tay thuôn về cổ tay
    arm_r = S.shape("512,872 546,856 584,847 626,838 664,842 702,862 738,890 772,914! 798,930 812,926! 818,906 840,868 866,832 888,800! 962,820! 956,862 942,912 930,960 920,994 906,1022 "
            "880,1038 842,1034 788,1020! 738,1008 694,1002 660,1006 636,1022 620,1048! 612,990 600,930", "coat",
            lit=("500,830 560,830 628,824 674,832 712,858 746,888 780,912 808,926 806,942 770,932 728,908 694,888 668,880 640,884 606,892 576,898 548,908 520,890",
                 "812,890 802,920 812,938 828,954 856,956 842,936 838,912 852,880 876,844 902,796 870,796 836,848"),
            shade=("610,1060 638,1008 676,988 730,992 784,1012 830,1026 868,1024 890,1004 908,950 924,890 938,820 990,820 990,1090 620,1090",),
            lines=("812,928 822,946 846,958 874,958", "818,908 842,922 870,920", "808,938 804,962 784,982", "804,940 782,950 758,948", "830,884 852,894 874,890", "912,1014 892,1008 876,992",
                   "624,1036 646,1000 678,976 716,964", "620,1030 632,984 642,944", "788,1024 800,1006 820,1000", "612,846 640,866 654,896"),
            gap=((500, 874, 622, 1020), (480, 836, 526, 960)))
    # viền lông cổ tay
    piv = (896, 812)
    mv = lambda t, dg: path(turn(t, piv, dg)) + (30, -10)
    ml = lambda t, dg: path(turn(t, piv, dg), False) + (30, -10)
    # găng: lòng bàn tay hướng về người xem; ụ ngón cái phồng ở gốc, khối bốn ngón hơi cong, bẻ ra ngoài so với cẳng tay
    mitt = "866,800! 852,782 832,766 808,742 788,714 780,690 788,674 806,672 826,686 846,712! 842,668 844,626 856,594 878,576 904,574 926,588 942,620 950,664 948,712 938,756 930,790! 898,804"
    S.shape(mv(mitt, 3), "mitt",
            lit=(mv("860,812 840,782 800,748 772,706 768,680 784,662 812,660 836,682 836,620 850,584 880,564 914,566 926,582 896,588 872,602 858,632 854,668 858,716 850,720 830,700 810,688 798,692 800,708 822,734 850,756 872,780", 3),),
            shade=(mv("960,620 938,650 934,710 918,752 890,776 862,790 862,820 960,820", 3),),
            lines=(ml("846,712 864,728 874,752 870,784", 3), ml("936,648 912,638 886,644", 3), ml("916,592 924,612 926,630", 3)))
    cuff = "838,798 834,780 848,769 860,775 872,764 886,769 898,760 912,767 926,758 940,766 955,766 964,782 960,800 966,816 952,832 938,843 924,838 911,851 896,846 882,853 867,843 852,843 843,829 832,814"
    S.shape(mv(cuff, 15), "trim", lit=(mv("826,750 826,846 850,846 860,824 856,806 872,792 884,776 900,766 900,750", 15),),
            shade=(mv("970,770 946,790 936,814 906,828 870,826 840,840 840,860 970,860", 15),),
            lines=(ml("890,786 896,800 892,812", 15), ml("918,782 926,796 922,808", 15), ml("868,800 874,812 870,824", 15)), w=1.9)

    # ---- 5. cổ, bóng cằm
    S.shape("326,874 350,850 420,840 488,846 526,866 500,890 420,900 350,896", "scarf", shade=("300,830 560,830 560,920 300,920",), w=2.0)
    neck = "376,790 378,850 372,900 420,930 470,900 464,850 470,780"
    S.shape(neck, "skin",
            shade=("360,770 384,822 410,846 440,852 480,836 480,770",))

    # ---- 6. khăn: hai đầu khăn, vòng quấn, nút
    coat = unary_union([torso, arm_l, arm_r])
    loop = geom(path(LOOP_LOW))
    hair_g = geom(path(FRONT))
    S.cast(unary_union([geom(path(LONG)), geom(path(SHORT)), loop, hair_g]), coat, 13, 15)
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
    tail(SHORT, ((430, 1084), (496, 1062), 6, 24),
         lines=("440,966 452,1008 458,1046",))
    S.poly(geom(path("426,1052 460,1046 496,1032 500,1046 462,1060 428,1066")).intersection(geom(path(SHORT))), "#a9cfa0")
    tail(LONG, ((306, 1226), (404, 1246), 9, 30),
         lit=("346,936 326,1000 318,1070 300,1160 290,1230 322,1236 334,1160 350,1080 356,1010 366,946",),
         shade=("424,960 404,1000 408,1080 398,1160 388,1250 420,1250 430,1100",),
         lines=("372,962 366,1010 368,1064", "392,962 396,1020 390,1090", "352,1180 346,1220"))
    G = geom(path(LONG))
    for q in ("300,1166 356,1178 420,1186 420,1196 356,1188 300,1176", "296,1196 352,1208 418,1216 418,1226 352,1218 296,1206"):
        S.poly(geom(path(q)).intersection(G), "#a9cfa0")
    S.stroke(np.vstack([path(LONG), path(LONG)[:1]]), COL["scarf"][2], 2.0)
    # vòng khăn: lớp dưới rồi lớp trên
    S.shape(LOOP_LOW, "scarf",
            lit=("308,876 308,940 336,952 346,930 334,900 344,880 336,862",),
            shade=("322,926 372,944 430,950 490,936 536,900 550,900 540,960 420,990 330,960",),
            lines=("500,952 512,930 530,914",))
    S.shape("318,886 324,866 344,862 380,880 420,888 466,878 504,858 526,862 536,882 520,910 474,934 420,942 366,934 330,912", "scarf",
            lit=("306,870 326,840 360,840 368,858 346,862 336,882 350,908 380,930 340,926 306,900",),
            shade=("340,850 380,872 420,880 466,870 506,850 512,862 470,886 420,898 376,890 340,870",),
            lines=("346,890 380,908 420,914", "520,864 486,892 446,904", "350,872 366,884"))
    knot = geom(path("346,930 356,914 380,906 408,912 428,926 434,948 424,970 400,982 370,980 352,964"))
    scarf = unary_union([loop, geom(path(LONG)), geom(path(SHORT))])
    S.cast(loop, unary_union([geom(path(LONG)), geom(path(SHORT))]).difference(loop), 3, 13)
    S.cast(knot, scarf, 11, 12)
    S.cast(hair_g, scarf, 10, 8)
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
    S.poly(geom(path("300,640! 304,720 318,762 340,794! 326,752 319,716 316,680")).intersection(fg), light)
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
    S.shape("262,690 234,780 204,860 176,936 142,996! 170,984 192,950 220,900 280,850", "hair", lit=("240,740 206,820 170,900 140,960 130,1000 150,996 172,964 190,920 212,866 236,800",))
    S.shape(FRONT, "hair",
            lit=("405,416! 356,446 326,482 304,526 284,576 268,634 257,700 250,756 244,806! 236,790 226,700 236,580 262,490 310,440",
                 "232,816! 230,858 218,900 206,944 204,990 188,1026 150,1050 150,960 180,900 214,840", "330,534! 312,584 298,650 292,720! 304,664 316,604",
                 "264,880! 252,936 246,990 250,1040 236,1080 206,1116 218,1062 224,1022 218,990 236,930", "318,910! 306,980 306,1050 304,1106 278,1190 286,1124 284,1070 278,1030 294,970"),
            lines=("405,429 402,470 408,520", "405,429 446,450 482,494 512,550", "405,429 372,452 354,510 354,574", "405,429 332,460 290,530 266,620", "300,606 286,690 268,780 246,880 220,960 212,996",
                   "306,740 304,820 290,910 278,980 274,1030", "543,634 546,590 536,546", "446,532 448,500 438,466", "324,900 326,970 316,1050", "560,700 572,770 588,840 594,900"), w=2.1)
    S.shape("322,770! 336,850 352,926 358,1000 346,1064 330,1100! 336,1040 333,970 324,900 318,830", "hair", lit=("318,900! 328,980 330,1050 326,1106 340,1050 341,980!",), w=1.9)
    hi = _mul(COL["hair"][0], (1.42, 1.34, 1.2))
    for q in ("346,530! 370,497 399,483! 399,493 384,502 374,518! 372,508 360,518", "411,481! 428,477 441,482! 442,492 428,489 416,494!",
              "450,484! 476,496 498,516! 496,522 482,512 478,524! 472,508 456,498!", "513,530! 526,544 533,562! 527,558 518,546!"):
        S.poly(path(q), hi)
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
