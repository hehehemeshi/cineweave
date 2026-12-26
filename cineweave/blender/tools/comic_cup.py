"""Vẽ cái chén vàng (art/comic/ch/cup.png), cùng dáng với chén Odric cầm trong odric_offer: đạo cụ rơi ở cảnh s2-3."""
from pathlib import Path

import cv2
import numpy as np

W, H, K = 260, 320, 4
im = np.zeros((H * K, W * K, 4), np.uint8)
P = lambda pts: [np.int32(np.array(pts) * K)]
left = [(22, 34), (34, 120), (46, 170), (44, 220), (26, 288)]
side = left + [(W - x, y) for x, y in left[::-1]]
INK, GOLD, SHADE, LIGHT = (10, 8, 8, 255), (52, 188, 240, 255), (34, 138, 198, 255), (150, 232, 255, 255)
cv2.ellipse(im, (W * K // 2, 288 * K), (104 * K, 18 * K), 0, 0, 360, GOLD, -1, cv2.LINE_AA)
cv2.fillPoly(im, P(side), GOLD, cv2.LINE_AA)
cv2.fillPoly(im, P([(176, 40), (236, 36), (226, 120), (214, 170), (216, 220), (232, 290), (186, 300), (180, 220), (178, 150)]), SHADE, cv2.LINE_AA)
cv2.fillPoly(im, P([(56, 60), (74, 62), (80, 160), (74, 270), (58, 266), (66, 170)]), LIGHT, cv2.LINE_AA)
cv2.polylines(im, P(left), False, INK, 7 * K, cv2.LINE_AA)
cv2.polylines(im, P([(W - x, y) for x, y in left]), False, INK, 7 * K, cv2.LINE_AA)
cv2.ellipse(im, (W * K // 2, 288 * K), (104 * K, 18 * K), 0, 0, 180, INK, 7 * K, cv2.LINE_AA)
cv2.ellipse(im, (W * K // 2, 34 * K), (108 * K, 22 * K), 0, 0, 360, (20, 62, 96, 255), -1, cv2.LINE_AA)
cv2.ellipse(im, (W * K // 2, 34 * K), (108 * K, 22 * K), 0, 0, 360, INK, 7 * K, cv2.LINE_AA)
cv2.imwrite(str(Path(__file__).resolve().parents[1] / "art/comic/ch/cup.png"), cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA))
