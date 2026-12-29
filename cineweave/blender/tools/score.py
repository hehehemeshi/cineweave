"""Nhạc nền viết bằng mã: một chủ đề "Chén Cổ" (Rê Dorian, nhịp 3/4) dùng cho cả loạt phim, phối lại theo tâm trạng từng đoạn.

    python tools/score.py <thư mục>          # xuất mỗi tâm trạng 30 giây để nghe thử

Nhạc là nốt tự viết, đàn bằng fluidsynth với bộ tiếng FluidR3_GM (giấy phép MIT): apt-get install fluidsynth fluid-soundfont-gm."""
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

SF2 = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
SR = 48000
# nhạc cụ General MIDI
HARP, LUTE, FLUTE, RECORDER, OBOE, VIOLIN, CELLO, BASS, STR, SLOW, TREM, PIZZ, CHOIR, HORN, BRASS, TIMP, TAIKO, CELESTA, BELLS, FIDDLE, OCARINA = 46, 24, 73, 74, 68, 40, 42, 43, 48, 49, 44, 45, 52, 60, 61, 47, 116, 8, 14, 110, 79

N = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)


def p(s):
    """'F#5' -> số nốt MIDI"""
    return N[s[0]] + (1 if "#" in s else -1 if "b" in s else 0) + 12 * (int(s[-1]) + 1)


# Chủ đề: (nốt, số phách) — 16 ô nhịp 3/4 cho phần A, 8 ô cho phần B
A = "D5:2 E5:1 F5:1.5 E5:.5 D5:1 C5:2 A4:1 B4:2 G4:1 A4:2 D5:1 C5:1.5 B4:.5 A4:1 G4:1 A4:1 C5:1 A4:3 " \
    "D5:2 E5:1 F5:1.5 E5:.5 D5:1 C5:2 A4:1 B4:2 G4:1 A4:1 C5:1 E5:1 D5:1.5 C5:.5 B4:1 C5:1 B4:1 C5:1 D5:3"
B = "A5:2 G5:1 F5:1 E5:1 D5:1 E5:2 C5:1 E5:3 F5:2 E5:1 D5:1 C5:1 A4:1 B4:2 C5:1 D5:3"
CA = "Dm Dm Am G Dm Am C Am Dm Dm Am G Am G C Dm".split()
CB = "F Dm C Am Dm Am G Dm".split()
CH = dict(Dm="D3 F3 A3", Am="A2 C3 E3", G="G2 B2 D3", C="C3 E3 G3", F="F2 A2 C3", Bb="Bb2 D3 F3", Gm="G2 Bb2 D3", A="A2 C#3 E3", D="D3 F#3 A3", Em="E3 G3 B3", Bm="B2 D3 F#3", Eb="Eb3 G3 Bb3")


def tune(s, major=False, up=0):
    out, t = [], 0.0
    for w in s.split():
        n, d = w.split(":")
        k = p(n)
        if major and k % 12 in (5, 0):                                    # Fa, Đô thăng lên: chủ đề sang Rê trưởng
            k += 1
        out.append((t, k + up, float(d)))
        t += float(d)
    return out


def chord(c, major=False):
    if major:
        c = {"Dm": "D", "Am": "A", "C": "A", "F": "D"}.get(c, c)
    return [p(n) for n in CH[c].split()]


