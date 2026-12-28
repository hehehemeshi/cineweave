"""turn: cảnh thử 10 giây "quay lại mỉm cười" của Sao tỉ lệ anime, hai bản: phác chì (sketch) và tô màu (colour).

    python turn.py sheet                      bảng xoay nhân vật (xem nhanh bằng PIL)          -> out/turn_sheet.png
    python turn.py still 150 [--pass sketch]  một khung render bằng Grease Pencil               -> out/turn_<pass>_0150.png
    python turn.py prev 60 96 3 [--close]     dải khung xem nhanh bằng PIL (cận đầu với --close)   -> out/turn_prev.png
    python turn.py render --pass colour       cả cảnh 240 khung, 1080x1920                      -> out/turn_colour.mp4
    python turn.py render --pass sketch [--draft]

Cùng một danh sách hình (anime.Art) cho cả hai bản: bản phác đi từng nét chì (nhấc bút ở góc, đè tay ở phía khuất
sáng, nhấn lại chỗ đậm), có nét dựng hình xanh đi hai lượt và vùng bóng gạch chì màu; bản tô màu là mảng phẳng, một
tông bóng mép sắc, nét có màu với bề dày theo lớp nét (bao / ranh giới / chi tiết / mặt) và theo hướng sáng.
Nhân vật vẽ on twos (đoạn quay đầu on ones); máy quay và tuyết chạy từng khung.
"""
import math
import os
import subprocess
import sys

import numpy as np

import anime as an
import solid as so

FPS, END = 24, 240

# Lời đăng phim (tiêu đề, hook, mô tả, thẻ), viết sau khi người dùng duyệt cảnh; viết cho bản quét phác sang bản hoàn thiện.
POST = dict(
    title="She Looks Back | Pencil Sketch to Anime Colour in 10 Seconds",
    hook="Watch the pencil lines turn into colour just before she smiles.",
    description=(
        "A winter moment in ten seconds: Sao waits in the falling snow, the wind lifts her hair and scarf, "
        "she looks back over her shoulder and laughs. It opens on the rough pencil pass with its construction "
        "lines still showing, then a wipe reveals the finished colour.\n\n"
        "2D animation made in Blender with Grease Pencil, every frame drawn by code at 24 fps."),
    tags=["#anime", "#animation", "#2danimation", "#blender", "#greasepencil", "#sketchtocolor", "#winter", "#shorts"])
RES = (1080, 1920)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
LIGHT = np.array([0.52, 0.58, 0.63])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
WIND = np.array([-1.0, 0.06, 0.16])
WIND = WIND / np.linalg.norm(WIND)
ONES = (60, 96)                                   # đoạn vẽ từng khung: lấy đà, quay đầu, lắng (một đoạn, hoặc nhiều đoạn)
# Phần riêng của từng cảnh. Một cảnh khác (greet.py) nạp một bản riêng của tệp này rồi thay T, pose_at, gust, ONES và
# các giá trị dưới đây; mọi hàm ở đây đọc chúng lúc chạy.
NAME = "turn"                                     # tiền tố tên tệp trong out/
SCRIPT = os.path.abspath(__file__)                # tệp được gọi lại cho từng đoạn khi render song song
LOOK = {}                                         # tuỳ chọn thêm cho finish.composite (phông, màu ánh sáng của cảnh)
PAL_LOOK = None                                   # hàm đổi bảng màu gốc thành bộ màu theo cảnh (finish.scene_palette)
PREV_BG = "#dbe9f6"


# ====================================================================== nhịp diễn

def _ease(u, kind):
    u = min(max(u, 0.0), 1.0)
    if kind == "lin":
        return u
    if kind == "in":
        return u * u
    if kind == "out":
        return 1 - (1 - u) ** 2
    return u * u * (3 - 2 * u)


def track(keys):
    """keys: [(khung, giá trị, kiểu vào đoạn kế)]. Giá trị là số hoặc bộ số."""
    fs = [k[0] for k in keys]

    def at(f):
        if f <= fs[0]:
            return keys[0][1]
        if f >= fs[-1]:
            return keys[-1][1]
        i = max(j for j in range(len(fs)) if fs[j] <= f)
        (f0, v0, kind), (f1, v1, _) = keys[i], keys[i + 1]
        u = _ease((f - f0) / (f1 - f0), kind)
        return tuple(a + (b - a) * u for a, b in zip(v0, v1)) if isinstance(v0, tuple) else v0 + (v1 - v0) * u
    return at


