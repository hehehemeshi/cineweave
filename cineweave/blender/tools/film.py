"""Một lệnh cho các việc lặp lại ở mọi phim: xem thử, render song song, nối phim, soi phim, kiểm số liệu.

    python tools/film.py stills s2-1 bang.jpg 100 240 400     # vài khung nửa cỡ trên một tấm (khung 12 hình/giây)
    python tools/film.py render s2-1 [a b ...]                # khung 60 hình/giây, 4 tiến trình; không ghi a b là cả phim
    python tools/film.py join s2-1                            # ghép hình + giọng, tóm tắt đầu, lời kết, nhạc và tiếng động -> samples/
    python tools/film.py sheet phim.mp4 thư_mục [giây=2.5]    # bảng khung trích từ phim: soi thứ tự cảnh, người vào ra, phụ đề
    python tools/film.py frames phim.mp4 thư_mục 12.5 80 ...  # khung cỡ thật tại các giây này: soi tay, miệng, mép khung
    python tools/film.py marks s2-1                           # hình nào hiện từ giây nào tới giây nào: để đặt tiếng động
    python tools/film.py check [s2-1 ...]                     # khổ, hình/giây, độ dài, độ to, chỗ im lặng, cỡ file

Thứ tự dùng và điều kiện qua từng bước: cineweave/learn/memory/tier3/comic-film-script-to-final.md
"""
import collections
import importlib
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
PROCS, CHUNK = 4, 120                    # 4 nhân máy; đoạn 120 khung 12 hình/giây


def mod(s):
    return f"{s.replace('-', '_')}_comic"


def py(*a, **k):
    return subprocess.run([sys.executable, *map(str, a)], cwd=HERE, **k)


def out_dir(s):
    return HERE / "out" / f"{s}-comic"


def scene_info(s):
    m = importlib.import_module(f"scenes.{mod(s)}")
    return m, m.build().frame_end


def render(s, *ab):
    m, end = scene_info(s)
    ab = [int(x) for x in ab] or [1, end]
    if len(ab) % 2:
        sys.exit("đoạn render phải đi từng cặp: đầu cuối")
    jobs = [(a, min(a + CHUNK - 1, b)) for a0, b in zip(ab[::2], ab[1::2]) for a in range(a0, b + 1, CHUNK)]

    def one(j):
        r = py("render_flat.py", mod(s), "--fps", 60, "--frames", "--threads", 1, "--only", *j, capture_output=True, text=True)
        warn = [x for x in (r.stdout + r.stderr).splitlines() if x.startswith("!!")]
        return j, r.returncode, warn, r.stderr[-600:]
    bad = 0
    with ThreadPoolExecutor(PROCS) as ex:
        for j, code, warn, err in ex.map(one, jobs):
            print(*j, "xong" if code == 0 else f"LỖI {code}: {err}", *warn, flush=True)
            bad += code != 0
    want = round(end * 60 / m.FPS)
    miss = [n for n in range(1, want + 1) if not (out_dir(s) / "f60" / f"{n:05d}.jpg").exists()]
    print(f"{want - len(miss)}/{want} khung" + (f", thiếu từ khung {miss[0]}" if miss else ""))
    sys.exit(bool(bad))


def join(s):
    for a in (["render_flat.py", mod(s), "--fps", 60, "--encode"], ["tools/recap.py", s], ["tools/recap.py", s, "--end"],
              ["tools/join_intro.py", s], ["tools/soundtrack.py", s]):
        print("==", *a, flush=True)
        if py(*a).returncode:
            sys.exit(f"dừng ở: {' '.join(map(str, a))}")
    check(s)