class Song:
    def __init__(self, bpm, seed=1):
        self.bpm, self.ev, self.ch, self.rng = bpm, [], {}, np.random.default_rng(seed)

    def inst(self, prog, vol=100, pan=64, rev=60, key=None):
        k = (prog, key)
        if k not in self.ch:
            c = [i for i in range(16) if i != 9][len(self.ch)]
            self.ch[k] = c
            self.ev += [(0, 0, bytes([0xC0 | c, prog])), (0, 1, bytes([0xB0 | c, 7, vol])), (0, 1, bytes([0xB0 | c, 10, pan])), (0, 1, bytes([0xB0 | c, 91, rev]))]
        return self.ch[k]

    def note(self, c, beat, k, dur, vel, loose=0.012):
        t = max(0, beat * 60 / self.bpm + self.rng.normal(0, loose))
        v = int(np.clip(vel + self.rng.normal(0, 4), 8, 124))
        self.ev += [(t, 3, bytes([0x90 | c, int(k), v])), (t + max(0.05, dur * 60 / self.bpm), 2, bytes([0x80 | c, int(k), 0]))]

    def swell(self, c, b0, b1, a, z):
        """To hoặc nhỏ dần (expression) từ phách b0 đến b1."""
        for i in range(17):
            self.ev.append(((b0 + (b1 - b0) * i / 16) * 60 / self.bpm, 1, bytes([0xB0 | c, 11, int(np.clip(a + (z - a) * i / 16, 0, 127))])))

    def render(self, dur, tail=4.0):
        ev = sorted((e for e in self.ev if e[0] < dur or e[1] == 2), key=lambda e: (e[0], e[1]))
        data, last = bytearray(b"\x00\xff\x51\x03" + struct.pack(">I", 500000)[1:]), 0
        for t, _, m in ev:
            tk = int(min(t, dur) * 960)
            d, last = tk - last, tk
            v = [d & 0x7F]
            while d > 0x7F:
                d >>= 7
                v.append((d & 0x7F) | 0x80)
            data += bytes(reversed(v)) + m
        k = int(tail * 960)
        data += bytes([(k >> 7) | 0x80, k & 0x7F, 0xFF, 0x2F, 0])
        with tempfile.TemporaryDirectory() as d:
            mid, wav = Path(d) / "a.mid", Path(d) / "a.wav"
            mid.write_bytes(b"MThd" + struct.pack(">IHHH", 6, 0, 1, 480) + b"MTrk" + struct.pack(">I", len(data)) + bytes(data))
            subprocess.run(["fluidsynth", "-niq", "-g", "0.5", "-r", str(SR), "-R", "1", "-C", "0", "-o", "synth.reverb.room-size=0.75", "-o", "synth.reverb.level=0.7", "-o", "synth.reverb.damp=0.4",
                            "-O", "float", "-T", "wav", "-F", str(wav), SF2, str(mid)], check=True, capture_output=True)
            import soundfile as sf
            x, _ = sf.read(wav, dtype="float64", always_2d=True)
        n = int((dur + tail) * SR)
        x = x[:n] if len(x) >= n else np.pad(x, ((0, n - len(x)), (0, 0)))
        return x


def form(bars, order="AAB", offset=0):
    """Chuỗi ô nhịp của chủ đề đủ cho `bars` ô: [(đoạn, ô trong đoạn, hợp âm)]"""
    out = []
    i = offset
    while len(out) < bars:
        s = order[i % len(order)]
        out += [(s, k, c) for k, c in enumerate(CA if s == "A" else CB)]
        i += 1
    out = out[:bars]
    out[-1] = (*out[-1][:2], "Dm")                                         # ô cuối đoạn luôn về hợp âm chủ
    return out


def melody(s, c, bars, vel, order="AAB", major=False, up=0, rests=(), legato=1.02, stretch=1, start=0):
    seq = {k: tune(v, major, up) for k, v in (("A", A), ("B", B))}
    b, i, end = start, 0, bars - 1
    s.note(c, end * 3 * stretch, p("D5") + up, 3 * stretch, vel)            # và giai điệu nghỉ ở nốt chủ
    while b < end:
        part = order[i % len(order)]
        n = 16 if part == "A" else 8
        if i not in rests:
            for t, k, d in seq[part]:
                if b * 3 + t < end * 3:
                    s.note(c, (b * 3 + t) * stretch, k, d * legato * stretch, vel + 6 * np.sin(np.pi * t / (n * 3)))
        b, i = b + n, i + 1


def bars_of(dur, bpm, beats=3):
    return max(1, int(round(dur * bpm / 60 / beats)))


# Mỗi tâm trạng: hàm (độ dài giây, hạt giống) -> Song đã soạn. Nhịp độ co giãn nhẹ để ô cuối rơi đúng chỗ hết đoạn.
def fit(dur, bpm, beats=3):
    n = bars_of(dur, bpm, beats)
    return n, n * beats * 60 / dur




