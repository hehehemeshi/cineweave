"""Render cảnh 2D:  python render_flat.py s1_1_flat [--still 40 150 ...]   ->  out/<cảnh>-flat/"""
import importlib
import subprocess
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from render import subtitles  # noqa: E402


def main():
    mod = importlib.import_module(f"scenes.{sys.argv[1]}")
    sc = mod.build()
    out = HERE / "out" / f"{mod.NAME}-flat"
    (out / "frames").mkdir(parents=True, exist_ok=True)
    stills = [int(a) for a in sys.argv[3:]] if "--still" in sys.argv else None
    for f in stills or range(1, sc.frame_end + 1):
        sc.frame_set(f)
        sc.render.filepath = str(out / ("still_%04d.png" % f if stills else "frames/%04d.png" % f))
        bpy.ops.render.render(write_still=True)
    if stills:
        return
    srt = out / "sub.srt"
    subtitles(mod.NAME, srt)
    wav = HERE / "audio" / f"{mod.NAME}.wav"
    audio = ["-i", str(wav)] if wav.exists() else []
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(mod.FPS), "-i", str(out / "frames" / "%04d.png"), *audio,
                    "-vf", f"subtitles={srt}:force_style='FontName=serif,FontSize=15,Outline=1,MarginV=18'",
                    "-r", "24", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", *(["-c:a", "aac", "-b:a", "128k"] if audio else []),
                    "-t", str(sc.frame_end / mod.FPS), str(out / f"{mod.NAME}-flat.mp4")], check=True)
if __name__ == "__main__":
    main()
