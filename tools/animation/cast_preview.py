"""Cả dàn nhân vật đứng chung một nền, đúng tỉ lệ với nhau: một ảnh và một video ngắn để người dùng xem cả bộ.

    python tools/animation/cast_preview.py [cho_dom bo cau_be_toc_roi be_hai_bim cau_be_doi_mu me meo_cam] [--width 1920] [--still]

Kết quả: studio/out/puppet/cast.jpg và cast.mp4. Người đứng yên, vẫy tay rồi cùng nhảy reo; con vật ở nửa trái đi vào từ mép trái, ở nửa
phải đi vào từ mép phải (lật gương), đi tới chỗ thì ngồi, cuối cùng nhảy cẫng. Tốc độ đi khớp với bàn chân nên chân không trượt trên nền.
"""
import argparse
import json
import os
import subprocess
import sys
from multiprocessing import get_context

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
import puppet_build  # noqa: E402

from cineweave.animation import paths  # noqa: E402
from cineweave.animation.motion import pet_actions  # noqa: E402
from cineweave.animation.motion.puppet_actions import FPS  # noqa: E402

PAPER, SECONDS = (246, 237, 219), 10.0
CAST = ["cho_dom", "bo", "cau_be_toc_roi", "be_hai_bim", "cau_be_doi_mu", "me", "meo_cam"]
SPEED = 2.0 * pet_actions.STRIDE / (pet_actions.STANCE * pet_actions.ACTIONS["walk"][1])       # đơn vị tờ mẫu mỗi giây
WALK = 4.0                                                                  # giây đi vào
_P = {}


def mix(a, b, t):
    """Trộn hai tư thế: khoá nào thiếu thì coi như bằng 0 (co giãn thì bằng 1)."""
    if isinstance(a, dict) or isinstance(b, dict):
        a, b = a or {}, b or {}
        rest = {"squash": (1.0, 1.0)}
        out = {k: mix(a.get(k, rest.get(k)), b.get(k, rest.get(k)), t) for k in {**a, **b}}
        if a.get("palm") != b.get("palm"):                                  # tay trẻ em có hai hình bàn tay: đổi hình đúng lúc cổ tay xoay nghiêng, không bật
            out["turn"] = 1.0 - abs(2.0 * t - 1.0)
        return out
    if isinstance(a, (tuple, list)) or isinstance(b, (tuple, list)):
        a, b = a or (0.0,) * len(b), b or (0.0,) * len(a)
        return tuple(mix(x, y, t) for x, y in zip(a, b))
    if isinstance(a, (str, bool)) or isinstance(b, (str, bool)):
        return a if t < 0.5 else b
    return (a or 0.0) * (1 - t) + (b or 0.0) * t


def play(acts, plan, s, blend=0.45):
    """Tư thế ở giây s theo lịch [(giây bắt đầu, động tác)...], chuyển êm trong blend giây."""
    j = max(i for i, (at, _) in enumerate(plan) if s >= at)
    pose = lambda i: acts[plan[i][1]][2](((s - plan[i][0]) / acts[plan[i][1]][1]) % 1.0)
    t = min(1.0, (s - plan[j][0]) / blend)
    return pose(j) if j == 0 or t >= 1 else mix(pose(j - 1), pose(j), t * t * t * (10 - 15 * t + 6 * t * t))


def _draw(job):
    cid, key, scale, flip = job
    p = _P[cid][0]
    im = p.render(_unkey(key), height=round(p.meta["size"][1] * scale / p.meta["scale"]))
    return ImageOps.mirror(im) if flip else im


def _key(pose):
    return json.dumps(pose, sort_keys=True, default=lambda v: float(v) if isinstance(v, np.floating) else v)


