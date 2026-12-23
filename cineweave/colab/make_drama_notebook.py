"""One scene read by a whole cast in one breath, to hear whether Fish Audio Drama 3 is the voice of the book.

  python3 colab/make_drama_notebook.py <folder with <who>.wav>  -> colab/drama_try.ipynb   (needs an A100)
Model: fishaudio/drama-3-int4, Fish Audio Community License 1.0 (read 2026-12-23): free also for paid work while yearly revenue is under
USD 500,000; whatever uses it must show "Built with Fish Audio". Sample voices: presets of VieNeu-TTS v3 Turbo (Apache 2.0).
"""
import base64, json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMMIT = "f613a21ea2bdbe7ddff44b189601771b517d4a91"
CAST = {  # speaker number: (who, what the sample says)
    "narrator": "Ngày xưa, bên kia cánh đồng cuối làng, có một bức tường bằng tuyết. Và đêm nay, tôi sẽ kể cho các bạn nghe chuyện về bức tường ấy.",
    "corin": "Tôi từ bên kia bức tường sang đây. Tôi chưa từng đi qua đó bao giờ, và tôi không biết phải trả bao nhiêu.",
    "maud": "Bánh vừa ra lò đấy, còn nóng hổi! Anh ăn đi, kẻo nguội mất, rồi hãy kể chuyện cho tôi nghe.",
    "sunnifa": "Mỗi thứ cho đi đều phải có một thứ trả lại. Chị giữ sợi dây này, và chị đếm từng cái nút một.",
    "tibb": "Lão già này đứng ở hàng rào năm mươi năm rồi, cô ạ. Chưa ai mặc cả được với lão đâu!"}
TELLERS = {'tuchon': None, 'nu1': 'n1', 'nam': 'n2', 'nu2': 'n3'}  # the storyteller's sample in each reading; None: no samples at all, the model finds its own voices
PARTS = [["p05b", "p06"], ["p07", "p08"]]
TAGS = {  # words of the scene -> the same words with a cue inside
    "Lão lại được hời hơn họ rồi.": "Lão lại được hời [chuckling] hơn họ rồi.", "Và giọt sáp đầu tiên lăn": "Và giọt sáp đầu tiên [whisper] lăn",
    "bãi chợ Marlhope gần như": "bãi chợ Marlhope [pause] gần như", "Bột mì đấy.": "Bột mì [laughing] đấy.", "Cô lấy đôi ủng của tôi vậy. Cô": "Cô lấy đôi ủng của tôi vậy. [anxious] Cô",
    "Anh đói, chỉ có thế thôi.": "Anh đói, [laughs] chỉ có thế thôi.", "Nếu đến rạng đông": "[frightened] Nếu đến rạng đông", "Và cánh cửa chớp sập xuống": "Và cánh cửa chớp [pause] sập xuống"}
