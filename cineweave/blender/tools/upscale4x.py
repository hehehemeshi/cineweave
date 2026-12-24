"""Phóng ảnh lên 4 lần bằng Real-ESRGAN, bản anime 6 khối (hợp với tranh nét mực, màu phẳng). Chạy bằng CPU, chỉ cần torch.

    python tools/upscale4x.py ảnh_vào ảnh_ra

Trọng số (17 MB, giấy phép BSD-3) tự tải về art/comic/.up4/ ở lần chạy đầu. up4(path) có lưu đệm kết quả ở đó.
"""
import sys
import urllib.request
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

CACHE = Path(__file__).resolve().parents[1] / "art" / "comic" / ".up4"
URL = "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.2.4/RealESRGAN_x4plus_anime_6B.pth"


class RDB(nn.Module):
    def __init__(s, nf=64, gc=32):
        super().__init__()
        s.conv1 = nn.Conv2d(nf, gc, 3, 1, 1); s.conv2 = nn.Conv2d(nf + gc, gc, 3, 1, 1); s.conv3 = nn.Conv2d(nf + 2 * gc, gc, 3, 1, 1)
        s.conv4 = nn.Conv2d(nf + 3 * gc, gc, 3, 1, 1); s.conv5 = nn.Conv2d(nf + 4 * gc, nf, 3, 1, 1)
    def forward(s, x):
        l = lambda t: F.leaky_relu(t, 0.2)
        x1 = l(s.conv1(x)); x2 = l(s.conv2(torch.cat((x, x1), 1))); x3 = l(s.conv3(torch.cat((x, x1, x2), 1)))
        x4 = l(s.conv4(torch.cat((x, x1, x2, x3), 1))); x5 = s.conv5(torch.cat((x, x1, x2, x3, x4), 1))
        return x5 * 0.2 + x

class RRDB(nn.Module):
    def __init__(s):
        super().__init__(); s.rdb1, s.rdb2, s.rdb3 = RDB(), RDB(), RDB()
    def forward(s, x):
        return s.rdb3(s.rdb2(s.rdb1(x))) * 0.2 + x

class Net(nn.Module):
    def __init__(s, nb=6):
        super().__init__()
        s.conv_first = nn.Conv2d(3, 64, 3, 1, 1); s.body = nn.Sequential(*[RRDB() for _ in range(nb)]); s.conv_body = nn.Conv2d(64, 64, 3, 1, 1)
        s.conv_up1 = nn.Conv2d(64, 64, 3, 1, 1); s.conv_up2 = nn.Conv2d(64, 64, 3, 1, 1); s.conv_hr = nn.Conv2d(64, 64, 3, 1, 1); s.conv_last = nn.Conv2d(64, 3, 3, 1, 1)
    def forward(s, x):
        f = s.conv_first(x); f = f + s.conv_body(s.body(f))
        f = F.leaky_relu(s.conv_up1(F.interpolate(f, scale_factor=2, mode="nearest")), 0.2)
        f = F.leaky_relu(s.conv_up2(F.interpolate(f, scale_factor=2, mode="nearest")), 0.2)
        return s.conv_last(F.leaky_relu(s.conv_hr(f), 0.2))


_net = None


def enlarge(bgr, tile=192, pad=12):
    """Ảnh BGR uint8 -> ảnh BGR uint8 lớn gấp 4. Xử lý từng ô để vừa bộ nhớ."""
    global _net
    if _net is None:
        weights = CACHE / "RealESRGAN_x4plus_anime_6B.pth"
        if not weights.exists():
            CACHE.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(URL, weights)
        sd = torch.load(weights, map_location="cpu")
        _net = Net()
        _net.load_state_dict(sd.get("params_ema", sd.get("params", sd)))
        _net.eval()
    h, w = bgr.shape[:2]
    x = torch.from_numpy(np.ascontiguousarray(bgr[..., ::-1])).float().div(255).permute(2, 0, 1)[None]
    out = torch.zeros(1, 3, h * 4, w * 4)
    with torch.no_grad():
        for y in range(0, h, tile):
            for xx in range(0, w, tile):
                y0, y1, x0, x1 = max(y - pad, 0), min(y + tile + pad, h), max(xx - pad, 0), min(xx + tile + pad, w)
                o = _net(x[:, :, y0:y1, x0:x1])
                oy, ox = (y - y0) * 4, (xx - x0) * 4
                hh, ww = (min(y + tile, h) - y) * 4, (min(xx + tile, w) - xx) * 4
                out[:, :, y * 4:y * 4 + hh, xx * 4:xx * 4 + ww] = o[:, :, oy:oy + hh, ox:ox + ww]
    return (out[0].clamp(0, 1).permute(1, 2, 0).numpy()[..., ::-1] * 255 + 0.5).astype(np.uint8)


def up4(path):
    """Ảnh ở path phóng 4 lần; kết quả lưu đệm theo tên file và ngày sửa."""
    path = Path(path)
    hit = CACHE / f"{path.parent.name}__{path.stem}__{int(path.stat().st_mtime)}.png"
    if hit.exists():
        return cv2.imread(str(hit))
    CACHE.mkdir(parents=True, exist_ok=True)
    big = enlarge(cv2.imread(str(path)))
    cv2.imwrite(str(hit), big)
    return big


def enlarge_cached(bgr):
    """Như enlarge, có lưu đệm theo nội dung ảnh (cho ảnh dựng trong bộ nhớ)."""
    import hashlib
    hit = CACHE / f"mem__{hashlib.md5(bgr.tobytes()).hexdigest()[:16]}__{bgr.shape[1]}x{bgr.shape[0]}.png"
    if hit.exists():
        return cv2.imread(str(hit))
    CACHE.mkdir(parents=True, exist_ok=True)
    big = enlarge(bgr)
    cv2.imwrite(str(hit), big)
    return big


if __name__ == "__main__":
    cv2.imwrite(sys.argv[2], enlarge(cv2.imread(sys.argv[1])))
