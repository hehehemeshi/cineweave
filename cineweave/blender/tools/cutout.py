"""Tách nhân vật khỏi nền: rembg -> giữ mảng lớn nhất -> cắt sát khung -> PNG trong suốt."""
import sys, cv2, numpy as np
from rembg import new_session, remove
s = new_session("isnet-general-use")
for src, dst in zip(sys.argv[1::2], sys.argv[2::2]):
    im = cv2.imread(src)
    a = remove(im, session=s, only_mask=True)
    m = (a > 100).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    m = (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    al = np.minimum(a.astype(np.float32) / 255, cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5) * 1.2).clip(0, 1)
    al = np.maximum(al, cv2.erode(m, np.ones((7, 7), np.uint8)).astype(np.float32))   # không để thủng bên trong
    ys, xs = np.where(m > 0)
    y0, y1, x0, x1 = max(ys.min() - 6, 0), ys.max() + 6, max(xs.min() - 6, 0), xs.max() + 6
    out = np.dstack([im, (al * 255).astype(np.uint8)])[y0:y1, x0:x1]
    cv2.imwrite(dst, out); print(dst, out.shape)
