"""Ghép đoạn mở đầu giới thiệu bối cảnh vào trước phim của một cảnh (không mã hoá lại: hai phim cùng khổ, cùng 60 hình/giây).

    python tools/join_intro.py s3-1 [đoạn-mở-đầu.mp4] [phim.mp4] [ra.mp4]

Mặc định: out/<cảnh>-intro/<cảnh>-intro.mp4 + out/<cảnh>-comic/<cảnh>-comic.mp4 + out/<cảnh>-outro/<cảnh>-outro.mp4 -> samples/<cảnh>_truyen-tranh.mp4
"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
s = sys.argv[1]
rest = [Path(a).resolve() for a in sys.argv[2:]]
default = [HERE / f"out/{s}-intro/{s}-intro.mp4", HERE / f"out/{s}-comic/{s}-comic.mp4", HERE / f"samples/{s}_truyen-tranh.mp4"]
intro, film, dst = rest + default[len(rest):]
end = HERE / f"out/{s}-outro/{s}-outro.mp4"                              # lời kết (tools/recap.py --end), nếu có
with tempfile.NamedTemporaryFile("w", suffix=".txt") as f:
    f.write("".join(f"file '{p}'\n" for p in (intro, film, *([end] if end.exists() else []))))
    f.flush()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f.name, "-c", "copy",
                    "-movflags", "+faststart", str(dst)], check=True)
print(dst)
