"""Quy trình dựng một phim ngắn 2D từ một file phim, dùng chung cho mọi phim.

    python film.py new <tên>                         tạo <tên>.py từ khung mẫu film_template.py
    python film.py <tên> check                       kiểm tra cảnh liền nhau, nhân vật đúng hồ sơ, test của module
    python film.py <tên> still <khung> [--draft] [--to đường_dẫn]
    python film.py <tên> board [--force]             bảng phân cảnh  -> out/<tên>_board.jpg
    python film.py <tên> review <a> <b> <bước>       khung soát diễn xuất, máy bám sát nhân vật -> out/<tên>_review/
    python film.py <tên> render [--draft] [--range a b] [--jobs n] [--force]
    python film.py <tên> encode [--draft]            ghép chữ và dựng mp4 -> out/<tên>[_draft].mp4
    python film.py <tên> sheet [--draft] [--step n]  bảng khung trích từ CHÍNH file mp4 -> out/<tên>[_draft]_sheet_*.jpg
    python film.py <tên> all [--draft]               check -> board -> render -> encode -> sheet
    python film.py <tên> post                        tiêu đề, hook, mô tả để đăng -> out/<tên>_post.md

Một file phim là một module Python trong thư mục này, khai:
    NAME, TITLE, FPS, SHOTS = [(tên cảnh, khung đầu, khung cuối)], END, TEXTS, BOARD, build(frames, res, samples, tight)
    (tuỳ chọn) check() -> danh sách lỗi
    (tuỳ chọn) POST = {"title", "hook", "description", "tags"}: lời đăng phim, viết sau khi người dùng duyệt bản nét
build() dựng cảnh bằng Stage ở dưới: bối cảnh (sets.py), nhân vật (cast.py), đạo cụ (props.py), chuyển động (motion.py).

Thứ tự làm việc: kịch bản -> SHOTS và BOARD -> `board` (duyệt bố cục) -> `render --draft` + `sheet` (soát chuyển động,
đổ bóng) -> người dùng duyệt -> `render` bản nét -> `encode` -> `sheet` -> tự soát trên file cuối rồi mới gửi -> `post` (tiêu đề, hook, mô tả).
"""
import importlib
import math
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from cineweave.animation import paths

FILMS = str(paths.FILMS)
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
CHUNK = 96                                   # mỗi đoạn một tiến trình: Blender hay sập sau ~140 khung


def shot_at(shots, f):
    """(tên cảnh, khung thứ mấy trong cảnh tính từ 0, số khung của cảnh)."""
    for name, a, b in shots:
        if a <= f <= b:
            return name, f - a, b - a + 1
    raise ValueError(f)


