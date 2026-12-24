"""Tách nền giấy kem của các bản vẽ truyện tranh thành hình cắt rời trong suốt (art/comic/ch) và phóng nét phông nền (art/comic/bg).

python tools/comic_cutouts.py
"""
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parents[1]
SRC = HERE / "samples" / "thiet-ke"
OUT = HERE / "art" / "comic"
# tên hình cắt -> (file nguồn, các vùng chữ nhật cần xoá tính theo tỉ lệ ảnh (x0, y0, x1, y1))
CH = {
    "ermyn_stand": ("comic-v4/ermyn.png", []), "ermyn_walk_cup": ("comic-v5/ermyn_walk_cup.jpg", []),
    "ermyn_beckon": ("comic-v5/ermyn_beckon.jpg", []), "ermyn_kneel": ("comic-v5/ermyn_kneel_well.jpg", []),
    "ermyn_sit_look": ("comic-v5/ermyn_sit_look.jpg", []), "ermyn_sit_cup": ("comic-v6/ermyn_sit_cup.png", []),
    "ermyn_weak": ("comic-v6/ermyn_weak.png", []), "ermyn_bed": ("comic-v6/ermyn_bed.png", []),
    "gerwin_stand": ("comic-v2/gerwin.png", []), "gerwin_carve": ("comic-v2/gerwin_carve.png", []),
    "gerwin_look": ("comic-v5/gerwin_look.jpg", []), "gerwin_walk": ("comic-v5/gerwin_walk.jpg", []),
    "gerwin_talk": ("comic-v5/gerwin_talk.jpg", []), "gerwin_gifts": ("comic-v5/gerwin_gifts.jpg", []),
    "carry": ("comic-v5/carry.jpg", [(0.0, 0.80, 0.34, 1.0)]),
    "wife_stand": ("comic-v2/wife.png", []), "wife_carry": ("comic-v6/wife_carry.png", []),
    "wife_kneel_child": ("comic-v6/wife_kneel_child.png", []), "wife_kneel_joy": ("comic-v5/wife_kneel_joy.jpg", []),
    "wife_thanks": ("comic-v5/wife_thanks.jpg", []), "wife_away": ("comic-v6/wife_away.png", []),
    "child_stand": ("comic-v6/child.png", []), "child_reach": ("comic-v6/child_reach.png", []),
    "fell_sit": ("comic-v3/fell.png", []), "fell_stand": ("comic-v5/fell_stand.jpg", []), "fell_lie": ("comic-v5/fell_lie.jpg", []),
}
BG = {"yard": "comic-v4/bg_yard.png", "yard_dusk": "comic-v5/bg_yard_dusk.jpg", "room": "comic-v4/bg_room.png", "door": "comic-v6/bg_door.png"}


def cutout(src, erase):
    im = cv2.imread(str(src))
    im = cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4)
    h, w = im.shape[:2]
    paper = np.median(np.concatenate([im[:8].reshape(-1, 3), im[-8:].reshape(-1, 3), im[:, :8].reshape(-1, 3)]), axis=0)
    dist = np.abs(im.astype(np.float32) - paper).max(axis=2)
    like = (dist < 26).astype(np.uint8)
    for x0, y0, x1, y1 in erase:
        like[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = 1
    inner = cv2.erode(like, np.ones((5, 5), np.uint8))             # khe hở nhỏ giữa các nét mực không cho nền tràn vào trong hình
    n, lab = cv2.connectedComponents(inner)
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    bg = np.isin(lab, edge[edge > 0]).astype(np.uint8)
    bg = cv2.dilate(bg, np.ones((7, 7), np.uint8)) & like
    alpha = cv2.GaussianBlur((1 - bg).astype(np.float32), (0, 0), 1.2)
    alpha = np.clip((alpha - 0.35) / 0.4, 0, 1)
    n, lab, st, _ = cv2.connectedComponentsWithStats((alpha > 0.5).astype(np.uint8))
    keep = np.isin(lab, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 0.0004 * h * w])   # bỏ các đốm lẻ
    alpha = alpha * cv2.dilate(keep.astype(np.uint8), np.ones((5, 5), np.uint8))
    ys, xs = np.where(alpha > 0.5)
    x0, x1, y0, y1 = max(xs.min() - 6, 0), min(xs.max() + 6, w), max(ys.min() - 6, 0), min(ys.max() + 2, h)
    return np.dstack([im, (alpha * 255).astype(np.uint8)])[y0:y1, x0:x1]


def main():
    (OUT / "ch").mkdir(parents=True, exist_ok=True)
    (OUT / "bg").mkdir(parents=True, exist_ok=True)
    for name, (src, erase) in CH.items():
        cv2.imwrite(str(OUT / "ch" / f"{name}.png"), cutout(SRC / src, erase))
    for name, src in BG.items():
        im = cv2.imread(str(SRC / src))
        big = cv2.resize(im, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        blur = cv2.GaussianBlur(big, (0, 0), 2.0)
        cv2.imwrite(str(OUT / "bg" / f"{name}.jpg"), cv2.addWeighted(big, 1.7, blur, -0.7, 0), [cv2.IMWRITE_JPEG_QUALITY, 93])


if __name__ == "__main__":
    main()