T = dict(
    head_yaw=track([(1, 150, "io"), (58, 150, "io"), (65, 158, "io"), (79, 35, "io"), (90, 43, "io"), (128, 43, "io"),
                    (150, 39, "io"), (240, 39, "io")]),
    head_pitch=track([(1, 7, "io"), (40, 9, "io"), (58, 7, "io"), (65, 2, "io"), (72, -7, "io"), (80, 1, "io"),
                      (90, 0, "io"), (128, 0, "io"), (150, -2, "io"), (156, 3, "io"), (164, 1, "io"), (240, 1, "io")]),
    head_roll=track([(1, 0, "io"), (58, 0, "io"), (65, -3, "io"), (79, 4, "io"), (90, 2, "io"), (128, 2, "io"),
                     (150, 8, "io"), (158, 12, "io"), (166, 10, "io"), (214, 10, "io"), (228, 7, "io"), (240, 7, "io")]),
    body_yaw=track([(1, 150, "io"), (64, 150, "io"), (68, 152, "io"), (86, 108, "io"), (96, 113, "io"), (128, 113, "io"),
                    (152, 109, "io"), (240, 109, "io")]),
    # lồng ngực xoay trước hông khi ngoái lại: thân là hai khối, không phải một ống
    twist=track([(1, 0, "io"), (64, 0, "io"), (80, -15, "io"), (92, -9, "io"), (128, -9, "io"), (152, -13, "io"),
                 (240, -12, "io")]),
    lean=track([(1, 0, "io"), (128, 0, "io"), (152, 5, "io"), (158, 7, "io"), (168, 5.5, "io"), (240, 5.5, "io")]),
    shrug=track([(1, 0, "io"), (128, 0, "io"), (150, 0.03, "io"), (157, 0.07, "io"), (166, 0.045, "io"),
                 (214, 0.045, "io"), (228, 0.03, "io"), (240, 0.03, "io")]),
    bounce=track([(1, 0, "io"), (150, 0, "io"), (156, 0.035, "io"), (163, 0, "io"), (240, 0, "io")]),
    # mặt
    eye=track([(1, 1, "io"), (66, 1, "lin"), (69, 0, "lin"), (77, 0, "lin"), (78, 0.62, "lin"), (79, 1, "io"), (110, 1, "lin"), (112, 0, "lin"),
               (114, 0, "lin"), (117, 1, "io"), (150, 1, "lin"), (154, 0, "lin"), (212, 0, "lin"), (218, 1, "io"),
               (240, 1, "io")]),
    joy=track([(1, 0, "io"), (148, 0, "lin"), (152, 1, "io"), (214, 1, "lin"), (218, 0.0, "io"), (240, 0, "io")]),
    wide=track([(1, 0, "io"), (76, 0, "out"), (81, 0.9, "io"), (104, 0.5, "io"), (126, 0, "io"), (240, 0, "io")]),
    squint=track([(1, 0, "io"), (126, 0, "io"), (148, 0.55, "io"), (214, 0.55, "io"), (222, 0.45, "io"), (240, 0.45, "io")]),
    smile=track([(1, 0.1, "io"), (118, 0.1, "io"), (146, 0.9, "io"), (240, 0.9, "io")]),
    mouth=track([(1, 0, "io"), (82, 0, "out"), (86, 0.30, "io"), (104, 0.22, "io"), (122, 0, "io"), (149, 0, "io"),
                 (155, 0.75, "io"), (212, 0.7, "io"), (220, 0.25, "io"), (240, 0.25, "io")]),
    brow=track([(1, 0, "io"), (74, 0, "out"), (80, 0.8, "io"), (122, 0.3, "io"), (150, 0.5, "io"), (240, 0.4, "io")]),
    gaze=track([(1, (0.0, 0.0), "io"), (79, (-0.3, 0.0), "out"), (84, (-0.62, 0.0), "io"), (240, (-0.62, 0.0), "io")]),
    # máy quay: đứng yên khi quay đầu, đẩy chậm vào sau khi cô bé đã nhìn về máy
    cam=track([(1, (-0.20, 4.56, 2.42), "io"), (96, (-0.20, 4.56, 2.42), "io"), (240, (0.02, 4.74, 2.02), "io")]),
)


def pose_at(f):
    breath = 0.008 * math.sin(2 * math.pi * f / 76.0)
    sway = 0.5 * math.sin(2 * math.pi * f / 130.0 + 0.6)
    p = dict(an.POSE, pos=(0.28, T["bounce"](f)), body_yaw=T["body_yaw"](f), lean=T["lean"](f), body_roll=sway,
             shrug=T["shrug"](f) + breath, head_yaw=T["head_yaw"](f), head_pitch=T["head_pitch"](f),
             twist=T["twist"](f),
             skirt_lag=T["body_yaw"](max(f - 3, 1)) - T["body_yaw"](f),      # vạt áo đi sau thân 3 khung

             head_roll=T["head_roll"](f) + sway * 0.6)
    e = dict(an.EXPR, open=T["eye"](f), joy=T["joy"](f), wide=T["wide"](f), squint=T["squint"](f), smile=T["smile"](f),
             mouth=T["mouth"](f), brow=T["brow"](f), gaze=T["gaze"](f))
    return p, e


OUT_FPS = None        # None: xuất đúng FPS (24, on twos). 60: khung xuất n ứng với thời điểm tf(n) trên trục 24 khung/giây,
                      # mỗi khung xuất là một hình vẽ riêng (không giữ hình), tóc và khăn nội suy giữa hai bước mô phỏng


def out_fps():
    return OUT_FPS or FPS


def n_out():
    """Số khung của bản xuất."""
    return END if not OUT_FPS else int(round(END * OUT_FPS / FPS))


def tf(n):
    """Khung xuất n (từ 1) -> vị trí trên trục thời gian 24 khung/giây của cảnh (số thực khi OUT_FPS khác FPS)."""
    return n if not OUT_FPS else 1 + (n - 1) * FPS / OUT_FPS


def sim_state(h):
    """Trạng thái tóc và khăn ở vị trí h của trục thời gian; h lẻ thì nội suy giữa hai khung mô phỏng kề nhau."""
    fr = sim(END).frames
    h = min(max(float(h), 1.0), float(END))
    a = int(math.floor(h))
    if h == a:
        return fr[a]
    A, Bn, u = fr[a], fr[min(a + 1, END)], h - a
    mix = lambda x, y: x * (1 - u) + y * u
    return dict(locks=[mix(x, y) for x, y in zip(A["locks"], Bn["locks"])], tails=[mix(x, y) for x, y in zip(A["tails"], Bn["tails"])],
                bang=[tuple(mix(np.asarray(x, float), np.asarray(y, float))) for x, y in zip(A["bang"], Bn["bang"])], t=mix(A["t"], Bn["t"]))


def held(f):
    """Khung hình vẽ thật sự dùng cho khung f: on twos, riêng đoạn ONES thì từng khung."""
    if OUT_FPS:
        return f
    for a, b in (ONES if isinstance(ONES[0], (tuple, list)) else (ONES,)):
        if a <= f <= b:
            return f
    return f - ((f - 1) % 2)


def gust(f):
    t = f / FPS
    g = 0.50 + 0.22 * math.sin(2 * math.pi * t / 3.3 + 0.8) + 0.12 * math.sin(2 * math.pi * t / 1.27 + 2.0)
    g += 0.30 * math.exp(-((f - 40) / 16.0) ** 2) + 0.28 * math.exp(-((f - 176) / 24.0) ** 2)
    return min(max(g, 0.15), 1.1)