# ------------------------------------------------------------------ sân khấu
class Stage:
    """Một cảnh quay trong bối cảnh `set_`: nền có thị sai, tuyết rơi, dấu chân, đạo cụ, nhân vật, và bóng của chúng.

        st = Stage(set_, frames, res, samples, fps)
        for f in frames:
            st.begin(f, (cx, cy, h))              # đặt máy quay; mở khung vẽ; tuyết rơi
            st.footprints(prints)                  # [(khung đặt chân, x, y)]
            st.prop(x, y, lambda pen: ...)         # đạo cụ đứng trên đất, có bóng tiếp đất và bóng đổ
            st.actor(ch, pose, gy)                 # nhân vật (cast.Character), tự lấy ánh sáng theo chỗ đứng
            st.fx / st.props / st.mat              # nét vẽ của khung hiện tại để vẽ thêm hiệu ứng
            st.extra("flash", -1, glow=...)        # lớp riêng của phim, ở độ sâu tuỳ chọn (âm = trước nhân vật)

    Thứ tự lớp từ xa tới gần: tuyết xa, dấu chân, bóng, đạo cụ, hiệu ứng (có quầng sáng), nhân vật, tuyết giữa, tuyết gần."""

    def __init__(self, set_, frames, res=(1080, 1920), samples=8, fps=24, snowfall=True):
        import bpy
        from cineweave.animation.core import gpkit as gk
        self.gk, self.set, self.res, self.fps, self.snowfall = gk, set_, res, fps, snowfall
        frames = list(frames)
        gk.setup_scene(res[0], res[1], fps=fps, frames=(min(frames), max(frames)), frame_width=9.0, bg=set_.bg, samples=samples)
        self.camera = bpy.context.scene.camera
        self.layers = set_.build_background()
        self.mat = gk.material("fill", stroke=None, fill="#ffffff")
        mk = lambda name, depth: gk.layer(gk.gp_object(name, depth=depth), name)
        self._snow_far, self._prints, self._shadows = mk("snow_far", 14), mk("prints", 9.6), mk("shadows", 8)
        self._props = mk("props", 3)
        fx_ob = gk.gp_object("fx", depth=2.5)
        self._fx = gk.layer(fx_ob, "fx")
        gk.glow(fx_ob, color="#ffe9a8", size=0.35, opacity=0.85, samples=8)
        self._actors, self._snow_mid = mk("actors", 0), mk("snow_mid", -2)
        near_ob = gk.gp_object("snow_near", depth=-5)
        self._snow_near = gk.layer(near_ob, "snow_near")
        gk.blur(near_ob, 0.06)
        self._extra = {}

    def begin(self, f, cam):
        gk = self.gk
        cx, cy, h = cam
        self.f, self.cam, self.hw = f, cam, h * self.res[0] / self.res[1] / 2.0
        c = self.camera
        c.data.ortho_scale = h
        c.location = (cx, -50.0, cy)
        c.data.keyframe_insert("ortho_scale", frame=f)
        c.keyframe_insert("location", frame=f)
        for ob, k in self.layers.values():                  # thị sai: lớp xa đi theo máy quay nhiều hơn
            ob.location.x = cx * (1.0 - k)
            ob.keyframe_insert("location", frame=f)
        far, mid, near = (gk.frame(l, f) for l in (self._snow_far, self._snow_mid, self._snow_near))
        if self.snowfall:
            self.set.draw_snow(far, self.mat, f, cam, 0.5, 90, 0.035, 1.3, 5, 0.8, fps=self.fps)
            self.set.draw_snow(mid, self.mat, f, cam, 1.0, 60, 0.055, 1.9, 6, fps=self.fps)
            self.set.draw_snow(near, self.mat, f, cam, 1.5, 16, 0.11, 2.8, 7, 0.9, fps=self.fps)
        self.prints, self.shadows = gk.frame(self._prints, f), gk.frame(self._shadows, f)
        self.props, self.fx, self.actors = gk.frame(self._props, f), gk.frame(self._fx, f), gk.frame(self._actors, f)
        for lay in self._extra.values():                    # lớp riêng của phim: khung trống, để nét của khung trước không lưu lại
            gk.frame(lay, f)

    def extra(self, name, depth, glow=None):
        """Nét vẽ của khung hiện tại trên một lớp riêng của phim; lớp được tạo ở lần gọi đầu."""
        gk = self.gk
        if name not in self._extra:
            ob = gk.gp_object(name, depth=depth)
            if glow:
                gk.glow(ob, **glow)
            self._extra[name] = gk.layer(ob, name)
        return gk.frame(self._extra[name], self.f)

    def visible(self, x, margin=1.5):
        return abs(x - self.cam[0]) < self.hw + margin

    def footprints(self, prints):
        """Dấu chân để lại trên tuyết: chỉ những dấu đã đặt trước khung này."""
        gk = self.gk
        for pf, px_, py_ in prints:
            if pf < self.f and self.visible(px_, 0.5):
                gk.stroke(self.prints, gk.ellipse(px_ + 0.10, py_ - 0.04, 0.30, 0.075, n=16), material=self.mat, cyclic=True,
                          fill_color="#9aaade", fill_opacity=0.8)

    def _cast(self, sil, y0, w, lamp_op, moon_op):
        """Trong quầng đèn chỉ còn bóng của đèn, ngoài quầng chỉ có bóng trăng: không có hai bóng ngược hướng."""
        from cineweave.animation.stage import sets
        if w < 0.98 and moon_op > 0:
            sets.fill_geom(self.shadows, self.set.shadow_on_snow(sil, y0, "moon"), self.mat, "#7f8fcb", moon_op)
        if w > 0.02:
            sets.fill_geom(self.shadows, self.set.shadow_on_snow(sil, y0, "lamp"), self.mat, "#6f7ec4", lamp_op)

    def prop(self, x, y, draw, contact=(-0.05, 0.98, 0.13), light_h=1.4, opacity=0.55, layer=None):
        """Đạo cụ đứng trên đất ở (x, y). draw(pen) vẽ nó quanh gốc toạ độ. contact: (lệch x, bán kính x, bán kính y) của
        bóng tiếp đất. layer: tên một lớp riêng nằm TRƯỚC nhân vật (đạo cụ đứng gần máy quay hơn); mặc định là sau."""
        from cineweave.animation.core import char
        gk = self.gk
        L = self.set.light(x, y + light_h)
        gk.stroke(self.shadows, gk.ellipse(x + contact[0], y - 0.02, contact[1], contact[2], n=28), material=self.mat,
                  cyclic=True, fill_color="#6f7ec4", fill_opacity=0.5)
        d = self.extra(layer, -0.5) if layer else self.props
        pen = char.Pen(d, L, lambda q: np.asarray(q, float) + np.array([x, y]), seed=self.f, boil_amp=0.0015, line=0.02)
        pen.sil = []
        draw(pen)
        self._cast(pen.sil, y, L.w, opacity * L.w, opacity * (1 - L.w) ** 1.5)
        return pen

    def actor(self, ch, p, gy=0.0, extra=None):
        """Nhân vật `ch` ở dáng `p`, đứng trên vạch đất gy. Càng gần cột đèn càng ấm, bóng nằm phía xa đèn; bóng tiếp
        đất nhạt dần khi nhảy. extra(pen) vẽ thêm vật cầm tay bằng cùng cây bút. Ngoài khung thì bỏ qua."""
        gk = self.gk
        if not self.visible(p["x"]):
            return None
        L = self.set.light(p["x"], 2.3 + gy)
        pen = ch.pen(self.actors, L, lambda q: np.asarray(q, float) + np.array([0.0, gy]), seed=self.f)
        pen.sil = []
        ch.draw(pen, p)
        if extra:
            extra(pen)
        k = 1.0 / (1.0 + 0.5 * p["y"])
        gk.stroke(self.shadows, gk.ellipse(p["x"] + 0.05, gy - 0.03, 0.55 * k, 0.085 * k, n=24), material=self.mat, cyclic=True,
                  fill_color="#6f7ec4", fill_opacity=0.40 * k)
        self._cast(pen.sil, gy, L.w, 0.60 * L.w * k, 0.55 * (1 - L.w) ** 1.5 * k)
        return pen


