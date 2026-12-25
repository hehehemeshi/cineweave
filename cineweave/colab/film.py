"""Pictures + the read lines -> one narrated episode, tall (9:16, 1080x1920): the picture in a window above, with a slow camera, falling snow and lamp flicker;
below it, on paper, the line being read, with the name of whoever speaks.

  python film.py <lang> <episode> <voice folder> <out.mp4> [workers]
The voice folder holds <lang>_<page>_<line>.ogg, one file for every line of heard.json. Needs numpy, opencv, Pillow, ffmpeg.
"""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BOOK = Path(__file__).resolve().parent.parent / "runs/pipe-unpaid-loaf-2/book"
W, H, FPS, FADE, SR = 1080, 1920, 24, .6, 44100
PX, PY, PW, PH = 40, 210, 1000, 750  # the window the picture is seen through
TEMPO = {"vi": 1.36, "en": 1.0}  # the teller quicker: 1.07 (about 187 syllables a minute) and 1.22 (213) were found too slow; of two samples the user chose 1.36 (about 238) over 1.5
WARM = "bass=g=3:f=180:w=0.7,equalizer=f=320:t=q:w=1:g=1.5,treble=g=-2.5:f=6000"
SERIF, BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
EPISODES = (("p00", "p09"), ("p10", "p15"), ("p16", "p24"), ("p25", "p31"), ("p32", "p99"))
TITLE = {"vi": "Ổ bánh không trả được  ·  Tập {}", "en": "The Unpaid Loaf  ·  Part {}"}
NAME = {"vi": {"corin": "CORIN", "maud": "MAUD", "sunnifa": "SUNNIFA", "tibb": "ÔNG LÃO TIBB", "girl": "CÔ BÉ", "boy": "CẬU BÉ"},
        "en": {"corin": "CORIN", "maud": "MAUD", "sunnifa": "SUNNIFA", "tibb": "OLD TIBB", "girl": "A GIRL", "boy": "A BOY"}}
