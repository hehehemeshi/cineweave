"""Xuất các động tác của một con rối cắt hình: dải khung hình nền trong suốt cho từng động tác và một video xem thử.

    python tools/animation/puppet_actions.py [be_hai_bim] [--fps 24] [--height 640] [--only wave,walk]

Kết quả nằm ở studio/out/puppet/<id>/:
    <động tác>.png      dải khung hình (lưới, nền trong suốt) kèm <động tác>.json ghi số khung, cỡ khung, tốc độ
    preview.mp4/.gif    mọi động tác chạy cạnh nhau trên nền giấy, có bóng dưới chân
    poses.jpg           vài khung chính của mỗi động tác
Gói bộ phận lấy ở cache/puppet/<id>/; chưa có thì tự cắt bằng puppet_build.
"""
import argparse
import json
import math
import os
import subprocess
import sys
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
import puppet_build  # noqa: E402

from cineweave.animation import paths  # noqa: E402
from cineweave.animation.character import puppet  # noqa: E402
from cineweave.animation.motion.puppet_actions import ACTIONS as DEFAULT, EXTRA  # noqa: E402

ACTIONS = {**DEFAULT, **EXTRA}

PAPER = (246, 237, 219)
INK = (88, 58, 46)
_P = {}


def _init(cid):
    _P["p"] = puppet.Puppet(puppet.load(puppet_build.pack_dir(cid)))


def _frame(job):
    name, t, height = job
    return _P["p"].render(ACTIONS[name][2](t), height=height)


def _font(size):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def _shadow(size, cx, gy, lift, scale):
    """Bóng mềm dưới chân; nhân vật càng nhảy cao bóng càng nhỏ và nhạt."""
    im = Image.new("L", size, 0)
    k = 1.0 - 0.35 * min(1.0, lift / 30.0)
    rx, ry = 78 * scale * k, 13 * scale * k
    ImageDraw.Draw(im).ellipse([cx - rx, gy - ry, cx + rx, gy + ry], fill=int(70 * k))
    return im.filter(ImageFilter.GaussianBlur(5 * scale))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cid", nargs="?", default="be_hai_bim")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--height", type=int, default=640)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    names = [n for n in ACTIONS if n in a.only.split(",")] if a.only else list(DEFAULT)
    if not os.path.exists(os.path.join(puppet_build.pack_dir(a.cid), "pack.json")):
        puppet_build.main(a.cid)
    out_dir = os.path.dirname(paths.out(f"puppet/{a.cid}/preview.mp4"))
    jobs = [(n, i / round(ACTIONS[n][1] * a.fps), a.height) for n in names for i in range(round(ACTIONS[n][1] * a.fps))]
    with Pool(min(4, os.cpu_count() or 1), _init, (a.cid,)) as pool:
        frames = pool.map(_frame, jobs, chunksize=4)
    seq = {n: [f for f, j in zip(frames, jobs) if j[0] == n] for n in names}

    for n in names:                                                         # dải khung hình cho từng động tác
        fs = seq[n]
        w, h = fs[0].size
        cols = min(len(fs), 8)
        sheet = Image.new("RGBA", (cols * w, math.ceil(len(fs) / cols) * h), (0, 0, 0, 0))
        for i, f in enumerate(fs):
            sheet.paste(f, ((i % cols) * w, (i // cols) * h))
        sheet.save(os.path.join(out_dir, f"{n}.png"))
        with open(os.path.join(out_dir, f"{n}.json"), "w") as fh:
            json.dump(dict(action=n, label=ACTIONS[n][0], frames=len(fs), columns=cols, frame_size=[w, h], fps=a.fps, loop=True), fh, ensure_ascii=False)

    meta = _P_meta(a.cid)
    scale = a.height / meta["size"][1]
    cx = (meta["joints"]["root"][0] + meta["margin"]) * meta["scale"] * scale
    gy = (meta["ground_y"] + meta["margin"]) * meta["scale"] * scale
    w, h = seq[names[0]][0].size
    pad, top = 10, 64
    total = math.lcm(*(len(seq[n]) for n in names))                          # mọi vòng lặp cùng khép kín ở khung cuối
    if total > a.fps * 12:
        total = 2 * max(len(seq[n]) for n in names)
    font = _font(30)
    tmp = os.path.join(out_dir, "_frames")
    os.makedirs(tmp, exist_ok=True)
    W, H = len(names) * w + (len(names) + 1) * pad, h + top + pad
    W, H = W + W % 2, H + H % 2
    for i in range(total):
        im = Image.new("RGB", (W, H), PAPER)
        d = ImageDraw.Draw(im)
        for c, n in enumerate(names):
            fs = seq[n]
            j = i % len(fs)
            x = pad + c * (w + pad)
            lift = -ACTIONS[n][2](j / len(fs)).get("offset", (0.0, 0.0))[1]
            im.paste((150, 130, 110), (x, top), _shadow((w, h), cx, gy, lift, scale * meta["scale"] / 4))
            im.paste(fs[j], (x, top), fs[j])
            d.text((x + w / 2, top / 2 + 4), ACTIONS[n][0], font=font, fill=INK, anchor="mm")
        im.save(os.path.join(tmp, f"{i:04d}.png"))
    mp4, gif = os.path.join(out_dir, "preview.mp4"), os.path.join(out_dir, "preview.gif")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(a.fps), "-i", os.path.join(tmp, "%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", mp4], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(a.fps), "-i", os.path.join(tmp, "%04d.png"), "-vf",
                    f"fps=12,scale={min(W, 1200)}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=none", gif], check=True)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)

    keys = 4                                                                 # tờ khung chính
    sheet = Image.new("RGB", (keys * w + (keys + 1) * pad + 230, len(names) * (h + pad) + pad), PAPER)
    d = ImageDraw.Draw(sheet)
    for r, n in enumerate(names):
        fs = seq[n]
        d.text((pad + 8, pad + r * (h + pad) + h / 2), ACTIONS[n][0], font=font, fill=INK, anchor="lm")
        for c in range(keys):
            f = fs[(c * len(fs)) // keys + (len(fs) // (2 * keys) if n != "cheer" else len(fs) // 8)]
            sheet.paste(f, (230 + pad + c * (w + pad), pad + r * (h + pad)), f)
    sheet.save(os.path.join(out_dir, "poses.jpg"), quality=92)
    print(out_dir)
    for n in names:
        print(f"  {n}: {len(seq[n])} khung, {seq[n][0].size[0]}x{seq[n][0].size[1]}")
    print("  preview.mp4, preview.gif, poses.jpg")


def _P_meta(cid):
    with open(os.path.join(puppet_build.pack_dir(cid), "pack.json")) as f:
        return json.load(f)


if __name__ == "__main__":
    main()
