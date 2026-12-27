"""Nhạc nền tổng hợp bằng code (numpy), không dùng bản thu có sẵn. Giai điệu lấy từ các bài đã thuộc phạm vi công cộng.

    from cineweave.animation.audio import music
    path = music.jingle_bells(paths.out("gift.wav"), fps=24, frames_per_beat=10)

Nhịp đặt theo KHUNG phim: một phách = `frames_per_beat` khung, nên động tác đặt đúng phách chỉ cần đếm khung.
jingle_bells: 18 ô nhịp 4/4 = 72 phách.
    ô 1-8    đoạn "Dashing through the snow" bằng hộp nhạc, nhẹ; hai ô cuối có tiếng chuông gió dâng lên
    ô 9-16   điệp khúc "Jingle bells" đủ bè: chuông, hộp nhạc, bass, lục lạc
    ô 17-18  hợp âm kết ngân dài

    python music.py [đường_dẫn.wav]
"""
import math
import sys
import wave

import numpy as np
from cineweave.animation import paths

SR = 44100
NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(name):
    """'E5', 'F#4', 'Bb3' -> tần số (A4 = 440)."""
    semi = NOTE[name[0]] + {"#": 1, "b": -1}.get(name[1], 0) if len(name) > 2 else NOTE[name[0]]
    return 440.0 * 2 ** ((semi - 9) / 12.0 + int(name[-1]) - 4)


def tone(freq, dur, partials, decay, attack=0.004):
    """Một nốt gõ: tổng các hoạ âm (bội số, biên độ, hệ số tắt riêng), tắt dần theo hàm mũ."""
    t = np.arange(int(SR * dur)) / SR
    out = np.zeros_like(t)
    for mult, amp, dk in partials:
        out += amp * np.sin(2 * math.pi * freq * mult * t) * np.exp(-t * decay * dk)
    return out * np.minimum(t / attack, 1.0) * np.minimum((dur - t) / 0.02, 1.0)


BOX = [(1, 1.0, 1.0), (2, 0.35, 1.6), (3, 0.12, 2.4), (4.2, 0.06, 4.0)]            # hộp nhạc
BELL = [(1, 1.0, 1.0), (2.76, 0.45, 1.8), (5.4, 0.22, 3.0), (8.9, 0.08, 5.0)]      # chuông thanh (glockenspiel)
BASS = [(1, 1.0, 1.0), (2, 0.5, 1.5), (3, 0.2, 2.5)]


def shaker(dur, level=1.0, seed=0):
    """Lục lạc xe trượt tuyết: tạp âm lọc lấy phần cao, tắt nhanh."""
    r = np.random.default_rng(seed)
    n = int(SR * dur)
    x = np.diff(r.standard_normal(n + 1))                       # vi phân: bỏ phần trầm
    ring = np.sin(2 * math.pi * 6200 * np.arange(n) / SR) * 0.6 + np.sin(2 * math.pi * 8100 * np.arange(n) / SR) * 0.4
    return level * (0.5 * x + 0.5 * x * ring) * np.exp(-np.arange(n) / SR * 38.0)