# ====================================================================== tóc và khăn: trễ, vượt, lắng

class Sim:
    """Mỗi lọn là một chuỗi đốt dài cố định. Đích của từng đốt = hình nghỉ theo đầu/thân + gió; đốt bám theo đích
    bằng lò xo tắt dần, càng xa gốc càng mềm, nên khi đầu quay ngọn tóc bị bỏ lại, vượt quá rồi lắng."""

    def __init__(self, C):
        self.C = C
        self.chains = [dict(l, on="head", amp=0.95 if l["kind"] == "back" else 0.30, flut=0.07) for l in C.locks] + \
                      [dict(t, on="body", amp=0.95, flut=0.15, wn=1.9) for t in C.tails]
        self.x = self.v = None
        self.frames = {}

    def targets(self, f, Xb, Xh, Xc=None):
        g, t = gust(f), f / FPS
        out = []
        for i, c in enumerate(self.chains):
            X = Xh if c["on"] == "head" else (Xc or Xb)
            p = X(c["rest"])
            n = len(p)
            s = np.linspace(0, 1, n)[:, None]
            free = np.clip((s - (0.30 if c["kind"] == "back" else 0.12)) / 0.7, 0, 1)
            d = WIND[None, :] * c["amp"] * g * free ** 1.4
            wave = c["flut"] * (0.5 + g) * free * np.sin(2 * math.pi * (t * 1.55 - c.get("wn", 1.3) * s + 0.37 * i))
            d = d + np.array([0.0, 1.0, 0.0])[None, :] * wave + np.array([0.0, 0.0, 1.0])[None, :] * wave * 0.5
            p = p + d
            for k in range(1, n):                         # giữ nguyên độ dài đốt: lọn bị thổi nghiêng chứ không dài ra
                u = p[k] - p[k - 1]
                p[k] = p[k - 1] + u / max(np.linalg.norm(u), 1e-9) * c["seg"][k - 1]
            out.append(p)
        return out

    def run(self, upto):
        C = self.C
        p0, _ = pose_at(1)
        Xb, Xh = C.frames(p0)
        self.x = self.targets(1, Xb, Xh, C.chest(p0, Xb))
        self.v = [np.zeros_like(a) for a in self.x]
        sub, dt = 4, 1.0 / FPS / 4
        for f in list(range(-47, 1)) + list(range(1, upto + 1)):
            ff = max(f, 1)
            p, _ = pose_at(ff)
            Xb, Xh = C.frames(p)
            tg = self.targets(f if f > 0 else f + 480, Xb, Xh, C.chest(p, Xb))
            for _ in range(sub):
                for i, c in enumerate(self.chains):
                    n = len(tg[i])
                    s = np.linspace(0, 1, n)[:, None]
                    if c["kind"] == "tail":
                        w, z = 22 - 13 * s, 0.42
                    elif c["kind"] == "back":
                        w, z = 30 - 20 * np.clip((s - 0.25) / 0.75, 0, 1), 0.50
                    else:
                        w, z = 30 - 16 * s, 0.55
                    acc = w * w * (tg[i] - self.x[i]) - 2 * z * w * self.v[i]
                    xn = self.x[i] + self.v[i] * dt + acc * dt * dt
                    k0 = 3 if c["kind"] == "back" else 1
                    xn[:k0] = tg[i][:k0]                              # gốc lọn gắn chặt vào đầu / nút khăn
                    xn[k0:] = C.collide(xn[k0:], Xb, Xh)
                    for k in range(1, n):
                        u = xn[k] - xn[k - 1]
                        xn[k] = xn[k - 1] + u / max(np.linalg.norm(u), 1e-9) * c["seg"][k - 1]
                    self.v[i] = (xn - self.x[i]) / dt
                    self.x[i] = xn
            if f >= 1:
                nl = len(C.locks)
                self.frames[f] = dict(locks=[a.copy() for a in self.x[:nl]], tails=[a.copy() for a in self.x[nl:]],
                                      bang=self.bangs(f, Xh), t=f / FPS)
        return self

    def bangs(self, f, Xh):
        g, t = gust(f), f / FPS
        wl = WIND @ Xh.R                                              # gió trong toạ độ đầu
        out = []
        for i, b in enumerate(self.C.H.hair["bangs"]):
            lon = math.radians(b["tip"][0])
            tang = np.array([math.cos(lon), 0.0, -math.sin(lon)])
            nrm = np.array([math.sin(lon), 0.0, math.cos(lon)])
            fl = math.sin(2 * math.pi * (t * 1.7 + 0.21 * i))
            dlon = 7.0 * g * float(wl @ tang) + 1.6 * fl * g
            dy = 0.030 * g * max(0.0, -float(wl @ nrm)) + 0.008 * fl * g
            out.append((dlon, dy))
        return out


# ====================================================================== dựng danh sách hình cho một khung

_C = None
_SIM = None


def character():
    global _C
    if _C is None:
        _C = an.Character()
    return _C


def sim(upto=END):
    """Mô phỏng tóc và khăn cho cả cảnh, tính MỘT lần (trạng thái khung f phụ thuộc mọi khung trước nó)."""
    global _SIM
    if _SIM is None:
        _SIM = Sim(character()).run(END)
    return _SIM


def art_at(f):
    C = character()
    h = held(f)
    p, e = pose_at(h)
    art = an.Art()
    info = C.draw(art, p, e, LIGHT, sim_state(max(h, 1)))
    return art, info


