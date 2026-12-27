#!/usr/bin/env python3
"""Xem một video YouTube và trích nội dung thành "gói xem" (watch pack).

Một gói xem gồm:
  cache/<id>/meta.json     tiêu đề, kênh, thời lượng, chương
  cache/<id>/chunks.jsonl  lời nói chia đoạn có mốc giờ (phụ đề, hoặc Whisper nếu không có phụ đề)
  cache/<id>/frames/       khung hình chính (chọn theo mức thay đổi của hình)
  cache/<id>/sheets/       bảng 2x2 khung hình có dán mốc giờ, để đọc nhanh
  cache/<id>/pack.md       lời nói + khung hình xếp theo thời gian: thứ mà người học (agent) đọc

Lệnh:
  watch.py search "<từ khoá>" [-n 10]       tìm video
  watch.py pack <id> [--height 720]         tải + trích + đóng gói
  watch.py packall [--only area]            đóng gói mọi video trong sources.json (lần lượt, nghỉ giữa hai video)
  watch.py frame <id> <mm:ss> [--crop x,y,w,h] [--width 1280]   lấy lại một khung ở độ nét gốc (tua lại xem kỹ)
  watch.py clip <id> <mm:ss> <giây> [--fps 4]   bảng các khung liên tiếp của một đoạn ngắn (xem chuyển động)

Video và phụ đề gốc chỉ nằm trong cache/ (không commit); thứ được giữ lại là ghi chú do người học viết.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from cineweave.animation.paths import LEARN as ROOT  # noqa: E402
CACHE = ROOT / "cache"
YTDLP = [sys.executable, "-m", "yt_dlp"]


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, **kw)


def mmss(t: float) -> str:
    t = int(round(t))
    return f"{t // 60:02d}:{t % 60:02d}"


def parse_time(s: str) -> float:
    parts = [float(p) for p in s.split(":")]
    t = 0.0
    for p in parts:
        t = t * 60 + p
    return t


# ---------------------------------------------------------------- tìm kiếm

def search(query: str, n: int = 10) -> list[dict]:
    out = run(YTDLP + [f"ytsearch{n}:{query}", "--flat-playlist", "-J"]).stdout
    data = json.loads(out)
    rows = []
    for e in data.get("entries", []):
        rows.append({"id": e.get("id"), "title": e.get("title"), "channel": e.get("channel"),
                     "duration": e.get("duration"), "views": e.get("view_count")})
    return rows


# ---------------------------------------------------------------- tải về

def fetch(vid: str, height: int = 720) -> Path:
    d = CACHE / vid
    d.mkdir(parents=True, exist_ok=True)
    url = f"https://www.youtube.com/watch?v={vid}"
    if not (d / "meta.json").exists():
        info = json.loads(run(YTDLP + ["-J", "--no-playlist", url]).stdout)
        meta = {k: info.get(k) for k in ("id", "title", "channel", "duration", "upload_date",
                                         "view_count", "chapters", "description", "language")}
        meta["url"] = url
        meta["has_manual_subs"] = sorted(k for k in (info.get("subtitles") or {}) if k.startswith("en"))
        meta["has_auto_subs"] = sorted(k for k in (info.get("automatic_captions") or {}) if k.startswith("en"))[:4]
        (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    if not list(d.glob("subs*.json3")):
        subprocess.run(YTDLP + ["--skip-download", "--no-playlist", "--write-subs", "--write-auto-subs",
                                "--sub-langs", "en,en-orig,en-US,en-GB", "--sub-format", "json3",
                                "-o", str(d / "subs.%(ext)s"), url], capture_output=True)
    if not (d / "video.mp4").exists():
        fmt = f"bv*[height<={height}][ext=mp4]+ba[ext=m4a]/b[height<={height}]/bv*[height<={height}]+ba/b"
        subprocess.run(YTDLP + ["-f", fmt, "--no-playlist", "--merge-output-format", "mp4",
                                "-o", str(d / "video.%(ext)s"), url], check=True, capture_output=True)
    return d


# ---------------------------------------------------------------- lời nói

def _pick_subs(d: Path) -> Path | None:
    # phụ đề do người làm > phụ đề tự động bản gốc > phụ đề tự động
    meta = json.loads((d / "meta.json").read_text())
    order = []
    if meta.get("has_manual_subs"):
        order += [f"subs.{k}.json3" for k in meta["has_manual_subs"]]
    order += ["subs.en-orig.json3", "subs.en.json3"]
    for name in order:
        if (d / name).exists():
            return d / name
    found = sorted(d.glob("subs*.json3"))
    return found[0] if found else None


def words_from_json3(path: Path) -> list[tuple[float, str]]:
    """Trả về [(giây, chữ)]. Phụ đề tự động có mốc giờ tới từng từ."""
    data = json.loads(path.read_text())
    words: list[tuple[float, str]] = []
    for ev in data.get("events", []):
        t0 = ev.get("tStartMs", 0)
        segs = ev.get("segs")
        if not segs:
            continue
        dur = ev.get("dDurationMs", 0)
        texts = [s.get("utf8", "") for s in segs]
        if "".join(texts).strip() == "":
            continue
        has_off = any("tOffsetMs" in s for s in segs)
        if has_off or len(segs) > 1:
            for s in segs:
                tx = s.get("utf8", "").replace("\n", " ")
                if tx.strip():
                    words.append(((t0 + s.get("tOffsetMs", 0)) / 1000, tx.strip()))
        else:
            # một câu trọn: rải các từ đều trong khoảng thời gian của câu
            toks = texts[0].replace("\n", " ").split()
            for i, tok in enumerate(toks):
                words.append(((t0 + dur * i / max(1, len(toks))) / 1000, tok))
    words.sort(key=lambda w: w[0])
    # phụ đề do người làm hay lặp dòng trước: bỏ lặp liền kề
    out: list[tuple[float, str]] = []
    for t, w in words:
        if out and out[-1][1] == w and t - out[-1][0] < 0.05:
            continue
        out.append((t, w))
    return out


def words_from_whisper(d: Path, model: str = "base.en") -> list[tuple[float, str]]:
    from faster_whisper import WhisperModel  # chỉ cần khi video không có phụ đề
    wav = d / "audio.wav"
    if not wav.exists():
        run(["ffmpeg", "-y", "-i", str(d / "video.mp4"), "-vn", "-ac", "1", "-ar", "16000", str(wav)])
    wm = WhisperModel(model, device="cpu", compute_type="int8")
    segs, _ = wm.transcribe(str(wav), word_timestamps=True, vad_filter=True)
    words = []
    for s in segs:
        for w in s.words or []:
            words.append((w.start, w.word.strip()))
    return words


def chunk_words(words, chapters, target=40.0, hard=65.0) -> list[dict]:
    """Chia lời nói thành đoạn ~40 giây; ngắt ở chỗ nghỉ lâu, ở dấu chấm câu, hoặc ở ranh giới chương."""
    bounds = sorted(c["start_time"] for c in (chapters or []) if c.get("start_time"))
    chunks, cur = [], []
    for i, (t, w) in enumerate(words):
        if cur:
            start = cur[0][0]
            gap = t - cur[-1][0]
            crossed = any(start < b <= t for b in bounds)
            long_enough = t - start >= target
            ends_sentence = cur[-1][1][-1:] in ".?!"
            if crossed or t - start >= hard or (long_enough and (gap > 0.9 or ends_sentence)):
                chunks.append(cur)
                cur = []
        cur.append((t, w))
    if cur:
        chunks.append(cur)
    out = []
    for i, c in enumerate(chunks):
        end = chunks[i + 1][0][0] if i + 1 < len(chunks) else c[-1][0] + 2
        text = re.sub(r"\s+", " ", " ".join(w for _, w in c)).strip()
        out.append({"i": i, "t0": round(c[0][0], 1), "t1": round(end, 1), "text": text})
    return out


# ---------------------------------------------------------------- khung hình

def _probe_frames(video: Path, fps: float = 1.0, size=(48, 27)) -> np.ndarray:
    """Đọc video ở fps thấp, cỡ rất nhỏ, xám: đủ để đo hình thay đổi bao nhiêu."""
    w, h = size
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps={fps},scale={w}:{h}",
                        "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True, check=True)
    arr = np.frombuffer(p.stdout, dtype=np.uint8)
    n = arr.size // (w * h)
    return arr[: n * w * h].reshape(n, h, w).astype(np.float32)


def pick_keyframes(video: Path, duration: float, per_min: float = 4.0, lo: int = 20, hi: int = 96) -> list[float]:
    """Chọn mốc giờ của khung hình chính.

    Mỗi giây đo mức thay đổi so với giây trước. Khung được rải đều theo một thang pha giữa
    "lượng thay đổi cộng dồn" và "thời gian": đoạn hình đổi nhiều (đang vẽ, đang thao tác)
    được nhiều khung hơn, đoạn tĩnh vẫn có khung. Mỗi khung lấy ở cuối một bước, lúc hình đã ổn định.
    """
    probe = _probe_frames(video)
    n = len(probe)
    if n < 3:
        return [0.0]
    diff = np.abs(probe[1:] - probe[:-1]).mean(axis=(1, 2))
    diff = np.concatenate([[0.0], diff])
    capped = np.minimum(diff, np.percentile(diff, 97) + 1e-6)  # một cú cắt cảnh không được nuốt hết ngân sách
    c = np.cumsum(capped)
    c = c / (c[-1] + 1e-9)
    tt = np.arange(n) / (n - 1)
    scale = 0.6 * c + 0.4 * tt
    k = int(min(hi, max(lo, duration / 60 * per_min)))
    targets = (np.arange(k) + 0.5) / k
    idx = np.searchsorted(scale, targets)
    idx = np.clip(idx, 0, n - 1)
    picked = []
    for i in idx:
        # lùi/tiến tối đa 2 giây để tìm khung ổn định nhất (ít thay đổi nhất so với khung kế bên)
        a, b = max(1, i - 2), min(n - 1, i + 2)
        j = a + int(np.argmin(diff[a:b + 1]))
        picked.append(j)
    # bỏ khung gần như một màu (chuyển cảnh, màn đen): không có gì để xem
    picked = sorted(j for j in set(picked) if probe[j].std() >= 6.0)
    # bỏ khung gần như trùng với khung trước đó
    kept = []
    for j in picked:
        if kept and np.abs(probe[j] - probe[kept[-1]]).mean() < 1.2:
            continue
        kept.append(j)
    return [float(j) for j in kept]


def extract_frame(video: Path, t: float, out: Path, width: int = 960, crop: str | None = None):
    vf = []
    if crop:
        x, y, w, h = crop.split(",")
        vf.append(f"crop={w}:{h}:{x}:{y}")
    vf.append(f"scale={width}:-2")
    run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1",
         "-vf", ",".join(vf), "-q:v", "3", str(out)])


def _font(size: int):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def make_sheets(frames: list[tuple[float, Path]], out_dir: Path, cols=2, rows=2, cell_w=768) -> list[dict]:
    """Ghép khung hình thành bảng, mỗi ô có nhãn mốc giờ. Trả về chỉ mục khung -> (bảng, ô)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("sheet_*.jpg"):
        old.unlink()
    font = _font(24)
    index = []
    per = cols * rows
    for s in range(0, len(frames), per):
        batch = frames[s:s + per]
        ims = [Image.open(p).convert("RGB") for _, p in batch]
        cw = cell_w
        ch = int(cw * ims[0].height / ims[0].width)
        bar = 34
        sheet = Image.new("RGB", (cols * cw, rows * (ch + bar)), (20, 20, 20))
        dr = ImageDraw.Draw(sheet)
        name = f"sheet_{s // per + 1:02d}.jpg"
        for k, (im, (t, _)) in enumerate(zip(ims, batch)):
            x, y = (k % cols) * cw, (k // cols) * (ch + bar)
            sheet.paste(im.resize((cw, ch), Image.LANCZOS), (x, y + bar))
            dr.text((x + 10, y + 4), f"[{k + 1}]  {mmss(t)}", fill=(255, 230, 90), font=font)
            index.append({"t": t, "sheet": name, "cell": k + 1})
        sheet.save(out_dir / name, quality=88)
    return index


# ---------------------------------------------------------------- đóng gói

def pack(vid: str, height: int = 720, per_min: float = 4.0, whisper: str = "base.en") -> Path:
    d = fetch(vid, height)
    meta = json.loads((d / "meta.json").read_text())
    video = d / "video.mp4"
    dur = float(meta.get("duration") or 0)

    subs = _pick_subs(d)
    source = "phụ đề " + subs.name if subs else f"whisper {whisper}"
    words = words_from_json3(subs) if subs else []
    if len(words) < 20:
        words = words_from_whisper(d, whisper)
        source = f"whisper {whisper}"
    chunks = chunk_words(words, meta.get("chapters"))
    with (d / "chunks.jsonl").open("w") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    times = pick_keyframes(video, dur, per_min)
    fdir = d / "frames"
    if fdir.exists():
        shutil.rmtree(fdir)
    fdir.mkdir()
    frames = []
    for t in times:
        p = fdir / f"f_{int(t):05d}.jpg"
        extract_frame(video, t, p)
        frames.append((t, p))
    index = make_sheets(frames, d / "sheets")
    (d / "frames.json").write_text(json.dumps(index, indent=1))

    # pack.md: lời nói và khung hình đan theo thời gian
    L = [f"# {meta['title']}", "",
         f"- Kênh: {meta.get('channel')}  ·  dài {mmss(dur)}  ·  {meta['url']}",
         f"- Lời nói lấy từ: {source}  ·  {len(chunks)} đoạn  ·  {len(frames)} khung hình trong {len(set(i['sheet'] for i in index))} bảng (`sheets/`)",
         f"- Tua lại xem kỹ một khung: `python tools/watch.py frame {vid} <mm:ss>`  ·  xem chuyển động: `python tools/watch.py clip {vid} <mm:ss> 3`",
         ""]
    chapters = meta.get("chapters") or []
    if chapters:
        L.append("## Chương")
        L += [f"- {mmss(c['start_time'])} {c['title']}" for c in chapters]
        L.append("")
    L.append("## Theo thời gian")
    fi = 0
    for c in chunks:
        shown = []
        while fi < len(index) and index[fi]["t"] < c["t1"]:
            shown.append(index[fi])
            fi += 1
        L.append(f"\n**[{mmss(c['t0'])}–{mmss(c['t1'])}]** {c['text']}")
        if shown:
            L.append("  ▶ hình: " + "; ".join(f"{mmss(s['t'])} → {s['sheet']} ô {s['cell']}" for s in shown))
    rest = index[fi:]
    if rest:
        L.append("\n▶ hình còn lại: " + "; ".join(f"{mmss(s['t'])} → {s['sheet']} ô {s['cell']}" for s in rest))
    (d / "pack.md").write_text("\n".join(L) + "\n")
    return d / "pack.md"


def clip_sheet(vid: str, t: float, seconds: float, fps: float = 4.0) -> Path:
    """Bảng các khung liên tiếp của một đoạn ngắn: để xem chuyển động, khoảng cách giữa các hình."""
    d = CACHE / vid
    tmp = d / "clip_tmp"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir()
    run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-t", f"{seconds:.2f}", "-i", str(d / "video.mp4"),
         "-vf", f"fps={fps},scale=512:-2", "-q:v", "4", str(tmp / "c_%03d.jpg")])
    files = sorted(tmp.glob("c_*.jpg"))
    frames = [(t + i / fps, p) for i, p in enumerate(files)]
    cols = 3
    rows = math.ceil(len(frames) / cols)
    out = d / "clips"
    out.mkdir(exist_ok=True)
    font = _font(20)
    ims = [Image.open(p).convert("RGB") for _, p in frames]
    cw, ch = ims[0].size
    sheet = Image.new("RGB", (cols * cw, rows * (ch + 28)), (20, 20, 20))
    dr = ImageDraw.Draw(sheet)
    for k, (im, (tt, _)) in enumerate(zip(ims, frames)):
        x, y = (k % cols) * cw, (k // cols) * (ch + 28)
        sheet.paste(im, (x, y + 28))
        dr.text((x + 8, y + 3), f"{tt:6.2f}s", fill=(255, 230, 90), font=font)
    path = out / f"clip_{int(t):05d}_{int(seconds * 10):03d}.jpg"
    sheet.save(path, quality=86)
    shutil.rmtree(tmp)
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search"); s.add_argument("query"); s.add_argument("-n", type=int, default=10)
    s = sub.add_parser("pack"); s.add_argument("id", nargs="+"); s.add_argument("--height", type=int, default=720)
    s.add_argument("--per-min", type=float, default=4.0); s.add_argument("--whisper", default="base.en")
    s = sub.add_parser("packall"); s.add_argument("--only"); s.add_argument("--height", type=int, default=720)
    s.add_argument("--pause", type=float, default=20.0)
    s = sub.add_parser("frame"); s.add_argument("id"); s.add_argument("time")
    s.add_argument("--crop"); s.add_argument("--width", type=int, default=1280)
    s = sub.add_parser("clip"); s.add_argument("id"); s.add_argument("time"); s.add_argument("seconds", type=float)
    s.add_argument("--fps", type=float, default=4.0)
    a = ap.parse_args()
    if a.cmd == "search":
        for r in search(a.query, a.n):
            print(f"{r['id']}  {mmss(r['duration'] or 0)}  {(r['views'] or 0) // 1000:>6}k  {r['channel']}  |  {r['title']}")
    elif a.cmd == "pack":
        for vid in a.id:
            try:
                print(pack(vid, a.height, a.per_min, a.whisper))
            except subprocess.CalledProcessError as e:
                print(f"LỖI {vid}: {(e.stderr or b'').decode()[-400:]}", file=sys.stderr)
    elif a.cmd == "packall":
        import time
        vids = json.loads((ROOT / "sources.json").read_text())["videos"]
        for v in vids:
            if a.only and v["area"] != a.only:
                continue
            if (CACHE / v["id"] / "pack.md").exists():
                print("đã có", v["id"])
                continue
            try:
                print(pack(v["id"], a.height, v.get("per_min", 4.0)), flush=True)
            except subprocess.CalledProcessError as e:
                msg = (e.stderr or b"").decode()[-300:]
                print(f"LỖI {v['id']}: {msg}", file=sys.stderr, flush=True)
                if "not a bot" in msg or "Sign in" in msg:
                    print("YouTube đòi đăng nhập: dừng, không thử tiếp.", file=sys.stderr)
                    sys.exit(2)
            time.sleep(a.pause)   # tải lần lượt, không dồn dập
    elif a.cmd == "frame":
        d = CACHE / a.id
        (d / "zoom").mkdir(exist_ok=True)
        t = parse_time(a.time)
        out = d / "zoom" / f"z_{int(t):05d}{'_c' if a.crop else ''}.jpg"
        extract_frame(d / "video.mp4", t, out, a.width, a.crop)
        print(out)
    elif a.cmd == "clip":
        print(clip_sheet(a.id, parse_time(a.time), a.seconds, a.fps))


if __name__ == "__main__":
    main()