class Mix:
    def __init__(self, seconds):
        self.buf = np.zeros((int(SR * seconds) + SR, 2))

    def add(self, t, sig, gain=1.0, pan=0.0):
        i = int(t * SR)
        n = min(len(sig), len(self.buf) - i)
        if n > 0:
            self.buf[i:i + n, 0] += sig[:n] * gain * (1 - max(pan, 0))
            self.buf[i:i + n, 1] += sig[:n] * gain * (1 + min(pan, 0))

    def render(self, path, seconds):
        x = self.buf.copy()
        for delay, g in ((0.089, 0.22), (0.151, 0.16), (0.233, 0.11), (0.347, 0.07)):       # vang phòng nhỏ
            d = int(delay * SR)
            x[d:] += self.buf[:-d][:, ::-1] * g
        x = x[:int(SR * seconds)]
        fade = int(SR * 1.2)
        x[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 2
        x = np.tanh(x / (np.abs(x).max() + 1e-9) * 1.4) / np.tanh(1.4) * 0.89
        with wave.open(path, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((x * 32767).astype("<i2").tobytes())
        return path


VERSE = [("G4", 1), ("E5", 1), ("D5", 1), ("C5", 1), ("G4", 3), ("G4", .5), ("G4", .5),
         ("G4", 1), ("E5", 1), ("D5", 1), ("C5", 1), ("A4", 4),
         ("A4", 1), ("F5", 1), ("E5", 1), ("D5", 1), ("B4", 4),
         ("G5", 1), ("G5", 1), ("F5", 1), ("D5", 1), ("E5", 4)]
CHORUS = [("E5", 1), ("E5", 1), ("E5", 2), ("E5", 1), ("E5", 1), ("E5", 2),
          ("E5", 1), ("G5", 1), ("C5", 1.5), ("D5", .5), ("E5", 4),
          ("F5", 1), ("F5", 1), ("F5", 1.5), ("F5", .5), ("F5", 1), ("E5", 1), ("E5", 1), ("E5", .5), ("E5", .5),
          ("G5", 1), ("G5", 1), ("F5", 1), ("D5", 1), ("C5", 4)]
VERSE_CH = ["C", "C", "C", "F", "F", "G", "G", "C"]
CHORUS_CH = ["C", "C", "C", "C", "F", "C", "G", "C"]
CHORD = {"C": ("C3", ["C4", "E4", "G4"]), "F": ("F2", ["C4", "F4", "A4"]), "G": ("G2", ["B3", "D4", "F4"])}
BARS = 18


def jingle_bells(path, fps=24, frames_per_beat=10):
    beat = frames_per_beat / fps
    total = BARS * 4 * beat
    m = Mix(total)
    # ---- ô 1-8: hộp nhạc nhẹ
    t = 0.0
    for name, d in VERSE:
        m.add(t * beat, tone(hz(name), 1.6, BOX, 3.2), 0.20, pan=0.1)
        t += d
    for bar, ch in enumerate(VERSE_CH):
        root, notes = CHORD[ch]
        m.add(bar * 4 * beat, tone(hz(root) * 2, 2.2, BOX, 1.6), 0.10)
        for i, nn in enumerate(notes + [notes[1]]):                                         # hợp âm rải
            m.add((bar * 4 + i) * beat, tone(hz(nn), 1.4, BOX, 2.6), 0.065, pan=-0.3)
        for b in (1, 3):                                                                    # lục lạc thưa, từ xa
            m.add((bar * 4 + b) * beat, shaker(0.2, 1.0, bar * 4 + b), 0.035 + 0.01 * bar, pan=0.4)
    # ---- ô 7-8: chuông gió dâng lên dẫn vào lúc biến hình (hết ô 8)
    scale = ["C5", "D5", "E5", "G5", "A5", "C6", "D6", "E6", "G6", "A6", "C7", "D7", "E7", "G7"]
    t0, t1 = 6 * 4 * beat, 8 * 4 * beat - 1.5 * beat
    for i, nn in enumerate(scale * 2):
        u = i / (2 * len(scale) - 1.0)
        m.add(t0 + (t1 - t0) * u ** 0.8, tone(hz(nn), 1.2, BELL, 4.0), 0.035 + 0.11 * u, pan=math.sin(i * 1.7) * 0.6)
    hit = 8 * 4 * beat - 2 * beat                                                           # điểm biến hình: 2 phách trước ô 9
    for nn in ("C6", "E6", "G6", "C7"):
        m.add(hit, tone(hz(nn), 2.6, BELL, 1.6), 0.16)
    m.add(hit, shaker(0.5, 1.0, 99), 0.22)
    # ---- ô 9-16: điệp khúc
    base = 8 * 4
    t = 0.0
    for name, d in CHORUS:
        m.add((base + t) * beat, tone(hz(name) * 2, 1.4, BELL, 3.4), 0.26, pan=0.15)        # chuông, cao hơn một quãng tám
        m.add((base + t) * beat, tone(hz(name), 1.0, BOX, 4.0), 0.22, pan=-0.15)
        t += d
    for bar, ch in enumerate(CHORUS_CH):
        root, notes = CHORD[ch]
        for b in range(4):
            tb = (base + bar * 4 + b) * beat
            if b % 2 == 0:                                                                  # bass phách 1 và 3, hợp âm phách 2 và 4
                m.add(tb, tone(hz(root) * (1.0 if b == 0 else 1.5), 0.6, BASS, 5.0), 0.34)
            else:
                for nn in notes:
                    m.add(tb, tone(hz(nn), 0.45, BOX, 7.0), 0.09, pan=-0.35)
            m.add(tb, shaker(0.18, 1.0, bar * 8 + b), 0.11, pan=0.45)                       # lục lạc theo móc đơn
            m.add(tb + beat / 2, shaker(0.14, 1.0, bar * 8 + b + 500), 0.06, pan=0.45)
    # ---- ô 17-18: hợp âm kết
    end = 16 * 4 * beat
    for i, nn in enumerate(("C3", "G3", "C4", "E4", "G4", "C5", "E5", "G5", "C6")):
        m.add(end + i * 0.045, tone(hz(nn), 3.4, BOX if i < 5 else BELL, 1.1), 0.20 if i else 0.34, pan=(i - 4) * 0.1)
    m.add(end, shaker(0.6, 1.0, 7), 0.16)
    return m.render(path, total)


def kick(dur=0.22):
    """Trống trầm: sóng sin trượt từ 130 Hz xuống 48 Hz."""
    t = np.arange(int(SR * dur)) / SR
    f = 48.0 + 82.0 * np.exp(-t * 28.0)
    return np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t * 14.0)


def clap(dur=0.16, seed=0):
    """Tiếng vỗ tay: ba chùm tạp âm sát nhau."""
    r = np.random.default_rng(seed)
    n = int(SR * dur)
    x = np.diff(r.standard_normal(n + 1))
    t = np.arange(n) / SR
    env = sum(np.exp(-np.maximum(t - d, 0) * 60.0) * (t >= d) for d in (0.0, 0.011, 0.023))
    return x * env * 0.5


def jingle_loop(path, fps=24, frames_per_beat=10, repeats=1, lively=False):
    """Điệp khúc Jingle Bells 8 ô nhịp, lặp vòng liền mạch: đuôi vang của cuối vòng được cộng vào đầu vòng, không tắt
    dần ở cuối. repeats: ghi liền mấy vòng. lively: bản nhộn nhịp hơn (bass đi từng phách, lục lạc móc kép, chuông rải
    xen giữa các phách)."""
    beat = frames_per_beat / fps
    total = 8 * 4 * beat
    m = Mix(total + 3.0)
    t = 0.0
    for name, d in CHORUS:
        m.add(t * beat, tone(hz(name) * 2, 1.4, BELL, 3.4), 0.26, pan=0.15)
        m.add(t * beat, tone(hz(name), 1.0, BOX, 4.0), 0.22, pan=-0.15)
        t += d
    for bar, ch in enumerate(CHORUS_CH):
        root, notes = CHORD[ch]
        for b in range(4):
            tb = (bar * 4 + b) * beat
            if b % 2 == 0:
                m.add(tb, tone(hz(root) * (1.0 if b == 0 else 1.5), 0.6, BASS, 5.0), 0.34)
                m.add(tb, kick(), 0.30)
            else:
                for nn in notes:
                    m.add(tb, tone(hz(nn), 0.45, BOX, 7.0), 0.09, pan=-0.35)
                m.add(tb, clap(seed=bar * 4 + b), 0.10, pan=-0.2)
            m.add(tb, shaker(0.18, 1.0, bar * 8 + b), 0.11, pan=0.45)
            m.add(tb + beat / 2, shaker(0.14, 1.0, bar * 8 + b + 500), 0.06, pan=0.45)
            if lively:
                if b % 2 == 1:                                                              # bass đi cả phách 2 và 4 (quãng năm, quãng tám)
                    m.add(tb, tone(hz(root) * (1.5 if b == 1 else 2.0), 0.4, BASS, 6.0), 0.22)
                m.add(tb + beat / 2, tone(hz(notes[(b + 1) % 3]) * 2, 0.5, BELL, 6.0), 0.07, pan=0.5)   # chuông rải ở nửa phách
                m.add(tb + beat / 2, tone(hz(root) * 2, 0.3, BASS, 8.0), 0.12)                 # bass nảy ở nửa phách
                for q in (0.25, 0.75):                                                      # lục lạc móc kép
                    m.add(tb + beat * q, shaker(0.09, 1.0, bar * 16 + b * 4 + int(q * 4) + 900), 0.04, pan=-0.45)
    x = m.buf.copy()
    for delay, g in ((0.089, 0.22), (0.151, 0.16), (0.233, 0.11), (0.347, 0.07)):
        d = int(delay * SR)
        x[d:] += m.buf[:-d][:, ::-1] * g
    n = int(round(SR * total))
    loop = x[:n].copy()
    tail = x[n:]
    loop[:len(tail)] += tail[:n]                                  # đuôi vang quấn về đầu vòng
    loop = np.tanh(loop / (np.abs(loop).max() + 1e-9) * 1.4) / np.tanh(1.4) * 0.89
    loop = np.concatenate([loop] * repeats)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((loop * 32767).astype("<i2").tobytes())
    return path


def tempo_map(fps, segs):
    """segs: [(số phách, số khung mỗi phách)]. Trả về (hàm phách -> giây, tổng số giây, tổng số khung)."""
    edges, t, b = [], 0.0, 0.0
    for n, fpb in segs:
        edges.append((b, t, fpb / float(fps)))
        b += n
        t += n * fpb / float(fps)

    def at(beat):
        for b0, t0, sec in reversed(edges):
            if beat >= b0:
                return t0 + (beat - b0) * sec
        return 0.0
    return at, t, int(round(t * fps))


def snare(dur=0.14, seed=0):
    r = np.random.default_rng(seed)
    n = int(SR * dur)
    t = np.arange(n) / SR
    return (0.7 * np.diff(r.standard_normal(n + 1)) * 0.5 + 0.5 * np.sin(2 * math.pi * 190 * t)) * np.exp(-t * 30.0)


ENDING1 = [("F5", 1), ("F5", 1), ("F5", 1.5), ("F5", .5), ("F5", 1), ("E5", 1), ("E5", 1), ("E5", .5), ("E5", .5),
           ("E5", 1), ("D5", 1), ("D5", 1), ("E5", 1), ("D5", 2), ("G5", 2)]             # "...one-horse open sleigh, hey!" (kết lửng)


def jingle_build(path, fps, segs):
    """Bản lặp vòng có cao trào. segs = [(phách, khung mỗi phách)] cho 6 đoạn: chậm 16 phách (hộp nhạc, câu đầu của bài),
    trống chuyển 4, cao trào 48 hoặc 64, đi xuống 4 + 4 (chậm dần, thưa dần), kết 4 (hợp âm kết ngân). Cao trào luôn mở
    bằng câu "Jingle bells": 48 phách = câu chính, kết lửng, rồi nhắc lại câu cuối để kết; 64 phách = trọn điệp khúc như
    bài gốc, nửa sau nâng lên một cung. Cuối bài nối về đầu đoạn chậm; đuôi vang quấn vòng."""
    assert [n for n, _ in segs][:2] == [16, 4] and [n for n, _ in segs][3:] == [4, 4, 4] and segs[2][0] in (48, 64)
    at, total, _ = tempo_map(fps, segs)
    m = Mix(total + 3.0)
    # ---- đoạn chậm: hộp nhạc
    t = 0.0
    for name, d in VERSE:
        if t >= 16:
            break
        m.add(at(t), tone(hz(name), 1.8, BOX, 2.8), 0.24, pan=0.1)
        t += d
    for bar, ch in enumerate(VERSE_CH[:4]):
        root, notes = CHORD[ch]
        m.add(at(bar * 4), tone(hz(root) * 2, 2.4, BOX, 1.5), 0.11)
        for i, nn in enumerate(notes + [notes[1]]):
            m.add(at(bar * 4 + i), tone(hz(nn), 1.5, BOX, 2.4), 0.07, pan=-0.3)
        for b in (1, 3):
            m.add(at(bar * 4 + b), shaker(0.2, 1.0, bar * 4 + b), 0.04, pan=0.4)
    # ---- ô trống chuyển: móc đơn rồi móc kép, to dần; chuông vuốt lên
    hits = [16, 16.5, 17, 17.5] + [18 + 0.25 * i for i in range(8)]
    for i, b in enumerate(hits):
        u = i / (len(hits) - 1.0)
        m.add(at(b), snare(seed=i), 0.10 + 0.22 * u, pan=0.3 * math.sin(i))
        if b == int(b):
            m.add(at(b), kick(), 0.30)
    scale = ["C5", "E5", "G5", "C6", "E6", "G6", "C7", "E7"]
    for i, nn in enumerate(scale):
        m.add(at(18 + 2.0 * i / len(scale)), tone(hz(nn), 0.9, BELL, 4.0), 0.05 + 0.012 * i, pan=math.sin(i * 1.7) * 0.5)
    # ---- cao trào: 12 ô
    base = 20
    m.add(at(base), shaker(0.6, 1.0, 77), 0.22)
    for nn in ("C6", "E6", "G6"):
        m.add(at(base), tone(hz(nn), 2.0, BELL, 2.0), 0.10)
    half_a, half_b, t = [], [], 0.0
    for name, d in CHORUS:
        (half_a if t < 16 else half_b).append((name, d))
        t += d
    if segs[2][0] == 48:
        parts = [(half_a, CHORUS_CH[:4], 0), (ENDING1, ["F", "C", "G", "G"], 0), (half_b, CHORUS_CH[4:], 0)]
    else:
        parts = [(half_a, CHORUS_CH[:4], 0), (ENDING1, ["F", "C", "G", "G"], 0), (half_a, CHORUS_CH[:4], 2), (half_b, CHORUS_CH[4:], 2)]
    lift = 1.0
    for pi, (notes_, chords, semis) in enumerate(parts):
        lift = 2 ** (semis / 12.0)
        pb = base + pi * 16
        t = 0.0
        for name, d in notes_:
            m.add(at(pb + t), tone(hz(name) * 2 * lift, 1.3, BELL, 3.6), 0.26, pan=0.15)
            m.add(at(pb + t), tone(hz(name) * lift, 0.9, BOX, 4.2), 0.22, pan=-0.15)
            if pi >= 2:                                                                     # phần sau: thêm chuông cao một quãng tám
                m.add(at(pb + t), tone(hz(name) * 4 * lift, 0.9, BELL, 5.0), 0.08, pan=0.4)
            t += d
        if pi:                                                                              # trống dồn nửa ô dẫn vào mỗi phần sau
            for i in range(8):
                m.add(at(pb - 2 + 0.25 * i), snare(seed=40 + pi * 8 + i), 0.08 + 0.02 * i)
        for bar, ch in enumerate(chords):
            root, notes = CHORD[ch]
            for b in range(4):
                k = pb + bar * 4 + b
                sd = pi * 100 + bar * 4 + b
                if b % 2 == 0:
                    m.add(at(k), tone(hz(root) * lift * (1.0 if b == 0 else 1.5), 0.5, BASS, 5.5), 0.34)
                    m.add(at(k), kick(), 0.32)
                else:
                    for nn in notes:
                        m.add(at(k), tone(hz(nn) * lift, 0.4, BOX, 7.5), 0.09, pan=-0.35)
                    m.add(at(k), clap(seed=sd), 0.12, pan=-0.2)
                    m.add(at(k), tone(hz(root) * lift * (1.5 if b == 1 else 2.0), 0.35, BASS, 6.5), 0.22)
                m.add(at(k), shaker(0.16, 1.0, sd * 2), 0.11, pan=0.45)
                m.add(at(k + 0.5), shaker(0.12, 1.0, sd * 2 + 500), 0.07, pan=0.45)
                m.add(at(k + 0.5), tone(hz(notes[(b + 1) % 3]) * 2 * lift, 0.45, BELL, 6.5), 0.07, pan=0.5)
                m.add(at(k + 0.5), tone(hz(root) * 2 * lift, 0.25, BASS, 8.5), 0.12)
                for q in (0.25, 0.75):
                    m.add(at(k + q), shaker(0.08, 1.0, sd * 4 + int(q * 4) + 900), 0.04, pan=-0.45)
    # ---- đi xuống: hai ô, chậm dần và thưa dần (Fa, Sol), không trống
    down = base + segs[2][0]
    for bar, (ch, line) in enumerate((("F", ["A5", "F5", "C5", "A4"]), ("G", ["G5", "D5", "B4", "G4"]))):
        root, notes = CHORD[ch]
        g = 1.0 - 0.35 * bar
        m.add(at(down + bar * 4), tone(hz(root) * 2 * lift, 2.2, BASS, 2.5), 0.22 * g)
        for i, nn in enumerate(line):
            m.add(at(down + bar * 4 + i), tone(hz(nn) * lift, 1.6, BOX, 2.6), 0.20 * g, pan=0.1)
            m.add(at(down + bar * 4 + i), tone(hz(notes[i % 3]) * lift, 1.2, BOX, 3.0), 0.06 * g, pan=-0.3)
            m.add(at(down + bar * 4 + i), shaker(0.18, 1.0, 300 + bar * 4 + i), 0.07 * g * (1 - i / 6.0), pan=0.4)
    # ---- kết: hợp âm Đô rải lên, ngân
    end = down + 8
    for i, nn in enumerate(("C3", "G3", "C4", "E4", "G4", "C5", "E5", "G5", "C6")):
        m.add(at(end) + i * 0.05, tone(hz(nn) * lift, 3.2, BOX if i < 5 else BELL, 1.2), 0.20 if i else 0.32, pan=(i - 4) * 0.1)
    m.add(at(end), shaker(0.6, 1.0, 7), 0.12)
    x = m.buf.copy()
    for delay, g in ((0.089, 0.22), (0.151, 0.16), (0.233, 0.11), (0.347, 0.07)):
        d = int(delay * SR)
        x[d:] += m.buf[:-d][:, ::-1] * g
    n = int(round(SR * total))
    loop = x[:n].copy()
    tail = x[n:]
    loop[:len(tail)] += tail[:n]
    loop = np.tanh(loop / (np.abs(loop).max() + 1e-9) * 1.4) / np.tanh(1.4) * 0.89
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((loop * 32767).astype("<i2").tobytes())
    return path


if __name__ == "__main__":
    print(jingle_bells(sys.argv[1] if len(sys.argv) > 1 else paths.out("jingle_bells.wav")))
