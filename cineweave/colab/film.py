"""Pictures + the spoken lines -> one narrated episode: slow camera, falling snow, lamp flicker, words to read along.

  python film.py <lang> <episode> <voice folder> <out.mp4> [workers]
The voice folder holds <lang>_<page>_<line>_<part>.wav and seg.py (how a line is cut into parts). Needs numpy, opencv, Pillow, soundfile, ffmpeg.
"""
import glob, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import cv2, numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont

BOOK = Path(__file__).resolve().parent.parent / "runs/pipe-unpaid-loaf-2/book"
W, H, FPS, FADE = 1280, 720, 24, .6
TEMPO = {"vi": .88, "en": 1.0}
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
# page: picture, how much snow falls, where a flame is (x, y, reach) or None, camera shots [(x, y, zoom) from, to]
SHOTS = {
    "p01": ("D_p01", .5, None, [((640, 352, 1), (645, 400, 1.18)), ((645, 470, 2.0), (645, 480, 2.3))]),
    "p02": ("T_p02", .3, None, [((640, 352, 1), (560, 352, 1.12)), ((420, 270, 1.6), (400, 290, 1.8))]),
    "p03": ("D_p03", .4, None, [((640, 352, 1), (680, 330, 1.15)), ((860, 250, 1.7), (870, 240, 1.9))]),
    "p04": ("T_p04", .3, None, [((640, 352, 1), (740, 352, 1.15)), ((860, 300, 1.35), (850, 290, 1.55))]),
    "p05": ("D_p05", .8, (870, 170, 260), [((560, 352, 1), (760, 330, 1.25))]),
    "p05b": ("D_p05b", .8, (697, 190, 280), [((640, 352, 1), (680, 340, 1.12)), ((640, 230, 1.7), (600, 220, 1.95))]),
    "p06": ("C_p06_3", .8, (665, 420, 260), [((500, 352, 1.05), (640, 352, 1)), ((900, 300, 1.55), (930, 290, 1.75))]),
    "p07": ("D_p07", .8, (665, 420, 260), [((640, 352, 1), (600, 330, 1.3))]),
    "p08": ("D_p08", .8, None, [((640, 352, 1), (680, 370, 1.12)), ((400, 260, 1.6), (380, 230, 1.9))]),
    "p09": ("D_p09", 1, None, [((250, 420, 1.9), (640, 352, 1))]),
}


def parts(line, seg):
    """The caption of each spoken part, with its quotation marks still on."""
    out, i = [], 0
    for s in seg(line):
        need = re.sub(r"\s", "", s); n = 0; a = i
        while n < len(need):
            if line[i] == need[n]: n += 1
            i += 1
        while i < len(line) and line[i] in '”"’': i += 1  # a closing mark touches its sentence, an opening one comes after a space
        out.append(line[a:i].strip())
    return out


def voice(lang, ep, folder):
    """One sound track, and for every page its start, end and captions."""
    sys.path.insert(0, str(folder)); from seg import seg
    tempo = TEMPO[lang]; track, pages, at, sr = [], [], 0, None
    for p in (p for p in json.loads((BOOK / "pages.json").read_text(encoding="utf-8"))["pages"] if p["episode"] == ep):
        start, caps = at, []
        for i, line in enumerate(p[lang]):
            files = sorted(glob.glob(f"{folder}/{lang}_{p['id']}_{i:02}_??.wav")); texts = parts(line, seg)
            assert len(files) == len(texts), (p["id"], i)
            for m, f in enumerate(files):
                a, sr = sf.read(f, dtype="float32"); a = a if a.ndim == 1 else a.mean(1)
                ix = np.where(np.abs(a) > .008)[0]; a = a[max(0, ix[0] - int(.03 * sr)):ix[-1] + int(.1 * sr)]
                a = a * (.08 / max(1e-4, np.sqrt((a ** 2).mean()))); last = m == len(files) - 1
                gap = 1.3 if last and i == len(p[lang]) - 1 else 2 if p["id"] == "p07" and i == 2 and last else .45
                z = np.zeros(int(gap * tempo * sr), "float32"); track += [a, z]
                caps.append((at / sr / tempo, (at + len(a) + min(len(z), int(.4 * sr))) / sr / tempo, texts[m])); at += len(a) + len(z)
        pages.append({"id": p["id"], "start": start / sr / tempo, "end": at / sr / tempo, "caps": caps})
    return np.concatenate(track), sr, pages


def snow(seed):
    r = np.random.default_rng(seed); layers = []
    for n, size, soft in ((170, 1.2, 1.2), (70, 2.2, 1.8), (22, 3.6, 3)):
        a = np.zeros((H, W), "uint8")
        for x, y in zip(r.integers(0, W, n), r.integers(0, H, n)): cv2.circle(a, (int(x), int(y)), round(size), 255, -1, cv2.LINE_AA)
        layers.append(cv2.GaussianBlur(a, (0, 0), soft).astype("float32") / 255 * (.9 if size < 3 else .6))
    return layers


