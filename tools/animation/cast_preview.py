"""Cả dàn nhân vật đứng chung một nền, đúng tỉ lệ với nhau: một ảnh và một video ngắn để người dùng xem cả bộ.

    python tools/animation/cast_preview.py [cho_dom bo cau_be_toc_roi be_hai_bim cau_be_doi_mu me meo_cam] [--width 1920] [--still | --at 1.5 8.2]

Kết quả: studio/out/puppet/cast.jpg và cast.mp4. Người đứng, lần lượt vẫy tay rồi cùng nhảy reo; con vật ở nửa trái đi vào từ mép trái, ở
nửa phải đi vào từ mép phải (lật gương), chậm dần, ngồi, cuối cùng nhảy cẫng. Cả màn là một mạch liền (motion.follow), chân không trượt trên nền.
"""
import argparse
import math
import os
import subprocess
import sys
from multiprocessing import get_context

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
import puppet_build  # noqa: E402

from cineweave.animation import paths  # noqa: E402
from cineweave.animation.motion import follow, pet_actions  # noqa: E402
from cineweave.animation.motion.puppet_actions import FPS  # noqa: E402

PAPER, SECONDS = (246, 237, 219), 12.0
CAST = ["cho_dom", "bo", "cau_be_toc_roi", "be_hai_bim", "cau_be_doi_mu", "me", "meo_cam"]
WALK = 3.6                                                                  # giây đi vào, chậm dần rồi dừng
_P, _S = {}, {}                                                             # nhân vật; bố cục của khung


def plan(who, i, acts):
    """(bảng động tác, lịch) của người thứ i trong hàng. Người: đứng, lần lượt vẫy, rồi cùng nhảy reo; con vật: đi vào, ngồi, đứng, nhảy cẫng."""
    if "pet" in who.meta:
        gait, _ = pet_actions.come_in(WALK)
        return dict(acts, come=("Đi vào", 2.0 * SECONDS, lambda t: gait(t * 2.0 * SECONDS))), ((0.0, "come"), (WALK - 0.1, "sit"), (6.8, "idle"), (8.1, "happy"), (9.6, "idle"))
    grown = hasattr(who, "bones")
    jump = 7.4 if grown else 7.5                                            # người lớn nhún lâu hơn: bắt đầu sớm một chút để cả nhà cùng lên cao
    return acts, ((0.0, "idle"), (0.9 + 0.5 * i, "wave"), (5.6 + 0.1 * i, "idle"), (jump, "cheer"), (jump + acts["cheer"][1], "idle"))


def _figure(c, pose):
    p, scale = _P[c][0], _S["scale"]
    im = p.render(pose, height=round(p.meta["size"][1] * scale / p.meta["scale"]))
    return ImageOps.mirror(im) if _S["flip"][c] else im


