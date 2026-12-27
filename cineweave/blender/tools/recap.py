"""Đoạn mở đầu của mỗi phim: dẫn nhập (phim đầu) hoặc tóm tắt phần trước (các phim sau), ghép từ chính khung hình đã dựng.

    python tools/recap.py s1-2 [--end] [--sheet ra.jpg]          --end: lời kết (bảng "outro") thay cho đoạn mở đầu

Đọc bảng "recap" trong tools/narration.json (mỗi câu: lời, tên trên ô chữ, dòng dưới, các đoạn phim nguồn) và mốc câu
trong audio/<cảnh>-intro.json (tools/narrate.py). Khung nguồn: out/<phim>-comic/f60. Ghi out/<cảnh>-intro/<cảnh>-intro.mp4;
ghép vào trước phim bằng tools/join_intro.py. --sheet: chỉ xuất tấm soát (đầu, giữa, cuối mỗi đoạn), không ghép phim.
"""
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from cwb import post  # noqa: E402

s, FPS = sys.argv[1], 60
LAST = "--end" in sys.argv
PART = "outro" if LAST else "intro"
rows = json.loads((HERE / "tools" / "narration.json").read_text())[s]["outro" if LAST else "recap"]
wav = HERE / "audio" / f"{s}-{PART}.wav"
voice = json.loads(wav.with_suffix(".json").read_text())
END = int(len(voice["env"]) / voice["env_hz"] * FPS)
CUTS = [0] + [round((l["start"] - 0.35) * FPS) for l in voice["lines"][1:]] + [END]


def frame(n):
    i = max(k for k, c in enumerate(CUTS[:-1]) if c <= n)
    _, head, sub, clips = rows[i]
    a, b = CUTS[i], CUTS[i + 1]
    need = sum(c[2] - c[1] for c in clips)                               # các đoạn chia nhau câu đọc theo độ dài, cùng một tốc độ
    x = (n - a) / (b - a) * need
    if need > (b - a) / FPS:                                              # đoạn phim dài hơn câu đọc: chiếu đúng tốc độ, bớt đuôi
        cut = [(c[2] - c[1]) * (b - a) / FPS / need for c in clips]
        x = (n - a) / FPS
    else:
        cut = [c[2] - c[1] for c in clips]
    for (film, t0, _, *card), d in zip(clips, cut):
        if x < d or (film, t0) == tuple(clips[-1][:2]):
            break
        x -= d
    path = HERE / "out" / f"{film}-comic" / "f60" / ("%05d.jpg" % (int((t0 + x) * FPS) + 1))
    im = cv2.imread(str(path))
    if im is None:
        sys.exit(f"thiếu khung nguồn {path}")
    if card:                                                              # đoạn phim có ô chữ riêng ("" = không có ô chữ)
        head, sub = card
    k = 1.0 if head else 0.0
    if card or len(clips) == 1 or not any(len(c) > 3 for c in clips):
        k *= min(post.ramp(n, a + 12, a + 30), post.ramp(n, b - 18, b - 4, 1.0, 0.0)) if not card else post.ramp(n, b - 18, b - 4, 1.0, 0.0)
    else:
        k *= post.ramp(n, a + 12, a + 30)
    title = head == "The Thirtieth Morning" or LAST
    if LAST:                                                              # lời kết: hình lùi vào bóng tối, chữ to giữa khung
        im = post.fade(im, 0.42)
        k = post.ramp(n, 50, 90)
    im = post.caption(im, k, head, sub, y=0.17 if title else 0.095, size=0.092 if title else 0.062, box=not title)
    if n < 40:
        im = post.fade(im, post.ramp(n, 0, 40))
    if n > END - 45:
        im = post.fade(im, post.ramp(n, END - 45, END - 2, 1.0, 0.0))
    return im


if "--sheet" in sys.argv:
    pick = [n for a, b in zip(CUTS, CUTS[1:]) for n in (a + 34, (a + b) // 2, b - 46)]
    ims = [cv2.resize(frame(n), (270, 480), interpolation=cv2.INTER_AREA) for n in pick]
    cv2.imwrite(sys.argv[sys.argv.index("--sheet") + 1], np.hstack(ims))
    sys.exit()

out = HERE / "out" / f"{s}-{PART}"
out.mkdir(parents=True, exist_ok=True)
import render_flat  # noqa: E402  (phụ đề cùng một kiểu với phim)
render_flat.portrait_subtitles(voice, out / "sub.ass", (1080, 1920))
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1080x1920", "-r", str(FPS), "-i", "-",
                      "-i", str(wav), "-vf", f"ass={out / 'sub.ass'},setsar=1", "-c:v", "libx264", "-preset", "slow", "-tune", "animation",
                      "-pix_fmt", "yuv420p", "-crf", "27", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-t", str(END / FPS),
                      str(out / f"{s}-{PART}.mp4")], stdin=subprocess.PIPE)
for n in range(END):
    p.stdin.write(frame(n).tobytes())
p.stdin.close()
if p.wait():
    sys.exit("ffmpeg hỏng")
print(out / f"{s}-{PART}.mp4", round(END / FPS, 1), "giây")
