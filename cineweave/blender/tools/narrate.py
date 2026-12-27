"""Thay lời dẫn của một phim đã dựng bằng lời dễ hiểu (tools/narration.json), không đụng tới hình.

    python tools/narrate.py s1-1 [s1-2 ...]      ->  audio/<cảnh>-film.wav/.json  và  audio/<cảnh>-intro.wav/.json, <cảnh>-outro.wav/.json

Lời thoại giữ nguyên từng mẫu tiếng (cắt từ audio/<cảnh>.wav) nên miệng vẫn khớp; chỉ lời dẫn được đọc lại, đặt vào các mốc
ghi trong bảng. audio/<cảnh>.json vẫn là bản gốc: các file scenes/*_comic.py dựa vào mốc câu của nó để cắt cảnh.
render_flat.py --encode dùng bản <cảnh>-film nếu có. Đoạn mở đầu: tools/recap.py ghép hình theo mốc trong <cảnh>-intro.json.
"""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parents[1]
AUDIO = HERE / "audio"
SR, STEP = 24000, 1000
VOICE, SPEED = "bm_george", 0.92
LEAD, GAP, TAIL, TAIL_END = 0.9, 0.65, 1.1, 2.4                                          # đoạn mở đầu: trước câu đầu, giữa hai câu, sau câu cuối
sys.argv, scenes = sys.argv[:1], sys.argv[1:]
from huggingface_hub import hf_hub_download  # noqa: E402
from kokoro_onnx import Kokoro  # noqa: E402

tts = Kokoro(hf_hub_download("onnx-community/Kokoro-82M-v1.0-ONNX", "onnx/model.onnx"), str(AUDIO / "voices.npz"))


def speak(text, speed=SPEED):
    wav, _ = tts.create(text, voice=VOICE, speed=speed, lang="en-gb")
    loud = np.flatnonzero(np.abs(wav) > 0.01)
    return wav[max(loud[0] - 480, 0):loud[-1] + 1200]


def save(name, track, lines):
    track = np.clip(track / max(np.abs(track).max(), 1e-6) * 0.9, -1, 1)
    sf.write(AUDIO / f"{name}.wav", track, SR)
    n = len(track) // STEP
    env = np.sqrt((track[:n * STEP].reshape(n, STEP) ** 2).mean(1))
    json.dump({"sr": SR, "env_hz": SR / STEP, "lines": lines, "env": [round(float(x), 3) for x in env / max(env.max(), 1e-6)]},
              open(AUDIO / f"{name}.json", "w"))


def row(name, rows):
    """Đọc lần lượt các câu của đoạn mở đầu hoặc lời kết; trả về độ dài (giây)."""
    out, lines, t = [np.zeros(int(LEAD * SR), np.float32)], [], LEAD
    for text, *_ in rows:
        w = speak(text)
        lines.append({"who": "narrator", "text": text, "start": round(t, 3), "end": round(t + len(w) / SR, 3)})
        out += [w, np.zeros(int(GAP * SR), np.float32)]
        t += len(w) / SR + GAP
    out.append(np.zeros(int(((TAIL if name.endswith("intro") else TAIL_END) - GAP) * SR), np.float32))
    save(name, np.concatenate(out), lines)
    return sum(map(len, out)) / SR


table = json.loads((HERE / "tools" / "narration.json").read_text())
for s in scenes:
    wav, _ = sf.read(AUDIO / f"{s}.wav", dtype="float32")
    said = [l for l in json.loads((AUDIO / f"{s}.json").read_text())["lines"] if l["who"] != "narrator"]
    track, lines = np.zeros_like(wav), []
    for l in said:                                                       # thoại: chép nguyên đoạn tiếng
        a, b = int(l["start"] * SR), min(int((l["end"] + 0.05) * SR), len(wav))
        track[a:b] = wav[a:b]
        lines.append({k: l[k] for k in ("who", "text", "start", "end")})
    peak = 0.80
    for t, text, limit in table[s]["film"]:
        w = speak(text)
        k = len(w) / SR / (limit - t)
        if k > 1:
            w = speak(text, SPEED * k * 1.03)
        end = t + len(w) / SR
        hit = [l for l in said if l["start"] < end + 0.15 and l["end"] > t - 0.15]
        print(s, f"{t:6.1f}-{end:6.1f} (hạn {limit}) tốc độ x{max(k, 1):.2f}", "!! NHANH" if k > 1.15 else "", "!! ĐÈ THOẠI" if hit else "", text[:50])
        a = int(t * SR)
        track[a:a + len(w)] += w * (peak / np.abs(w).max())
        lines.append({"who": "narrator", "text": text, "start": round(t, 2), "end": round(end, 2)})
    save(f"{s}-film", track, sorted(lines, key=lambda l: l["start"]))
    for part, rows in (("intro", table[s]["recap"]), ("outro", table[s].get("outro", []))):
        if rows:
            print(s, part, round(row(f"{s}-{part}", rows), 1), "giây")