def caption(text):
    """Words on a soft dark band at the foot of the picture: colour and alpha."""
    f = ImageFont.truetype(FONT, 27); words, lines = text.split(), [""]
    for w in words:
        t = (lines[-1] + " " + w).strip()
        if f.getlength(t) > W - 200: lines.append(w)
        else: lines[-1] = t
    h = 40 * len(lines) + 56; im = Image.new("L", (W, H)); d = ImageDraw.Draw(im)
    for k, t in enumerate(lines): d.text((W / 2, H - h + 40 + 40 * k), t, 255, f, anchor="ma")
    a = np.asarray(im).astype("float32")[..., None] / 255
    y = np.clip((np.arange(H) - (H - h)) / 40, 0, 1)[:, None, None] * .62
    return a, y.astype("float32")


def page(job):
    pg, out, n0, n1 = job; name, amount, flame, shots = SHOTS[pg["id"]]
    base = cv2.imread(str(BOOK / "look" / f"{name}.jpg")); base = cv2.resize(base, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_LANCZOS4)
    bh, bw = base.shape[:2]; fly = snow(len(pg["id"]) + n0); T = (n1 - n0) / FPS
    cuts = [0] + [min((c[1] - pg["start"] for c in pg["caps"][:-1]), key=lambda t: abs(t - T * k / len(shots))) for k in range(1, len(shots))] + [T]
    def look(k, t):
        (x0, y0, z0), (x1, y1, z1) = shots[k]; u = np.clip((t - cuts[k]) / (cuts[k + 1] - cuts[k]), 0, 1); u = u * u * (3 - 2 * u) * .5 + u * .5
        z = z0 + (z1 - z0) * u; w = bw / z; h = w * H / W
        if h > bh: h = bh; w = h * W / H
        x = np.clip((x0 + (x1 - x0) * u) * 1.5, w / 2, bw - w / 2); y = np.clip((y0 + (y1 - y0) * u) * 1.5, h / 2, bh - h / 2); s = W / w
        M = np.float32([[s, 0, W / 2 - x * s], [0, s, H / 2 - y * s]]); im = cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype("float32")
        if flame:
            fx, fy, r = flame; q = .05 * np.sin(t * 7.1) + .035 * np.sin(t * 11.7 + 1) + .02 * np.sin(t * 23)
            cx, cy = fx * 1.5 * s + M[0, 2], fy * 1.5 * s + M[1, 2]
            g = np.exp(-(((XX - cx) ** 2 + (YY - cy) ** 2) / (2 * (r * 1.5 * s * .6) ** 2)))[..., None]; im *= 1 + g * q * np.float32([.8, 1, 1.15])
        return im
    YY, XX = np.mgrid[0:H, 0:W].astype("float32"); caps = [(a, b, caption(t)) for a, b, t in pg["caps"]]
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-threads", "1", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for n in range(n0, n1):
        t = (n - n0) / FPS; k = max(i for i in range(len(shots)) if t >= cuts[i]); im = look(k, t)
        if k and t - cuts[k] < FADE: u = (t - cuts[k]) / FADE; im = im * u + look(k - 1, cuts[k]) * (1 - u)
        for v, a in zip((26, 48, 86), fly):
            M = np.float32([[1, 0, 0], [0, 1, 0]]); dy = int(v * n / FPS) % H; dx = int(v * .25 * n / FPS + 14 * np.sin(n / FPS * .5 + v)) % W
            im += (np.roll(a, (dy, dx), (0, 1))[..., None] * amount * .75) * (255 - im)
        im *= min(1, (t + .02) / .5, (T - t) / .5)
        s = n / FPS
        for a, b, (ink, band) in caps:
            e = min(1, (s - a + .25) / .25, (b - s) / .25)
            if e > 0: im = im * (1 - band * e); im = im * (1 - ink * e) + np.float32([214, 236, 250]) * ink * e
        ff.stdin.write(np.clip(im, 0, 255).astype("uint8").tobytes())
    ff.stdin.close(); assert ff.wait() == 0
    return out


if __name__ == "__main__":
    lang, ep, folder, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]; cv2.setNumThreads(1)
    a, sr, pages = voice(lang, ep, folder); tmp = tempfile.mkdtemp(); sf.write(f"{tmp}/a.wav", a, sr)
    jobs = [(p, f"{tmp}/{p['id']}.mp4", round(p["start"] * FPS), round(p["end"] * FPS)) for p in pages]
    with ProcessPoolExecutor(int(sys.argv[5]) if len(sys.argv) > 5 else 3) as ex: files = list(ex.map(page, jobs))
    Path(f"{tmp}/l.txt").write_text("".join(f"file '{f}'\n" for f in files))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{tmp}/l.txt", "-i", f"{tmp}/a.wav", "-c:v", "copy", "-af", f"atempo={TEMPO[lang]},loudnorm=I=-18:TP=-2", "-ar", "44100", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out], check=True)
    print(out, round(pages[-1]["end"]), "s", round(os.path.getsize(out) / 1e6, 1), "MB")
