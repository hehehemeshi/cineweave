"""Gắn khung xương cho hình cắt rời: tìm vị trí hình cắt trong tranh gốc rồi chép toạ độ khớp sang.

    python tools/rig_cutouts.py <hình cắt rời.png> <tranh gốc.png> <khung xương.json>  [...lặp lại bộ ba]

Ghi <hình cắt rời>.rig.json: {"size": [rộng, cao], "kp": {tên khớp: [x, y]}} theo điểm ảnh của hình cắt rời.
"""
import json
import sys

import cv2
import numpy as np

for cut, raw, kpf in zip(sys.argv[1::3], sys.argv[2::3], sys.argv[3::3]):
    a = cv2.imread(cut, cv2.IMREAD_UNCHANGED)
    r = cv2.imread(raw)
    m = (a[..., 3] > 200).astype(np.uint8)
    res = cv2.matchTemplate(r, a[..., :3], cv2.TM_SQDIFF, mask=np.dstack([m] * 3))
    lo, _, (x0, y0), _ = cv2.minMaxLoc(res)
    k = json.load(open(kpf))
    sx, sy = r.shape[1] / k["size"][0], r.shape[0] / k["size"][1]
    kp = {n: [round(x * sx - x0, 1), round(y * sy - y0, 1)] for n, (x, y) in k["kp"].items()}
    json.dump({"size": [a.shape[1], a.shape[0]], "kp": kp}, open(cut[:-4] + ".rig.json", "w"))
    print(cut, "offset", (x0, y0), "err", round(lo / max(m.sum(), 1), 1))