def stills(s, dst, *frames):
    import cv2
    import numpy as np
    r = py("render_flat.py", mod(s), "--half", "--still", *frames, capture_output=True, text=True)
    print(*[x for x in (r.stdout + r.stderr).splitlines() if x.startswith("!!") or "Error" in x], sep="\n")
    if r.returncode:
        sys.exit(r.stderr[-800:])
    ims = []
    for f in frames:
        im = cv2.imread(str(out_dir(s) / f"still_{int(f):04d}.png"))
        cv2.putText(im, f"f{f}", (8, 34), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
        ims.append(im)
    ims += [np.full_like(ims[0], 255)] * (-len(ims) % min(4, len(ims)))
    n = min(4, len(ims))
    cv2.imwrite(dst, np.vstack([np.hstack(ims[i:i + n]) for i in range(0, len(ims), n)]))
    print(dst)


def sheet(film, folder, step="2.5"):
    Path(folder).mkdir(parents=True, exist_ok=True)
    dst = Path(folder) / f"{Path(film).stem}_%02d.jpg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", film, "-vf",
                    f"fps=1/{step}:round=down,scale=360:640,drawtext=text='%{{pts\\:hms}}':fontsize=24:fontcolor=yellow:box=1:boxcolor=black:x=4:y=4,tile=6x2",
                    str(dst)], check=True)
    print(*sorted(Path(folder).glob(f"{Path(film).stem}_*.jpg")), sep="\n")


def frames(film, folder, *secs):
    Path(folder).mkdir(parents=True, exist_ok=True)
    for t in secs:
        dst = Path(folder) / f"{Path(film).stem}_{float(t):07.2f}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", t, "-i", film, "-frames:v", "1", str(dst)], check=True)
        print(dst)


def marks(s):
    from cwb import flat
    shown, cams = collections.defaultdict(dict), {}

    def wrap(cls):
        old = cls.show

        def show(self, f, on=True):
            shown[(self.mesh if hasattr(self, "mesh") else self.ob).name][f] = on
            return old(self, f, on)
        cls.show = show
    for cls in (flat.Cutout, flat.Puppet, flat.Glow):
        wrap(cls)
    camera = flat.camera

    def cam(sc, f, plate, *a, **k):
        cams[f] = plate.ob.name
        return camera(sc, f, plate, *a, **k)
    flat.camera = cam
    m, end = scene_info(s)
    last = None
    for f in sorted(cams):
        if cams[f] != last:
            print(f"{f / m.FPS:7.1f}  phông {cams[f]}")
            last = cams[f]
    rows = []
    for name, keys in shown.items():
        on = None
        for f in sorted(keys):
            if keys[f] and on is None:
                on = f
            if not keys[f] and on is not None:
                rows.append((on, f - 1, name))
                on = None
        if on is not None:
            rows.append((on, end, name))
    for a, b, name in sorted(rows):
        print(f"{a / m.FPS:7.1f} - {b / m.FPS:6.1f}  {name}")


def check(*names):
    bad = 0
    for s in names or sorted(p.name.split("_")[0] for p in (HERE / "samples").glob("s?-?_truyen-tranh.mp4")):
        f = HERE / f"samples/{s}_truyen-tranh.mp4"
        d = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(f)],
                                      capture_output=True, text=True, check=True).stdout)
        v = next(x for x in d["streams"] if x["codec_type"] == "video")
        a = [x for x in d["streams"] if x["codec_type"] == "audio"]
        fps = float(Fraction(v["avg_frame_rate"]))
        log = subprocess.run(["ffmpeg", "-nostats", "-i", str(f), "-vn", "-af", "silencedetect=n=-50dB:d=1.5,ebur128=peak=sample",
                              "-f", "null", "-"], capture_output=True, text=True).stderr if a else ""
        lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", log)
        peak = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", log)
        quiet = [round(float(x), 1) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
        mb = f.stat().st_size / 1e6
        err = [t for t, no in (("khổ", (v["width"], v["height"]) != (1080, 1920)), ("hình/giây", abs(fps - 60) > .05),
                               ("không có tiếng", not a), ("độ to", bool(lufs) and not -19 <= float(lufs[-1]) <= -15),
                               ("im lặng từ giây " + str(quiet), bool(quiet)), ("file trên 100 MB, GitHub không nhận", mb > 100)) if no]
        bad += bool(err)
        print(f"{s}  {v['width']}x{v['height']}  {fps:.2f} hình/giây  {float(d['format']['duration']):.1f} s  "
              f"{lufs[-1] if lufs else '-'} LUFS  đỉnh {peak[-1] if peak else '-'} dB  {mb:.0f} MB  " + ("SAI: " + "; ".join(err) if err else "đạt"))
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    cmds = dict(stills=stills, render=render, join=join, sheet=sheet, frames=frames, marks=marks, check=check)
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    cmds[sys.argv[1]](*sys.argv[2:])