INK = {"narrator": (58, 44, 34), "corin": (62, 84, 110), "maud": (140, 78, 40), "sunnifa": (52, 52, 72), "tibb": (96, 80, 52), "girl": (150, 70, 70), "boy": (70, 100, 70)}
PAUSE = {("p07", 3): 1.6}  # after "Nothing."
# page: picture, how much snow falls, where a flame is (x, y, reach) or None, camera shots [(x, y, zoom) from, to], all in the picture's own 1280x704.
# A shot may carry a third part, {...}: "at", the caption of the page (counted from 0) with which the shot begins, so that the picture shows who speaks and
# what is told (shots without it share the page evenly); and "pic", "snow", "flame", when the shot looks at another picture than the page's own, for a page
# whose lines happen in more than one place.
LEAD = .3  # a shot tied to a caption begins this long before it: the cross-fade is half done when the line starts
SHOTS = {
    "p00": ("D_wall", .5, None, [((960, 250, 1.5), (640, 352, 1)), ((640, 352, 1), (645, 380, 1.5))]),  # the framing lead: the Wall and its law
    "p01": ("D_p01", .5, None, [((480, 352, 1), (640, 400, 1.2)), ((645, 470, 1.9), (645, 480, 2.2))]),
    "p02": ("F_p02", .3, None, [((860, 300, 1.1), (560, 300, 1.3))]),
    "p03": ("D_p03", .4, None, [((560, 330, 1.05), (800, 320, 1.15))]),
    "p04": ("F_p04", .3, None, [((810, 352, 1), (640, 380, 1.3)), ((580, 400, 1.6), (600, 420, 1.8))]),
    "p05": ("F_p05", .8, (870, 170, 260), [((560, 352, 1), (780, 330, 1.2))]),
    "p05b": ("D_p05b", .8, (697, 190, 280), [((640, 352, 1), (700, 340, 1.12)), ((660, 250, 1.6), (640, 230, 1.85))]),
    "p06": ("F_p06", .8, (667, 427, 260), [((480, 352, 1.05), (800, 340, 1.3))]),
    "p07": ("F_p07", .8, (667, 427, 260), [((640, 352, 1), (560, 380, 1.4))]),
    "p08": ("F_p08", .8, None, [((470, 330, 1.3), (640, 352, 1))]),
    "p09": ("D_p09", 1, None, [((250, 420, 1.9), (640, 352, 1))]),
    "p10": ("F_p10", .3, None, [((840, 280, 1.2), (560, 290, 1.3))]),
    "p11": ("F_p11", .15, None, [((480, 352, 1.05), (800, 330, 1.2))]),
    "p11b": ("F_p11b", .15, None, [((760, 280, 1.2), (500, 360, 1.25))]),
    "p12": ("F_p12", .15, None, [((480, 352, 1), (810, 300, 1.3))]),
    "p13": ("F_p13", .8, (690, 470, 260), [((640, 352, 1), (640, 440, 1.35))]),
    "p14": ("F_p14", .8, (670, 480, 260), [((470, 400, 1.15), (700, 500, 1.35))]),
    "p15": ("F_p15", .8, (674, 442, 260), [((880, 320, 1.35), (640, 352, 1))]),
    # part 3: the bakehouse (no snow indoors; the oven fire flickers), the thorn hedge, the Wall
    "p16": ("F_p16", 0, (983, 355, 300), [((960, 360, 1.5), (900, 360, 1.3)), ((330, 300, 1.4), (520, 300, 1.15))]),
    "p17": ("F_p17", 0, (981, 363, 300), [((300, 300, 1.25), (640, 300, 1.1)), ((500, 250, 1.5), (520, 260, 1.7))]),
    "p18": ("F_p18", 0, (983, 355, 300), [((460, 300, 1.4), (430, 330, 1.7)), ((520, 420, 1.6), (460, 360, 1.25))]),
    "p19": ("F_p19", 0, (970, 375, 300), [((480, 290, 1.7), (500, 300, 1.5)), ((700, 300, 1.5), (600, 300, 1.2))]),
    "p19b": ("F_p19b", 0, (983, 355, 300), [((340, 300, 1.7), (330, 290, 1.9)), ((600, 400, 1.7), (620, 420, 2.0)), ((400, 352, 1.1), (250, 352, 1.3))]),
    "p20": ("F_p20", .3, None, [((760, 352, 1), (700, 330, 1.2)), ((590, 260, 1.6), (580, 280, 1.9))]),
    "p21": ("F_p21", .3, None, [((800, 270, 1.6), (780, 300, 1.8)), ((720, 300, 1.3), (560, 352, 1))]),
    "p22": ("F_p22", .3, None, [((480, 370, 1.5), (760, 365, 1.45)), ((860, 360, 1.5), (640, 380, 1.4))]),
    "p23": ("F_p23", .5, None, [((660, 380, 1.6), (650, 390, 1.9)), ((330, 400, 1.5), (420, 400, 1.3)), ((500, 400, 1.15), (560, 390, 1.35))]),
    "p24": ("F_p24", .3, None, [((860, 300, 1.4), (760, 340, 1.2)), ((450, 360, 1.5), (440, 352, 1.7)), ((640, 352, 1.15), (640, 352, 1))]),
    # part 4: the field before the Wall (the pot's red light flickers), the cold bakehouse, what Tibb remembers, the red window
    # part 4, every shot tied to its line (the owner found the part full of faults: the picture did not show what was being told)
    "p25": ("F_p25", .3, (740, 500, 140), [
        ((500, 330, 1.15), (700, 352, 1.35), {"pic": "D_shut", "snow": .5, "flame": None}),                 # the law: the Wall shut for ever
        ((640, 352, 1), (560, 370, 1.3), {"at": 3, "pic": "D_street", "snow": .4, "flame": None}),          # the dark village
        ((1076, 270, 2.3), (1090, 220, 2.5), {"at": 5, "pic": "G_p28", "snow": 0, "flame": None}),          # the cracked oven
        ((294, 400, 1.6), (270, 380, 1.75), {"at": 7}),                                                     # Maud before the Wall; the gap and Corin are not yet seen
        ((640, 352, 1.1), (650, 360, 1.6), {"at": 10, "pic": "D_wall", "flame": None}),                     # the gap opens
        ((760, 360, 1.3), (880, 350, 1.8), {"at": 11, "pic": "D_street", "snow": .4, "flame": None}),       # what the people in grey see
        ((640, 380, 1.15), (770, 450, 2), {"at": 13})]),                                                    # Corin comes out alone
    "p26": ("F_p26", .3, (646, 634, 120), [((430, 330, 1.7), (450, 320, 1.9)), ((800, 275, 1.7), (800, 250, 1.85), {"at": 1}), ((600, 330, 1.25), (610, 320, 1.35), {"at": 2}),
            ((660, 519, 1.9), (790, 262, 1.8), {"at": 4}), ((800, 255, 1.85), (800, 240, 2.05), {"at": 5})]),                                               # the pot set down, then the hand on the button
    "p26b": ("G_p26b", .3, (597, 614, 120), [((880, 250, 1.6), (860, 230, 1.8)), ((350, 380, 1.8), (340, 360, 2), {"at": 2}), ((600, 352, 1.05), (610, 322, 1.15), {"at": 3}),
             ((850, 210, 1.95), (845, 200, 2.1), {"at": 4}), ((810, 330, 2.6), (855, 212, 1.95), {"at": 5})]),
    "p27": ("G_p27", .3, (653, 590, 170), [((640, 380, 1.15), (645, 430, 1.42)), ((440, 330, 1.7), (450, 320, 1.8), {"at": 1}), ((640, 380, 1.3), (650, 400, 1.4), {"at": 2}),
            ((860, 400, 1.6), (820, 422, 1.7), {"at": 4}), ((440, 320, 1.8), (480, 380, 1.65), {"at": 6})]),
    "p28": ("G_p28", 0, (524, 446, 120), [
        ((860, 400, 1.7), (850, 380, 1.85), {"pic": "G_p27", "snow": .3, "flame": (653, 590, 170)}),        # the first lines are still out by the Wall
        ((435, 410, 1.6), (445, 385, 1.7), {"at": 1, "pic": "G_p27", "snow": .3, "flame": (653, 590, 170)}),
        ((560, 420, 1.4), (575, 388, 2.3), {"at": 2, "pic": "D_street", "snow": .4, "flame": None}),        # up the lane, one small dark window
        ((520, 330, 1.25), (540, 320, 1.4), {"at": 4}),                                                     # the bakehouse
        ((800, 300, 1.5), (810, 290, 1.55), {"at": 5}),                                                     # Maud and the cold oven behind her arm
        ((560, 310, 1.45), (555, 300, 1.52), {"at": 6}),                                                    # she to Corin
        ((290, 280, 2), (288, 270, 2.12), {"at": 7})]),                                                     # Corin
    "p28b": ("G_p28b", 0, (535, 448, 130), [((640, 352, 1), (600, 345, 1.08)), ((330, 290, 1.5), (310, 240, 1.95), {"at": 1}), ((1000, 330, 1.9), (1010, 320, 2.05), {"at": 4}),
             ((640, 352, 1.02), (640, 340, 1.12), {"at": 5}), ((305, 240, 1.95), (300, 230, 2.05), {"at": 8})]),            # the two together where they answer one another line by line
    "p29": ("F_p29", .4, None, [((470, 400, 1.4), (540, 430, 1.8)), ((600, 470, 2.2), (625, 450, 2.6), {"at": 3}),            # the child alone, till the old man comes into his own telling
            ((860, 250, 1.6), (800, 330, 1.25), {"at": 6}), ((570, 400, 1.75), (620, 410, 2.3), {"at": 7})]),
    "p29b": ("F_p29b", .4, None, [((600, 350, 1.3), (560, 340, 1.7)), ((420, 330, 2), (420, 310, 2.3), {"at": 2}),
             ((310, 238, 1.92), (305, 230, 2.05), {"at": 3, "pic": "G_p28b", "snow": 0, "flame": (535, 448, 130)})]),          # "your mother": the old man who tells it
    "p30": ("F_p30", 0, (805, 460, 200), [((1045, 310, 1.9), (1045, 290, 2.25)),                                           # Maud looks (the small girl is in no picture yet)
            ((750, 318, 1.75), (760, 312, 1.8), {"at": 2}), ((860, 440, 2.6), (850, 432, 2.75), {"at": 3}), ((850, 215, 2.6), (850, 185, 2.75), {"at": 4}), ((1057, 330, 2.1), (1060, 320, 2.2), {"at": 5})]),
    "p31": ("F_p31", .5, (150, 365, 200), [((361, 352, 1.3), (276, 360, 1.7)), ((420, 400, 1.5), (530, 430, 2), {"at": 2}),
            ((900, 440, 1.5), (940, 470, 1.8), {"at": 4, "flame": (1021, 427, 260)}),                                       # hot bread at the door
            ((308, 243, 1.9), (302, 232, 2.05), {"at": 5, "pic": "G_p28b", "snow": 0, "flame": (535, 448, 130)}),            # old Tibb
            ((1040, 330, 2.1), (1030, 310, 2.4), {"at": 6, "pic": "G_p28b", "snow": 0, "flame": None})]),                   # Corin, who eats nothing
    "p31b": ("G_p31b", 0, (775, 425, 200), [((755, 425, 2.7), (795, 312, 1.85)), ((960, 325, 1.7), (975, 310, 1.8), {"at": 1})]),
    # part 5 (p32b, p34, p35, p37, p40 wait for their mends)
    "p32": ("F_p32", .3, (413, 495, 110), [((680, 410, 1.6), (640, 400, 1.25)), ((413, 470, 1.8), (600, 380, 1.3))]),
    "p32b": ("F_p32b", .3, None, [((653, 400, 1.7), (740, 330, 1.5)), ((720, 420, 1.9), (520, 440, 1.6)), ((500, 430, 1.4), (560, 400, 1.15))]),
    "p33": ("F_p33", .2, None, [((640, 352, 1.05), (560, 400, 1.4)), ((613, 500, 1.9), (840, 300, 1.6)), ((527, 320, 1.9), (530, 340, 1.5))]),
    "p34": ("F_p34", .2, None, [((640, 352, 1), (680, 300, 1.4)), ((680, 220, 2), (700, 200, 1.7)), ((760, 220, 1.6), (900, 300, 1.25))]),
    "p35": ("F_p35", .2, None, [((900, 320, 1.3), (700, 260, 1.5)), ((705, 260, 2.2), (690, 230, 1.8)), ((760, 200, 1.9), (700, 300, 1.2))]),
    "p36": ("F_p36", .2, (657, 338, 90), [((707, 200, 1.5), (760, 300, 1.2)), ((660, 336, 2.1), (790, 300, 1.35))]),
    "p37": ("F_p37", .5, (660, 427, 240), [((300, 330, 1.2), (560, 352, 1.05)), ((850, 260, 1.8), (880, 300, 1.5)), ((890, 520, 2.2), (960, 380, 1.6)), ((760, 400, 2.1), (800, 360, 1.6))]),
    "p38": ("F_p38", .8, (667, 427, 260), [((330, 400, 1.2), (533, 420, 1.8)), ((740, 440, 2), (700, 360, 1.4))]),
    "p39": ("F_p39", .8, (673, 416, 260), [((853, 280, 1.7), (760, 330, 1.3)), ((467, 420, 2.1), (480, 410, 1.8)), ((640, 352, 1.2), (640, 352, 1))]),
    "p40": ("F_p40", .2, None, [((1000, 360, 1.3), (760, 400, 1.5)), ((560, 300, 2.1), (540, 260, 1.8)), ((720, 380, 1.7), (900, 370, 1.4))]),
    "p41": ("F_p41", .2, None, [((640, 352, 1), (690, 300, 1.4)), ((667, 345, 2.1), (687, 230, 1.7))]),
    "p42": ("F_p42", 0, None, [((400, 560, 1.5), (640, 400, 1.1)), ((900, 430, 1.4), (700, 300, 1.7))]),
}


