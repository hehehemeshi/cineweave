"""Render cảnh 2D:  python render_flat.py s1_1_flat [--from 469 | --only 85 216 ...] [--still 40 150 ...]   ->  out/<cảnh>-flat/

--from N: chỉ render lại từ khung N (các khung trước giữ nguyên), rồi ghép cả phim.
--frames: chỉ render khung hình, chưa ghép phim (để chạy song song nhiều tiến trình, mỗi tiến trình một đoạn --only);
--encode: không render, chỉ ghép phim từ các khung đã có. --threads N: số luồng render của tiến trình này.
Khung hình đếm theo mod.FPS (12: các mốc diễn xuất), còn phim ra 30 hình/giây (OFPS): mọi chuyển động được nội suy mềm giữa các
mốc (flat.smooth) và render ở cả các thời điểm lẻ, nên máy lướt không giật. --only a b vẫn tính theo khung 12 hình/giây.
Cảnh có thể khai GRADE = [(khung, (r, g, b)), ...]: nhân màu toàn khung hình, nội suy giữa các mốc (hoàng hôn, ánh lửa).
Cảnh có thể khai POST(khung, ảnh BGR) -> ảnh: xử lý thêm từng khung sau khi render (mờ, tối viền, chớp sáng, tối dần...).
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
from cwb import flat  # noqa: E402
from cwb.fast import Fast, Unsupported  # noqa: E402
from render import subtitles  # noqa: E402
from tools.comic_review import CUT, unreviewed  # noqa: E402


def grade(im, f, keys):
    if not keys:
        return im
    fs = [k[0] for k in keys]
    g = np.array([np.interp(f, fs, [k[1][c] for k in keys]) for c in range(3)])
    return im if np.allclose(g, 1) else np.clip(im.astype(np.float32) * g[::-1], 0, 255).astype(np.uint8)


def voice_subtitles(voice, out):
    def ts(s):
        return f"{int(s // 3600):02d}:{int(s % 3600 // 60):02d}:{s % 60:06.3f}".replace(".", ",")
    with out.open("w", encoding="utf-8") as f:
        for i, ln in enumerate(voice["lines"], 1):
            who = "" if ln["who"] == "narrator" else ln["who"] + ": "
            f.write(f"{i}\n{ts(ln['start'])} --> {ts(ln['end'] + 0.4)}\n{who}{ln['text']}\n\n")


def pieces(text, limit=66):
    """Chia một câu dài thành các đoạn phụ đề ngắn (tối đa limit ký tự): ngắt ở dấu câu, gộp các vế ngắn liền nhau,
    không gộp qua chỗ hết câu trừ khi cả hai đều rất ngắn."""
    clauses, cur = [], ""
    for word in text.split():
        cur = f"{cur} {word}".strip()
        if cur[-1] in ",;:.?!":
            clauses.append(cur)
            cur = ""
    if cur:
        clauses.append(cur)
    out = []
    for c in clauses:
        while len(c) > limit:                         # vế dài quá: cắt ở khoảng trắng gần giữa
            cuts = [i for i, ch in enumerate(c) if ch == " "]
            i = min(cuts, key=lambda i: abs(i - len(c) / 2))
            out.append(c[:i])
            c = c[i + 1:]
        ended = out and out[-1][-1] in ".?!"
        if out and len(out[-1]) + 1 + len(c) <= (limit * 0.55 if ended else limit):
            out[-1] = f"{out[-1]} {c}"
        else:
            out.append(c)
    return out


def two_lines(text, wide=31):
    """Đoạn dài hơn wide ký tự thì ngắt làm hai dòng gần bằng nhau."""
    if len(text) <= wide:
        return text
    cuts = [i for i, ch in enumerate(text) if ch == " "]
    i = min(cuts, key=lambda i: abs(i - len(text) / 2))
    return text[:i] + r"\N" + text[i + 1:]


def portrait_subtitles(voice, out, size, style=None):
    """Phụ đề cho khung dọc (file .ass, toạ độ đúng bằng điểm ảnh): mỗi lần hiện tối đa hai dòng ngắn, chạy theo giọng đọc.
    Mốc đổi đoạn chia theo số chữ rồi dời tới chỗ giọng lặng nhất gần đó. Lời dẫn in nghiêng; lời thoại có tên người nói."""
    W, H = size
    st = dict(font="Liberation Serif", size=round(H * 0.031), margin=round(H * 0.175), outline=round(H * 0.0021, 1))
    st.update(style or {})
    hz, env = voice["env_hz"], voice["env"]

    def ts(s):
        return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"

    def quiet(t, lo, hi):
        a, b = max(int((t - 0.35) * hz), int((lo + 0.25) * hz)), min(int((t + 0.35) * hz), int((hi - 0.25) * hz))
        return t if b <= a else min(range(a, b + 1), key=lambda i: (env[i], abs(i / hz - t))) / hz

    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: say,{st['font']},{st['size']},&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,1,0,0,0,100,100,0,0,1,{st['outline']},1.5,2,{round(W * 0.06)},{round(W * 0.06)},{st['margin']},1
Style: tell,{st['font']},{st['size']},&H00F2F7FA,&H00FFFFFF,&H00101010,&H80000000,1,1,0,0,100,100,0,0,1,{st['outline']},1.5,2,{round(W * 0.06)},{round(W * 0.06)},{st['margin']},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    with out.open("w", encoding="utf-8") as f:
        f.write(head)
        for ln, after_ln in zip(voice["lines"], [*voice["lines"][1:], None]):
            tell = ln["who"] == "narrator"
            parts = pieces(ln["text"])
            total = sum(len(p) for p in parts)
            marks, done = [ln["start"]], 0
            for p in parts[:-1]:
                done += len(p)
                marks.append(quiet(ln["start"] + (ln["end"] - ln["start"]) * done / total, marks[-1], ln["end"]))
            marks.append(min(ln["end"] + 0.4, after_ln["start"] if after_ln else 1e9))      # không chồng lên câu sau
            for i, p in enumerate(parts):
                name = "" if tell or i else r"{\c&H9BD8FF&}" + ln["who"] + r":{\c} "
                f.write(f"Dialogue: 0,{ts(marks[i])},{ts(marks[i + 1])},{'tell' if tell else 'say'},,0,0,0,,{name}{two_lines(p)}\n")


OFPS = 30                                              # hình/giây của phim ra (màn hình điện thoại 60 Hz chia chẵn cho 30)


def after(mod, src, f, cuts):
    """GRADE và POST ở thời điểm f (có thể lẻ). POST viết theo khung nguyên: thời điểm lẻ thì pha kết quả của hai khung kề."""
    src = grade(src, f, getattr(mod, "GRADE", None))
    if not hasattr(mod, "POST"):
        return src
    a, t = int(f), f - int(f)
    out = mod.POST(a, src.copy())
    out = src if out is None else out
    if t > 1e-3 and a + 1 not in cuts:
        nxt = mod.POST(a + 1, src.copy())
        nxt = src if nxt is None else nxt
        out = cv2.addWeighted(out, 1 - t, nxt, t, 0)
    return out


def main():
    global OFPS
    if "--fps" in sys.argv:                       # --fps 60: phim ra số hình/giây khác
        i = sys.argv.index("--fps")
        OFPS = int(sys.argv[i + 1])
        del sys.argv[i:i + 2]
    fdir = f"f{OFPS}"
    mod = importlib.import_module(f"scenes.{sys.argv[1]}")
    sc = mod.build()
    out = HERE / "out" / getattr(mod, "OUT", f"{mod.NAME}-flat")
    (out / fdir).mkdir(parents=True, exist_ok=True)
    used = [Path(bpy.path.abspath(i.filepath)).resolve() for i in bpy.data.images if i.filepath]
    todo = unreviewed(p for p in used if p.parent == CUT)
    if todo:                                      # hình chưa soát tận mắt thì không được vào phim (tools/comic_review.py)
        print("!! hình chưa duyệt:", *todo, flush=True)
        if "--still" not in sys.argv:
            sys.exit(1)
    cuts = flat.smooth(sc)
    count = round(sc.frame_end * OFPS / mod.FPS)
    when = lambda n: 1 + (n - 1) * mod.FPS / OFPS       # hình thứ n của phim ứng với khung (lẻ) nào
    if "--half" in sys.argv:                      # bản xem thử cỡ một nửa (nhanh gấp 4)
        sc.render.resolution_percentage = 50
        sys.argv.remove("--half")
    flags = {k: k in sys.argv and not sys.argv.remove(k) for k in ("--frames", "--encode", "--missing", "--cycles")}   # --missing: bỏ qua hình đã có
    if "--threads" in sys.argv:
        i = sys.argv.index("--threads")
        sc.render.threads_mode, sc.render.threads = "FIXED", int(sys.argv[i + 1])
        cv2.setNumThreads(int(sys.argv[i + 1]))
        del sys.argv[i:i + 2]
    stills = [int(a) for a in sys.argv[sys.argv.index("--still") + 1:]] if "--still" in sys.argv else None
    first = int(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 1
    spans = [(first, sc.frame_end)]
    if "--only" in sys.argv:                      # --only a b [c d ...]: chỉ render lại các đoạn khung này
        r = [int(x) for x in sys.argv[sys.argv.index("--only") + 1:]]
        spans = list(zip(r[::2], r[1::2]))
    img = sc.render.image_settings
    if stills:
        jobs = [(f, out / ("still_%04d.png" % f)) for f in stills]
    else:
        img.file_format, img.quality = "JPEG", 97
        jobs = [] if flags["--encode"] else [(when(n), out / fdir / ("%05d.jpg" % n)) for n in range(1, count + 1)
                                             if any(a <= when(n) + 1e-6 < b + 1 for a, b in spans)]
    if flags["--missing"]:
        jobs = [(f, p) for f, p in jobs if not p.exists()]
    quick = None
    if jobs and not flags["--cycles"]:            # ghép nhanh bằng cwb/fast.py; cảnh có thứ nó không hiểu thì dùng Cycles
        try:
            quick = Fast(sc)
        except Unsupported as e:
            print("dùng Cycles:", e)
    for f, path in jobs:
        f = round(f, 4)
        sc.frame_set(int(f), subframe=f - int(f))
        if quick:
            im = quick.frame()
        else:
            sc.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            im = cv2.imread(str(path))
        cv2.imwrite(str(path), after(mod, im, f, cuts), [cv2.IMWRITE_JPEG_QUALITY, 97])
    if stills or flags["--frames"]:
        return
    missing = [n for n in range(1, count + 1) if not (out / fdir / ("%05d.jpg" % n)).exists()]
    if missing:
        sys.exit(f"thiếu {len(missing)} khung hình (từ khung {missing[0]}): chưa ghép phim")
    srt = out / "sub.srt"
    wav = HERE / "audio" / f"{mod.NAME}.wav"
    if (HERE / "audio" / f"{mod.NAME}-film.wav").exists():   # lời dẫn viết lại cho dễ hiểu (tools/narrate.py); thoại không đổi
        wav = HERE / "audio" / f"{mod.NAME}-film.wav"
    size = (sc.render.resolution_x, sc.render.resolution_y)
    if wav.exists() and size[1] > size[0]:        # khung dọc: phụ đề ngắn, chữ to, nằm trên vùng nút bấm của ứng dụng xem
        portrait_subtitles(json.loads(wav.with_suffix(".json").read_text()), out / "sub.ass", size, getattr(mod, "SUB", None))
        burn = f"ass={out / 'sub.ass'}"
    else:
        if wav.exists():
            voice_subtitles(json.loads(wav.with_suffix(".json").read_text()), srt)
        else:
            subtitles(mod.NAME, srt)
        burn = f"subtitles={srt}:force_style='FontName=serif,FontSize=13,Outline=1,MarginV=14'"
    audio = ["-i", str(wav)] if wav.exists() else []
    # setsar=1: ghi rõ điểm ảnh vuông. Khung hình đã qua POST được ghi lại bằng OpenCV nên mất thông tin này; thiếu nó, file
    # phim không ghi tỷ lệ hiển thị 9:16 (trình xem phải tự đoán).
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(OFPS), "-i", str(out / fdir / "%05d.jpg"), *audio,
                    "-vf", burn + ",setsar=1", "-r", str(OFPS), "-c:v", "libx264", "-preset", "slow", "-tune", "animation", "-pix_fmt", "yuv420p",
                    "-crf", str(getattr(mod, "CRF", 20)), *(["-c:a", "aac", "-b:a", "128k"] if audio else []),
                    "-movflags", "+faststart", "-t", str(sc.frame_end / mod.FPS), str(out / f"{out.name}.mp4")], check=True)


if __name__ == "__main__":
    main()