def palette():
    C = character()
    pal = dict(C.pal)
    pal.update(scarf_stripe=C.pal["scarf"][2], glint="#ffffff")
    for k, v in dict(brow="#5a3426", iris_glow="#ffc27a", iris_ray="#7a3d20", lash_end="#8a4634", teeth="#fffaf4",
                     hair_glow=an._to_hex((an._hx(C.pal["hair"][0]) * 0.80 + an._hx(C.pal["skin"][0]) * 0.20) * (1.05, 0.97, 0.92)),
                     scarf_rib=C.pal["scarf"][1], mitt_rib=C.pal["mitt"][1], coat_stitch=C.pal["coat"][1], trim_line="#b9a6a4",
                     coat_trace=C.pal["coat"][3], scarf_trace=C.pal["scarf"][3],
                     button=["#5a2a2c", "#3a1a20", "#8a4a48", "#2a1218"]).items():
        pal.setdefault(k, v)
    return PAL_LOOK(pal) if PAL_LOOK else pal


def trace_colours(pal):
    """Màu nét của bản hoàn thiện (nét màu, iro-trace): nét bao của một mảng lấy màu bóng của chính chất liệu đó, kéo
    sẫm và đậm lên, thay cho một màu nét gần đen dùng chung. Da và tóc dùng màu nét riêng đã có trong hồ sơ."""
    skin = an._to_hex(an._hx(pal["line_skin"]) * 0.45 + an._hx(pal["line"]) * 0.55)      # nâu đỏ sẫm: nét hàm vẫn đọc rõ
    out = dict(skin=skin, hair=pal["line_hair"], hair_glow=pal["line_hair"], trim=pal["trim_line"])
    for k in ("coat", "scarf", "mitt", "scarf_stripe", "white", "teeth", "blush", "tongue"):
        v = pal.get(k)
        if v is None:
            continue
        sh = an._hx(v if isinstance(v, str) else v[min(1, len(v) - 1)])
        mx = sh.max()
        sat = mx + (sh - mx) * 1.25                              # đậm màu hơn
        out[k] = an._to_hex(np.clip(sat * (0.62 if k in ("coat", "scarf", "mitt") else 0.74), 0, 255))
    return out


def _col(pal, key, tone=0):
    v = pal.get(key, "#ff00ff")
    return v if isinstance(v, str) else v[min(tone, len(v) - 1)]


# ====================================================================== xuất sang Grease Pencil

def gp_batch(drawing, strokes):
    """Ghi nhiều nét một lần vào một drawing. Mỗi nét: dict(pts (n,2), radius (số hoặc mảng), color hex hoặc None,
    opacity, cyclic, fill hex hoặc None, fill_opacity, line bool, mat)."""
    import bpy
    import gpkit as gk
    if not strokes:
        return
    sizes = [len(s["pts"]) for s in strokes]
    gp, at = drawing.id_data, drawing.attributes
    base_pts = len(at["position"].data) if at.get("position") else 0
    base_cv = len(drawing.curve_offsets) - 1 if base_pts else 0
    drawing.add_strokes(sizes)
    n = sum(sizes)
    pos = np.zeros((n, 3), np.float32)
    rad = np.zeros(n, np.float32)
    opa = np.zeros(n, np.float32)
    vcol = np.zeros((n, 4), np.float32)
    k = 0
    for s, m in zip(strokes, sizes):
        p = np.asarray(s["pts"], np.float32)
        pos[k:k + m, 0], pos[k:k + m, 2] = p[:, 0], p[:, 1]
        rad[k:k + m] = s.get("radius", 0.01)
        opa[k:k + m] = s.get("opacity", 1.0)
        if s.get("color"):
            vcol[k:k + m] = gk.hex_rgba(s["color"])
        k += m

    def put(name, dtype, field, vals, dim, domain, base):
        a = at.get(name) or at.new(name, dtype, domain)
        buf = np.zeros(len(a.data) * dim, np.float32 if dtype.startswith("FLOAT") else (np.bool_ if dtype == "BOOLEAN" else np.int32))
        a.data.foreach_get(field, buf)
        buf[base * dim:] = np.asarray(vals).ravel()
        a.data.foreach_set(field, buf)

    put("position", "FLOAT_VECTOR", "vector", pos, 3, "POINT", base_pts)
    put("radius", "FLOAT", "value", rad, 1, "POINT", base_pts)
    put("opacity", "FLOAT", "value", opa, 1, "POINT", base_pts)
    put("vertex_color", "FLOAT_COLOR", "color", vcol, 4, "POINT", base_pts)
    nc = len(strokes)
    mats = [gk._slot(gp, s["mat"]) for s in strokes]
    fills = [(base_cv + i + 1) if s.get("fill") else 0 for i, s in enumerate(strokes)]
    fcol = np.zeros((nc, 4), np.float32)
    for i, s in enumerate(strokes):
        if s.get("fill"):
            fcol[i] = gk.hex_rgba(s["fill"])
    put("cyclic", "BOOLEAN", "value", [bool(s.get("cyclic")) for s in strokes], 1, "CURVE", base_cv)
    put("material_index", "INT", "value", mats, 1, "CURVE", base_cv)
    put("fill_id", "INT", "value", fills, 1, "CURVE", base_cv)
    put("hide_stroke", "BOOLEAN", "value", [not s.get("line", True) for s in strokes], 1, "CURVE", base_cv)
    put("softness", "FLOAT", "value", [s.get("softness", 0.0) for s in strokes], 1, "CURVE", base_cv)
    put("start_cap", "INT8", "value", [0] * nc, 1, "CURVE", base_cv)
    put("end_cap", "INT8", "value", [0] * nc, 1, "CURVE", base_cv)
    put("fill_opacity", "FLOAT", "value", [s.get("fill_opacity", 1.0) for s in strokes], 1, "CURVE", base_cv)
    put("fill_color", "FLOAT_COLOR", "color", fcol, 4, "CURVE", base_cv)
    drawing.tag_positions_changed()


def _taper(n, a, b):
    t = np.linspace(0, 1, n)
    return np.minimum(1.0, np.minimum(a + (1 - a) * np.sin(np.clip(t / 0.3, 0, 1) * math.pi / 2),
                                      b + (1 - b) * np.sin(np.clip((1 - t) / 0.3, 0, 1) * math.pi / 2)))


