"""Ghép khẩu hình miệng vào hình cắt rời, để nhân vật nhép miệng theo giọng đọc.

Mỗi bản vẽ có lời thoại cần ba khẩu hình: khép, hé, mở. Một trong ba là chính bản vẽ gốc. Khẩu hình ngược lại do model
vẽ lại trên một ô cắt quanh đầu (samples/thiet-ke/comic-mouths/<hình>__open_a.jpg, ...__shut_b.jpg; việc vẽ khai trong
design/colab/run.py). Ở đây chỉ vùng miệng-cằm của bản model vẽ được ghép vào bản gốc, nên phần còn lại của hình không
xê dịch khi đổi khẩu hình. Khẩu hình hé = miệng mở ép dẹt lại.

    python tools/comic_mouths.py [--sheet bảng_kiểm_tra.png] [--src thư_mục_ảnh_model]

Ghi art/comic/ch/<hình>__open.png + __half.png (bản gốc khép miệng) hoặc __shut.png + __half.png (bản gốc mở miệng).
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comic_cutouts import CH, OUT, SRC, load2x, matte  # noqa: E402

MOUTHS = SRC / "comic-mouths"
# Toạ độ tính theo ảnh gốc (chưa phóng). kind: khẩu hình model vẽ (bản gốc là khẩu hình ngược lại).
# head: góc trên-trái ô cắt 256 px đã đưa cho model (bản a; bản b là ô 384 px cùng tâm). pick: dùng bản a hay b.
# anchor: vùng mắt-mũi để so khớp vị trí. patch: elip (tâm x, tâm y, bán kính x, bán kính y) lấy từ bản model vẽ.
# band: khung (x0, y0, x1, y1) quanh cái miệng đang mở, để ép dẹt thành khẩu hình hé. alpha: đường viền hình đổi theo.
M = {
    "ermyn_walk_cup": dict(kind="open", head=(247, 100), pick="a", anchor=(340, 190, 422, 242), patch=(381, 259, 24, 17),
                           band=(364, 246, 398, 268)),
    "ermyn_beckon": dict(kind="shut", head=(264, 112), pick="a", anchor=(358, 200, 440, 252), patch=(400, 273, 24, 19),
                         band=(383, 257, 417, 285)),
    "ermyn_kneel": dict(kind="open", head=(147, 347), pick="a", anchor=(225, 470, 300, 518), patch=(268, 535, 20, 15),
                        band=(252, 524, 276, 542), alpha=True),
    "ermyn_sit_look": dict(kind="open", head=(232, 134), pick="a", anchor=(350, 235, 425, 288), patch=(398, 304, 20, 15),
                           band=(384, 293, 413, 312), alpha=True),
    "gerwin_talk": dict(kind="shut", head=(277, 62), pick="a", anchor=(345, 150, 420, 205), patch=(386, 233, 26, 24),
                        band=(369, 211, 404, 247), alpha=True),
    "gerwin_carve": dict(kind="open", head=(230, 110), pick="a", anchor=(318, 212, 392, 260), patch=(355, 277, 22, 15),
                         band=(340, 265, 370, 286)),
    "ermyn_bed": dict(kind="shut", head=(169, 120), pick="a", anchor=(262, 215, 345, 270), patch=(300, 294, 28, 21),
                      band=(280, 274, 320, 306)),
}


def crop_of(name, pick, shape):
    """Ô cắt (x0, y0, cạnh) đã đưa cho model, theo ảnh gốc."""
    x0, y0 = M[name]["head"]
    if pick == "a":
        return x0, y0, 256
    h, w = shape[0] // 2, shape[1] // 2
    return min(max(x0 - 64, 0), w - 384), min(max(y0 - 64, 0), h - 384), 384


def on_canvas(name, pick, S2, src):
    """Đặt ảnh model vẽ (ô cắt quanh đầu) về đúng chỗ trên ảnh gốc đã phóng 2 lần, rồi dịch cho khớp vùng mắt-mũi."""
    f = next((p for p in (src / f"{name}__{M[name]['kind']}_{pick}{e}" for e in (".png", ".jpg")) if p.exists()), None)
    if f is None:
        return None, None
    x0, y0, c = crop_of(name, pick, S2.shape)
    v = cv2.imread(str(f))
    v = cv2.resize(v, (2 * c, 2 * c), interpolation=cv2.INTER_AREA if 2 * c < v.shape[0] else cv2.INTER_LANCZOS4)
    V2 = S2.copy()
    V2[2 * y0:2 * y0 + 2 * c, 2 * x0:2 * x0 + 2 * c] = v
    ax0, ay0, ax1, ay1 = (2 * t for t in M[name]["anchor"])
    r = 20
    tpl = cv2.cvtColor(S2[ay0:ay1, ax0:ax1], cv2.COLOR_BGR2GRAY)
    win = cv2.cvtColor(V2[ay0 - r:ay1 + r, ax0 - r:ax1 + r], cv2.COLOR_BGR2GRAY)
    _, score, _, (mx, my) = cv2.minMaxLoc(cv2.matchTemplate(win, tpl, cv2.TM_CCOEFF_NORMED))
    dx, dy = mx - r, my - r
    V2 = cv2.warpAffine(V2, np.float32([[1, 0, -dx], [0, 1, -dy]]), (S2.shape[1], S2.shape[0]), borderMode=cv2.BORDER_REPLICATE)
    return V2, (dx, dy, round(float(score), 3))


def ellipse(shape, cx, cy, rx, ry, feather=4.0):
    m = np.zeros(shape[:2], np.float32)
    cv2.ellipse(m, (int(2 * cx), int(2 * cy)), (int(2 * rx), int(2 * ry)), 0, 0, 360, 1.0, -1)
    return cv2.GaussianBlur(m, (0, 0), feather)


def graft(S, V, aS, name):
    """Bản gốc S (BGR) + vùng miệng-cằm của bản model vẽ V -> ảnh BGRA trên cả khổ giấy."""
    cfg = M[name]
    m = ellipse(S.shape, *cfg["patch"])
    ring = (m > 0.05) & (m < 0.6)
    V = np.clip(V.astype(np.float32) + (np.median(S[ring], axis=0) - np.median(V[ring], axis=0)), 0, 255)   # khớp màu da ở mép vùng ghép
    aV = matte(V.astype(np.uint8)) if cfg.get("alpha") else aS
    rgb = S * (1 - m[..., None]) + V * m[..., None]
    return np.dstack([rgb, (aS * (1 - m) + aV * m) * 255.0])


def squash(shut, wide, band, k=0.55):
    """Khẩu hình hé: cái miệng đang mở (wide) ép dẹt lại theo chiều dọc, neo ở môi trên, đặt lên bản khép miệng (shut)."""
    x0, y0, x1, y1 = (2 * t for t in band)
    h2 = int(round((y1 - y0) * k))
    strip = cv2.resize(wide[y0:y1, x0:x1], (x1 - x0, h2), interpolation=cv2.INTER_AREA)
    m = np.zeros((h2, x1 - x0), np.float32)
    cv2.ellipse(m, ((x1 - x0) // 2, h2 // 2), ((x1 - x0) // 2 - 5, h2 // 2 - 3), 0, 0, 360, 1.0, -1)
    m = cv2.GaussianBlur(m, (0, 0), 2.5)[..., None]
    out = shut.copy()
    out[y0:y0 + h2, x0:x1] = out[y0:y0 + h2, x0:x1] * (1 - m) + strip * m
    return out


def main():
    src = Path(sys.argv[sys.argv.index("--src") + 1]) if "--src" in sys.argv else MOUTHS
    sheet = Path(sys.argv[sys.argv.index("--sheet") + 1]) if "--sheet" in sys.argv else None
    boxes = json.loads((OUT / "ch" / "boxes.json").read_text())
    rows = []
    for name, cfg in M.items():
        S2 = load2x(SRC / CH[name][0])
        x0, y0, x1, y1 = boxes[name]
        base = cv2.imread(str(OUT / "ch" / f"{name}.png"), cv2.IMREAD_UNCHANGED)
        aS = np.zeros(S2.shape[:2], np.float32)
        aS[y0:y1, x0:x1] = base[..., 3] / 255.0
        raw = S2                                                     # bản vẽ gốc: để so khớp vị trí ô model vẽ
        S2 = S2.copy()
        S2[y0:y1, x0:x1] = base[..., :3]                             # màu lấy từ hình cắt đã xử lý, để ngoài vùng miệng không đổi gì
        cand = {p: on_canvas(name, p, raw, src) for p in "ab"}
        V2, fit = cand[cfg["pick"]]
        if V2 is None:
            print(name, "chưa có ảnh model vẽ, bỏ qua")
            continue
        full = np.dstack([S2.astype(np.float32), aS * 255.0])
        other = graft(S2.astype(np.float32), V2, aS, name)
        shut, wide = (full, other) if cfg["kind"] == "open" else (other, full)
        half = squash(shut, wide, cfg["band"])
        for key, im in ((cfg["kind"], other), ("half", half)):
            cv2.imwrite(str(OUT / "ch" / f"{name}__{key}.png"), np.clip(im, 0, 255).astype(np.uint8)[y0:y1, x0:x1])
        print(name, "ghép bản", cfg["pick"], "lệch/khớp", fit, {p: c[1] for p, c in cand.items() if p != cfg["pick"]})
        if sheet:                                                    # bảng kiểm tra: gốc | bản a | bản b | khép | hé | mở, phóng to vùng miệng
            cx, cy = 2 * cfg["patch"][0], 2 * cfg["patch"][1]
            win = lambda im: cv2.resize(np.ascontiguousarray(im[cy - 110:cy + 110, cx - 110:cx + 110, :3]).astype(np.uint8), (330, 330),
                                        interpolation=cv2.INTER_CUBIC)
            tiles = [win(S2)] + [win(c[0]) if c[0] is not None else np.zeros((330, 330, 3), np.uint8) for c in cand.values()]
            mark = win(S2).copy()
            px, py, rx, ry = cfg["patch"]
            cv2.ellipse(mark, (165, 165), (int(rx * 3), int(ry * 3)), 0, 0, 360, (0, 0, 255), 1)
            bx0, by0, bx1, by1 = cfg["band"]
            cv2.rectangle(mark, (int(165 + (bx0 - px) * 3), int(165 + (by0 - py) * 3)), (int(165 + (bx1 - px) * 3), int(165 + (by1 - py) * 3)), (255, 0, 0), 1)
            for im in (shut, half, wide):                            # trên nền tím để thấy đường viền
                a = im[..., 3:] / 255.0
                tiles.append(win(im[..., :3] * a + np.array([200, 90, 160], np.float32) * (1 - a)))
            cv2.putText(tiles[0], name, (4, 14), 0, 0.45, (0, 0, 200), 1)
            rows.append(np.hstack(tiles[:1] + [mark] + tiles[1:]))
    if sheet and rows:
        cv2.imwrite(str(sheet), np.vstack(rows))


if __name__ == "__main__":
    main()
