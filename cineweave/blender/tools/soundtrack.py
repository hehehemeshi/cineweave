"""Nhạc nền và tiếng động cho phim truyện tranh: dựng cả đường tiếng rồi thay vào phim, không động tới hình.

    python tools/soundtrack.py s1-1 [phim.mp4]          # sửa tại chỗ samples/s1-1_truyen-tranh.mp4

Giọng đọc luôn lấy lại từ audio/<cảnh>-{intro,film,outro}.wav nên chạy bao nhiêu lần cũng không trộn chồng. Chạy sau tools/join_intro.py.
Bảng CUES: thời gian tính bằng giây trong phần phim chính (sau đoạn tóm tắt). Nhạc: tools/score.py; tiếng động: assets/sounds (bản thu CC0) và tools/sfx.py (tổng hợp)."""
import json
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.ndimage import maximum_filter1d
from scipy.signal import butter, fftconvolve, resample_poly, sosfiltfilt

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "tools"))
import score  # noqa: E402
import sfx  # noqa: E402

SR = 48000
VOICE = -17.5                                                              # độ to từng câu thoại (dB RMS)
MUSIC = -26.5                                                              # độ to của nhạc khi không ai nói (dB RMS)
DUCK, DUCK_AMB, HOLE = -8.0, -5.0, -7.0                                               # khi có người nói: nhạc và tiếng động lùi xuống