def _unkey(key):
    fix = lambda v: {k: fix(x) for k, x in v.items()} if isinstance(v, dict) else tuple(fix(x) for x in v) if isinstance(v, list) else v
    return fix(json.loads(key))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*", default=CAST)
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--gap", type=float, default=40.0)
    ap.add_argument("--still", action="store_true", help="chỉ ảnh, không dựng video")
    a = ap.parse_args()
    for cid in a.ids:
        _P[cid] = puppet_build.character(cid, light=True)
    pet = {c: "pet" in _P[c][0].meta for c in a.ids}
    flip = {c: pet[c] and i >= len(a.ids) / 2 for i, c in enumerate(a.ids)}

    spot, x, tall, high = {}, a.gap, 0.0, {}                                      # chỗ đứng: sát nhau theo bề rộng thật của dáng đứng
    for c in a.ids:
        p, acts, _ = _P[c]
        al = np.asarray(p.render(acts["idle"][2](0.0), height=p.meta["size"][1] // p.meta["scale"]))[..., 3] > 127
        al = al[:, ::-1] if flip[c] else al
        cols, rows = np.where(al.any(0))[0], np.where(al.any(1))[0]
        spot[c] = x - cols[0]
        x += cols[-1] - cols[0] + a.gap
        high[c] = p.meta["ground_y"] + p.meta["margin"] - rows[0]
        tall = max(tall, high[c])
    scale = float(a.width / x)
    H = int(round((tall + 34 + 46 + 24) * scale / 2) * 2)                   # chừa chỗ nhảy lên và bóng dưới chân
    ground = H - 46 * scale

    def plan(i, c):
        if pet[c]:
            return [(0.0, "walk"), (WALK, "sit"), (7.6, "idle"), (8.2, "happy")]
        return [(0.0, "idle"), (1.0 + 0.6 * i, "wave"), (5.5 + 0.1 * i, "idle"), (7.0, "cheer")]
    n = 1 if a.still else round(SECONDS * FPS)
    keys = {c: [_key(play(_P[c][1], plan(i, c), 5.0 if a.still and not pet[c] and i % 2 else (WALK + 1.0 if a.still else j / FPS))) for j in range(n)] for i, c in enumerate(a.ids)}
    rest = {c: _key(_P[c][1]["sit" if pet[c] else "idle"][2](0.0)) for c in a.ids}
    jobs = sorted({(c, k, scale, flip[c]) for c in a.ids for k in keys[c] + [rest[c]]})
    with get_context("fork").Pool(min(4, os.cpu_count() or 1)) as pool:
        art = dict(zip(jobs, pool.map(_draw, jobs, chunksize=4)))

    def page(poses, s):
        im = Image.new("RGB", (a.width, H), PAPER)
        soft = Image.new("L", (a.width, H), 0)
        place = []
        for c in sorted(a.ids, key=high.get, reverse=True):                 # người cao đứng sau, để tay bố mẹ giơ lên không che mặt các bé
            m = _P[c][0].meta
            pose = _unkey(poses[c])
            away = SPEED * max(0.0, WALK - s) * (1 if flip[c] else -1) if pet[c] else 0.0
            at = (spot[c] + away) * scale
            f = art[(c, poses[c], scale, flip[c])]
            root = m["joints"]["root"][0] + m["margin"] + (18.0 if pet[c] else 0.0)
            cx = at + (f.width - root * scale if flip[c] else root * scale)
            k = 1.0 - 0.35 * min(1.0, -pose.get("offset", (0.0, 0.0))[1] / 30.0)
            r = m.get("shadow", 74) * scale * k
            ImageDraw.Draw(soft).ellipse([cx - r, ground - 9 * scale * k, cx + r, ground + 9 * scale * k], fill=int(70 * k))
            place.append((f, (round(at), round(ground - (m["ground_y"] + m["margin"]) * scale))))
        im.paste((150, 130, 110), (0, 0), soft.filter(ImageFilter.GaussianBlur(4 * scale)))
        for f, xy in place:
            im.paste(f, xy, f)
        return im
    out = paths.out("puppet/cast.jpg")
    page(rest, SECONDS).save(out, quality=94)
    print(out)
    if a.still:
        return
    mp4 = out[:-4] + ".mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{a.width}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", mp4], stdin=subprocess.PIPE)
    for j in range(n):
        ff.stdin.write(page({c: keys[c][j] for c in a.ids}, j / FPS).tobytes())
    ff.stdin.close()
    if ff.wait():
        sys.exit("ffmpeg hỏng")
    print(mp4, f"{a.width}x{H}, {n} khung")


if __name__ == "__main__":
    main()