def _page(s):
    """Khung hình ở giây s; s=None: ảnh tĩnh, người đứng, con vật ngồi."""
    scale, W, H, spot, flip = (_S[n] for n in ("scale", "W", "H", "spot", "flip"))
    ground = H - 46 * scale
    im = Image.new("RGB", (W, H), PAPER)
    soft, place = Image.new("L", (W, H), 0), []
    for c in sorted(spot, key=_S["high"].get, reverse=True):                # người cao đứng sau, để tay bố mẹ giơ lên không che mặt các bé
        p, acts, act = _P[c]
        m, pet = p.meta, "pet" in p.meta
        pose = acts["sit" if pet else "idle"][2](0.0) if s is None else act(s / SECONDS)
        away = pet_actions.come_in(WALK)[1](s) * (1 if flip[c] else -1) if pet and s is not None else 0.0
        at = (spot[c] + away) * scale
        f = _figure(c, pose)
        root = m["joints"]["root"][0] + m["margin"] + (18.0 if pet else 0.0)
        cx = at + (f.width - root * scale if flip[c] else root * scale)
        k = 1.0 - 0.35 * min(1.0, max(0.0, -pose.get("offset", (0.0, 0.0))[1]) / 30.0)
        r = m.get("shadow", 74) * scale * k
        ImageDraw.Draw(soft).ellipse([cx - r, ground - 9 * scale * k, cx + r, ground + 9 * scale * k], fill=int(70 * k))
        place.append((f, at, ground - (m["ground_y"] + m["margin"]) * scale))
    im.paste((150, 130, 110), (0, 0), soft.filter(ImageFilter.GaussianBlur(4 * scale)))
    for f, x, y in place:                                                   # đi vào chậm dần: dời theo phần lẻ của điểm ảnh, không thì chân giật từng nấc
        ix = math.floor(x)
        f = f.transform((f.width + 1, f.height), Image.AFFINE, (1, 0, ix - x, 0, 1, 0), Image.BILINEAR)
        im.paste(f, (ix, round(y)), f)
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*", default=CAST)
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--gap", type=float, default=84.0)
    ap.add_argument("--still", action="store_true", help="chỉ ảnh, không dựng video")
    ap.add_argument("--at", type=float, nargs="+", help="chỉ vẽ vài khung ở những giây này, xếp dọc, để xem trước khi dựng cả video")
    a = ap.parse_args()
    flip, spot, x, tall, high, last = {}, {}, a.gap, 0.0, {}, None                # chỗ đứng: sát nhau theo bề rộng thật của dáng đứng
    for i, c in enumerate(a.ids):
        p, acts, _ = puppet_build.character(c, light=True)
        table, when = plan(p, i, puppet_build.moves(p).ACTIONS)
        act = follow.perform(p, table, when, SECONDS, blend=puppet_build.moves(p).BLEND)[2]
        if not a.still:
            act(0.0)                                                        # tính con lắc một lần trước khi chia việc
        _P[c] = p, acts, act
        flip[c] = "pet" in p.meta and i >= len(a.ids) / 2
        al = np.asarray(p.render(acts["idle"][2](0.0), height=p.meta["size"][1] // p.meta["scale"]))[..., 3] > 127
        al = al[:, ::-1] if flip[c] else al
        cols, rows = np.where(al.any(0))[0], np.where(al.any(1))[0]
        kind = "pet" if "pet" in p.meta else "lon" if hasattr(p, "bones") else "be"
        x += 0.65 * a.gap if {last, kind} == {"lon", "be"} else 0.0         # tay người lớn dang ngang đầu trẻ em: đứng xa hơn cho khỏi vướng lúc nhảy
        last = kind
        spot[c] = x - cols[0]
        x += cols[-1] - cols[0] + a.gap
        high[c] = p.meta["ground_y"] + p.meta["margin"] - rows[0]
        tall = max(tall, high[c])
    scale = float(a.width / x)
    H = int(round((tall + 34 + 46 + 24) * scale / 2) * 2)                   # chừa chỗ nhảy lên và bóng dưới chân
    _S.update(scale=scale, W=a.width, H=H, spot=spot, flip=flip, high=high)
    out = paths.out("puppet/cast.jpg")
    _page(None).save(out, quality=94)
    print(out)
    if a.still:
        return
    if a.at:
        with get_context("fork").Pool(min(4, os.cpu_count() or 1)) as pool:
            got = pool.map(_page, a.at)
        sheet = Image.new("RGB", (a.width, H * len(got)))
        for i, im in enumerate(got):
            sheet.paste(im, (0, i * H))
        sheet.save(out[:-4] + "_at.png")
        print(out[:-4] + "_at.png")
        return
    n = round(SECONDS * FPS)
    mp4 = out[:-4] + ".mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{a.width}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", mp4], stdin=subprocess.PIPE)
    with get_context("fork").Pool(min(4, os.cpu_count() or 1)) as pool:
        for im in pool.imap(_page, [j / FPS for j in range(n)], chunksize=4):
            ff.stdin.write(im.tobytes())
    ff.stdin.close()
    if ff.wait():
        sys.exit("ffmpeg hỏng")
    print(mp4, f"{a.width}x{H}, {n} khung")


if __name__ == "__main__":
    main()
