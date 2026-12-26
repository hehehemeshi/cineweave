"""Sinh giọng đọc cho một cảnh bằng model chạy tại chỗ (Kokoro 82M, bản ONNX; CPU, khoảng 1 giây mỗi câu).

    python tools/tts.py s1-1 --shots 4        ->  audio/s1-1.wav  và  audio/s1-1.json

Đọc lời từ outputs/the-thirtieth-morning/07-san-xuat/dung-phim.csv: cột voice_over do người dẫn chuyện đọc,
cột dialogue dạng "Tên: câu nói" do giọng của nhân vật đó đọc. Mỗi câu bắt đầu sau đầu shot 0.3 giây (LEADS: riêng từng shot),
hai câu trong một shot cách nhau 0.4 giây (GAPS: riêng từng shot);
lời dài hơn shot thì mọi câu trong shot đọc nhanh lên như nhau.
audio/<cảnh>.json ghi từng câu (ai nói, bắt đầu, kết thúc), mốc thời gian của từng âm trong câu ("ph": [âm, bắt đầu, kết
thúc], giây tính từ đầu cảnh) để khớp miệng, và độ to của giọng theo từng 1/24 giây.

Mốc từng âm lấy từ chính model: bản ONNX chỉ trả về tiếng, nên lần chạy đầu tạo một bản sao của model có thêm đầu ra
"duration" (số khung 25 ms của mỗi âm; cần gói onnx). Tiếng sinh ra không đổi. Thiếu gói onnx thì không có "ph", miệng
sẽ nhép theo độ to.

Cần: pip install kokoro-onnx soundfile onnx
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
VOICES = {"narrator": ("bm_george", 0.92), "Ermyn": ("bf_emma", 0.95), "Gerwin": ("bm_lewis", 0.95),
          "Ragnald": ("bm_daniel", 0.90), "Odric": ("bm_fable", 0.86), "Wulfric": ("bf_lily", 0.80)}
PITCH = {"Wulfric": 1.16}          # giọng trẻ con: bộ giọng không có, nên đọc chậm lại rồi phát nhanh lên ngần này lần (cao giọng lên)
ALIAS = {"Ragnald of Greyhallow": "Ragnald"}          # tên trong kịch bản -> tên ngắn (hiện trên phụ đề)
SR, STEP, LEAD, GAP = 24000, 1000, 0.3, 0.4     # STEP mẫu = 1/24 giây; GAP: quãng nghỉ giữa hai câu trong một shot
# shot mở đầu bằng một quãng diễn không lời: câu đầu vào muộn hơn (giây)
LEADS = {"s1-2-sh3": 3.0, "s2-1-sh2": 1.5, "s2-1-sh3": 6.8, "s2-1-sh4": 3.2, "s2-1-sh6": 0.6, "s2-1-sh7": 2.2, "s2-1-sh10": 0.5,
         "s2-2-sh1": 1.0, "s2-2-sh2": 1.5, "s2-2-sh3": 2.0, "s2-2-sh4": 2.0, "s2-2-sh5": 3.6, "s2-2-sh6": 1.6, "s2-2-sh7": 1.2,
         "s2-2-sh8": 2.2, "s2-2-sh9": 3.0, "s2-2-sh10": 1.8,
         "s2-3-sh1": 1.2, "s2-3-sh2": 2.6, "s2-3-sh3": 2.4, "s2-3-sh4": 2.0, "s2-3-sh6": 1.5, "s2-3-sh7": 1.2, "s2-3-sh9": 6.5, "s2-3-sh10": 2.0,
         "s3-1-sh1": 1.2, "s3-1-sh2": 1.8, "s3-1-sh3": 3.0, "s3-1-sh4": 2.6, "s3-1-sh5": 0.6, "s3-1-sh6": 3.6, "s3-1-sh7": 4.4,
         "s3-1-sh8": 4.6, "s3-1-sh9": 5.0, "s3-1-sh10": 2.6}
GAPS = {"s2-1-sh6": 1.2, "s2-1-sh7": 1.3, "s2-2-sh3": 1.8, "s2-2-sh5": 1.0, "s2-2-sh7": 1.4, "s2-2-sh9": 1.6, "s2-3-sh6": 1.4, "s2-3-sh7": 1.6, "s2-3-sh10": 1.3, "s3-1-sh5": 1.2, "s3-1-sh8": 1.4, "s3-1-sh9": 1.2}     # quãng nghỉ riêng của shot: lời dẫn dứt rồi nhân vật mới cất tiếng
VO_LAST = {"s2-2-sh7", "s2-3-sh10"}      # shot có lời dẫn đọc sau câu thoại (lời dẫn nói về điều nhân vật vừa nghe)

# đoạn mở đầu giới thiệu bối cảnh (<cảnh>-intro): mỗi câu một shot, lời viết riêng theo truyện; các câu cách nhau INTRO_GAP giây
INTROS = {"s3-1-intro": [
    "This is the dale of the Elder Well. Its Cup can heal any hurt, but only once in thirty days.",
    "Beyond the wood stands Greyhallow, the tower of Lord Ragnald.",
    "His son Wulfric is wasting to death.",
    "So by night he carried off Ermyn, the keeper of the Cup, to heal the boy on the thirtieth day.",
    "Gerwin came to free her, and now he lies in irons. If she fails, he hangs.",
    "But someone in this house is poisoning the child, a little every night."]}
INTRO_LEAD, INTRO_GAP, INTRO_TAIL = 1.6, 0.75, 1.5

ap = argparse.ArgumentParser()
ap.add_argument("scene")
ap.add_argument("--shots", type=int, default=0, help="chỉ lấy N dòng đầu của cảnh")
a = ap.parse_args()

rows = [{"shot": f"{a.scene}{i + 1}", "voice_over": x, "dialogue": "", "start_s": 0, "end_s": 60} for i, x in enumerate(INTROS[a.scene])] \
    if a.scene in INTROS else [r for r in csv.DictReader(open(CSV, encoding="utf-8")) if r["scene"] == a.scene]
rows = rows[:a.shots] if a.shots else rows
t0 = float(rows[0]["start_s"])
voices_npz = HERE / "audio" / "voices.npz"
voices_npz.parent.mkdir(exist_ok=True)
if not voices_npz.exists() or any(v not in np.load(voices_npz).files for v, _ in VOICES.values()):
    np.savez(voices_npz, **{v: np.fromfile(hf_hub_download(REPO, f"voices/{v}.bin"), dtype=np.float32).reshape(-1, 1, 256)
                            for v, _ in VOICES.values()})


def timed_model(path):
    """Bản sao của model có thêm đầu ra "duration" (thời lượng từng âm), để kokoro_onnx trả về mốc thời gian từng âm."""
    out = HERE / "audio" / ".cache" / "kokoro_timed.onnx"
    if not out.exists():
        try:
            import onnx
        except ImportError:
            print("!! thiếu gói onnx: không lấy được mốc từng âm, miệng sẽ nhép theo độ to")
            return path
        m = onnx.load(path)
        dur = next(n.output[0] for n in m.graph.node if n.op_type == "Clip" and n.name.startswith("/encoder/"))
        m.graph.node.append(onnx.helper.make_node("Identity", [dur], ["duration"], name="expose_duration"))
        m.graph.output.append(onnx.helper.make_tensor_value_info("duration", onnx.TensorProto.FLOAT, None))
        out.parent.mkdir(exist_ok=True)
        onnx.save(m, str(out))
    return str(out)


tts = Kokoro(timed_model(hf_hub_download(REPO, "onnx/model.onnx")), str(voices_npz))


def speak(text, voice, speed, pitch=1.0):
    """Đọc một câu: (tiếng, [(âm, bắt đầu, kết thúc)] tính từ đầu câu). Không chèn thêm quãng nghỉ sau dấu câu."""
    wav, _, spoken = tts.create_timed(text, voice=voice, speed=speed, lang="en-gb", sentence_pause=0.0, clause_pause=0.0)
    if pitch != 1.0:
        wav = np.interp(np.arange(0, len(wav) - 1, pitch), np.arange(len(wav)), wav).astype(np.float32)
    return wav, [(t.phoneme, t.start / pitch, t.end / pitch) for t in spoken]


track = np.zeros(int((float(rows[-1]["end_s"]) - t0) * SR), np.float32)
lines = []
t = 0.0
for r in rows:
    s0 = float(r["start_s"]) - t0
    if a.scene in INTROS:                                      # nối tiếp nhau: câu sau bắt đầu khi câu trước dứt
        s0 = (t + INTRO_GAP - GAP if lines else INTRO_LEAD) - LEAD
    s1 = max(float(x["end_s"]) for x in rows if x["shot"] == r["shot"]) - t0   # shot chia nhiều phần: câu được trải hết shot
    parts = [("narrator", r["voice_over"])] if r["voice_over"] else []
    parts += [tuple(x.strip() for x in d.split(":", 1)) for d in r["dialogue"].split("|") if ":" in d]
    if r["shot"] in VO_LAST:
        parts = parts[1:] + parts[:1]
    parts = [(ALIAS.get(who, who), text) for who, text in parts]
    say = lambda k: [speak(text, VOICES[who][0], VOICES[who][1] * k, PITCH.get(who, 1.0)) for who, text in parts]
    wavs, k = say(1.0), 1.0
    lead, gap = LEADS.get(r["shot"], LEAD), GAPS.get(r["shot"], GAP)
    room = s1 - 0.1 - (s0 + lead)
    need = sum(len(w) for w, _ in wavs) / SR + gap * (len(wavs) - 1)
    if parts and need > room:                                  # lời dài hơn shot: mọi câu trong shot đọc nhanh lên như nhau
        k = (need - gap * (len(wavs) - 1)) / max(room - gap * (len(wavs) - 1), 1.0) * 1.03
        wavs = say(k)
    t = s0 + lead
    for (who, text), (wav, spoken) in zip(parts, wavs):
        i = int(t * SR)
        wav = wav[:len(track) - i]
        track[i:i + len(wav)] += wav
        lines.append({"shot": r["shot"], "who": who, "text": text, "start": round(t, 2), "end": round(t + len(wav) / SR, 2),
                      "voice": VOICES[who][0], "speed": round(VOICES[who][1] * k, 2)})
        print(lines[-1])
        if spoken:
            lines[-1]["ph"] = [[p, round(i / SR + p0, 3), round(i / SR + p1, 3)] for p, p0, p1 in spoken]
        t += len(wav) / SR + gap

if a.scene in INTROS:
    track = track[:int((lines[-1]["end"] + INTRO_TAIL) * SR)]
track = np.clip(track / max(np.abs(track).max(), 1e-6) * 0.9, -1, 1)
out = HERE / "audio" / f"{a.scene}.wav"
sf.write(out, track, SR)
n = len(track) // STEP
env = np.sqrt((track[:n * STEP].reshape(n, STEP) ** 2).mean(1))
json.dump({"sr": SR, "env_hz": SR / STEP, "lines": lines, "env": [round(float(x), 3) for x in env / max(env.max(), 1e-6)]},
          open(out.with_suffix(".json"), "w"))
print(out, round(len(track) / SR, 1), "s")
