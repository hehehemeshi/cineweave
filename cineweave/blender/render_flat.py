"""Render cảnh 2D:  python render_flat.py s1_1_flat [--from 469 | --only 85 216 ...] [--still 40 150 ...]   ->  out/<cảnh>-flat/

--from N: chỉ render lại từ khung N (các khung trước giữ nguyên), rồi ghép cả phim.
Cảnh có thể khai GRADE = [(khung, (r, g, b)), ...]: nhân màu toàn khung hình, nội suy giữa các mốc (hoàng hôn, ánh lửa).
Có audio/<cảnh>.wav thì ghép tiếng, và phụ đề chạy theo đúng lúc từng câu được đọc (audio/<cảnh>.json).
"""
import importlib
import json
import subprocess
import sys
from pathlib import Path

import bpy
import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from render import subtitles  # noqa: E402


def grade(path, f, keys):
    if not keys or f <= keys[0][0] and keys[0][1] == (1, 1, 1):
        return
    fs = [k[0] for k in keys]
    g = np.array([np.interp(f, fs, [k[1][c] for k in keys]) for c in range(3)])
    if np.allclose(g, 1):
        return
    im = cv2.imread(str(path)).astype(np.float32)
    cv2.imwrite(str(path), np.clip(im * g[::-1], 0, 255).astype(np.uint8))


def voice_subtitles(voice, out):
    def ts(s):
        return f"{int(s // 3600):02d}:{int(s % 3600 // 60):02d}:{s % 60:06.3f}".replace(".", ",")
    with out.open("w", encoding="utf-8") as f:
        for i, ln in enumerate(voice["lines"], 1):
            who = "" if ln["who"] == "narrator" else ln["who"] + ": "
            f.write(f"{i}\n{ts(ln['start'])} --> {ts(ln['end'] + 0.4)}\n{who}{ln['text']}\n\n")


def main():
    mod = importlib.import_module(f"scenes.{sys.argv[1]}")
    sc = mod.build()
    out = HERE / "out" / getattr(mod, "OUT", f"{mod.NAME}-flat")
    (out / "frames").mkdir(parents=True, exist_ok=True)
    stills = [int(a) for a in sys.argv[sys.argv.index("--still") + 1:]] if "--still" in sys.argv else None
    first = int(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 1
    todo = range(first, sc.frame_end + 1)
    if "--only" in sys.argv:                      # --only a b [c d ...]: chỉ render lại các đoạn khung này
        r = [int(x) for x in sys.argv[sys.argv.index("--only") + 1:]]
        todo = [f for a, b in zip(r[::2], r[1::2]) for f in range(a, b + 1)]
    for f in stills or todo:
        sc.frame_set(f)
        path = out / ("still_%04d.png" % f if stills else "frames/%04d.png" % f)
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        grade(path, f, getattr(mod, "GRADE", None))
    if stills:
        return
    srt = out / "sub.srt"
    wav = HERE / "audio" / f"{mod.NAME}.wav"
    if wav.exists():
        voice_subtitles(json.loads(wav.with_suffix(".json").read_text()), srt)
    else:
        subtitles(mod.NAME, srt)
    audio = ["-i", str(wav)] if wav.exists() else []
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(mod.FPS), "-i", str(out / "frames" / "%04d.png"), *audio,
                    "-vf", f"subtitles={srt}:force_style='FontName=serif,FontSize=13,Outline=1,MarginV=14'",
                    "-r", "24", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(getattr(mod, "CRF", 20)), *(["-c:a", "aac", "-b:a", "128k"] if audio else []),
                    "-t", str(sc.frame_end / mod.FPS), str(out / f"{out.name}.mp4")], check=True)


if __name__ == "__main__":
    main()