def ke(dur, seed):                                                        # kể chuyện: đàn luýt, dây mềm, sáo dọc
    n, bpm = fit(dur, 88)
    s = Song(bpm, seed)
    lute, pad, rec, cel = s.inst(LUTE, 96, 50), s.inst(SLOW, 62, 74), s.inst(RECORDER, 70, 60, 90), s.inst(CELLO, 70, 78)
    f = form(n, "AB")
    for b, (_, _, c) in enumerate(f):
        k = chord(c)
        for i, q in enumerate((k[0], k[1] + 12, k[2] + 12, k[0] + 24, k[2] + 12, k[1] + 12)):
            s.note(lute, b * 3 + i * 0.5, q, 1.4, 66 if i == 0 else 48)
        for q in k:
            s.note(pad, b * 3, q + 12, 3.05, 46)
        s.note(cel, b * 3, k[0], 3, 52)
    melody(s, rec, n, 54, "AB")
    return s


def am(dur, seed):                                                        # ấm áp, ở nhà: đàn hạc, sáo, dây
    n, bpm = fit(dur, 84)
    s = Song(bpm, seed)
    h, pad, fl, cel = s.inst(HARP, 100, 48), s.inst(SLOW, 66, 72), s.inst(FLUTE, 74, 58, 90), s.inst(CELLO, 72, 80)
    for b, (_, _, c) in enumerate(form(n, "AB")):
        k = chord(c)
        for i, q in enumerate((k[0], k[2], k[0] + 12, k[1] + 12, k[2] + 12, k[1] + 12)):
            s.note(h, b * 3 + i * 0.5, q, 2, 60 - 3 * (i % 2))
        for q in k:
            s.note(pad, b * 3, q + 12, 3.05, 44)
        s.note(cel, b * 3, k[0], 2.9, 50)
    melody(s, fl, n, 56, "AB")
    return s


def buon(dur, seed):                                                      # buồn, bệnh: xen-lô hát chủ đề chậm
    n, bpm = fit(dur, 63)
    s = Song(bpm, seed)
    cel, pad, h, ob = s.inst(CELLO, 92, 70, 80), s.inst(SLOW, 60, 56, 90), s.inst(HARP, 70, 44, 90), s.inst(OBOE, 50, 84, 100)
    for b, (_, _, c) in enumerate(form(n, "AB")):
        k = chord({"C": "F", "G": "Gm"}.get(c, c))
        for q in k:
            s.note(pad, b * 3, q + (12 if q < 48 else 0), 3.1, 44)
        s.note(h, b * 3, k[0], 3, 42)
        s.note(h, b * 3 + 1, k[2] + 12, 2, 34)
    for t, k, d in tune(A if n <= 16 else A + " " + B, up=-12):
        if t < n * 3 and k % 12 != 11:
            s.note(cel, t, k, d * 1.03, 60)
        elif t < n * 3:
            s.note(cel, t, k - 1, d * 1.03, 58)
    if n > 24:
        melody(s, ob, n, 46, "A", start=24)
    return s


def dem(dur, seed):                                                       # đêm, bí ẩn: quãng năm trầm, hạc thưa, hợp xướng mờ
    n, bpm = fit(dur, 58, 4)
    s = Song(bpm, seed)
    low, ch, h, ce = s.inst(STR, 60, 64, 90), s.inst(CHOIR, 44, 64, 110), s.inst(HARP, 76, 40, 100), s.inst(CELESTA, 48, 90, 110)
    prog = [("D2 A2", "D4 F4 A4"), ("D2 A2", "D4 G4 Bb4"), ("C2 G2", "E4 G4 C5"), ("D2 A2", "D4 F4 A4"), ("Bb1 F2", "D4 F4 Bb4"), ("G1 D2", "D4 G4 Bb4"), ("A1 E2", "C4 E4 A4"), ("D2 A2", "D4 F4 A4")]
    motif = [("D5", 0), ("E5", 1), ("F5", 1.5), ("D5", 2.5)]
    for b in range(n):
        lo, hi = prog[b % 8]
        for q in lo.split():
            s.note(low, b * 4, p(q) + 12, 4.1, 46)
        for q in hi.split():
            s.note(ch, b * 4, p(q) - (12 if b % 2 else 0), 4.1, 40)
        for i, q in enumerate(hi.split()):
            if s.rng.random() < 0.7:
                s.note(h, b * 4 + i * 0.5 + (2 if b % 2 else 0), p(q), 3, 44)
        if b % 4 == 2:
            for q, t in motif:
                s.note(ce, b * 4 + t, p(q) + 12, 2, 44)
    return s