CELLS = [
    ("md", "# Nghe thử: Fish Audio Drama 3 đọc cảnh cây nến và ổ bánh\n\nChọn GPU **A100** (Runtime > Change runtime type), bấm **Run all**, chờ chữ **DONE**. Nghe ngay ở ô cuối. Rồi **File > Save a copy in GitHub**, nhánh `claude/dunsany-dataset`, một lần thôi. Nếu có lỗi thì cũng lưu, để đọc được lỗi. Không cần khóa hay token nào."),
    ("code", """# 1. The card, the program, the model
import json, base64, os, subprocess, time, urllib.request, urllib.error
JOB = json.loads(r'''__JOB__''')
T0 = time.time(); print(subprocess.run(['nvidia-smi'], capture_output=True, text=True).stdout[:900])
gb = int(subprocess.run(['nvidia-smi', '--query-gpu=memory.total', '--format=csv,noheader,nounits'], capture_output=True, text=True).stdout.split()[0]) / 1000
assert gb > 30, 'Can GPU A100: Runtime > Change runtime type'
def sh(c, keep=1500):
    r = subprocess.run(c, shell=True, capture_output=True, text=True, executable='/bin/bash'); print(c[:90], '->', r.returncode, round(time.time() - T0), 's')
    if r.returncode: print((r.stdout + r.stderr)[-keep * 3:])
    return r.returncode == 0
OK = (sh('pip install -q uv') and sh(f"git clone -q https://github.com/sgl-project/sglang-omni.git && cd sglang-omni && git checkout -q {JOB['commit']}")
      and sh('cd sglang-omni && uv venv -q .venv -p 3.12 && source .venv/bin/activate && uv pip install -q --prerelease=allow -e ".[fishaudio]"')
      and sh("cd sglang-omni && source .venv/bin/activate && python -c \\"import torch; assert torch.cuda.is_available(), 'driver qua cu'; print(torch.cuda.get_device_name(0))\\"")
      and sh('cd sglang-omni && source .venv/bin/activate && hf download fishaudio/drama-3-int4'))"""),
    ("code", """# 2. Start it, and wait until it answers
up = False
if OK:
    log = open('server.log', 'w'); sv = subprocess.Popen('cd sglang-omni && source .venv/bin/activate && exec sgl-omni serve --config examples/configs/drama3_tts_rtx5090.yaml --port 8000', shell=True, executable='/bin/bash', stdout=log, stderr=subprocess.STDOUT)
    while time.time() - T0 < 3000 and sv.poll() is None and not up:
        try: up = urllib.request.urlopen('http://localhost:8000/health', timeout=5).status == 200
        except Exception: time.sleep(5)
    print('san sang' if up else 'KHONG CHAY DUOC', round(time.time() - T0), 's')
if not up and os.path.exists('server.log'): print(open('server.log').read()[-9000:])"""),
    ("code", """# 3. The scene, each half in one breath
R = {}
if up:
    for n, b in JOB['voices'].items(): open(n + '.wav', 'wb').write(base64.b64decode(b))
    for kind, teller in JOB['tellers'].items():
        refs = [{'audio_path': os.path.abspath((teller if who == 'narrator' else who) + '.wav'), 'text': f'<|speaker:{i}|> {text}'} for i, (who, text) in enumerate(JOB['cast'].items())] if teller else []
        halves = JOB['scene']
        for take in (1, 2):
            fs = []
            for h, text in enumerate(halves):
                b = json.dumps({'input': text, 'max_new_tokens': 1500, **({'references': refs} if refs else {})}).encode(); t = time.time()
                try:
                    a = urllib.request.urlopen(urllib.request.Request('http://localhost:8000/v1/audio/speech', b, {'Content-Type': 'application/json'}), timeout=600).read(); open(f'{kind}{take}_{h}.wav', 'wb').write(a); fs.append(f'{kind}{take}_{h}.wav'); print(kind, take, h, len(a), round(time.time() - t), 's')
                except urllib.error.HTTPError as e: print('LOI', e.code, e.read()[:800])
                except Exception as e: print('LOI', repr(e)[:400])
            if len(fs) == len(halves):
                n = f'{kind}_{take}.ogg'; subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', fs[0], '-i', fs[1], '-filter_complex', '[0:a][1:a]concat=n=2:v=0:a=1,silenceremove=stop_periods=-1:stop_duration=1.5:stop_threshold=-50dB', '-ac', '1', '-c:a', 'libopus', '-b:a', '96k', n], check=True); R[n] = base64.b64encode(open(n, 'rb').read()).decode()
    if not R: print(open('server.log').read()[-6000:])"""),
    ("code", """# 4. Listen here
from IPython.display import Audio, display
for n in R: print({'tuchon': 'May tu chon giong', 'nu1': 'Nguoi ke: nu, giong Nam', 'nam': 'Nguoi ke: nam, giong Nam', 'nu2': 'Nguoi ke: nu, giong Bac'}[n.split('_')[0]], '- ban', n.split('_')[1][0]); display(Audio(n))
print('BOOK<' + json.dumps(R) + '>END')
print('DONE' if R else 'CHUA DUOC, nhung van luu', round((time.time() - T0) / 60), 'phut. Now: File > Save a copy in GitHub')"""),
]


def make(folder):
    heard = json.loads((ROOT / "runs/pipe-unpaid-loaf-2/book/heard.json").read_text(encoding="utf-8")); who = list(CAST)
    plain = ["\n".join(f"<|speaker:{who.index(x['who'])}|> {x['vi']}" for p in part for x in heard[p]) for part in PARTS]; acted = plain[:]
    for a, b in TAGS.items():
        assert sum(t.count(a) for t in acted) == 1, a
        acted = [t.replace(a, b) for t in acted]
    voices = {w: base64.b64encode(Path(folder, w + ".wav").read_bytes()).decode() for w in who[1:] + [t for t in TELLERS.values() if t]}
    text = json.dumps({"commit": COMMIT, "cast": CAST, "voices": voices, "tellers": TELLERS, "scene": acted}, ensure_ascii=False); assert "'''" not in text
    cells = [{"cell_type": "markdown" if k == "md" else "code", "metadata": {}, "source": s.replace("__JOB__", text).splitlines(True), **({} if k == "md" else {"execution_count": None, "outputs": []})} for k, s in CELLS]
    nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "A100", "provenance": []}, "kernelspec": {"display_name": "Python 3", "name": "python3"}}, "nbformat": 4, "nbformat_minor": 0}
    (ROOT / "colab/drama_try.ipynb").write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8"); print("colab/drama_try.ipynb", round(len(text) / 1e6, 1), "MB"); print("\n".join(acted))


if __name__ == "__main__":
    make(sys.argv[1])