def pieces(text, most=105):
    """A line cut for reading along: at the ends of sentences, a long sentence at its commas. No word is changed."""
    out = []
    for s in re.split(r"(?<=[.?!…])\s+", text.strip()):
        while len(s) > most:
            cuts = [m.end() for m in re.finditer(r"[,;:] ", s) if m.end() <= most]
            k = cuts[-1] if cuts else s.rfind(" ", 0, most) + 1
            out.append(s[:k].strip()); s = s[k:]
        if out and len(out[-1]) + 1 + len(s) <= most and out[-1][-1] in ".?!…": out[-1] += " " + s
        else: out.append(s)
    return out


def sound(f):
    a = np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, "float32")
    ix = np.where(np.abs(a) > .006)[0]; a = a[max(0, ix[0] - int(.03 * SR)):ix[-1] + int(.08 * SR)]
    return a * (.08 / max(1e-4, np.sqrt((a ** 2).mean())))


def voice(lang, ep, folder):
    """One sound track, and for every page its start, end and what is read when: (from, to, who, words)."""
    heard = json.loads((BOOK / "heard.json").read_text(encoding="utf-8")); tempo = TEMPO[lang]; a0, a1 = EPISODES[ep - 1]
    track, pages, at = [np.zeros(int(.8 * SR), "float32")], [], int(.8 * SR)
    for p in (p for p in heard if a0 <= p[:3] <= a1):
        start, caps = (0 if not pages else at), []
        for i, x in enumerate(heard[p]):
            both = [sound(f"{folder}/{lang}_{p}_{i:02}{'.' + w if '+' in x['who'] else ''}.ogg") for w in x["who"].split("+")]  # two who speak together are laid one over the other
            a = sum(np.pad(b, (0, max(map(len, both)) - len(b))) for b in both) / len(both) ** .5
            last = i == len(heard[p]) - 1; turn = not last and heard[p][i + 1]["who"] != x["who"]
            z = np.zeros(int(PAUSE.get((p, i), .95 if last else .42 if turn else .3) * tempo * SR), "float32"); track += [a, z]
            cut = pieces(x[lang]); n = sum(map(len, cut)); t = at
            for k, c in enumerate(cut):
                d = len(a) * len(c) / n; caps.append((t / SR / tempo, (t + d + (min(len(z), int(.35 * SR)) if k == len(cut) - 1 else 0)) / SR / tempo, x["who"], c)); t += d
            at += len(a) + len(z)
        pages.append({"id": p, "start": start / SR / tempo, "end": at / SR / tempo, "caps": caps})
    return np.concatenate(track), pages