def lo(dur, seed):                                                        # lo lắng, dò xét: gảy dây đều, dây căng nền
    n, bpm = fit(dur, 92, 4)
    s = Song(bpm, seed)
    pz, hi, bs, cl = s.inst(PIZZ, 88, 50), s.inst(TREM, 40, 80, 90), s.inst(BASS, 80, 70), s.inst(CELLO, 76, 60, 80)
    prog = ["Dm", "Dm", "Bb", "Gm", "Dm", "C", "Bb", "Am"]
    for b in range(n):
        k = chord(prog[b % 8])
        pat = (k[0], k[2], k[1] + 12, k[2], k[0] + 12, k[2], k[1] + 12, k[2])
        for i, q in enumerate(pat):
            if i % 2 == 0 or b % 2:
                s.note(pz, b * 4 + i * 0.5, q + 12, 0.4, 54 if i % 4 == 0 else 42)
        s.note(bs, b * 4, k[0], 3.8, 50)
        s.note(hi, b * 4, k[0] + 36, 4.05, 34)
        s.note(hi, b * 4, k[1] + 24, 4.05, 32)
        if b % 4 >= 2:
            for t, q, d in ((0, k[2] + 12, 1.5), (1.5, k[1] + 12, 0.5), (2, k[0] + 12, 2)):
                s.note(cl, b * 4 + t, q, d, 52)
    return s


def doa(dur, seed):                                                       # đe doạ: trống trầm, đồng thấp, bán cung
    n, bpm = fit(dur, 76, 4)
    s = Song(bpm, seed)
    bs, tr, hn, dr, vn = s.inst(BASS, 96, 64), s.inst(TREM, 70, 70, 80), s.inst(HORN, 74, 50, 90), s.inst(TAIKO, 92, 64, 70), s.inst(STR, 60, 84, 80)
    root = ["D2", "D2", "Eb2", "D2", "Bb1", "C2", "Eb2", "D2"]
    for b in range(n):
        r = p(root[b % 8])
        for i in range(8):
            s.note(bs, b * 4 + i * 0.5, r + 12 if i % 4 != 3 else r + 13, 0.45, 62 if i % 4 == 0 else 46)
        for q in (r + 24, r + 27 if b % 4 != 2 else r + 28, r + 31):
            s.note(tr, b * 4, q, 4.05, 48)
        s.note(dr, b * 4, 45, 1, 82)
        s.note(dr, b * 4 + 2.5, 45, 0.5, 58)
        s.note(dr, b * 4 + 3, 48, 1, 66)
        if b % 4 in (1, 2):
            for t, q, d in (((0, "D4", 2), (2, "E4", 1), (3, "F4", 1)) if b % 4 == 1 else ((0, "Eb4", 3), (3, "D4", 1))):
                s.note(hn, b * 4 + t, p(q), d, 62)
        s.note(vn, b * 4, p("D5") if b % 2 else p("Eb5"), 4, 34)
    return s


def danh(dur, seed):                                                      # đánh nhau
    n, bpm = fit(dur, 144, 4)
    s = Song(bpm, seed)
    st, bs, br, tm, tk = s.inst(STR, 92, 54, 50), s.inst(BASS, 100, 74, 40), s.inst(BRASS, 84, 64, 70), s.inst(TIMP, 96, 64, 60), s.inst(TAIKO, 100, 64, 60)
    root = ["D3", "D3", "F3", "Eb3", "D3", "Bb2", "C3", "Eb3"]
    for b in range(n):
        r = p(root[b % 8])
        for i, q in enumerate((0, 0, 12, 0, 7, 0, 8, 7)):
            s.note(st, b * 4 + i * 0.5, r + q, 0.35, 84 if i in (0, 2, 4) else 68, 0.006)
            s.note(bs, b * 4 + i * 0.5, r - 12, 0.35, 78, 0.006)
        for t in (0, 1.5, 3):
            s.note(tk, b * 4 + t, 45, 0.5, 98)
        s.note(tm, b * 4, 38, 1, 88)
        if b % 2 == 0:
            for q in (0, 7, 12, 15):
                s.note(br, b * 4, r + q, 1.6, 84)
        else:
            for t, q in ((0, 15), (1, 14), (2, 12)):
                s.note(br, b * 4 + t, r + q, 0.9, 78)
    return s


