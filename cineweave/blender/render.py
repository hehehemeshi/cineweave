"""Dựng một cảnh từ scenes/<tên>.py và render.

    python render.py s1_1 --still 40 150 270 400     # vài khung xem thử -> out/<cảnh>/still_XXXX.png
    python render.py s1_1                            # cả cảnh -> out/<cảnh>/<cảnh>.mp4 (+ shots/<cảnh>.blend)
    python render.py s1_1 --light evening --still 40 # cùng cảnh, giờ khác
"""
import argparse
import csv
import importlib
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PKG = HERE.parents[1] / "outputs" / "the-thirtieth-morning" / "07-san-xuat"


def subtitles(scene_id, out):
    """Phụ đề từ dung-phim.csv (lời dẫn / thoại) vì bản dựng này chưa có tiếng."""
    def ts(s):
        return f"{int(s // 3600):02d}:{int(s % 3600 // 60):02d}:{s % 60:06.3f}".replace(".", ",")
    rows = [r for r in csv.DictReader((PKG / "dung-phim.csv").open(encoding="utf-8")) if r["scene"] == scene_id]
    t0 = float(rows[0]["start_s"])
    with out.open("w", encoding="utf-8") as f:
        for i, r in enumerate(rows, 1):
            text = r["dialogue"] or r["voice_over"]
            if text:
                f.write(f"{i}\n{ts(float(r['start_s']) - t0 + 0.3)} --> {ts(float(r['end_s']) - t0 - 0.2)}\n{text}\n\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("--still", type=int, nargs="*")
    ap.add_argument("--light")
    ap.add_argument("--chunk", type=int, nargs=2, help=argparse.SUPPRESS)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--last-shot", type=int, help="chỉ render tới shot thứ N")
    a = ap.parse_args()
    mod = importlib.import_module(f"scenes.{a.scene}")
    out = HERE / "out" / mod.NAME
    (out / "frames").mkdir(parents=True, exist_ok=True)
    end = mod.SHOTS[(a.last_shot or len(mod.SHOTS)) - 1][2]

    if a.still is None and a.chunk is None:               # tiến trình cha: chia khung cho các tiến trình con
        n = a.jobs
        procs = [subprocess.Popen([sys.executable, __file__, a.scene, "--chunk", str(k), str(n), "--last-shot",
                                   str(a.last_shot or len(mod.SHOTS))], stdout=subprocess.DEVNULL)
                 for k in range(n)]
        if any(p.wait() for p in procs):
            sys.exit("render lỗi")
        srt = out / f"{mod.NAME}.srt"
        subtitles(mod.NAME, srt)
        mp4 = out / f"{mod.NAME}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(mod.FPS), "-start_number", "1",
                        "-i", str(out / "frames" / "%04d.png"), "-frames:v", str(end),
                        "-vf", f"subtitles={srt}:force_style='FontSize=15,Outline=1,MarginV=18'",
                        "-r", "24", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", str(mp4)], check=True)
        print(mp4)
        return

    import bpy
    sc = mod.build(a.light or mod.LIGHT)
    if a.still is not None:
        for f in a.still:
            sc.frame_set(f)
            for m in sorted(sc.timeline_markers, key=lambda m: m.frame):
                if m.frame <= f and m.camera:
                    sc.camera = m.camera
            sc.render.filepath = str(out / f"still_{a.light or mod.LIGHT}_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        return
    k, n = a.chunk
    if k == 0:                                             # lưu file cảnh để mở bằng Blender
        (HERE / "shots").mkdir(exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "shots" / f"{mod.NAME}.blend"), compress=True)
        bpy.ops.file.make_paths_relative()
        bpy.ops.wm.save_mainfile()
    sc.render.threads_mode, sc.render.threads = "FIXED", 1
    for f in range(1 + k, end + 1, n):
        sc.frame_set(f)
        for m in sorted(sc.timeline_markers, key=lambda m: m.frame):
            if m.frame <= f and m.camera:
                sc.camera = m.camera
        sc.render.filepath = str(out / "frames" / f"{f:04d}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
