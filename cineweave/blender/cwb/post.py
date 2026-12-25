"""Xử lý từng khung hình sau khi render (ảnh BGR uint8), cho hàm POST(khung, ảnh) của cảnh: mắt người sắp ngất nhìn nhoè và
tối dần, chớp sáng lúc bị đánh, tối dần cuối cảnh. Không cần bpy.
"""
import cv2
import numpy as np


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def ramp(f, f0, f1, a=0.0, b=1.0):
    """Giá trị đi từ a (ở khung f0) tới b (ở khung f1), mượt ở hai đầu."""
    return a + (b - a) * ease((f - f0) / max(f1 - f0, 1))


def fade(im, k):
    """k = 1: giữ nguyên; k = 0: đen hẳn."""
    return im if k >= 0.999 else np.clip(im.astype(np.float32) * max(k, 0.0), 0, 255).astype(np.uint8)


def flash(im, k, color=(255, 255, 255)):
    """Pha thêm màu sáng: k = 1 là trắng hẳn."""
    if k <= 0.001:
        return im
    return np.clip(im.astype(np.float32) * (1 - k) + np.array(color, np.float32) * k, 0, 255).astype(np.uint8)


def blur(im, sigma):
    """Nhoè cả khung, sigma tính theo phần nghìn bề ngang khung."""
    s = sigma * im.shape[1] / 1000.0
    return im if s < 0.3 else cv2.GaussianBlur(im, (0, 0), s)


def vignette(im, strength, inner=0.35, outer=0.95, center=(0.5, 0.5)):
    """Tối dần ra viền: từ bán kính inner (sáng nguyên) tới outer (tối đi strength), tính theo nửa đường chéo khung."""
    if strength <= 0.001:
        return im
    h, w = im.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot((x - center[0] * w) / w, (y - center[1] * h) / h) / (0.5 * np.hypot(1, 1))
    t = np.clip((d - inner) / max(outer - inner, 1e-3), 0, 1)
    t = t * t * (3 - 2 * t)
    return np.clip(im.astype(np.float32) * (1 - strength * t)[..., None], 0, 255).astype(np.uint8)


def ghost(im, dx, dy=0.0, alpha=0.35):
    """Hình đôi (mắt hoa): pha thêm một bản lệch đi (dx, dy) phần nghìn bề ngang khung."""
    if alpha <= 0.001 or (abs(dx) < 0.05 and abs(dy) < 0.05):
        return im
    h, w = im.shape[:2]
    m = np.float32([[1, 0, dx * w / 1000.0], [0, 1, dy * w / 1000.0]])
    moved = cv2.warpAffine(im, m, (w, h), borderMode=cv2.BORDER_REFLECT)
    return cv2.addWeighted(im, 1 - alpha, moved, alpha, 0)


def shake(im, dx, dy):
    """Rung máy: dời cả khung (phần nghìn bề ngang), mép lộ ra thì lấy ảnh soi gương."""
    if abs(dx) < 0.05 and abs(dy) < 0.05:
        return im
    h, w = im.shape[:2]
    m = np.float32([[1, 0, dx * w / 1000.0], [0, 1, dy * w / 1000.0]])
    return cv2.warpAffine(im, m, (w, h), borderMode=cv2.BORDER_REFLECT)