# nhac: (từ, đến, tâm trạng, thêm dB) | nen: (từ, đến, tiếng nền, dB) | tieng: (lúc, tiếng, dB)
CUES = {
    "s1-1": dict(
        ket="ket_buon", vang=[(119, 144)],
        nhac=[(0, 12, "am", 0), (12.4, 39, "buon", 0), (39, 59, "dieu", 1), (59, 87.5, "buon", -1), (88, 102, "ke", 0), (102, 118.6, "lo", 0), (119, 144, "dem", 1)],
        nen=[(0, 88, "nen_suoi", -13), (0, 88, "nen_chim", -13), (0, 119, "nen_gio", -21), (88, 102, "nen_suoi", -20), (88, 102, "nen_chim", -15), (102, 119, "nen_suoi", -15), (102, 119, "nen_chim_chieu", -14),
             (108, 119, "nen_de2", -20), (10.6, 14.2, "nen_buoc_co", -10), (20.7, 27, "nen_buoc_co", -10), (10.1, 12.5, "nen_cho_tho", -12), (102.1, 107.5, "nen_buoc_co", -10), (112.5, 118.8, "nen_doan_ngua", -21),
             (119, 144, "nen_lua", -12), (119.3, 125.6, "nen_buoc_da", -13)],
        tieng=[(16.0, "ho", -11), (25.0, "ho", -14), (39.6, "chuong_gio", -9), (40.4, "rot", -7), (49.4, "vut", -16), (52.2, "be_cuoi", -13), (88.8, "got", -9), (91.4, "got2", -10), (94.0, "got", -11), (96.4, "got2", -10),
               (98.6, "got", -9), (101.0, "got2", -9), (118.6, "cua_ket", -11)]),
    "s1-2": dict(
        ket="ket_buon", vang=[(8, 34), (116, 125)],
        nhac=[(0, 18.4, "dem", 1), (19, 34, "lo", 0), (34.3, 62, "doa", 0), (62, 93, "lo", 0), (93, 102.4, "doa", 1), (102.4, 111.7, "danh", 3), (114, 125, "buon", 0), (125, 136.2, "quan", 0), (136.2, 148, "buon", 1)],
        nen=[(0, 8, "nen_gio_hu", -12), (0, 8, "nen_de2", -18), (0, 8, "nen_suoi", -19), (8, 34, "nen_lua", -11), (8, 34, "nen_gio_hu", -23), (34, 116, "nen_duoc", -14), (34, 116, "nen_gio_hu", -17),
             (42, 46.2, "nen_doan_ngua", -17), (116, 125, "nen_lua", -11), (120.8, 125, "nen_buoc_da", -11), (125, 137, "nen_doan_ngua", -10), (125, 140, "nen_duoc", -18), (125, 148, "nen_gio_hu", -13), (138, 148, "nen_de2", -18)],
        tieng=[(3.8, "cu", -13), (17.9, "go_cua_gap", -4), (20.8, "sua", -9), (22.1, "go_cua_gap", -6), (28.4, "rut_guom", -8), (33.2, "cua_ket", -8), (35.8, "ngua_tho", -13), (61.9, "ngua_hi2", -13), (92.6, "gu", -8), (98.0, "gu2", -7),
               (103.0, "vut", -5), (103.6, "vut2", -5), (104.15, "choang", -4), (104.75, "nga", -5), (104.9, "sua2", -6), (105.4, "gu2", -5), (106.9, "dam", -3), (107.1, "re", -5), (107.3, "nga2", -6), (110.5, "vut", -4), (111.2, "dam", -2),
               (111.5, "nga", -3), (118.6, "dat_chen", -9), (124.4, "cua_ket", -12), (125.4, "ngua_hi", -12), (142.4, "cu", -14), (145.4, "re2", -14)]),
    "s2-1": dict(
        ket="ket_buon", vang=[(17, 31), (75, 82)],
        nhac=[(0, 31, "buon", 0), (31, 48, "ke", 0), (48, 63, "yen", 0), (63, 75, "lo", 0), (75, 93, "quan", 0), (93, 101, "dem", 2)],
        nen=[(0, 17, "nen_gio", -13), (0, 17, "nen_suoi", -21), (17, 31, "nen_gio_hu", -14), (31, 75, "nen_gio", -15), (41, 75, "nen_suoi", -20), (41.1, 43.5, "nen_buoc_suong", -9), (8.0, 10.8, "nen_cho_tho", -12), (75, 82, "nen_dan_bo", -15),
             (78.6, 82, "nen_buoc_da", -12), (82, 93, "nen_buoc_suong", -9), (82, 93, "nen_chim", -14), (82, 93, "nen_gio", -18), (93, 101, "nen_suoi", -11), (93, 101, "nen_chim", -13)],
        tieng=[(4.3, "ga_gay", -14), (6.1, "re", -9), (11.0, "vai", -13), (20.4, "re2", -13), (31.3, "got", -8), (32.9, "got2", -8), (45.2, "qua", -13), (59.0, "sua", -13)]
        + [(63.7 + 0.42 * k, "scratch", -13) for k in range(6)] + [(72.3 + 0.36 * k, "scratch", -13) for k in range(5)] + [(77.3, "chat", -7)]),
    "s2-2": dict(
        ket="ket_buon", vang=[(8, 175)],
        nhac=[(0, 8.4, "quan", 0), (8.6, 33, "buon", 0), (33, 52, "lo", 0), (52, 61, "dem", 1), (61, 77, "yen", 0), (77, 103.4, "lo", 0), (103.4, 117, "buon", 0), (117, 135, "dem", 1), (135, 163.4, "doa", 0), (164, 175, "lo", 1)],
        nen=[(0, 7, "nen_doan_ngua", -8), (0, 8, "nen_gio", -14), (8, 167, "nen_than", -14), (8, 167, "nen_gio_hu", -25), (19.6, 24.6, "nen_buoc_da", -9), (163.2, 166.6, "nen_buoc_da", -11), (167, 175, "nen_duoc", -15), (172, 175, "nen_buoc_bac", -7)],
        tieng=[(0.2, "ngua_hi", -13), (5.4, "qua", -14), (6.4, "cua_nang", -7), (17.4, "ho", -11), (24.0, "vai", -14), (47.0, "ho2", -12), (60.8, "cua_ket", -9), (63.6, "dat_chen", -10), (74.4, "dat_chen", -8), (75.4, "ho", -13), (113.0, "cua_go", -9), (129.6, "cu", -16),
               (134.6, "cua_ket", -10), (166.0, "cua_nang", -5)]),
    "s2-3": dict(
        ket="ket_buon", vang=[(35, 168)],
        nhac=[(0, 20, "dem", 1), (20, 43, "lo", 0), (47, 63.6, "yen", 0), (64, 87, "lo", -1), (87, 100, "buon", 0), (105.7, 122.4, "danh", 0), (122.6, 138.6, "buon", 0), (139, 151, "doa", 0), (151, 168, "buon", 1)],
        nen=[(0, 7, "nen_gio_hu", -13), (7, 20, "nen_de", -17), (7, 20, "nen_gio", -17), (16, 20, "nen_cho_tho", -13), (20, 35, "nen_duoc", -17), (20, 35, "nen_gio_hu", -19), (30.2, 35, "nen_buoc_da", -11), (35, 43, "nen_buoc_bac", -6), (35, 43, "nen_duoc", -14),
             (43, 100, "nen_than", -14), (100, 102.8, "nen_buoc_bac", -6), (102.8, 151, "nen_than", -16), (109, 113, "nen_buoc_da", -4), (109.4, 113.4, "nen_buoc_da", -5), (112, 151, "nen_duoc", -17), (126.4, 131, "nen_buoc_da", -10), (151, 168, "nen_duoc", -16)],
        tieng=[(0.0, "chuong", -11), (8.0, "cu", -12), (20.2, "go_cua", -8), (21.8, "khoa", -10), (27.0, "cua_ket", -9), (43.0, "cua_ket2", -13), (47.0, "vai", -12), (102.8, "hoang", -7), (106.25, "cupfall", -4), (107.4, "hoang2", -11), (109.0, "cua_nang", -5),
               (111.0, "rut_guom", -9), (124.9, "chat", -7), (125.3, "xich_roi", -13), (150.9, "xich", -7), (154.6, "xich2", -7), (156.0, "xich_roi", -8), (156.5, "cua_nang", -3), (157.6, "khoa", -9), (160.6, "cua_go", -9)]),
    "s3-1": dict(
        ket="ket_buon", vang=[(0, 16), (23, 137)],
        nhac=[(0, 15.8, "lo", 0), (16, 27.6, "buon", 0), (28, 46, "lo", 0), (46, 66.6, "quan", -1), (68.6, 87, "doa", 0), (87, 106.8, "lo", 0), (107, 127, "dem", 1), (127, 137, "lo", 0)],
        nen=[(0, 16, "nen_than", -13), (16, 19.1, "nen_gio_hu", -9), (16, 19.1, "nen_giay_kho", -6), (19.1, 23.3, "nen_gio", -14), (23.3, 127, "nen_than", -14), (23.3, 127, "nen_gio_hu", -25), (12.4, 15.8, "nen_buoc_da", -13), (59.4, 65, "nen_buoc_da", -7), (103.4, 107, "nen_buoc_da", -10),
             (127, 137, "nen_than", -18), (127, 137, "nen_chim", -17)],
        tieng=[(0.0, "chuong", -16), (6.0, "cua_ket", -11), (17.4, "qua", -12), (19.1, "hu", -7), (33.0, "ngua_hi", -15), (66.7, "cua_go", -5), (69.0, "cua_ket2", -9), (69.5, "gu", -6), (71.6, "gu2", -6), (75.2, "bot", -9), (78.4, "bot", -10), (81.8, "dat_chen", -11),
               (89.6, "re2", -10), (95.3, "dat_chen", -9), (102.2, "dat_chen", -7), (106.6, "cua_go", -8), (109.4, "cu", -14), (117.2, "vai", -14), (127.4, "ga_gay", -14), (128.6, "vai2", -9), (131.4, "cua_go", -6)]),
    "s3-2": dict(
        ket="ket", vang=[(0, 15.4), (18.6, 112.8), (116.3, 191)],
        nhac=[(0, 31.4, "quan", -1), (31.7, 60, "lo", 0), (60, 76, "dem", 1), (76, 95, "doa", 0), (95.1, 107.4, "danh", 2), (109, 137, "doa", -1), (137.4, 163, "buon", 0), (163, 184.2, "dieu", 2), (184.2, 191, "thang", 2)],
        nen=[(0, 191, "nen_lua2", -17), (0, 15.5, "nen_dam_dong", -9), (15.5, 18.6, "nen_gio_hu", -9), (15.5, 18.6, "nen_giay_kho", -7), (18.6, 31.7, "nen_dam_dong", -12), (31.7, 95, "nen_dam_dong", -19), (46.0, 49.0, "nen_dam_dong", -9), (85.6, 89, "nen_dam_dong", -9),
             (95, 109, "nen_dam_dong", -4), (112.8, 116.3, "nen_ngua", -14), (112.8, 116.3, "nen_gio_hu", -14), (109, 163, "nen_dam_dong", -20), (184.4, 191, "nen_dam_dong", -9), (0.4, 6, "nen_buoc_da", -13)],
        tieng=[(12.8, "xich", -9), (17.2, "qua", -13), (46.0, "hoang2", -13), (66.4, "cua_go", -11), (75.2, "vai2", -9), (76.2, "bot", -9), (85.8, "hoang", -11), (95.1, "hoang", -7), (95.3, "hoang2", -8), (96.0, "ho", -11), (99.0, "gu", -8), (101.6, "rut_guom", -7), (103.6, "vut", -5),
               (103.9, "sua2", -8), (104.5, "dam", -4), (105.3, "vut2", -6), (105.9, "choang2", -7), (106.8, "nga", -3), (107.2, "nem", -6), (107.4, "hoang", -8), (163.8, "chuong_gio", -9), (166.6, "shimmer", -13), (167.0, "rot", -5), (175.6, "dat_chen", -10),
               (179.1, "chuong_gio2", -10), (184.6, "reo", -16), (187.6, "nac", -15)]),
    "s3-3": dict(
        ket="ket", vang=[(123, 128.7)],
        nhac=[(0, 26, "am", 0), (26.3, 41, "thang", 0), (41, 71, "buon", 0), (71, 93, "ke", 0), (93, 123, "yen", 0), (123, 137, "dieu", 0), (137, 161, "thang", 1)],
        nen=[(0, 123, "nen_chim_chieu", -13), (0, 123, "nen_suoi", -15), (0, 161, "nen_gio", -21), (7, 21, "nen_ngua", -10), (27, 29, "nen_buoc_co", -8), (29, 33, "nen_cho_tho", -12), (35.4, 40.4, "nen_cho_uong", -6), (43.2, 46.1, "nen_gio_hu", -10), (43.2, 46.1, "nen_giay_kho", -7),
             (123, 128.7, "nen_lua", -12), (128.7, 161, "nen_chim_chieu", -14), (128.7, 137, "nen_suoi", -17), (137, 146.5, "nen_ngua", -9), (137, 161, "nen_suoi", -11), (146, 161, "nen_de2", -19)],
        tieng=[(12.4, "ngua_tho", -11), (19.4, "ngua_hi", -11), (21.2, "cua_ket", -10), (26.8, "sua2", -7), (44.0, "qua", -13), (59.4, "chuong", -10), (71.2, "vai", -13), (93.0, "vai2", -14), (103.2, "xich_roi", -14), (125.6, "dat_chen", -8), (126.0, "chuong_gio", -15), (129.0, "got", -8),
               (131.2, "got2", -9), (133.6, "got", -9), (135.4, "got2", -8), (137.2, "ngua_hi2", -13), (143.9, "be_cuoi", -10), (152.0, "sua", -18)]),
}
INTRO = {"s1-1": 29 + 1 / 30, "s1-2": 23.5, "s2-1": 23 + 5 / 6, "s2-2": 24 + 11 / 12, "s2-3": 26 + 5 / 12, "s3-1": 28 + 1 / 30, "s3-2": 24 + 37 / 60, "s3-3": 24 + 7 / 60}   # độ dài hình của đoạn tóm tắt
SYNTH = dict(scratch=dict(d=0.32), cupfall={}, shimmer=dict(d=3.0))