def quan(dur, seed):                                                      # quân đi, uy quyền của Ragnald: trống, kèn, chủ đề thứ
    n, bpm = fit(dur, 72, 4)
    s = Song(bpm, seed)
    dr, hn, lo_, bs = s.inst(TAIKO, 88, 64, 80), s.inst(HORN, 80, 52, 90), s.inst(STR, 72, 76, 80), s.inst(BASS, 90, 70)
    prog = ["Dm", "C", "Bb", "Am", "Dm", "F", "Gm", "Am"]
    tn = [("D4", 2), ("E4", 1), ("F4", 1), ("E4", 2), ("C4", 2), ("D4", 2), ("Bb3", 2), ("A3", 4), ("D4", 2), ("E4", 1), ("F4", 1), ("A4", 2), ("F4", 2), ("G4", 1.5), ("F4", .5), ("D4", 2), ("E4", 4)]
    for b in range(n):
        k = chord(prog[b % 8])
        s.note(bs, b * 4, k[0], 3.6, 62)
        for q in k:
            s.note(lo_, b * 4, q, 4.02, 50)
        for t, v in ((0, 80), (1, 50), (1.5, 44), (2, 70), (3, 50), (3.5, 46)):
            s.note(dr, b * 4 + t, 43 if t in (0, 2) else 50, 0.5, v)
    t = 0
    while t < n * 4:
        for q, d in tn:
            if t < n * 4:
                s.note(hn, t, p(q), d * 0.97, 62)
            t += d
    return s


def dieu(dur, seed):                                                      # phép màu của Chén: hạc vuốt, chuông nhỏ, hợp xướng, Rê trưởng
    n, bpm = fit(dur, 76)
    s = Song(bpm, seed)
    h, ch, ce, st, vl = s.inst(HARP, 104, 44, 100), s.inst(CHOIR, 72, 64, 110), s.inst(CELESTA, 78, 88, 110), s.inst(SLOW, 80, 64, 90), s.inst(VIOLIN, 58, 76, 100)
    for b, (_, _, c) in enumerate(form(n, "AB")):
        k = chord(c, True)
        up = [q + 12 * o for o in (0, 1, 2) for q in k]
        for i in range(12):
            s.note(h, b * 3 + i * 0.25, up[i if i < 9 else 16 - i], 2, 56, 0.006)
        for q in k:
            s.note(ch, b * 3, q + 12, 3.1, 52)
            s.note(st, b * 3, q + 12, 3.1, 52)
        s.note(st, b * 3, k[0], 3.1, 56)
    melody(s, ce, n, 58, "AB", True, 12)
    melody(s, vl, n, 50, "AB", True)
    return s


def thang(dur, seed):                                                     # đoàn tụ, chiến thắng: cả dàn nhạc
    n, bpm = fit(dur, 92)
    s = Song(bpm, seed)
    hn, st, vl, cel, tm, h, fl = s.inst(HORN, 78, 46, 80), s.inst(STR, 88, 64, 70), s.inst(VIOLIN, 70, 40, 90), s.inst(CELLO, 80, 84, 70), s.inst(TIMP, 74, 64, 80), s.inst(HARP, 84, 36, 80), s.inst(FLUTE, 66, 74, 90)
    for b, (_, _, c) in enumerate(form(n, "AB")):
        k = chord(c, True)
        for q in k:
            s.note(st, b * 3, q + 12, 3.05, 60)
            s.note(hn, b * 3, q, 2.9, 44)
        for i, q in enumerate((k[0], k[1], k[2], k[0] + 12, k[2], k[1])):
            s.note(cel, b * 3 + i * 0.5, q, 0.6, 58)
            s.note(h, b * 3 + i * 0.5, q + 24, 1.2, 46)
        if b % 4 == 0:
            s.note(tm, b * 3, 38, 2, 62)
    melody(s, vl, n, 68, "AB", True)
    melody(s, fl, n, 58, "AB", True, 12)
    return s