# ------------------------------------------------------------------ render, chữ, dựng phim
def out(film, kind, draft=False):
    d = "_draft" if draft else ""
    return paths.out({"frames": f"{film.NAME}{d}_frames", "mp4": f"{film.NAME}{d}.mp4",
                                      "board_dir": f"{film.NAME}_board", "board": f"{film.NAME}_board.jpg",
                                      "review": f"{film.NAME}_review", "sheet": f"{film.NAME}{d}_sheet"}[kind])


def quality(draft):
    return ((540, 960), 2) if draft else ((1080, 1920), 8)


def frame_path(film, f, draft):
    return os.path.join(out(film, "frames", draft), f"f{f:04d}.png")


def render_range(film, a, b, draft):
    from cineweave.animation.core import gpkit as gk
    res, samples = quality(draft)
    film.build(range(a, b + 1), res, samples)
    os.makedirs(out(film, "frames", draft), exist_ok=True)
    for f in range(a, b + 1):
        gk.render_still(frame_path(film, f, draft), f)


def overlay(film, im, f):
    """Chữ tựa và chữ kết, đặt bằng PIL lên khung đã render. TEXTS: (chữ, khung đầu, khung cuối, vị trí dọc, cỡ chữ,
    vị trí ngang); chữ hiện dần trong 12 khung và mờ dần ở cuối, trừ khi kéo tới hết phim."""
    from PIL import Image, ImageDraw, ImageFont
    ramp = lambda t, a, b: (lambda u: u * u * (3 - 2 * u))(min(max((t - a) / (b - a), 0.0), 1.0))
    for text, a, b, v, size, hx in film.TEXTS:
        if a <= f <= b:
            alpha = ramp(f, a, a + 12) * (1 - ramp(f, b - 12, b) if b < film.END else 1.0)
            w, h = im.size
            font = ImageFont.truetype(FONT_B, int(size * w / 1080))
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
            dr = ImageDraw.Draw(lay)
            o = max(2, int(4 * w / 1080))
            dr.text((w * hx + o, h * v + o), text, fill=(11, 16, 48, int(150 * alpha)), font=font, anchor="mm")
            dr.text((w * hx, h * v), text, fill=(255, 244, 214, int(255 * alpha)), font=font, anchor="mm")
            im = Image.alpha_composite(im.convert("RGBA"), lay)
    return im.convert("RGB")