def paper(seed=1):
    r = np.random.default_rng(seed); n = r.normal(0, 1, (H // 4, W // 4)).astype("float32")
    n = np.asarray(Image.fromarray(((n - n.min()) / (n.max() - n.min()) * 255).astype("uint8")).resize((W, H), 3).filter(ImageFilter.GaussianBlur(3))).astype("float32") / 255 - .5
    y, x = np.mgrid[0:H, 0:W].astype("float32"); v = 1 - .16 * (((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
    return Image.fromarray(np.clip((np.float32([246, 238, 222]) + n[..., None] * 16) * v[..., None], 0, 255).astype("uint8"))


def sheet(title):
    """The page without its picture and words (BGR), and how much of the picture shows through the window."""
    im = paper(); d = ImageDraw.Draw(im); d.text((W / 2, 118), title, (120, 98, 76), ImageFont.truetype(SERIF, 30), anchor="mm"); d.line((W / 2 - 60, 150, W / 2 + 60, 150), (170, 148, 120), 2)
    sh = Image.new("L", (W, H), 0); ImageDraw.Draw(sh).rounded_rectangle((PX + 6, PY + 12, PX + PW + 6, PY + PH + 12), 26, 120)
    im.paste(Image.new("RGB", (W, H), (60, 44, 30)), (0, 0), sh.filter(ImageFilter.GaussianBlur(16)))
    ImageDraw.Draw(im).rounded_rectangle((PX - 2, PY - 2, PX + PW + 1, PY + PH + 1), 28, fill=(92, 70, 50))
    m = Image.new("L", (PW, PH), 0); ImageDraw.Draw(m).rounded_rectangle((1, 1, PW - 2, PH - 2), 25, 255)
    return np.asarray(im)[..., ::-1].astype("float32"), np.asarray(m.filter(ImageFilter.GaussianBlur(.7))).astype("float32")[..., None] / 255


def words(who, text, lang):
    """The words of one caption on the lower half: where they sit (y0, y1), their ink (BGR) and its strength."""
    im = Image.new("L", (W, 640), 0); d = ImageDraw.Draw(im); y = 40
    if who != "narrator": d.text((W / 2, y), "  ".join("  &  ".join(NAME[lang][w] for w in who.split("+"))), 255, ImageFont.truetype(BOLD, 30), anchor="mm"); y += 66
    size, gap = (54, 80) if len(text) < 70 else (48, 72) if len(text) < 110 else (44, 66)
    f = ImageFont.truetype(SERIF, size); lines = [""]
    for w in text.split():
        t = (lines[-1] + " " + w).strip()
        if f.getlength(t) > 900 and lines[-1]: lines.append(w)
        else: lines[-1] = t
    for k, t in enumerate(lines): d.text((W / 2, y + gap * k), t, 255, f, anchor="ma")
    return 1020, 1660, np.float32(INK.get(who, INK["narrator"])[::-1]), np.asarray(im).astype("float32")[..., None] / 255


def snow(seed):
    r = np.random.default_rng(seed); layers = []
    for n, size, soft in ((120, 1.2, 1.2), (50, 2.2, 1.8), (16, 3.6, 3)):
        a = np.zeros((PH, PW), "uint8")
        for x, y in zip(r.integers(0, PW, n), r.integers(0, PH, n)): cv2.circle(a, (int(x), int(y)), round(size), 255, -1, cv2.LINE_AA)
        layers.append(cv2.GaussianBlur(a, (0, 0), soft).astype("float32") / 255 * (.9 if size < 3 else .6))
    return layers


def page(job):
    pg, out, n0, n1, lang, title = job; name, amount, flame, shots = SHOTS[pg["id"]]
    opt = [{"pic": name, "snow": amount, "flame": flame, **(s[2] if len(s) > 2 else {})} for s in shots]
    bases = {n: cv2.resize(cv2.imread(str(next((BOOK / "look").glob(n + ".*")))), None, fx=1.5, fy=1.5, interpolation=cv2.INTER_LANCZOS4) for n in {o["pic"] for o in opt}}
    fly = snow(len(pg["id"]) + n0); T = (n1 - n0) / FPS; back, hole = sheet(title); ends = [c[1] - pg["start"] for c in pg["caps"][:-1]]
    cuts = [0] + [max(0, pg["caps"][o["at"]][0] - pg["start"] - LEAD) if "at" in o else min(ends, key=lambda t: abs(t - T * k / len(shots))) for k, o in enumerate(opt) if k] + [T]
    assert all(a < b for a, b in zip(cuts, cuts[1:])), (pg["id"], cuts)
    YY, XX = np.mgrid[0:PH, 0:PW].astype("float32")
    def look(k, t):
        (x0, y0, z0), (x1, y1, z1) = shots[k][:2]; base, flame = bases[opt[k]["pic"]], opt[k]["flame"]; bh, bw = base.shape[:2]; u = np.clip((t - cuts[k]) / (cuts[k + 1] - cuts[k]), 0, 1); u = u * u * (3 - 2 * u) * .5 + u * .5
        h = bh / (z0 + (z1 - z0) * u); w = h * PW / PH
        x = np.clip((x0 + (x1 - x0) * u) * 1.5, w / 2, bw - w / 2); y = np.clip((y0 + (y1 - y0) * u) * 1.5, h / 2, bh - h / 2); s = PW / w
        M = np.float32([[s, 0, PW / 2 - x * s], [0, s, PH / 2 - y * s]]); im = cv2.warpAffine(base, M, (PW, PH), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype("float32")
        if flame:
            fx, fy, r = flame; q = .05 * np.sin(t * 7.1) + .035 * np.sin(t * 11.7 + 1) + .02 * np.sin(t * 23)
            cx, cy = fx * 1.5 * s + M[0, 2], fy * 1.5 * s + M[1, 2]
            g = np.exp(-(((XX - cx) ** 2 + (YY - cy) ** 2) / (2 * (r * 1.5 * s * .6) ** 2)))[..., None]; im *= 1 + g * q * np.float32([.8, 1, 1.15])
        return im
    caps = [(a, b, words(who, t, lang)) for a, b, who, t in pg["caps"]]
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for n in range(n0, n1):
        t = (n - n0) / FPS; k = max(i for i in range(len(shots)) if t >= cuts[i]); im = look(k, t)
        if k and t - cuts[k] < FADE: u = (t - cuts[k]) / FADE; im = im * u + look(k - 1, cuts[k]) * (1 - u)
        for v, a in zip((26, 48, 86), fly):
            dy = int(v * n / FPS) % PH; dx = int(v * .25 * n / FPS + 14 * np.sin(n / FPS * .5 + v)) % PW
            im += (np.roll(a, (dy, dx), (0, 1))[..., None] * opt[k]["snow"] * .75) * (255 - im)
        e = min(1, (t + .02) / .5, (T - t) / .5); fr = back.copy(); win = fr[PY:PY + PH, PX:PX + PW]; win[:] = win * (1 - hole * e) + im * hole * e
        s = n / FPS
        for a, b, (y0, y1, ink, alpha) in caps:
            q = min(1, (s - a + .2) / .2, (b - s) / .2)
            if q > 0: fr[y0:y1] = fr[y0:y1] * (1 - alpha * q) + ink * alpha * q
        ff.stdin.write(np.clip(fr, 0, 255).astype("uint8").tobytes())
    ff.stdin.close(); assert ff.wait() == 0
    return out


if __name__ == "__main__":
    lang, ep, folder, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]; cv2.setNumThreads(1)
    a, pages = voice(lang, ep, folder); tmp = tempfile.mkdtemp(); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", f"{tmp}/a.wav"], input=a.tobytes(), check=True)
    jobs = [(p, f"{tmp}/{p['id']}.mp4", round(p["start"] * FPS), round(p["end"] * FPS), lang, TITLE[lang].format(ep)) for p in pages]
    with ProcessPoolExecutor(int(sys.argv[5]) if len(sys.argv) > 5 else 3) as ex: files = list(ex.map(page, jobs))
    Path(f"{tmp}/l.txt").write_text("".join(f"file '{f}'\n" for f in files))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{tmp}/l.txt", "-i", f"{tmp}/a.wav", "-c:v", "copy", "-af", f"atempo={TEMPO[lang]},{WARM},loudnorm=I=-16:TP=-1.5", "-ar", "44100", "-c:a", "aac", "-b:a", "160k",
                    "-movflags", "+faststart", "-shortest", out], check=True)
    print(out, round(pages[-1]["end"]), "s", round(os.path.getsize(out) / 1e6, 1), "MB")