def _resample(p, step, closed=False):
    p = np.asarray(p, float)
    if closed:
        p = np.vstack([p, p[:1]])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    if d[-1] < 1e-6:
        return p[:1]
    m = max(3, int(round(d[-1] / step)) + 1)
    s = np.linspace(0, d[-1], m)
    out = np.stack([np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])], axis=1)
    return out[:-1] if closed else out


def strokes_colour(art, pal, mats, u, skip=(), refine=False):
    """Bản tô màu. u = bề rộng một điểm ảnh theo đơn vị nhân vật (ở cỡ khung gốc). skip: các khoá màu không vẽ
    (bản phim bỏ 'blush' vì khâu hậu kỳ vẽ má hồng mềm). refine: bản hoàn thiện, nét mảnh hơn và nét bao mang màu của
    chất liệu (trace_colours)."""
    out = []
    base = (REFINE_LINE if refine else 1.5) * u          # bán kính nét bao: nét rộng 3 px ở khung 1080x1920
    trace = trace_colours(pal) if refine else {}
    for it in art.items:
        k = it["k"]
        if it.get("col") in skip:
            continue
        if k == "fill":
            out.append(dict(pts=it["pts"], cyclic=True, fill=_col(pal, it["col"]), line=False, mat=mats["fill"]))
            if it["line"]:
                q = _resample(it["pts"], 4 * u, True)
                if len(q) >= 3:
                    out.append(dict(pts=q, cyclic=True, radius=base * it["lw"] * an.outline_weight(q, art.light2, it.get("wt", 1.0)),
                                    color=trace.get(it["col"], _col(pal, it["lcol"])) if it["lcol"] == "line" else
                                    _col(pal, it["lcol"]), mat=mats["ink"]))
        elif k == "shade":
            out.append(dict(pts=it["pts"], cyclic=True, fill=_col(pal, it["col"], an.TONE[it["tone"]]),
                            line=False, mat=mats["fill"]))
        elif k == "line":
            p = _resample(it["pts"], 4 * u, it.get("closed", False))
            if len(p) < 2:
                continue
            span = float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()) / (base * it["lw"])
            wgt = np.ones(len(p)) if it.get("closed", False) else an.stroke_weight(len(p), it["taper"], it.get("zone", (0.1, 0.2)), span)
            out.append(dict(pts=p, cyclic=it.get("closed", False), radius=base * it["lw"] * wgt,
                            color=_col(pal, it["col"]), mat=mats["ink"]))
    return out


PAPER, GRAPHITE, BLUE, RED = "#f3eee2", "#35353f", "#6f9fe0", "#e07a66"
REFINE_LINE = 1.25                           # bán kính nét bao của bản hoàn thiện (điểm ảnh ở khung 1080x1920)
FILMISH = ("film", "refine")                 # các lớp chỉ render nhân vật trên nền trong suốt rồi ghép ở finish.py
DARK_FILL = {"lash", "pupil", "brow"}        # hình tô đặc bằng chì: hàng mi, con ngươi, lông mày


def _wobble(p, rng, amp, closed=False):
    """Nét chì: lệch tần số thấp, mỗi hình vẽ một kiểu, nên nét 'sống' khi chiếu liên tiếp."""
    n = len(p)
    t = np.linspace(0, 2 * math.pi * (1.0 if closed else 0.8), n)
    out = np.array(p, float)
    L = max(np.linalg.norm(np.diff(p, axis=0), axis=1).sum(), 1e-6)
    a = amp * min(1.0, L / (amp * 40))
    for ax in (0, 1):
        ph = rng.uniform(0, 2 * math.pi, 3)
        k = max(1.0, L / (amp * 55))
        out[:, ax] += a * (np.sin(k * t + ph[0]) + 0.6 * np.sin(2.3 * k * t + ph[1]) + 0.35 * np.sin(5.1 * k * t + ph[2])) / 1.6
    return out