def encode(film, draft, a=1, b=None):
    from cineweave.animation.core import gpkit as gk
    from PIL import Image
    b = b or film.END
    dst = out(film, "frames", draft) + "_final"
    os.makedirs(dst, exist_ok=True)
    for f in range(a, b + 1):
        overlay(film, Image.open(frame_path(film, f, draft)), f).save(os.path.join(dst, f"f{f:04d}.png"))
    mp4 = gk.encode_frames(dst, out(film, "mp4", draft), film.FPS, a, b)
    if hasattr(film, "audio") and a == 1 and b == film.END:      # nhạc nền: file wav do film.audio() tạo, dài đúng bằng phim
        wav = film.audio(paths.out(f"{film.NAME}.wav"))
        tmp = mp4[:-4] + "_silent.mp4"
        os.replace(mp4, tmp)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-shortest", "-movflags", "+faststart", mp4], check=True)
        os.remove(tmp)
    return mp4


def _self(film, *args):
    return [sys.executable, "-m", "cineweave.animation.film.film", film.NAME] + [str(a) for a in args]


def render(film, draft, a=1, b=None, jobs=2, force=False):
    """Render những đoạn còn thiếu khung (mỗi đoạn CHUNK khung, một tiến trình), `jobs` đoạn chạy song song, rồi dựng mp4."""
    b = b or film.END
    todo = []
    for c0 in range(a, b + 1, CHUNK):
        c1 = min(c0 + CHUNK - 1, b)
        if force:
            todo.append((c0, c1))
            continue
        gaps = [f for f in range(c0, c1 + 1) if not os.path.exists(frame_path(film, f, draft))]
        if gaps:                                   # chạy tiếp từ khung thiếu đầu tiên, không vẽ lại khung đã có
            todo.append((gaps[0], c1))
    run = lambda c: subprocess.run(_self(film, "chunk", c[0], c[1]) + (["--draft"] if draft else []), stdout=subprocess.DEVNULL)
    with ThreadPoolExecutor(max(1, jobs)) as ex:
        list(ex.map(run, todo))
    missing = [f for f in range(a, b + 1) if not os.path.exists(frame_path(film, f, draft))]
    if missing:
        print("thiếu khung:", missing[:20])
        return None
    return encode(film, draft, a, b)


