"""The voices of all five episodes, on Colab (any GPU).

  python3 colab/make_voice_notebook.py make <folder with vi/<who>.wav and en/<who>.wav>   -> colab/voice_book.ipynb
  python3 colab/make_book_notebook.py unpack <saved notebook> <folder>                    -> <lang>_<page>_<nn>.ogg, voice_scores.json
Models: openbmb/VoxCPM2 (speaks, Apache 2.0), openai/whisper-large-v3-turbo (listens and has bad lines said again, MIT).
"""
import base64, json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CELLS = [
    ("md", "# Dàn giọng: cả 5 tập, tiếng Việt và tiếng Anh\n\nChọn một GPU (Runtime > Change runtime type; **T4 là đủ**, A100 thì nhanh hơn), bấm **Run all**, chờ chữ **DONE**, rồi **File > Save a copy in GitHub**, nhánh `claude/dunsany-dataset`, một lần thôi. Không cần khóa hay token nào."),
    ("code", "# 1. Libraries, the lines and the chosen voices\n!pip install -q voxcpm soundfile\nimport json, base64, os, time, glob, subprocess, torch\nassert torch.cuda.is_available(), 'Chua chon GPU: Runtime > Change runtime type'\nJOB = json.loads(r'''__JOB__''')\nopen('cast_book.py', 'w', encoding='utf-8').write(JOB['cast'])\nfor n, b in JOB['voices'].items():\n    os.makedirs('voices/' + n.split('/')[0], exist_ok=True); open('t.ogg', 'wb').write(base64.b64decode(b))\n    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 't.ogg', f'voices/{n}.wav'], check=True)\nT0 = time.time(); print(torch.cuda.get_device_name(0), len(JOB['voices']), 'giong')"),
    ("code", "# 2. The one who speaks and the one who listens\nimport cast_book as C, numpy as np\nfrom transformers import pipeline\nm = C.load()\near = pipeline('automatic-speech-recognition', model='openai/whisper-large-v3-turbo', torch_dtype=torch.float16, device=0)\ndef hear(a, sr, lang):\n    n = int(len(a) * 16000 / sr); x = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype('float32')\n    try: return ear({'raw': x, 'sampling_rate': 16000}, return_timestamps=True, generate_kwargs={'language': lang, 'task': 'transcribe'})['text']\n    except Exception as e: print('khong nghe duoc:', repr(e)[:200]); return ''"),
    ("code", "# 3. Every line, in its own voice\nS = {}\nfor lang in ('vi', 'en'):\n    S.update({f'{lang}_{k}': v for k, v in C.read(m, JOB['heard'], 'voices', lang, list(JOB['heard']), hear).items()})\nprint('cau kem nhat:', sorted((v[0], k) for k, v in S.items())[:15])"),
    ("code", "# 4. Pack everything into this cell's output\nR = {'voice_scores.json': base64.b64encode(json.dumps(S, ensure_ascii=False).encode()).decode()}\nfor lang in ('vi', 'en'):\n    for f in sorted(glob.glob(f'voices/{lang}/lines/*.wav')):\n        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f, '-ac', '1', '-c:a', 'libopus', '-b:a', '48k', 't.ogg'], check=True)\n        R[f'{lang}_{os.path.basename(f)[:-4]}.ogg'] = base64.b64encode(open('t.ogg', 'rb').read()).decode()\nprint(len(R), 'files', round(sum(map(len, R.values())) / 1e6, 1), 'MB', round((time.time() - T0) / 60), 'phut')\nprint('BOOK<' + json.dumps(R) + '>END')\nprint('DONE. Now: File > Save a copy in GitHub')"),
]


def make(folder):
    voices = {}
    for lang in ("vi", "en"):
        for f in sorted(Path(folder, lang).glob("*.wav")):
            if "_" in f.stem: continue
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(f), "-ac", "1", "-c:a", "libopus", "-b:a", "96k", "/tmp/voice.ogg"], check=True)
            voices[f"{lang}/{f.stem}"] = base64.b64encode(Path("/tmp/voice.ogg").read_bytes()).decode()
    heard = json.loads((ROOT / "runs/pipe-unpaid-loaf-2/book/heard.json").read_text(encoding="utf-8"))
    need = {f"{l}/{w}" for l in ("vi", "en") for v in heard.values() for x in v for w in x["who"].split("+")}
    assert need <= set(voices), need - set(voices)
    text = json.dumps({"cast": (ROOT / "colab/cast.py").read_text(encoding="utf-8"), "heard": heard, "voices": voices}, ensure_ascii=False)
    assert "'''" not in text
    cells = [{"cell_type": "markdown" if k == "md" else "code", "metadata": {}, "source": s.replace("__JOB__", text).splitlines(True), **({} if k == "md" else {"execution_count": None, "outputs": []})} for k, s in CELLS]
    nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4", "provenance": []}, "kernelspec": {"display_name": "Python 3", "name": "python3"}}, "nbformat": 4, "nbformat_minor": 0}
    (ROOT / "colab/voice_book.ipynb").write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8"); print("colab/voice_book.ipynb", len(voices), "voices", sum(map(len, heard.values())), "lines")


if __name__ == "__main__":
    make(sys.argv[2])
