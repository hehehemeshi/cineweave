"""Phông nền truyện tranh cho khung dọc 9:16 (art/comic/bg): nối thêm trời phía trên và nền đất phía dưới tranh gốc 16:9,
rồi phóng nét 4 lần.

    python tools/comic_plates.py [tên ...] [--sheet file.jpg]

Phần nối thêm dùng lại chính nét vẽ của tranh: màu nền lấy từ mép tranh, bụi cỏ là các bụi cỏ cắt ra từ tranh rồi rải lại.
Các bụi cỏ cao bị mép dưới tranh gốc cắt ngang thì xoá đi (nối xuống sẽ lộ vết cắt). Trong nhà thì nối tiếp nền gạch (soi
gương dải gạch sát mép tranh, giãn dần), tối dần về phía máy.
Ghi art/comic/bg/<tên>.jpg và plates.json: base = cao/rộng của tranh gốc, top = phần nối phía trên (theo bề ngang tranh).
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from upscale4x import enlarge_cached  # noqa: E402

HERE = Path(__file__).resolve().parents[1]
SRC = HERE / "samples" / "thiet-ke"
OUT = HERE / "art" / "comic" / "bg"

# top, bottom: phần nối thêm, tính theo bề ngang tranh. ground: cách nối phía dưới ("grass" nền cỏ, "floor" nền gạch, None
# không nối). clean: dải sát mép dưới (px) trong đó xoá các bụi cỏ bị cắt ngang.
# tones: hai sắc nền đất (RGB: mảng sáng, mảng sẫm). ink: nét mực là các điểm tối hơn mức này.
# donors: các ô (u0, v0, u1, v1) chỉ có cỏ, để lấy mẫu bụi cỏ. keep: khoảng u không xoá gì (bóng cây đổ dài ở mép phải).
# like: dùng lại mọi thông số của một phông khác. night: nhuộm ánh trăng, trời thành trời sao. moon: trăng bán nguyệt
# (u, v của tâm, bán kính; theo bề ngang tranh, v âm = phía trên mép tranh gốc). warm: ô cửa (u0, v0, u1, v1) hắt ánh bếp
# (warm_open: cỡ ô lọc bỏ nét mực mảnh khỏi mảng tối của ô cửa, cho ô cửa nhỏ). frost: phủ sương giá, tên kiểu ánh sáng trong FROSTS.
# palette: đổi bảng màu, các cặp (màu gốc, màu mới). vanish: điểm (u, v) nơi các vệt bóng cây trên đất hội tụ (ground "rays").
P = {
    "yard": dict(src="comic-v4/bg_yard.png", top=0.15, bottom=0.22, ground="grass", clean=110, seed=3, ink=92,
                 tones=((157, 174, 103), (140, 155, 92)),
                 donors=[(0.0, 0.76, 0.22, 0.86), (0.34, 0.75, 0.45, 0.97), (0.74, 0.74, 1.0, 0.93), (0.45, 0.91, 0.75, 0.97)]),
    "yard_dusk": dict(patch=((1022, 812, 1280, 880, 118), (880, 850, 972, 880, 102)), src="comic-v5/bg_yard_dusk.jpg", top=0.12, bottom=0.22, ground="grass", clean=110, seed=5, ink=48,
                      tones=((178, 92, 44), (163, 84, 42)), keep=(0.80, 1.0),
                      donors=[(0.36, 0.72, 0.46, 0.97), (0.46, 0.88, 0.80, 0.97), (0.0, 0.84, 0.24, 0.90)]),
    "door": dict(src="comic-v6/bg_door.png", top=0.0, bottom=0.20, ground="grass", clean=30, seed=7, ink=92,
                 tones=((164, 184, 107), (145, 161, 97)),
                 donors=[(0.0, 0.905, 0.38, 0.975), (0.64, 0.905, 1.0, 0.975)]),
    "room": dict(src="comic-v4/bg_room.png", top=0.0, bottom=0.20, ground="floor"),
    # phông đêm: chính tranh ban ngày, nhuộm ánh trăng (night_grade) rồi nối trời sao; nét vẽ giữ nguyên nên cùng một nét với s1-1
    "yard_night": dict(like="yard", night=True, top=0.62, moon=(0.570, 0.065, 0.021), warm=(0.270, 0.585, 0.330, 0.725), warm_open=7),
    "door_night": dict(like="door", night=True, warm=(0.385, 0.24, 0.62, 0.80)),
    # phông sương giá (s2-1): chính tranh ban ngày, cỏ và mái cỏ phủ sương muối (frost_grade), ánh rạng đông hoặc nắng sớm
    "yard_dawn": dict(like="yard", frost="dawn"),
    "yard_sun": dict(like="yard", frost="sun"),
    "door_dawn": dict(like="door", frost="dawn"),
    "yard_gold": dict(like="yard", frost="gold"), "door_gold": dict(like="door", frost="gold"),
    # s2-1: căn nhà lúc rạng đông, bếp đã tàn (model vẽ lại từ bg_room, bố cục giữ nguyên nên nối nền gạch như phông room)
    "room_cold": dict(src="comic-v9/bg_room_cold.jpg", top=0.0, bottom=0.20, ground="floor"),
    # s2-1: chuồng bò sau nhà lúc rạng đông và bìa rừng lúc mặt trời lên: đổi bảng màu (palette) cho khớp yard_dawn, yard_sun
    "byre": dict(src="comic-v9/bg_byre.jpg", top=0.12, bottom=0.22, ground="grass", even=True, clean=60, seed=4, ink=92,
                 tones=((211, 230, 252), (187, 210, 242)), donors=[(0.62, 0.62, 1.0, 0.86), (0.02, 0.78, 0.55, 0.92)],
                 palette=[((8, 8, 10), (8, 8, 10)), ((213, 232, 253), (186, 203, 213)), ((187, 210, 242), (162, 181, 196)),
                          ((172, 186, 205), (156, 180, 204)), ((203, 196, 210), (205, 204, 206)), ((244, 200, 212), (233, 214, 196)),
                          ((130, 143, 175), (130, 134, 144)), ((85, 98, 130), (92, 96, 106)), ((150, 163, 198), (148, 153, 163)), ((140, 170, 160), (158, 176, 188)),
                          ((85, 115, 110), (104, 122, 134)), ((60, 68, 90), (52, 56, 66)), ((120, 118, 125), (118, 116, 122)),
                          ((150, 130, 110), (146, 130, 114))]),
    "wood": dict(src="comic-v9/bg_wood.jpg", top=0.0, bottom=0.25, ground="rays", seed=6, ink=92, vanish=(0.695, 0.600),
                 tones=((253, 253, 253), (67, 108, 177)), donors=[(0.0, 0.74, 0.09, 0.97), (0.02, 0.72, 0.24, 0.84), (0.705, 0.80, 0.80, 0.97)],
                 palette=[((8, 8, 10), (8, 8, 10)), ((253, 253, 253), (246, 228, 204)), ((67, 108, 177), (168, 180, 193)),
                          ((255, 249, 220), (238, 232, 210)), ((245, 180, 180), (243, 202, 176)), ((250, 70, 80), (243, 128, 88)),
                          ((72, 82, 105), (88, 90, 100)), ((40, 47, 61), (40, 44, 54)), ((120, 125, 145), (142, 145, 153))]),
    # s2-2: căn buồng trên tháp Greyhallow lúc chập tối; ánh than đỏ gắt được kéo về cam ấm cho hợp ánh bếp ở các cảnh trước
    "bower": dict(src="comic-v10/bg_bower.jpg", top=0.0, bottom=0.20, ground="floor", ember=0.55, lift=0.13),
    "bower_night": dict(src="comic-v10/bg_bower_night.jpg", top=0.0, bottom=0.20, ground="floor", ember=0.45, roof=0.1075, lift=0.13),
    # ba phông khổ dọc vẽ sẵn đủ cao, không nối thêm: cửa buồng tháp nhìn từ trong, cầu thang xoáy, sân thành trước cổng
    "bowerdoor": dict(src="comic-v10/bg_bowerdoor.jpg", top=0.0, bottom=0.0, ground=None, ember=0.55, straw=True, lift=1.4, deep=(64, 58, 56), dim=(0.62, 0.50, 0.47)),
    "stair": dict(src="comic-v10/bg_stair.jpg", top=0.0, bottom=0.0, ground=None, dim=(0.62, 0.58, 0.55)),
    "gate": dict(src="comic-v10/bg_gate.jpg", top=0.0, bottom=0.0, ground=None, ember=0.35),
    # s2-3: nửa đêm không trăng (murk): sân thành (cổng khép: khoảng trời trong vòm cổng tô tối, close), bìa rừng; hai phông vẽ riêng
    "gate_night": dict(src="comic-v10/bg_gate.jpg", top=0.0, bottom=0.0, ground=None, murk=(0.27, 0.165, 0.125), close=(0.66, 0.50, 0.90, 0.705)),
    "wood_night": dict(like="wood", bottom=0.55, murk=(0.115, 0.066, 0.050), nosun=(0.710, 0.285, 0.125),
                       palette=[((8, 8, 10), (8, 8, 10)), ((253, 253, 253), (214, 214, 210)), ((67, 108, 177), (206, 208, 208)),
                                ((255, 249, 220), (168, 168, 172)), ((245, 180, 180), (168, 168, 172)), ((250, 70, 80), (168, 168, 172)),
                                ((72, 82, 105), (88, 90, 100)), ((40, 47, 61), (40, 44, 54)), ((120, 125, 145), (120, 124, 134))]),
    # s3-1: buồng tháp, cánh cửa khép (closed: vẽ thêm cánh cửa vào ô cửa mở); rạng sáng: hết ánh than, đá ngả xanh lạnh (cold)
    "bowerdoor_shut": dict(like="bowerdoor", closed=True),
    "bowerdoor_dawn": dict(like="bowerdoor", cold=(0.98, 0.90, 0.82), dim=(0.92, 0.84, 0.80)),
    "bowerdoor_shut_dawn": dict(like="bowerdoor", closed=True, cold=(0.98, 0.90, 0.82), dim=(0.92, 0.84, 0.80)),
    "gallows": dict(src="comic-v12/bg_gallows.jpg", top=0.0, bottom=0.0, ground=None, ember=0.35),
    # s3-2: đại sảnh sáng sớm (cửa ra sân bên trái) và chiếc bàn của lãnh chúa
    "hall": dict(src="comic-v13/bg_hall.jpg", top=0.0, bottom=0.0, ground=None, straw=True),
    "dais": dict(src="comic-v13/bg_dais.jpg", top=0.0, bottom=0.0, ground=None, pale=0.62, straw=True, lift=1.4, deep=(48, 44, 42)),
    # s3-3: mộ của Wynna bên nhà nguyện (cây thánh giá trên đầu hồi và chữ trên bia vẽ bằng mã)
    "grave": dict(src="comic-v13/bg_grave.jpg", top=0.0, bottom=0.0, ground=None, chapel=True),
    "postern": dict(src="comic-v11/bg_postern.jpg", top=0.0, bottom=0.0, ground=None, murk=(0.60, 0.48, 0.42)),
    "stair_torch": dict(src="comic-v11/bg_stair_torch.jpg", top=0.0, bottom=0.0, ground=None, ember=0.40),
}


def ember(im, k):
    """Ánh than đỏ rực -> cam ấm và dịu bớt: đổi màu các vùng đỏ no, k = mức đổi (0..1). Nét mực và vùng tối giữ nguyên."""
    f = im.astype(np.float32)
    b, g, r = f[..., 0], f[..., 1], f[..., 2]
    red = np.clip((r - np.maximum(g, b)) / 120.0, 0, 1) * k
    out = np.dstack([b * (1 - 0.10 * red), g + 0.42 * (r - g) * red, r * (1 - 0.16 * red)])
    return np.clip(out, 0, 255).astype(np.uint8)


def luma(im):
    return cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)


def lowpass(im, hide, sigma):
    """Làm mờ mà bỏ qua các điểm bị che (hide = 1): cho ra màu nền đất bên dưới nét vẽ."""
    w = (1.0 - hide.astype(np.float32))[..., None]
    num = cv2.GaussianBlur(im.astype(np.float32) * w, (0, 0), sigma)
    den = cv2.GaussianBlur(w, (0, 0), sigma)
    den = den[..., None] if den.ndim == 2 else den
    return num / np.maximum(den, 1e-3)


def not_ground(im, tones, far=24):
    """Các điểm không phải nền đất: màu cách xa cả hai sắc nền (nét mực, lá cỏ, đá...)."""
    f = im.astype(np.float32)
    d = np.min([np.linalg.norm(f - np.array(t[::-1], np.float32), axis=2) for t in tones], axis=0)
    return cv2.morphologyEx((d > far).astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))


def ground_tone(im, tones, sigma=16, hide=None):
    """Màu nền đất bên dưới nét vẽ. Chỗ bị che kín thì lấy màu từ xa hơn."""
    m = cv2.dilate(not_ground(im, tones), np.ones((7, 7), np.uint8))
    m = m if hide is None else np.maximum(m, hide)
    out, need = None, None
    for sg in (sigma, sigma * 3, sigma * 9, sigma * 30):
        seen = cv2.GaussianBlur(1.0 - m.astype(np.float32), (0, 0), sg)
        t = lowpass(im, m, sg)
        if out is None:
            out, need = t, seen < 0.3
        else:
            out[need] = t[need]
            need = need & (seen < 0.3)
    return out


def clean_bottom(im, p):
    """Xoá các bụi cỏ chạm mép dưới (bị mép tranh cắt ngang) trong dải clean px sát mép: cả nét mực lẫn phần lá tô màu."""
    h, w = im.shape[:2]
    ink = (luma(im) < p["ink"]).astype(np.uint8)
    solid = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19)))   # lá nằm giữa hai nét
    part = np.zeros((h, w), np.uint8)
    part[h - p["clean"]:] = np.maximum(solid, cv2.morphologyEx(not_ground(im, p["tones"]), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)))[h - p["clean"]:]
    if p.get("keep"):
        part[:, int(p["keep"][0] * w):int(p["keep"][1] * w)] = 0
    n, lab = cv2.connectedComponents(part, connectivity=8)
    touch = np.unique(lab[h - 2:][part[h - 2:] > 0])
    gone = np.isin(lab, touch[touch > 0]).astype(np.uint8)
    gone = cv2.morphologyEx(gone, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))   # cả bụi, kể cả kẽ lá
    gone = cv2.dilate(gone, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    gone[:h - p["clean"] - 8] = 0
    a = cv2.GaussianBlur(gone.astype(np.float32), (0, 0), 1.5)[..., None]
    return (im * (1 - a) + ground_tone(im, p["tones"], hide=cv2.dilate(gone, np.ones((5, 5), np.uint8))) * a).astype(np.uint8)


def tufts(im, p):
    """Cắt các bụi cỏ nhỏ (nét mực) trong các ô donors: danh sách (màu BGR, alpha)."""
    h, w = im.shape[:2]
    ink = (luma(im) < p["ink"]).astype(np.uint8)
    tone = luma(ground_tone(im, p["tones"], 10).astype(np.uint8))
    alpha = np.clip((tone - luma(im)) / np.maximum(tone - p["ink"] * 0.5, 1), 0, 1)
    grp = cv2.dilate(ink, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 7)))       # gom các nét của cùng một bụi
    out = []
    for u0, v0, u1, v1 in p["donors"]:
        x0, y0, x1, y1 = int(u0 * w), int(v0 * h), int(u1 * w), int(v1 * h)
        n, lab, st, _ = cv2.connectedComponentsWithStats(grp[y0:y1, x0:x1], connectivity=8)
        for i in range(1, n):
            x, y, bw, bh, area = st[i]
            if not (20 <= bw <= 90 and 9 <= bh <= 44 and bw >= 1.4 * bh) or x == 0 or y == 0 or x + bw >= x1 - x0 or y + bh >= y1 - y0:
                continue
            sl = np.s_[y0 + y:y0 + y + bh, x0 + x:x0 + x + bw]
            a = alpha[sl] * (lab[y:y + bh, x:x + bw] == i)
            if a.sum() < 40 or a.sum() > 0.3 * bw * bh:                                    # bỏ mảng mực đặc (không phải bụi cỏ)
                continue
            out.append((im[sl].copy(), a.astype(np.float32)))
    return out


def stamp(dst, sprite, x, y):
    bgr, a = sprite
    h, w = a.shape
    H, W = dst.shape[:2]
    if x < 0 or y < 0 or x + w > W or y + h > H:
        return
    roi = dst[y:y + h, x:x + w].astype(np.float32)
    dst[y:y + h, x:x + w] = (roi * (1 - a[..., None]) + bgr * a[..., None]).astype(np.uint8)


def grass_below(im, px, p, rng):
    """Nối px dòng nền cỏ phía dưới ảnh (đã xoá bụi cỏ bị cắt): hai sắc sáng/sẫm thành mảng dài, nối tiếp các mảng ở mép tranh."""
    h, w = im.shape[:2]
    light, dark = (np.array(t[::-1], np.float32) for t in p["tones"])
    tone = ground_tone(im, p["tones"])
    edge = cv2.GaussianBlur(tone[h - 8:h - 1].mean(0)[None], (0, 0), 6)[0]              # màu nền ở mép dưới, theo từng cột
    at_edge = np.clip(((edge - light) * (dark - light)).sum(1) / ((dark - light) ** 2).sum(), -0.3, 1.3)   # 0 = sáng, 1 = sẫm
    def field(cy, cx):
        return cv2.resize(rng.standard_normal((px // cy + 3, w // cx + 3)).astype(np.float32), (w, px), interpolation=cv2.INTER_CUBIC)
    n = field(64, 360) + 0.45 * field(34, 170)
    ramp = np.clip(np.arange(px) / 60.0, 0, 1)[:, None]
    m = 1 / (1 + np.exp(-(n * ramp + (at_edge[None] * 2 - 1) * (1 - ramp) * 1.2) / 0.035))    # bờ mảng mềm cỡ vài px
    keep = (1 - np.clip(np.arange(px) / 14.0, 0, 1))[:, None, None]                    # sát mép: giữ đúng màu của tranh
    ext = (light * (1 - m[..., None]) + dark * m[..., None]) * (1 - keep) + edge[None] * keep
    out = np.vstack([im, np.clip(ext, 0, 255).astype(np.uint8)])
    sprites = tufts(im, p)
    if sprites:
        for gy in range(h - 4, h + px - 30, 54):                                         # rải bụi cỏ: gần máy thì to hơn
            for gx in range(-40, w, 118):
                if rng.random() < 0.36:
                    continue
                bgr, a = sprites[rng.integers(len(sprites))]
                k = 1.05 + 0.9 * (gy - h + 4) / px + rng.uniform(-0.1, 0.15)
                bgr = cv2.resize(bgr, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
                a = cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
                if rng.random() < 0.5:
                    bgr, a = bgr[:, ::-1], a[:, ::-1]
                stamp(out, (bgr, np.clip(a, 0, 1)), gx + int(rng.uniform(0, 90)), gy + int(rng.uniform(0, 36)))
    return out


def floor_below(im, px, band=56, legs=0.845, k0=1.3, k1=2.6, wide=0.5, cu=0.45):
    """Trong nhà: nối px dòng nền gạch phía dưới tranh. Dải band px sát mép tranh (chỉ có gạch nền) được soi gương xuống,
    hết dải thì soi ngược trở lại, cứ thế; nét gạch liền qua mọi chỗ nối vì hai bên chỗ nối là ảnh gương của nhau. Càng xuống
    dưới (càng gần máy) gạch càng to: kéo giãn dọc từ k0 tới k1 lần, giãn ngang quanh u = cu tới 1 + wide lần.
    legs: từ u này sang phải có chân ghế chạm mép tranh; ở đó lấy gạch của dải bên trái lật sang để chân ghế không soi bóng
    xuống nền (phần nối dưới chân ghế vì thế không khớp nét với tranh: đừng đặt khung hình vào góc đó)."""
    h, w = im.shape[:2]
    src = im.copy()
    x0 = int(legs * w)
    src[h - band:, x0:] = src[h - band:, 2 * x0 - w:x0][:, ::-1]
    r = np.arange(px, dtype=np.float32)
    t = px / (k1 - k0) * np.log((k0 + (k1 - k0) * r / px) / k0)                          # đã đi bao nhiêu dòng của dải gạch
    tri = np.abs((t + band) % (2 * band) - band)                                         # 0 ở mép tranh, band ở đầu trên của dải
    my = np.repeat((h - 1 - np.clip(tri, 0, band - 1))[:, None], w, 1).astype(np.float32)
    m = (1 + wide * r / px)[:, None]
    mx = (cu * w + (np.arange(w, dtype=np.float32)[None] - cu * w) / m).astype(np.float32)
    ext = cv2.remap(src, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    return np.vstack([im, ext])


def scatter(out, sprites, h, px, rng, rows=54, cols=118, odds=0.64):
    """Rải bụi cỏ xuống px dòng nối thêm bên dưới dòng h: gần máy thì to hơn."""
    w = out.shape[1]
    for gy in range(h - 4, h + px - 30, rows):
        for gx in range(-40, w, cols):
            if rng.random() > odds:
                continue
            bgr, a = sprites[rng.integers(len(sprites))]
            k = 1.05 + 0.9 * (gy - h + 4) / px + rng.uniform(-0.1, 0.15)
            bgr = cv2.resize(bgr, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
            a = cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
            if rng.random() < 0.5:
                bgr, a = bgr[:, ::-1], a[:, ::-1]
            stamp(out, (bgr, np.clip(a, 0, 1)), gx + int(rng.uniform(0, 90)), gy + int(rng.uniform(0, 36)))
    return out


def rays_below(im, px, p, rng, band=96):
    """Nối px dòng đất có các vệt bóng cây toả ra từ điểm vanish: mỗi điểm mới lấy màu (sáng hay bóng) của tia đi qua nó, theo
    đa số các điểm không phải nét mực trên tia ấy trong 26 dòng sát mép. Bụi cỏ bị mép tranh cắt ngang (trong band dòng sát mép) thì xoá, rải bụi mới."""
    h, w = im.shape[:2]
    vx, vy = p["vanish"][0] * w, p["vanish"][1] * h
    light, dark = (np.array(t[::-1], np.float32) for t in p["tones"])
    f = im.astype(np.float32)
    dl, dd = np.linalg.norm(f - light, axis=2), np.linalg.norm(f - dark, axis=2)
    seen = (np.minimum(dl, dd) < 40).astype(np.float32)
    blue = (dd < dl).astype(np.float32) * seen
    x = np.arange(-w, 2 * w, dtype=np.float32)                                            # vị trí của tia trên dòng mép (h - 1)
    num = den = 0
    for y in range(h - 26, h):
        at = (vx + (x - vx) * (y - vy) / (h - 1 - vy)).astype(np.float32)[None]
        row = np.full_like(at, y)
        num = num + cv2.remap(blue, at, row, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[0]
        den = den + cv2.remap(seen, at, row, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[0]
    vote = cv2.GaussianBlur((num / np.maximum(den, 1e-3))[None], (0, 0), 2)[0]
    yy, xx = np.mgrid[h - band:h + px, 0:w].astype(np.float32)
    at = vx + (xx - vx) * (h - 1 - vy) / (yy - vy) + w                                    # chỉ số trong x
    m = cv2.remap(vote[None].astype(np.float32), at, np.zeros_like(at), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    m = np.clip((m - 0.5) / 0.12 + 0.5, 0, 1)[..., None]
    flat = light * (1 - m) + dark * m
    out = np.vstack([f, flat[band:]])
    ink = (luma(im)[h - band:] < 78).astype(np.uint8)                                       # nét chạm mép dưới: xoá cả bụi
    n, lab = cv2.connectedComponents(cv2.dilate(ink, np.ones((5, 9), np.uint8)))
    gone = np.isin(lab, [i for i in np.unique(lab[-30:]) if i]).astype(np.float32)
    a = cv2.GaussianBlur(cv2.dilate(gone, np.ones((5, 5), np.uint8)), (0, 0), 0.8)[..., None]
    out[h - band:h] = out[h - band:h] * (1 - a) + flat[:band] * a
    return scatter(np.clip(out, 0, 255).astype(np.uint8), tufts(im, p), h, px, rng, cols=100)


def repaint(im, pairs, width=26.0):
    """Đổi bảng màu: mỗi điểm ảnh dịch màu theo các cặp (màu gốc, màu mới) gần nó nhất, chuyển mềm giữa các cặp."""
    f = im.astype(np.float32)
    num, den = np.zeros_like(f), np.zeros(f.shape[:2], np.float32)
    d2 = [((f - np.array(a[::-1], np.float32)) ** 2).sum(2) for a, _ in pairs]
    near = np.min(d2, axis=0)
    for q, (a, b) in zip(d2, pairs):
        k = np.exp((near - q) / (2 * width ** 2))
        num += k[..., None] * (np.array(b[::-1], np.float32) - np.array(a[::-1], np.float32))
        den += k
    return np.clip(f + num / den[..., None], 0, 255).astype(np.uint8)


SOFT = 0.0013                                                                            # độ mờ hậu cảnh, theo bề ngang tranh
NIGHT = (20, 13, 12)                                                                     # BGR: bóng tối hơi xanh như trần nhà


def shade(h, w, px, start=0.985, full=0.80):
    """Lớp phủ trong suốt -> tối dần xuống dưới (BGRA, cỡ nhỏ): nền nhà ở gần máy chìm dần vào bóng tối, từ v = start
    tới đáy phần nối thêm (ở đó đậm full)."""
    y = np.arange(h + px, dtype=np.float32)
    t = np.clip((y - start * h) / (h + px - start * h), 0, 1)
    t = t * t * (3 - 2 * t) * full
    out = np.zeros((h + px, w, 4), np.uint8)
    out[..., :3] = NIGHT
    out[..., 3] = (t * 255)[:, None]
    return cv2.resize(out, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)


def sky_above(im, px, rng, even=False):
    """Nối px dòng trời phía trên: màu trời ở mép trên kéo lên, đậm dần theo đà sẵn có, thêm vài vệt mây mềm.
    even: mép trên có chỗ không phải trời (nóc nhà chạm mép): lấy một màu trời đều cho cả bề ngang."""
    h, w = im.shape[:2]
    f = im.astype(np.float32)
    edge = cv2.GaussianBlur(f[1:9].mean(0)[None], (0, 0), 60)[0]
    far = np.full_like(edge, np.median(f[1:9].reshape(-1, 3), axis=0) if even else edge.mean(0))
    edge = far if even else edge
    slope = (f[0:16].mean((0, 1)) - f[90:130].mean((0, 1))) / 102.0                      # đổi màu mỗi px khi lên cao
    d = np.arange(px, 0, -1, dtype=np.float32)[:, None, None]                           # khoảng cách tới mép tranh gốc
    t = np.clip(d / 90.0, 0, 1)
    sky = edge[None] * (1 - t) + far[None] * t + np.clip(slope * d * 0.55, -26, 26)
    lum = luma(im[:int(h * 0.3)])
    cloud = f[:int(h * 0.3)][lum >= np.percentile(lum, 96)].mean(0)                      # màu mây sáng nhất trong tranh
    veil = np.zeros((px, w), np.float32)
    for _ in range(3):
        cx, cy = int(rng.uniform(0.1, 0.9) * w), int(rng.uniform(0.15, 0.7) * px)
        cv2.ellipse(veil, (cx, cy), (int(rng.uniform(150, 330)), int(rng.uniform(7, 15))), rng.uniform(-2, 2), 0, 360, 1.0, -1)
    veil = cv2.GaussianBlur(veil, (0, 0), 26, sigmaY=7)[..., None] * 0.55
    sky = sky * (1 - veil) + cloud * veil
    return np.vstack([np.clip(sky, 0, 255).astype(np.uint8), im])


def night_above(im, px, rng, p):
    """Nối px dòng trời đêm phía trên: màu trời ở mép trên kéo lên, sẫm dần về đỉnh trời (zenith = độ sẫm), rải sao
    (stars = số sao mỗi điểm ảnh)."""
    h, w = im.shape[:2]
    f = im.astype(np.float32)
    edge = cv2.GaussianBlur(f[1:9].mean(0)[None], (0, 0), 60)[0]
    zen = edge.mean(0) * p.get("zenith", 0.7)
    d = np.arange(px, 0, -1, dtype=np.float32)[:, None, None]
    t = np.clip(d / px, 0, 1) ** 0.85
    sky = edge[None] * (1 - t) + zen[None, None] * t
    lay = stars((px, w), rng, p)[..., None]
    sky = sky * (1 - lay) + np.array(STAR, np.float32) * lay
    return np.vstack([np.clip(sky, 0, 255).astype(np.uint8), im])


SKY = (74, 40, 24)                                                                       # BGR: trời đêm sát chân trời
MOONLIGHT = (0.62, 0.36, 0.24)                                                           # BGR: nhân màu dưới trăng (ánh sáng tuyến tính)


def night_grade(im, p, h0):
    """Tranh ban ngày -> đêm trăng: bớt màu, nhân sắc xanh lam trong ánh sáng tuyến tính; nét mực giữ nguyên. Trời (mảng
    sáng nối với mép trên) thành màu trời đêm phẳng. h0: chiều cao tranh gốc (im đã nối thêm nền đất). Trả về (tranh, mặt nạ trời)."""
    f = (im.astype(np.float32) / 255) ** 2.2
    g = f.mean(2, keepdims=True)
    k = p.get("colour", 0.5)
    out = np.clip((f * k + g * (1 - k)) * np.array(MOONLIGHT, np.float32) * p.get("gain", 1.0), 0, 1) ** (1 / 2.2) * 255
    h, w = im.shape[:2]
    sky = np.zeros((h, w), np.uint8)
    if p.get("top"):
        bright = (im.min(2) > 150).astype(np.uint8)                                      # trời xanh nhạt và mây
        n, lab = cv2.connectedComponents(bright)
        ids = np.unique(lab[0][bright[0] > 0])
        sky = cv2.dilate(np.isin(lab, ids[ids > 0]).astype(np.uint8), np.ones((3, 3), np.uint8))
        a = cv2.GaussianBlur(sky.astype(np.float32), (0, 0), 0.7)[..., None]
        out = out * (1 - a) + np.array(SKY, np.float32) * a
    if p.get("warm"):                                                                    # ô cửa mở: trong nhà hắt ánh bếp
        u0, v0, u1, v1 = p["warm"]
        x0, y0, x1, y1 = int(u0 * w), int(v0 * h0), int(u1 * w), int(v1 * h0)
        hole = np.zeros((h, w), np.float32)
        hole[y0:y1, x0:x1] = (luma(im)[y0:y1, x0:x1] < 14)
        if p.get("warm_open"):                                                           # ô cửa nhỏ: bỏ nét mực của khung cửa ra khỏi mặt nạ
            k = np.ones((p["warm_open"],) * 2, np.uint8)
            hole = cv2.dilate(cv2.morphologyEx(hole, cv2.MORPH_OPEN, k), np.ones((3, 3), np.uint8))
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.hypot((xx - (x0 + x1) / 2) / (x1 - x0), (yy - (y0 * 0.25 + y1 * 0.75)) / (y1 - y0))
        t = np.clip(1 - d / 0.75, 0, 1)[..., None]
        glow = np.array((14, 30, 62), np.float32) * (1 - t) + np.array((40, 96, 176), np.float32) * t
        a = cv2.GaussianBlur(hole, (0, 0), 0.8)[..., None]
        out = out * (1 - a) + glow * a
    return np.clip(out, 0, 255).astype(np.uint8), sky


# Sương giá. Mỗi kiểu ánh sáng: frost = hai sắc sương muối thay cho hai sắc cỏ (BGR: mảng sáng, mảng sẫm); tint = nhân màu
# mọi thứ không phải trời (ánh sáng tuyến tính); colour = phần màu giữ lại; sky = nhân màu trời ở đỉnh trời và ở chân trời.
FROSTS = {
    "dawn": dict(frost=((240, 232, 222), (222, 204, 188)), tint=(0.90, 0.80, 0.72), colour=0.75,
                 sky=((0.92, 0.80, 0.72), (0.84, 0.86, 1.0))),
    "sun": dict(frost=((232, 240, 250), (232, 212, 196)), tint=(0.86, 0.96, 1.04), colour=1.0,
                sky=((1.0, 0.95, 0.88), (0.80, 0.97, 1.08))),
    # chiều muộn mùa xuân (s3-3): cỏ vẫn xanh (rime=0), nắng thấp vàng ấm, chân trời vàng cam
    "gold": dict(rime=0.0, frost=((240, 232, 222), (222, 204, 188)), tint=(0.50, 0.80, 1.06), colour=1.0,
                 sky=((0.80, 0.86, 1.02), (0.34, 0.72, 1.06))),
}


def frost_grade(im, kind, p):
    """Tranh ban ngày -> sáng sớm sương giá: mọi mảng ngả xanh lá (cỏ, mái cỏ) đổi sang hai sắc trắng của sương muối, theo
    đúng mảng sáng/sẫm sẵn có của cỏ; nét mực và mọi thứ khác giữ nguyên, rồi nhuộm ánh sáng (FROSTS). Trời (mảng sáng nối
    với mép trên) nhuộm riêng: đỉnh trời một màu, chân trời một màu."""
    q = FROSTS[kind]
    f = im.astype(np.float32)
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(np.float32)
    hue, sat, val = hsv[..., 0], hsv[..., 1] / 255, hsv[..., 2] / 255
    green = np.clip((hue - 24) / 6, 0, 1) * np.clip((64 - hue) / 8, 0, 1) * np.clip((sat - 0.10) / 0.12, 0, 1)
    green *= np.clip((val - 0.30) / 0.18, 0, 1)                                           # nét mực và ô cửa tối: không phải cỏ
    light, dark = (np.array(t[::-1], np.float32) for t in p["tones"])
    y = luma(im)
    yl, yd = float(luma(light[None, None].astype(np.uint8))[0, 0]), float(luma(dark[None, None].astype(np.uint8))[0, 0])
    t = np.clip((y - yd) / max(yl - yd, 1.0), -2.5, 1.5)[..., None]                       # 1 = mảng cỏ sáng, 0 = mảng sẫm, âm = mái cỏ, bóng
    fl, fd = (np.array(c, np.float32) for c in q["frost"])
    rime = np.where(t >= 0, fd + (fl - fd) * t, fd * (1 + 0.10 * t))                      # tối hơn mảng sẫm: cùng sắc, chỉ sẫm đi
    a = (green * 0.90 * q.get("rime", 1.0))[..., None]
    f = f * (1 - a) + rime * a
    h, w = im.shape[:2]
    bright = (im.min(2) > 150).astype(np.uint8)
    n, lab = cv2.connectedComponents(bright)
    ids = np.unique(lab[0][bright[0] > 0])
    sky = cv2.GaussianBlur(np.isin(lab, ids[ids > 0]).astype(np.float32), (0, 0), 0.8)[..., None] if bright[0].any() else np.zeros((h, w, 1), np.float32)
    lin = (np.clip(f, 0, 255) / 255) ** 2.2
    g = lin.mean(2, keepdims=True)
    land = (lin * q["colour"] + g * (1 - q["colour"])) * np.array(q["tint"], np.float32)
    rows = np.nonzero(sky[..., 0].max(1) > 0.5)[0]
    if len(rows):
        k = np.clip((np.arange(h, dtype=np.float32) - rows[0]) / max(rows[-1] - rows[0], 1), 0, 1)[:, None, None] ** 1.6
        air = lin * (np.array(q["sky"][0], np.float32) * (1 - k) + np.array(q["sky"][1], np.float32) * k)
        land = land * (1 - sky) + air * sky
    return (np.clip(land, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)


def stars(shape, rng, p, mask=None):
    """Lớp sao (0..1): chấm sáng nhỏ, thưa, thỉnh thoảng một ngôi to hơn."""
    h, w = shape
    lay = np.zeros((h, w), np.float32)
    sizes, odds = (0.55, 0.8, 1.05, 1.5, 2.1), (0.34, 0.30, 0.2, 0.12, 0.04)
    for _ in range(int(p.get("stars", 3.5e-4) * h * w)):
        x, y = rng.uniform(2, w - 2), rng.uniform(2, h - 3)
        r = sizes[int(rng.choice(len(sizes), p=odds))]
        cv2.circle(lay, (int(x * 16), int(y * 16)), int(r * 16), float(rng.uniform(0.5, 1.0)), -1, cv2.LINE_AA, shift=4)
    return lay if mask is None else lay * (cv2.erode(mask, np.ones((9, 9), np.uint8)) > 0)


STAR = (250, 242, 238)                                                                   # BGR


def moon(im, cx, cy, r):
    """Trăng bán nguyệt kiểu truyện tranh: nửa đĩa màu kem, viền mực xanh sẫm, quầng sáng mờ."""
    f = im.astype(np.float32)
    h, w = im.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot(xx - cx, yy - cy)
    halo = np.clip(1 - d / (r * 4.5), 0, 1)[..., None] ** 2 * 0.22
    f = f * (1 - halo) + np.array((150, 120, 96), np.float32) * halo
    S = 8                                                                                # vẽ ở cỡ lớn rồi thu lại cho mượt
    x0, y0, n = int(cx - r * 1.5), int(cy - r * 1.5), int(r * 3)
    big = np.zeros((n * S, n * S), np.uint8)
    c = (n * S // 2, n * S // 2)
    cv2.ellipse(big, c, (int(r * S), int(r * S)), -22, -90, 90, 255, -1, cv2.LINE_AA)      # nửa đĩa, nghiêng nhẹ
    line = cv2.dilate(big, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(1.6 * S) | 1, int(1.6 * S) | 1)))
    disc = cv2.resize(big, (n, n), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
    line = cv2.resize(line, (n, n), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
    roi = f[y0:y0 + n, x0:x0 + n]
    roi[:] = roi * (1 - line) + np.array((58, 30, 20), np.float32) * line
    roi[:] = roi * (1 - disc) + np.array((206, 232, 240), np.float32) * disc
    return np.clip(f, 0, 255).astype(np.uint8)


def murk(ext, p):
    """Đêm không trăng: bớt màu, nhân sắc xanh tối; cửa sổ đỏ của tháp vẫn sáng. Làm sau khi phóng to: phóng một bức tranh đã
    tối thì model phóng ảnh tự bày ra các vệt đen loang trong mảng tối."""
    H, W = ext.shape[:2]
    f = (ext.astype(np.float32) / 255) ** 2.2
    red = np.clip((ext[..., 2].astype(np.float32) - np.maximum(ext[..., 0], ext[..., 1]) - 95) / 40, 0, 1)
    red[int(0.30 * H):] = 0
    red = np.clip(cv2.GaussianBlur(cv2.morphologyEx(red, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), (0, 0), W / 720), 0, 1)[..., None]
    g = f.mean(2, keepdims=True)
    dark = (f * 0.35 + g * 0.65) * np.array(p["murk"], np.float32)
    if p.get("close"):
        u0, v0, u1, v1 = p["close"]
        hole = np.zeros((H, W), np.float32)
        sl = np.s_[int(v0 * H):int(v1 * H), int(u0 * W):int(u1 * W)]
        e = ext[sl].astype(np.float32)
        hole[sl] = (e[..., 2] - e[..., 0] > 26)
        hole = cv2.GaussianBlur(cv2.dilate(hole, np.ones((3, 3))), (0, 0), W / 1000)[..., None]
        dark = dark * (1 - hole) + np.array((0.0045, 0.0032, 0.0030), np.float32) * hole
    return (np.clip(dark * (1 - red) + f * red, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)


def close_door(im):
    """Phông bowerdoor (720 x 1280): cánh cửa gỗ khép kín ô cửa, cùng màu gỗ và hai đai sắt cùng độ cao với cánh cửa đang mở."""
    K, rng = 4, np.random.default_rng(8)
    ox, oy = 340, 300
    hole = [(101, 680), (101, 215), (108, 190), (122, 165), (145, 140), (165, 125), (190, 113), (215, 109), (235, 112), (255, 122), (275, 141),
            (290, 165), (300, 195), (305, 235), (305, 702)]
    P = lambda pts: np.round((np.array(pts, float) + (ox, oy)) * K).astype(np.int32)
    big = cv2.resize(im, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
    wood = np.median(im[oy + 240:oy + 360, ox + 106:ox + 185].reshape(-1, 3).astype(float), axis=0)
    ink = (6, 6, 8)
    leaf = np.full_like(big, 0)
    leaf[:] = wood
    base = lambda x: 680 + (x - 101) * 22 / 204                             # chân cửa hơi chúc về bên phải
    xs = np.linspace(101, 305, 8)
    for i, x in enumerate(xs[:-1]):                                         # bảy tấm ván, đậm nhạt khác nhau một chút
        cv2.fillPoly(leaf, [P([(x, 80), (xs[i + 1], 80), (xs[i + 1], 720), (x, 720)])], tuple(wood * (1 + 0.07 * (-1) ** i * rng.uniform(0.4, 1))))
        for _ in range(7):                                                  # vân gỗ
            gx, gy, n = x + rng.uniform(6, 23), rng.uniform(120, 640), rng.uniform(14, 60)
            pts = [(gx + rng.uniform(-1.2, 1.2), gy + n * t) for t in (0, .33, .66, 1)]
            cv2.polylines(leaf, [P(pts)], False, ink, round(1.3 * K), cv2.LINE_AA)
    for x in xs[1:-1]:
        cv2.polylines(leaf, [P([(x + 0.8 * np.sin(y / 37 + x), y) for y in range(90, 720, 12)])], False, ink, round(1.8 * K), cv2.LINE_AA)
    for y in (378, 608):                                                    # hai đai sắt
        band = [(101, y - 8), (296, y - 4), (301, y + 3), (296, y + 11), (101, y + 9)]
        cv2.fillPoly(leaf, [P(band)], tuple(wood * 0.62))
        cv2.polylines(leaf, [P(band)], True, ink, round(1.8 * K), cv2.LINE_AA)
        for x in xs[:-1] + 14:
            cv2.circle(leaf, tuple(P([(x, y + 1)])[0]), round(2.6 * K), tuple(wood * 1.35), -1, cv2.LINE_AA)
            cv2.circle(leaf, tuple(P([(x, y + 1)])[0]), round(2.6 * K), ink, round(1.0 * K), cv2.LINE_AA)
    c = tuple(P([(283, 487)])[0])                                           # vòng kéo cửa
    cv2.circle(leaf, c, 11 * K, ink, 5 * K, cv2.LINE_AA)
    cv2.circle(leaf, c, 11 * K, tuple(wood * 1.25), 2 * K, cv2.LINE_AA)
    cv2.circle(leaf, (c[0], c[1] - 12 * K), 4 * K, ink, -1, cv2.LINE_AA)
    m = np.zeros(big.shape[:2], np.uint8)
    cv2.fillPoly(m, [P(hole)], 255, cv2.LINE_AA)
    d = cv2.distanceTransform((m > 127).astype(np.uint8), cv2.DIST_L2, 5) / K
    leaf = leaf * (0.55 + 0.45 * np.clip(d / 9, 0, 1))[..., None]             # vành cửa đổ bóng lên cánh
    a = (m / 255.0)[..., None]
    big = (big * (1 - a) + leaf * a).astype(np.uint8)
    cv2.polylines(big, [P(hole)], True, ink, round(2.2 * K), cv2.LINE_AA)
    return cv2.resize(big, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_AREA)


def chapel(im):
    """Model vẽ nhà nguyện giống hệt nhà của Ermyn và để trống tấm bia: thêm thánh giá đá trên đầu hồi, khắc tên WYNNA."""
    from PIL import ImageFont, Image, ImageDraw
    k, h, w = 4, *im.shape[:2]
    big = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    x, y, a, up, arm = 100, 358, 6, 78, 24
    cross = [(x - a - 4, y), (x - a, y - up + 34), (x - arm, y - up + 34), (x - arm, y - up + 21), (x - a, y - up + 21), (x - a, y - up), (x + a, y - up),
             (x + a, y - up + 21), (x + arm, y - up + 21), (x + arm, y - up + 34), (x + a, y - up + 34), (x + a + 4, y)]
    c = [np.array(cross, np.int32) * k]
    cv2.fillPoly(big, c, (168, 166, 166), cv2.LINE_AA)
    cv2.polylines(big, c, True, (10, 8, 8), 3 * k, cv2.LINE_AA)
    pic = Image.fromarray(big)
    d = ImageDraw.Draw(pic)
    font = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf", 37 * k)
    d.rectangle([344 * k, 780 * k, 384 * k, 806 * k], fill=pic.getpixel((400 * k, 780 * k)))
    for off, col in ((2 * k, (206, 204, 204)), (0, (52, 48, 48))):
        d.text((393 * k + off, 812 * k + off), "WYNNA", font=font, fill=col, anchor="mm")
    d.line([(330 * k, 852 * k), (456 * k, 850 * k)], fill=(70, 66, 66), width=3 * k)
    return cv2.resize(np.array(pic), (w, h), interpolation=cv2.INTER_AREA)


def build(name):
    p = P[name]
    if p.get("like"):
        p = {**P[p["like"]], **{k: v for k, v in p.items() if k != "like"}}
    im = cv2.imread(str(SRC / p["src"]))
    h, w = im.shape[:2]
    if p.get("chapel"):
        im = chapel(im)
    if p.get("closed"):
        im = close_door(im)
    if p.get("cold"):                                                      # rạng sáng: bỏ ánh than, nhuộm xanh nhạt
        g = im.astype(np.float32)
        g = np.minimum(luma(im), g.min(2) * 0.6 + luma(im) * 0.4)[..., None]
        im = np.clip((im * 0.12 + g * 0.88) * np.array(p["cold"], np.float32) * 1.12, 0, 255).astype(np.uint8)
    rng = np.random.default_rng(p.get("seed", 1))
    top, bottom = round(p["top"] * w), round(p["bottom"] * w)
    if p["ground"] == "grass":
        ext = grass_below(clean_bottom(im, p), bottom, p, rng)
    elif p["ground"] == "rays":
        ext = rays_below(im, bottom, p, rng)
    elif p["ground"] == "floor":
        ext = floor_below(im, bottom)
        cv2.imwrite(str(OUT / f"{name}_shade.png"), shade(h, w, bottom))
    else:
        ext = im
    if p.get("night"):
        ext, sky = night_grade(ext, p, h)
        lay = stars(sky.shape, rng, p, sky)[..., None]
        ext = (ext * (1 - lay) + np.array(STAR, np.float32) * lay).astype(np.uint8)
        if top:
            ext = night_above(ext, top, rng, p)
        if p.get("moon"):
            u, v, r = p["moon"]
            ext = moon(ext, u * w, top + v * w, r * w)
    elif top:
        ext = sky_above(ext, top, rng, p.get("even", False))
    if p.get("frost"):
        ext = frost_grade(ext, p["frost"], p)
    if p.get("palette"):
        ext = repaint(ext, p["palette"])
    if p.get("ember"):
        ext = ember(ext, p["ember"])
    if p.get("pale"):                                                      # ánh nắng vẽ vàng gắt: đưa về màu kem như phông hall
        f = ext.astype(np.float32)
        top3 = f.max(2, keepdims=True)
        tame = f * (1 - p["pale"]) + top3 * np.array((0.70, 0.93, 1.0), np.float32) * p["pale"]
        warm = np.clip((f[..., 2:] - f[..., :1]) / 40, 0, 1) * (f[..., 1:2] <= f[..., 2:] + 2)
        ext = np.clip(f * (1 - warm) + tame * warm, 0, 255).astype(np.uint8)
    if p.get("murk"):
        H, W = ext.shape[:2]
        if p.get("nosun"):                                                 # mặt trời và quầng hồng (u, v, bán kính; theo bề ngang) -> màu trời cùng dòng
            u, v, rad = (x * W for x in p["nosun"])
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            y = luma(ext)
            col = np.median(ext[:, int(0.10 * W):int(0.30 * W)].astype(np.float32), axis=1)[:, None]
            near = np.clip((rad * 1.6 - np.hypot(xx - u, yy - v)) / (0.03 * W), 0, 1)
            a = near * np.clip((y - 112) / 14, 0, 1)
            a[int(0.345 * W):] = 0
            ext = ext * (1 - a[..., None]) + col * a[..., None]
            ext = ext * (1 - near[..., None]) + ext.mean(2, keepdims=True) * near[..., None]          # hết sắc nắng trên thân cây
            firs, rng2 = np.zeros((H, W), np.uint8), np.random.default_rng(4)    # hàng linh sam đen che chỗ mặt trời, nối với rừng ở bên phải
            base = int(0.372 * W)
            for k, uu in enumerate(np.arange(0.655, 0.80, 0.0135)):
                top, x = int((0.292 - 0.040 * k / 10 + rng2.uniform(-0.016, 0.012)) * W), int(uu * W)
                n = 9
                for q in range(n):                                          # từng tầng cành: răng cưa như hàng cây vẽ sẵn
                    y0, y1 = top + (base - top) * q / n, top + (base - top) * (q + 1.35) / n
                    hw = 0.0022 * W + 0.0125 * W * (q + 1) / n
                    cv2.fillPoly(firs, [np.array([[x, y0], [x + hw, y1], [x + hw * .4, y1 - 2], [x - hw * .4, y1 - 2], [x - hw, y1]], np.int32)], 255, cv2.LINE_AA)
            m = (firs / 255.0) * np.clip((y - 100) / 20, 0, 1)
            ext = (ext * (1 - m[..., None]) + np.array((26, 22, 20), np.float32) * m[..., None]).astype(np.uint8)
    if p.get("roof"):                                                      # model vẽ sao lên khoảng tối giữa các xà nhà: tô lại đen
        up = ext[:round(p["roof"] * w)]
        star = (up.min(2) > 62).astype(np.uint8)
        up[cv2.dilate(star, np.ones((7, 7), np.uint8)) > 0] = (6, 5, 5)
    if p.get("straw"):                                                     # bụi cỏ xanh mọc trong nhà -> cói khô rải sàn
        f = ext.astype(np.float32)
        green = np.clip((f[..., 1] - np.maximum(f[..., 0], f[..., 2]) + 2) / 10.0, 0, 1) * (np.abs(f[..., 1] - f[..., 0]) > 12)
        dry = np.dstack([f[..., 1] * 0.42, f[..., 1] * 0.86, f[..., 1] * 1.12])
        ext = np.clip(f * (1 - green[..., None]) + dry * green[..., None], 0, 255).astype(np.uint8)
    if p.get("lift"):                                                      # khoảng đen kịt lớn (giữa các xà nhà, lòng cửa): nâng lên màu
        f = ext.astype(np.float32)                                         # đá trong bóng tối, để tóc đen, áo choàng đen đứng trước đó vẫn thấy hình
        black = (ext.max(2) < 30).astype(np.uint8)
        gap = cv2.dilate(cv2.morphologyEx(black, cv2.MORPH_OPEN, np.ones((23, 23), np.uint8)), np.ones((41, 41), np.uint8))
        gap &= cv2.erode(black, np.ones((7, 7), np.uint8))                  # chừa lại nét mực viền quanh khoảng ấy
        gap[int(p["lift"] * w):] = 0
        if p["ground"] == "floor":                                         # nóc giường chạm trổ ở bên phải: không đụng tới
            gap[int(0.097 * w):, int(0.755 * w):] = 0
        g = cv2.GaussianBlur(gap.astype(np.float32), (0, 0), 1.0)[..., None]
        ext = np.clip(f * (1 - g) + np.array(p.get("deep", (40, 30, 28)), np.float32) * g, 0, 255).astype(np.uint8)
    if p.get("dim"):                                                       # nhân màu (BGR): phông vẽ sáng quá so với căn buồng tối
        f = ext.astype(np.float32)
        warm = np.clip((f[..., 2] - f[..., 0]) / 60.0, 0, 1)[..., None]    # chỗ hắt ánh than thì giữ sáng hơn
        ext = np.clip(f * (np.array(p["dim"], np.float32) * (1 - warm) + 0.80 * warm), 0, 255).astype(np.uint8)
    if p.get("ember") and p["ground"] == "floor":
        # phần nền nối thêm (gương của nền gốc) soi lại vệt sáng của lò than và cọng cói: đưa về màu đá trong bóng tối
        low = ext[h + top - 12:].astype(np.float32)
        warm = np.clip((low[..., 2] - low[..., 0] + 6) / 8.0, 0, 1)
        tone = np.median(low[(warm == 0) & (low.max(2) > 34)], axis=0)
        warm = np.clip(cv2.GaussianBlur(cv2.dilate(warm, np.ones((9, 9))), (0, 0), 2), 0, 1)[..., None]
        stone = np.clip(low.mean(2, keepdims=True) / 62.0, 0, 1) * tone
        ext[h + top - 12:] = low * (1 - warm) + stone * warm
    return ext, dict(base=h / w, top=top / w, bottom=bottom / w)


def patched(ext, boxes):
    """Chỗ nối tranh với phần đất vẽ thêm còn sót mảng cắt vuông: chép đất ở phía dưới (cách dy) đè lên, mép mờ dần."""
    for x0, y0, x1, y1, dy in boxes:
        m = np.zeros(ext.shape[:2], np.float32)
        m[y0:y1, x0:x1 + (40 if x1 >= ext.shape[1] else 0)] = 1
        m = cv2.GaussianBlur(cv2.copyMakeBorder(m, 0, 0, 0, 40, cv2.BORDER_REPLICATE), (0, 0), 4)[:, :ext.shape[1], None]
        ext = (ext * (1 - m) + np.roll(ext, -dy, axis=0) * m).astype(ext.dtype)
    return ext


def main():
    args = sys.argv[1:]
    sheet = args[args.index("--sheet") + 1] if "--sheet" in args else None
    names = [a for a in args if a in P] or list(P)
    OUT.mkdir(parents=True, exist_ok=True)
    meta = json.loads((OUT / "plates.json").read_text()) if (OUT / "plates.json").exists() else {}
    small = []
    for name in names:
        src = P[P[name].get("like", name)].get("src")
        if src and not (SRC / src).exists():
            print(name, "chưa có bản vẽ gốc", src, "nên bỏ qua")
            continue
        ext, meta[name] = build(name)
        ext = patched(ext, P[name].get("patch", ()))
        dark = {**P[P[name].get("like", name)], **P[name]}
        small.append(murk(ext, dark) if dark.get("murk") else ext)
        if not sheet:
            big = enlarge_cached(ext)
            big = murk(big, dark) if dark.get("murk") else big
            cv2.imwrite(str(OUT / f"{name}.jpg"), big, [cv2.IMWRITE_JPEG_QUALITY, 90])
            # bản mờ (cỡ một nửa): hậu cảnh mất nét cho các cận cảnh, nơi nét vẽ của phông bị phóng to hơn nét nhân vật
            soft = cv2.GaussianBlur(cv2.resize(big, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA), (0, 0), SOFT * big.shape[1] / 2)
            cv2.imwrite(str(OUT / f"{name}_soft.jpg"), soft, [cv2.IMWRITE_JPEG_QUALITY, 88])
            print(name, ext.shape[1] * 4, ext.shape[0] * 4, meta[name])
    if sheet:
        H = max(s.shape[0] for s in small)
        cv2.imwrite(sheet, np.hstack([cv2.copyMakeBorder(s, 0, H - s.shape[0], 0, 8, cv2.BORDER_CONSTANT, value=(255, 0, 255)) for s in small]))
    else:
        (OUT / "plates.json").write_text(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