def board(film, force=False):
    """Bảng phân cảnh: mỗi mục của BOARD một khung chính render từ đúng mã phim, kèm lời tả."""
    from PIL import Image, ImageDraw, ImageFont
    bd = out(film, "board_dir")
    os.makedirs(bd, exist_ok=True)
    for f, _, _ in film.BOARD:
        path = os.path.join(bd, f"f{f:04d}.png")
        if force or not os.path.exists(path):
            subprocess.run(_self(film, "still", f, "--to", path), check=True, stdout=subprocess.DEVNULL)
    tw, th, cap, cols = 432, 768, 150, 4
    rows = math.ceil(len(film.BOARD) / cols)
    W, H = cols * (tw + 24) + 24, rows * (th + cap + 24) + 110
    im = Image.new("RGB", (W, H), "#f3ead8")
    dr = ImageDraw.Draw(im)
    big, bold, reg = ImageFont.truetype(FONT_B, 44), ImageFont.truetype(FONT_B, 26), ImageFont.truetype(FONT_R, 23)
    dr.text((W / 2, 52), f"{film.TITLE} · bảng phân cảnh · {film.END / film.FPS:g} giây · 9:16", fill="#3a2030", font=big, anchor="mm")
    for i, (f, title, text) in enumerate(film.BOARD):
        x, y = 24 + (i % cols) * (tw + 24), 110 + (i // cols) * (th + cap + 24)
        fr = overlay(film, Image.open(os.path.join(bd, f"f{f:04d}.png")), f).resize((tw, th), Image.LANCZOS)
        im.paste(fr, (x, y))
        dr.rectangle([x, y, x + tw - 1, y + th - 1], outline="#3a2030", width=2)
        dr.text((x + 4, y + th + 10), title, fill="#3a2030", font=bold)
        dr.multiline_text((x + 4, y + th + 46), text, fill="#4a3a40", font=reg, spacing=6)
    im.save(out(film, "board"), quality=90)
    return out(film, "board")


def sheet(film, draft, step=12):
    """Bảng khung trích từ chính file mp4 (mỗi `step` khung một ảnh, 36 ảnh một tấm), để tự soát trước khi gửi: đây là
    thứ người xem sẽ thấy, không phải khung render lẻ. Trả về danh sách file."""
    mp4 = out(film, "mp4", draft)
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                            "stream=width,height,nb_read_frames:format=duration", "-of", "csv=p=0", mp4],
                           capture_output=True, text=True).stdout.split()
    print("file:", mp4, "|", " ".join(probe), f"| mong đợi {film.END} khung, {film.END / film.FPS:g} giây")
    base = out(film, "sheet", draft)
    for old in [p for p in os.listdir(os.path.dirname(base)) if p.startswith(os.path.basename(base) + "_")]:
        os.remove(os.path.join(os.path.dirname(base), old))
    rows = min(4, math.ceil(math.ceil(film.END / step) / 9))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp4, "-vf", f"select='not(mod(n,{step}))',scale=216:384,tile=9x{rows}",
                    "-vsync", "0", "-q:v", "3", base + "_%d.jpg"], check=True)
    return sorted(os.path.join(os.path.dirname(base), p) for p in os.listdir(os.path.dirname(base))
                  if p.startswith(os.path.basename(base) + "_"))


def check(film):
    """Lỗi tìm được mà không cần render: cảnh không liền nhau, độ dài, chữ và bảng phân cảnh nằm ngoài phim, và các kiểm
    tra riêng của phim (film.check)."""
    errs = []
    if film.SHOTS[0][1] != 1:
        errs.append("cảnh đầu phải bắt đầu ở khung 1")
    for (n0, _, b0), (n1, a1, _) in zip(film.SHOTS, film.SHOTS[1:]):
        if a1 != b0 + 1:
            errs.append(f"cảnh {n1} không nối liền sau {n0}")
    if film.END != film.SHOTS[-1][2]:
        errs.append("END khác khung cuối của cảnh cuối")
    for text, a, b, v, size, hx in film.TEXTS:
        if not (1 <= a < b <= film.END and 0 < v < 1 and 0 < hx < 1):
            errs.append(f"chữ '{text}' nằm ngoài phim hoặc ngoài khung")
    for f, title, _ in film.BOARD:
        if not 1 <= f <= film.END:
            errs.append(f"bảng phân cảnh: khung {f} ({title}) nằm ngoài phim")
    if hasattr(film, "check"):
        errs += list(film.check())
    return errs


def new(name):
    """Tạo một file phim mới từ khung mẫu."""
    if not name.isidentifier() or name in ("film", "film_template", "sets", "props", "cast", "char", "motion", "gpkit"):
        raise SystemExit(f"tên phim không dùng được: {name}")
    dst = os.path.join(FILMS, name + ".py")
    if os.path.exists(dst):
        raise SystemExit(f"đã có {dst}")
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "film_template.py"), encoding="utf-8").read()
    open(dst, "w", encoding="utf-8").write(src.replace('NAME = "film_template"', f'NAME = "{name}"'))
    return dst


POST_LIMITS = {"title": 60, "hook": 80}      # ký tự: tiêu đề không bị cắt trên điện thoại; hook đọc xong trong 2 giây