def strokes_sketch(art, mats, u, seed):
    from shapely.geometry import LineString
    rng = np.random.default_rng(seed)
    out, guides = [], []
    r = 0.95 * u

    def pencil(p, lw=1.0, closed=False, col=GRAPHITE, op=0.86, twice=True, amp=1.1, wgt=None):
        p = _resample(p, 5 * u, closed)
        if len(p) < 2:
            return
        if wgt is not None:
            wgt = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(wgt)), wgt)
        for j in range(2 if twice else 1):
            q = _wobble(p, rng, amp * u * (1.0 if j == 0 else 1.7), closed)
            pr = 0.75 + 0.35 * np.sin(np.linspace(0, math.pi, len(q)) * rng.uniform(0.8, 1.6) + rng.uniform(0, 1.5)) ** 2
            if not closed:
                pr = pr * _taper(len(q), 0.30, 0.30)
            if wgt is not None:
                pr = pr * wgt
            out.append(dict(pts=q, cyclic=closed, radius=r * lw * pr * (1.0 if j == 0 else 0.7), color=col,
                            opacity=op * (1.0 if j == 0 else 0.45), mat=mats["ink"]))

    def contour(ring, lw, wt):
        """Nét viền của một hình trong bản phác: người vẽ không đi một vòng kín mà đi từng nét, nhấc bút ở góc và ở chỗ
        đổi chiều cong; nét vượt quá góc một chút, phía khuất sáng đè tay đậm hơn, phía sáng nhẹ tay và có chỗ hở."""
        q = _resample(ring, 5 * u, True)
        n = len(q)
        if n < 10:
            pencil(q, lw, closed=True)
            return
        w = np.maximum(an.outline_weight(q, art.light2, 1.5 * wt), 0.78)
        k = max(2, n // 40)
        v1, v2 = q - np.roll(q, k, axis=0), np.roll(q, -k, axis=0) - q
        ang = np.abs(np.arctan2(v1[:, 0] * v2[:, 1] - v1[:, 1] * v2[:, 0], (v1 * v2).sum(axis=1)))
        cuts = [i for i in range(n) if ang[i] > 0.55 and ang[i] >= ang[i - 1] and ang[i] >= ang[(i + 1) % n]]
        maxlen = int(1.1 / (5 * u))                               # nét dài nhất khoảng 1,1 đầu: quá thì nhấc bút
        if not cuts:
            cuts = [int(rng.integers(0, n))]
        cuts = sorted(set(cuts))
        segs = []
        for a0, a1 in zip(cuts, cuts[1:] + [cuts[0] + n]):
            m = a1 - a0
            parts = max(1, int(math.ceil(m / maxlen)))
            for j in range(parts):
                segs.append((a0 + m * j // parts, a0 + m * (j + 1) // parts))
        over = max(1, int(round(2.0 * rng.uniform(0.6, 1.4))))
        for a0, a1 in segs:
            if a1 - a0 < 3:
                continue
            lo, hi = a0 - over, a1 + over
            if float(w[np.arange(a0, a1) % n].mean()) < 0.80 and rng.random() < 0.5:   # mép hứng sáng: có khi bỏ lửng cuối nét
                hi = a1 - int((a1 - a0) * rng.uniform(0.10, 0.22))
            idx = np.arange(lo, hi + 1) % n
            pencil(q[idx], lw, wgt=w[idx], twice=rng.random() < 0.7, op=0.82)
        # nhấn: chỗ nét viền quay hẳn về phía khuất sáng được đi lại một nét ngắn, đậm
        heavy = w > 1.0 + 0.72 * (w.max() - 1.0)
        if w.max() > 1.2 and not heavy.all():
            k0 = int(np.argmin(heavy))
            run = []
            for j in range(k0, k0 + n + 1):
                i = j % n
                if heavy[i] and j < k0 + n:
                    run.append(i)
                elif run:
                    if len(run) >= 6:
                        pencil(q[run], lw * 1.1, wgt=w[run], twice=False, op=1.0, amp=0.7)
                    run = []

    for it in art.items:
        k = it["k"]
        if k == "fill":
            dark = it["col"] in DARK_FILL
            if it["col"] == "iris":                         # tròng mắt: đánh một lớp chì nhạt, để trắng thì mắt trông như trợn
                out.append(dict(pts=it["pts"], cyclic=True, fill=PAPER, line=False, mat=mats["fill"], fill_opacity=1.0))
            out.append(dict(pts=it["pts"], cyclic=True, fill=GRAPHITE if dark or it["col"] == "iris" else PAPER, line=False,
                            mat=mats["fill"], fill_opacity=0.88 if dark else 0.34 if it["col"] == "iris" else 1.0))
            if it["line"]:
                contour(it["pts"], it["lw"], it.get("wt", 1.0))
            elif it["col"] in ("iris", "glint", "mouth"):
                pencil(it["pts"], 0.7, closed=True, twice=False, amp=0.5)
            elif it["col"] == "blush":                     # má hồng: ba vạch chì đỏ
                c = it["pts"].mean(axis=0)
                w = np.ptp(it["pts"][:, 0])
                for dx in (-0.25, 0.0, 0.25):
                    a = c + (dx * w - 0.012, -0.018)
                    pencil(np.array([a, a + (0.024, 0.036)]), 0.8, col=RED, op=0.7, twice=False, amp=0.3)
        elif k == "shade":
            if it["col"] in ("iris", "white"):              # các lớp tô trong mắt không phải nét phác: vẽ viền chúng thành vòng đồng tâm rối
                continue
            hi = it["tone"] == "hi"
            col = RED if hi else BLUE
            pencil(it["pts"], 0.7, closed=True, col=col, op=0.75, twice=False, amp=0.8)
            if not hi:                                      # vùng bóng: gạch chéo thưa bằng chì xanh
                pg = so.poly(it["pts"])
                if pg.area > 0.004:
                    x0, y0, x1, y1 = pg.bounds
                    step = 9 * u
                    for c0 in np.arange(x0 - (y1 - y0), x1, step):
                        ln = LineString([(c0, y0), (c0 + (y1 - y0), y1)]).intersection(pg.buffer(-1.5 * u))
                        for g in so.lines(ln, 6 * u):
                            pencil(np.asarray(g.coords), 0.55, col=col, op=0.42, twice=False, amp=0.4)
        elif k == "line":
            pencil(it["pts"], min(max(it["lw"], 0.6), 1.0), closed=it.get("closed", False))
        elif k == "guide":
            guides.append(it)
    for it in guides:                                       # nét dựng hình: chì xanh nhạt, mỗi đường đi hai lượt hơi lệch nhau
        p = _resample(it["pts"], 6 * u, it["closed"])
        if len(p) >= 2:
            for amp, op in ((1.2, 0.34), (2.6, 0.22)):
                out.append(dict(pts=_wobble(p, rng, amp * u, it["closed"]), cyclic=it["closed"], radius=0.6 * u, color=BLUE,
                                opacity=op, mat=mats["ink"]))
    return out


# ====================================================================== nền

def build_background(pass_, frames):
    import gpkit as gk
    fillm = gk.material("bg_fill", stroke=None, fill="#ffffff")
    if pass_ == "sketch":
        bg = gk.gp_object("bg", depth=30.0)
        d = gk.frame(gk.layer(bg, "bg"), 1)
        ink = gk.material("bg_ink", stroke=BLUE, fill=None)
        u = 2.42 / RES[0]
        rng = np.random.default_rng(5)
        st = []
        # đường chân trời (tầm mắt máy quay) và hai dải đồi phác bằng chì xanh
        for y0, amp, op in ((3.55, 0.10, 0.45), (3.25, 0.16, 0.35)):
            x = np.linspace(-2.2, 2.2, 60)
            y = y0 + amp * np.sin(x * 1.3 + y0) + 0.05 * np.sin(x * 3.1)
            st.append(dict(pts=_wobble(np.stack([x, y], axis=1), rng, 2 * u), radius=1.0 * u, color=BLUE, opacity=op, mat=ink))
        gp_batch(d, st)
        return
    sky = gk.gp_object("sky", depth=40.0)
    d = gk.frame(gk.layer(sky, "sky"), 1)
    gk.gradient_rect(d, -4, 1.0, 4, 8.5, ["#f4f8fc", "#dbe9f6", "#b9d3ee", "#9cc0e6"], name="sky_grad")
    far = gk.gp_object("far", depth=30.0)
    d = gk.frame(gk.layer(far, "far"), 1)
    x = np.linspace(-4, 4, 80)
    for y0, amp, col in ((3.95, 0.16, "#cfdff0"), (3.55, 0.12, "#e3edf7"), (3.10, 0.10, "#f3f7fb")):
        y = y0 + amp * np.sin(x * 1.1 + y0 * 2) + 0.05 * np.sin(x * 2.9 + y0)
        gk.stroke(d, np.vstack([np.stack([x, y], axis=1), [[4, 0], [-4, 0]]]), material=fillm, cyclic=True, fill_color=col)
    # rặng thông xa, nhoè như ngoài vùng nét
    rng = np.random.default_rng(11)
    for cx in (-1.75, -1.25, -0.9, 0.55, 1.05, 1.45, 1.8, -0.45):
        h = rng.uniform(0.45, 0.85)
        b = 3.80 + 0.12 * math.sin(cx * 1.1 + 7.9) - 0.06
        w = h * 0.30
        pts = []
        for i in range(4):
            yy, ww = b + h * i / 4, w * (1 - i / 4.6)
            pts += [(cx - ww, yy), (cx - ww * 0.45, yy + h / 4)]
        pts.append((cx, b + h * 1.05))
        left = np.array(pts)
        right = left[::-1] * (-1, 1) + (2 * cx, 0)
        gk.stroke(d, np.vstack([left, right]), material=fillm, cyclic=True, fill_color="#b4c9e2")
    gk.blur(far, size=0.035, samples=4)


def snow_strokes(f, layer_i, n, size, speed, seed, mat, bounds):
    """Một lớp bông tuyết ở khung f: rơi chéo theo gió, lặp vòng trong vùng bounds."""
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = bounds
    W, Hh = x1 - x0, y1 - y0
    bx, by = rng.uniform(0, W, n), rng.uniform(0, Hh, n)
    sp = rng.uniform(0.75, 1.25, n) * speed
    ph = rng.uniform(0, 2 * math.pi, n)
    sz = rng.uniform(0.6, 1.3, n) * size
    t = f / FPS
    x = x0 + (bx - sp * 0.55 * t + 0.05 * np.sin(1.7 * t + ph)) % W
    y = y0 + (by - sp * t) % Hh
    out = []
    for i in range(n):
        out.append(dict(pts=so.ellipse2((x[i], y[i]), sz[i], n=10), cyclic=True, fill="#ffffff", line=False, mat=mat))
    return out


# ====================================================================== dựng cảnh và render

def build(frames, pass_="colour", res=RES, samples=8, cam_fixed=None):
    import bpy
    import gpkit as gk
    cam0 = T["cam"](1)
    sc = gk.setup_scene(res[0], res[1], out_fps(), (min(frames), max(frames)), frame_width=cam0[2],
                        bg=PAPER if pass_ == "sketch" else "#dbe9f6", samples=samples)
    sc.render.dither_intensity = 0.4 if pass_ == "colour" else 0.0
    film = pass_ in FILMISH                           # bản phim: chỉ nhân vật trên nền trong suốt, phông và tuyết do finish.py ghép
    if film:
        sc.render.film_transparent = True
        sc.render.image_settings.color_mode = "RGBA"
    mats = dict(fill=gk.material("fill", stroke=None, fill="#ffffff"), ink=gk.material("ink", stroke="#000000", fill=None))
    u = cam0[2] / RES[0]
    pal = palette()
    if not film:
        build_background(pass_, frames)
    ch = gk.gp_object("sao", depth=0.0)
    lay = gk.layer(ch, "art")
    done = set()
    sim(max(frames))
    for f in sorted(frames):
        h = held(tf(f))
        key = f if OUT_FPS else h
        if key in done:
            continue
        done.add(key)
        art, _ = art_at(h)
        d = gk.frame(lay, key if key >= min(frames) else min(frames))
        gp_batch(d, strokes_sketch(art, mats, u, seed=int(key)) if pass_ == "sketch" else
                 strokes_colour(art, pal, mats, u, skip=("blush",) if film else (), refine=pass_ == "refine"))
    if pass_ == "colour":
        b = (-2.2, 1.6, 2.2, 8.0)
        for i, (n, size, speed, depth, blur) in enumerate(((70, 0.011, 0.55, 20.0, 0.0), (34, 0.020, 0.85, -5.0, 0.012),
                                                           (9, 0.050, 1.35, -10.0, 0.05))):
            ob = gk.gp_object(f"snow{i}", depth=depth)
            sl = gk.layer(ob, "snow", opacity=(0.75, 0.9, 0.8)[i])
            for f in sorted(frames):
                gp_batch(gk.frame(sl, f), snow_strokes(tf(f), i, n, size, speed, 40 + i, mats["fill"], b))
            if blur:
                gk.blur(ob, size=blur, samples=4)
    # máy quay
    cam = sc.camera
    for f in sorted(frames):
        cx, cy, w = cam_fixed or T["cam"](tf(f))
        cam.location = (cx, -50.0, cy)
        cam.data.ortho_scale = w * max(res) / res[0]
        cam.keyframe_insert("location", frame=f)
        cam.data.keyframe_insert("ortho_scale", frame=f)
    for idb in (cam, cam.data):
        for fc in gk._fcurves(idb):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    return sc


def frames_dir(pass_, draft):
    return os.path.join(OUT, f"{NAME}_{pass_}{'_draft' if draft else ''}{f'_{OUT_FPS}fps' if OUT_FPS else ''}_frames")


def film_finish(f, ch_path, out_path, res=RES, pass_="film"):
    """Khâu hậu kỳ của bản phim cho khung f: ghép ảnh nhân vật (nền trong suốt) với phông vẽ bằng mã, sáng viền, tuyết.
    pass_='refine': thêm các bước của bản hoàn thiện (finish.REFINE)."""
    import finish
    t = tf(f)
    art, _ = art_at(t)
    return finish.finish_file(ch_path, art, T["cam"](t), t, out_path, cam0=T["cam"](1),
                              opts=dict(finish.REFINE if pass_ == "refine" else {}, pal=palette(), **LOOK))


def render_range(a, b, pass_, draft):
    import gpkit as gk
    res = (540, 960) if draft else RES
    sc = build(list(range(a, b + 1)), pass_, res, samples=4 if draft else 8)
    fd = frames_dir(pass_, draft)
    os.makedirs(fd, exist_ok=True)
    if pass_ in FILMISH:
        os.makedirs(fd + "_char", exist_ok=True)
    for f in range(a, b + 1):
        if pass_ in FILMISH:
            ch = os.path.join(fd + "_char", f"f{f:04d}.png")
            gk.render_still(ch, f, sc)
            film_finish(f, ch, os.path.join(fd, f"f{f:04d}.png"), res, pass_)
        else:
            gk.render_still(os.path.join(fd, f"f{f:04d}.png"), f, sc)
        print("frame", f, flush=True)


def encode(pass_, draft):
    import gpkit as gk
    path = os.path.join(OUT, f"{NAME}_{pass_}{'_draft' if draft else ''}{f'_{OUT_FPS}fps' if OUT_FPS else ''}.mp4")
    return gk.encode_frames(frames_dir(pass_, draft), path, out_fps(), 1, n_out(), crf=17)


def main():
    argv = sys.argv[1:]
    cmd = argv[0] if argv else "sheet"
    pass_ = argv[argv.index("--pass") + 1] if "--pass" in argv else "colour"
    draft = "--draft" in argv
    global OUT_FPS
    if "--fps" in argv and cmd in ("range", "render", "encode"):          # xuất ở tốc độ khung khác 24 (ví dụ --fps 60)
        v = int(argv[argv.index("--fps") + 1])
        OUT_FPS = None if v == FPS else v
    os.makedirs(OUT, exist_ok=True)
    if cmd == "sheet":
        import preview
        from PIL import Image
        C = character()
        tiles = []
        for by, hy in ((0, 0), (40, 25), (109, 39), (150, 150)):
            art = an.Art()
            C.draw(art, dict(an.POSE, body_yaw=by, head_yaw=hy), dict(an.EXPR, smile=0.4), LIGHT)
            tiles.append(preview.render(art, palette(), (0, 4.3, 2.6), size=(640, 1138)))
        W = Image.new("RGB", (640 * 4, 1138), "white")
        for i, t in enumerate(tiles):
            W.paste(t, (i * 640, 0))
        W.save(os.path.join(OUT, f"{NAME}_sheet.png"))
    elif cmd == "prev":                                   # xem nhanh bằng PIL: prev a b step [w]
        import preview
        from PIL import Image
        a, b, step = int(argv[1]), int(argv[2]), int(argv[3])
        close = "--close" in argv
        fs = list(range(a, b + 1, step))
        tiles = []
        for f in fs:
            art, info = art_at(f)
            cam = T["cam"](f)
            if close:
                c = info["Xh"]((0, 0.25, 0))
                cam = (c[0], c[1] - 0.05, 1.5)
            tiles.append(preview.render(art, palette(), cam, size=(540, 960) if not close else (720, 720), bg=PREV_BG))
        cols = min(len(tiles), 6 if not close else 4)
        rows = (len(tiles) + cols - 1) // cols
        tw, th = tiles[0].size
        W = Image.new("RGB", (tw * cols, th * rows), "white")
        for i, t in enumerate(tiles):
            W.paste(t, ((i % cols) * tw, (i // cols) * th))
        W.save(argv[argv.index("--to") + 1] if "--to" in argv else os.path.join(OUT, f"{NAME}_prev.png"))
        print(fs)
    elif cmd == "still":
        import gpkit as gk
        f = int(argv[1])
        sc = build([f], pass_, (540, 960) if draft else RES, samples=4 if draft else 8)
        path = argv[argv.index("--to") + 1] if "--to" in argv else os.path.join(OUT, f"{NAME}_{pass_}_{f:04d}.png")
        if pass_ in FILMISH:
            ch = path[:-4] + "_char.png"
            t = gk.render_still(ch, f, sc)
            film_finish(f, ch, path, (540, 960) if draft else RES, pass_)
            print(t, path)
        else:
            print(gk.render_still(path, f, sc), path)
    elif cmd == "range":
        render_range(int(argv[1]), int(argv[2]), pass_, draft)
    elif cmd == "render":
        fd = frames_dir(pass_, draft)
        chunk, procs = 40, []
        N = n_out()
        todo = [f for f in range(1, N + 1) if "--force" in argv or not os.path.exists(os.path.join(fd, f"f{f:04d}.png"))]
        starts = sorted({(f - 1) // chunk * chunk + 1 for f in todo})
        jobs = int(argv[argv.index("--jobs") + 1]) if "--jobs" in argv else 3
        while starts or procs:
            while starts and len(procs) < jobs:
                a = starts.pop(0)
                cmdl = [sys.executable, SCRIPT, "range", str(a), str(min(a + chunk - 1, N)), "--pass", pass_] + \
                       (["--draft"] if draft else []) + (["--fps", str(OUT_FPS)] if OUT_FPS else [])
                procs.append(subprocess.Popen(cmdl, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            procs[0].wait()
            procs = [p for p in procs if p.poll() is None]
        missing = [f for f in range(1, N + 1) if not os.path.exists(os.path.join(fd, f"f{f:04d}.png"))]
        print("missing", missing)
        if not missing:
            print(encode(pass_, draft))
    elif cmd == "encode":
        print(encode(pass_, draft))


if __name__ == "__main__":
    main()
