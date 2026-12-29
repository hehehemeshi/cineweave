"""Vài tiếng động tổng hợp bằng mã (numpy), cho những tiếng không tìm được bản thu CC0 hợp: que vạch đất, chén rơi, Chén tự đầy.

Mỗi hàm nhận rng (và độ dài) và trả về mảng mono ở SR. tools/soundtrack.py dùng; các tiếng khác nằm ở assets/sounds."""
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000


def T(d):
    return np.arange(int(d * SR)) / SR


def norm(x, peak=1.0):
    return x / (np.abs(x).max() + 1e-9) * peak


def band(x, lo, hi, order=2):
    lo, hi = max(lo, 10), min(hi, SR * 0.48)
    return sosfilt(butter(order, (lo, hi), "band", fs=SR, output="sos"), x)


def low(x, f, order=2):
    return sosfilt(butter(order, f, "low", fs=SR, output="sos"), x)


def slow(rng, n, rate, lo=0.0, hi=1.0):
    """Đường ngẫu nhiên mềm, đổi khoảng rate lần mỗi giây."""
    k = max(4, int(n / SR * rate) + 4)
    p = np.linspace(0, k - 1, n)
    v = rng.random(k)
    i = np.clip(p.astype(int), 0, k - 2)
    t = p - i
    t = t * t * (3 - 2 * t)
    return lo + (hi - lo) * (v[i] * (1 - t) + v[i + 1] * t)


def put(out, x, at, g=1.0):
    i = int(at * SR)
    if i < 0:
        x, i = x[-i:], 0
    n = min(len(x), len(out) - i)
    if n > 0:
        out[i:i + n] += x[:n] * g


def ring(rng, parts, d, att=0.0005):
    """Vật rắn bị gõ: tổng các hoạ âm tắt dần. parts = [(tần số, biên độ, thời gian tắt)]."""
    t = T(d)
    x = sum(a * np.sin(2 * np.pi * f * t + rng.random() * 6.28) * np.exp(-t / tau) for f, a, tau in parts)
    return x * np.minimum(1, t / att)


def burst(rng, d, lo, hi, tau, att=0.001):
    t = T(d)
    return norm(band(rng.standard_normal(len(t)), lo, hi)) * np.exp(-t / tau) * np.minimum(1, t / att)


def room(x, rng, rt=1.4, wet=0.35, dark=3500):
    """Vang của phòng đá: chập với nhiễu tắt dần."""
    t = T(rt)
    ir = low(rng.standard_normal(len(t)), dark) * np.exp(-6.9 * t / rt)
    ir /= np.sqrt((ir ** 2).sum())
    pad = np.concatenate([x, np.zeros(len(t))])
    return pad + wet * fftconvolve(pad, ir)[:len(pad)]


def cupfall(rng):
    """Chén kim loại rơi xuống đá: nảy nhanh dần rồi lăn."""
    x = np.zeros(int(2.2 * SR))
    at, gap, g, f = 0.0, 0.34, 1.0, rng.uniform(820, 980)
    while gap > 0.018:
        put(x, ring(rng, [(f * rng.uniform(0.99, 1.01), 1, 0.12), (f * 2.42, 0.8, 0.09), (f * 4.1, 0.6, 0.05), (f * 6.3, 0.3, 0.03)], 0.5) + 0.5 * burst(rng, 0.5, 1500, 7000, 0.004), at, g)
        at, gap, g = at + gap, gap * 0.68, g * 0.72
    return norm(x)


def scratch(rng, d=0.5):
    n = int(d * SR)
    return norm(band(rng.standard_normal(n), 1100, 7000) * slow(rng, n, 30, 0.2, 1) * np.sin(np.pi * np.linspace(0, 1, n)) ** 0.5)


def shimmer(rng, d=3.5):
    x = np.zeros(int((d + 2.5) * SR))
    scale = [587.3, 740, 880, 1174.7, 1480, 1760, 2349.3, 2960, 3520]
    for k in range(30):
        f = scale[min(8, int(k / 30 * 7 + rng.integers(0, 3)))]
        put(x, ring(rng, [(f, 1, 0.7), (f * 2.76, 0.25, 0.25), (f * 5.4, 0.08, 0.1)], 2.4, 0.004), d * (k / 30) ** 0.85 * 0.8 + 0.05 * rng.random(), rng.uniform(0.3, 1) * (587 / f) ** 0.3)
    return norm(room(x, rng, 2.2, 0.6, 7000))