def yen(dur, seed):                                                       # bình yên, tình bạn: trưởng, nhỏ nhẹ
    n, bpm = fit(dur, 76)
    s = Song(bpm, seed)
    lute, pad, cl, ob = s.inst(LUTE, 92, 50), s.inst(SLOW, 64, 70, 80), s.inst(CELLO, 74, 80, 80), s.inst(OBOE, 62, 56, 90)
    for b, (_, _, c) in enumerate(form(n, "AB")):
        k = chord(c, True)
        for i, q in enumerate((k[0], k[2], k[0] + 12, k[1] + 12, k[0] + 12, k[2])):
            s.note(lute, b * 3 + i * 0.5, q, 1.8, 58 if i == 0 else 44)
        for q in k:
            s.note(pad, b * 3, q + 12, 3.05, 44)
        s.note(cl, b * 3, k[0], 3, 50)
    melody(s, ob, n, 52, "AB", True)
    return s


def ket(dur, seed, major=True):                                           # lời kết: tám ô cuối của chủ đề, ngân ở nốt chủ
    s = Song(8 * 3 * 60 / max(6.5, dur - 2.2), seed)
    h, pad, rec, cel, be = s.inst(HARP, 100, 46), s.inst(SLOW, 76, 70, 80), s.inst(RECORDER, 78, 58, 90), s.inst(CELLO, 76, 80), s.inst(CELESTA, 60, 84, 100)
    for b, c in enumerate(CA[8:]):
        k = chord(c, major)
        for i, q in enumerate((k[0], k[2], k[0] + 12, k[1] + 12, k[2] + 12, k[1] + 12)):
            if b < 7 or i == 0:
                s.note(h, b * 3 + i * 0.5, q, 2.5, 62 - 3 * (i % 2))
        for q in k:
            s.note(pad, b * 3, q + 12, 3.05 if b < 7 else 6, 48)
        s.note(cel, b * 3, k[0], 2.95 if b < 7 else 6, 54)
    for t, k, d in tune(A, major):
        if t >= 24:
            s.note(rec, t - 24, k, d * 1.02 if t < 45 else 5, 62)
    k = chord("Dm", major)
    for i, q in enumerate((k[0] + 12, k[2] + 12, k[0] + 24, k[1] + 24, k[2] + 24, k[0] + 36)):
        s.note(h, 21 + i * 0.3, q, 6, 56)
        s.note(be, 21.1 + i * 0.3, q + 12, 5, 42)
    return s


def ket_buon(dur, seed):
    return ket(dur, seed, False)


MOODS = dict(ke=ke, am=am, buon=buon, dem=dem, lo=lo, doa=doa, danh=danh, quan=quan, dieu=dieu, thang=thang, yen=yen, ket=ket, ket_buon=ket_buon)
CAPS = dict(ke="gentle medieval lute and flute folk music", am="warm gentle harp and flute music", buon="sad slow cello music", dem="mysterious quiet night music", lo="tense suspense music with pizzicato strings",
            doa="dark threatening orchestral music", danh="fast action battle music", quan="slow military march with drums and horns", dieu="magical wondrous music with harp and choir", thang="joyful triumphant orchestral music",
            yen="peaceful calm happy acoustic music", ket="happy ending music", ket_buon="melancholic ending music")

if __name__ == "__main__":
    import json

    from scipy.io import wavfile
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for m, f in MOODS.items():
        x = f(9.6 if "ket" in m else 30, 1).render(9.6 if "ket" in m else 30)
        print(m, "đỉnh %.2f rms %.1f dB" % (np.abs(x).max(), 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)))
        wavfile.write(out / f"{m}.wav", SR, (x / np.abs(x).max() * 28000).astype(np.int16))
    (out / "label.json").write_text(json.dumps(CAPS))