def db(v):
    return 10 ** (v / 20)


def load(name, rng, cache={}):
    if name in SYNTH:                                                      # tổng hợp: đưa về cùng độ to với bản thu
        x = getattr(sfx, name)(rng, **SYNTH[name])
        return x / np.sqrt(np.convolve(x ** 2, np.ones(4800) / 4800, "same").max() + 1e-12) * 0.2
    if name not in cache:
        x, sr = sf.read(HERE / f"assets/sounds/{name}.ogg", dtype="float64")
        cache[name] = resample_poly(x, 160, 147)
    return cache[name]


def loop(x, n, start):
    """Lặp tiếng nền cho đủ n mẫu, chỗ nối chồng mờ 0,8 giây."""
    f = min(int(0.8 * SR), len(x) // 4)
    w = np.sin(np.linspace(0, np.pi / 2, f))
    body = x[:-f].copy()
    body[:f] = body[:f] * w + x[-f:] * w[::-1]
    return np.resize(np.roll(body, -start), n)


def envelope(voice):
    """1 khi có người nói, 0 khi im; lùi trước 0,25 giây và nhả chậm để nhạc không giật cục."""
    h = SR // 100
    e = np.sqrt((voice[:len(voice) // h * h].reshape(-1, h) ** 2).mean(1))
    on = maximum_filter1d((e > db(-38)).astype(float), 61)                 # nối các chỗ ngắt hơi ngắn hơn 0,6 giây
    k = np.hanning(51)
    on = np.convolve(np.pad(on, 25, mode="edge"), k / k.sum(), "valid")
    return np.interp(np.arange(len(voice)) / h, np.arange(len(on)), on)


def build(s, voice, comic0, outro0):
    c, n, rng = CUES[s], len(voice), np.random.default_rng(zlib.crc32(s.encode()))
    T = n / SR
    music, amb = np.zeros((n, 2)), np.zeros((n, 2))

    def add(bus, x, at, g):
        i = int(at * SR)
        m = min(len(x), n - i)
        if m > 0:
            bus[i:i + m] += (x if x.ndim == 2 else x[:, None])[:m] * g

    sec = [(0, comic0 - 0.2, "ke", 0)] + [(a + comic0, min(b + comic0, outro0 - 0.1), m, g) for a, b, m, g in c["nhac"]] + [(outro0, T, c["ket"], 1)]
    for i, (a, b, mood, g) in enumerate(sec):
        last = i == len(sec) - 1
        x = score.MOODS[mood](b - a, i + 1).render(b - a, 0.0 if last else 3.0)
        body = x[:int((b - a) * SR)]
        x = x / np.sqrt((body ** 2).mean()) * db(MUSIC + g)
        fi, fo = int((0.05 if mood == "danh" else 0.35) * SR), int((1.6 if last else 3.0) * SR)
        x[:fi] *= np.linspace(0, 1, fi)[:, None]
        x[-fo:] *= (np.linspace(1, 0, fo) ** 1.5)[:, None]
        add(music, x, a, 1)

    def wet(t):
        return any(a <= t < b for a, b in c["vang"])

    t = np.arange(int(1.3 * SR)) / SR
    ir = np.stack([sfx.low(rng.standard_normal(len(t)), 3200) * np.exp(-6.9 * t / 1.2) for _ in range(2)], 1)
    ir /= np.sqrt((ir ** 2).sum(0))
    for a, b, name, g in c["nen"]:
        x, m = load(name, rng), int((b - a) * SR)
        y = np.stack([loop(x, m, int(rng.integers(len(x)))) for _ in range(2)], 1) if "buoc" not in name and "ngua" not in name and "cho_" not in name else np.repeat(loop(x, m, 0)[:, None], 2, 1)
        f = min(int((1.2 if b - a > 12 else 0.5) * SR), m // 3)
        y[:f] *= np.linspace(0, 1, f)[:, None]
        y[-f:] *= np.linspace(1, 0, f)[:, None]
        add(amb, y, a + comic0, db(g + 3))
    for at, name, g in c["tieng"]:
        x = load(name, rng)
        pan = rng.uniform(-0.25, 0.25)
        y = np.stack([x * np.cos((pan + 1) * np.pi / 4), x * np.sin((pan + 1) * np.pi / 4)], 1) * 2 ** 0.5
        add(amb, y, at + comic0, db(g))
        if wet(at):
            add(amb, np.stack([fftconvolve(y[:, k], ir[:, k]) for k in (0, 1)], 1), at + comic0, db(g - 11))
    d = envelope(voice)[:, None]
    music = hole(music, d) * db(DUCK * d)
    amb = hole(amb, d) * db(DUCK_AMB * d)
    f = int(0.6 * SR)
    amb[-f:] *= np.linspace(1, 0, f)[:, None]
    return music, amb


def hole(x, d):
    """Khi có người nói, bớt thêm riêng dải 500-4000 Hz (chỗ nghe ra lời) để lời luôn rõ."""
    mid = sosfiltfilt(butter(1, (500, 4000), "band", fs=SR, output="sos"), x, axis=0)
    return x + mid * (db(HOLE * d) - 1)


def level(x, sr, lines):
    """Kéo các câu thoại về cùng độ to: câu nói nhỏ được nâng tối đa 6 dB, câu to hạ tối đa 3 dB."""
    x = x.copy()
    rms = []
    for q in lines:
        y = x[int(q["start"] * sr):int(q["end"] * sr)]
        h = sr // 50
        e = (y[:len(y) // h * h].reshape(-1, h) ** 2).mean(1)
        rms.append(10 * np.log10(e[e > e.max() * 1e-3].mean() + 1e-12))
    g = np.ones(len(x))
    for q, r in zip(lines, rms):
        g[int(max(0, q["start"] - 0.05) * sr):int((q["end"] + 0.1) * sr)] = db(np.clip(VOICE - r, -3, 6))
    k = np.hanning(int(0.06 * sr) | 1)
    return x * fftconvolve(np.pad(g, len(k) // 2, mode="edge"), k / k.sum(), "valid")[:len(x)]


def limit(x, top=0.89):
    peak = maximum_filter1d(np.abs(x).max(1), 481)
    g = np.minimum(1, top / np.maximum(peak, 1e-9))
    k = np.hanning(481)
    g = np.convolve(np.pad(g, 240, mode="edge"), k / k.sum(), "valid")
    return np.clip(x * g[:, None], -0.98, 0.98)


def probe(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of", "csv=p=0", str(f)], check=True, capture_output=True, text=True).stdout.strip().strip(","))


def main():
    s = sys.argv[1]
    film = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / f"samples/{s}_truyen-tranh.mp4"
    parts = []
    for k in ("intro", "film", "outro"):
        x, sr = sf.read(HERE / f"audio/{s}-{k}.wav", dtype="float64")
        lines = json.loads((HERE / f"audio/{s}-{k}.json").read_text())["lines"]
        parts.append(resample_poly(level(x, sr, lines), SR // sr, 1))
    total = probe(film)
    at = [0.0, INTRO[s], INTRO[s] + len(parts[1]) // SR]                    # phim chính luôn chẵn giây
    voice = np.zeros(int(round(total * SR)))
    for t, x in zip(at, parts):
        i = int(round(t * SR))
        m = min(len(x), len(voice) - i)
        voice[i:i + m] += x[:m]
    if abs(at[2] + len(parts[2]) / SR - total) > 0.15:
        sys.exit(f"{s}: giọng dài {at[2] + len(parts[2]) / SR:.2f} giây, phim dài {total:.2f} giây — ghép lại phim trước")
    music, amb = build(s, voice, at[1], at[2])
    mix = limit(voice[:, None] + music + amb)
    stem = HERE / f"out/{s}-sound"
    stem.mkdir(parents=True, exist_ok=True)
    for n, x in (("voice", voice), ("music", music), ("sfx", amb), ("mix", mix)):
        sf.write(stem / f"{n}.wav", x.astype(np.float32), SR)
    with tempfile.TemporaryDirectory(dir=stem) as d:
        out = Path(d) / film.name
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(film), "-i", str(stem / "mix.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)], check=True)
        out.replace(film)
    print(film, f"{total:.1f} giây")


if __name__ == "__main__":
    main()