def post_issues(film):
    """Lỗi của lời đăng: thiếu mục, tiêu đề hoặc hook quá dài, mô tả không nói phim dài bao lâu, thẻ sai dạng."""
    post = getattr(film, "POST", None)
    if not post:
        return ["file phim chưa khai POST = {title, hook, description, tags}"]
    errs = [f"POST thiếu mục {k}" for k in ("title", "hook", "description", "tags") if not post.get(k)]
    for k, n in POST_LIMITS.items():
        if len(post.get(k, "")) > n:
            errs.append(f"POST {k} dài {len(post[k])} ký tự, quá {n}")
    if post.get("hook") and post.get("description") and post["hook"].strip() == post["description"].strip().split("\n")[0]:
        errs.append("POST description lặp lại hook ở dòng đầu")
    tags = post.get("tags") or []
    errs += [f"POST thẻ sai dạng: {t}" for t in tags if not t.startswith("#") or " " in t]
    if not 3 <= len(tags) <= 8:
        errs.append(f"POST cần 3 đến 8 thẻ, đang có {len(tags)}")
    return errs


def post(film):
    """Ghi lời đăng phim ra out/<tên>_post.md kèm khổ hình, số hình/giây và độ dài tính từ file phim."""
    errs = post_issues(film)
    if errs:
        raise SystemExit("\n".join(errs))
    p = film.POST
    secs = film.END / film.FPS
    lines = [f"# {p['title']}", "", "## Hook", p["hook"], "", "## Description", p["description"], "",
             " ".join(p["tags"]), "", "## File",
             f"{film.NAME}.mp4 · 1080x1920 (9:16) · {film.FPS} fps · {secs:.1f} s"
             + (" · loop" if getattr(film, "LOOP", False) else "")]
    path = paths.out(f"{film.NAME}_post.md")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return path


def main(film, argv):
    draft = "--draft" in argv
    opt = lambda key, n=1, default=None: [argv[argv.index(key) + 1 + i] for i in range(n)] if key in argv else default
    cmd = argv[0] if argv else "board"
    if cmd == "still":
        from cineweave.animation.core import gpkit as gk
        f = int(argv[1])
        res, samples = quality(draft)
        film.build([f], res, samples)
        path = (opt("--to") or [paths.out(f"{film.NAME}_still_{f:04d}.png")])[0]
        gk.render_still(path, f)
        print(path)
    elif cmd == "board":
        print(board(film, "--force" in argv))
    elif cmd == "review":
        from cineweave.animation.core import gpkit as gk
        a, b, step = int(argv[1]), int(argv[2]), int(argv[3])
        fs = list(range(a, b + 1, step))
        film.build(fs, (450, 600), 2, tight=True)
        os.makedirs(out(film, "review"), exist_ok=True)
        for f in fs:
            gk.render_still(os.path.join(out(film, "review"), f"f{f:04d}.png"), f)
        print(out(film, "review"))
    elif cmd == "chunk":
        render_range(film, int(argv[1]), int(argv[2]), draft)
    elif cmd == "render":
        a, b = map(int, opt("--range", 2, (1, film.END)))
        print(render(film, draft, a, b, int((opt("--jobs") or [2])[0]), "--force" in argv))
    elif cmd == "encode":
        print(encode(film, draft))
    elif cmd == "sheet":
        print("\n".join(sheet(film, draft, int((opt("--step") or [12])[0]))))
    elif cmd == "post":
        print(post(film))
    elif cmd == "check":
        errs = check(film)
        print("\n".join(errs) if errs else "ok")
        sys.exit(1 if errs else 0)
    elif cmd == "all":
        errs = check(film)
        if errs:
            raise SystemExit("\n".join(errs))
        print(board(film, "--force" in argv))
        mp4 = render(film, draft, jobs=int((opt("--jobs") or [2])[0]), force="--force" in argv)
        if mp4:
            print(mp4)
            print("\n".join(sheet(film, draft)))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.path.insert(0, FILMS)
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    if sys.argv[1] == "new":
        print(new(sys.argv[2]))
    else:
        main(importlib.import_module(sys.argv[1]), sys.argv[2:])
