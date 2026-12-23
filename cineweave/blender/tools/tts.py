"""Sinh giọng đọc cho một cảnh bằng model chạy tại chỗ (Kokoro 82M, bản ONNX; CPU, khoảng 1 giây mỗi câu).

    python tools/tts.py s1-1 --shots 4        ->  audio/s1-1.wav  và  audio/s1-1.json

Đọc lời từ outputs/the-thirtieth-morning/07-san-xuat/dung-phim.csv: cột voice_over do người dẫn chuyện đọc,
cột dialogue dạng "Tên: câu nói" do giọng của nhân vật đó đọc. Mỗi câu bắt đầu sau đầu shot 0.3 giây.
audio/<cảnh>.json ghi từng câu (ai nói, bắt đầu, kết thúc) và độ to của giọng theo từng 1/24 giây, để khớp miệng.

Cần: pip install kokoro-onnx soundfile
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
import soundfile as sf
from huggingface_hub import hf_hub_download
from kokoro_onnx import Kokoro

HERE = Path(__file__).resolve().parents[1]
CSV = HERE.parents[1] / "outputs" / "the-thirtieth-morning" / "07-san-xuat" / "dung-phim.csv"
REPO = "onnx-community/Kokoro-82M-v1.0-ONNX"
VOICES = {"narrator": ("bm_george", 0.92), "Ermyn": ("bf_emma", 0.95), "Gerwin": ("bm_lewis", 0.95)}
SR, STEP, LEAD = 24000, 1000, 0.3     # STEP mẫu = 1/24 giây

ap = argparse.ArgumentParser()
ap.add_argument("scene")
ap.add_argument("--shots", type=int, default=0, help="chỉ lấy N dòng đầu của cảnh")
a = ap.parse_args()

rows = [r for r in csv.DictReader(open(CSV, encoding="utf-8")) if r["scene"] == a.scene]
rows = rows[:a.shots] if a.shots else rows
t0 = float(rows[0]["start_s"])
voices_npz = HERE / "audio" / "voices.npz"
voices_npz.parent.mkdir(exist_ok=True)
if not voices_npz.exists():
    np.savez(voices_npz, **{v: np.fromfile(hf_hub_download(REPO, f"voices/{v}.bin"), dtype=np.float32).reshape(-1, 1, 256)
                            for v, _ in VOICES.values()})
tts = Kokoro(hf_hub_download(REPO, "onnx/model.onnx"), str(voices_npz))

track = np.zeros(int((float(rows[-1]["end_s"]) - t0) * SR), np.float32)
lines = []
for r in rows:
    s0 = float(r["start_s"]) - t0
    s1 = max(float(x["end_s"]) for x in rows if x["shot"] == r["shot"]) - t0   # shot chia nhiều phần: câu được trải hết shot
    parts = [("narrator", r["voice_over"])] if r["voice_over"] else []
    parts += [tuple(x.strip() for x in d.split(":", 1)) for d in r["dialogue"].split("|") if ":" in d]
    t = s0 + LEAD
    for who, text in parts:
        voice, speed = VOICES[who]
        wav, _ = tts.create(text, voice=voice, speed=speed, lang="en-gb")
        if t + len(wav) / SR > s1 - 0.1:                      # câu dài hơn shot: đọc nhanh lên cho vừa
            speed *= (len(wav) / SR) / max(s1 - 0.1 - t, 1.0) * 1.03
            wav, _ = tts.create(text, voice=voice, speed=speed, lang="en-gb")
        i = int(t * SR)
        wav = wav[:len(track) - i]
        track[i:i + len(wav)] += wav
        lines.append({"shot": r["shot"], "who": who, "text": text, "start": round(t, 2), "end": round(t + len(wav) / SR, 2),
                      "voice": voice, "speed": round(speed, 2)})
        print(lines[-1])
        t += len(wav) / SR + 0.4

track = np.clip(track / max(np.abs(track).max(), 1e-6) * 0.9, -1, 1)
out = HERE / "audio" / f"{a.scene}.wav"
sf.write(out, track, SR)
n = len(track) // STEP
env = np.sqrt((track[:n * STEP].reshape(n, STEP) ** 2).mean(1))
json.dump({"sr": SR, "env_hz": SR / STEP, "lines": lines, "env": [round(float(x), 3) for x in env / max(env.max(), 1e-6)]},
          open(out.with_suffix(".json"), "w"))
print(out, round(len(track) / SR, 1), "s")
