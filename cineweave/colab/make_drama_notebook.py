"""One scene read by a whole cast in one breath, to hear whether Fish Audio Drama 3 is the voice of the book.

  python3 colab/make_drama_notebook.py <folder with <who>.wav>  -> colab/drama_try.ipynb   (an L4 is enough)
Model: fishaudio/drama-3 as packed by Jmica/Drama-3-GGUF, run by audio.cpp; Fish Audio Community License 1.0 (read 2026-12-23): free also for paid work while yearly revenue is under
USD 500,000; whatever uses it must show "Built with Fish Audio". Sample voices: presets of VieNeu-TTS v3 Turbo (Apache 2.0).
"""
import base64, json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMMIT = "d7d8dd26f5e9edd43098678ed2e7f88524ee58e5"  # of 0xShug0/audio.cpp, Apache 2.0
FILE, REVISION = "drama-3-backbone-8bit-experts-Q3_K_S.gguf", "060acc8e5d9e5d16baf647c775dfe1a1438f5f35"  # of Jmica/Drama-3-GGUF, 18.9 GiB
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
    ("md", "# Nghe thử: Fish Audio Drama 3 đọc cảnh cây nến và ổ bánh\n\nChọn GPU **L4** (A100 cũng được; T4 thì không), bấm **Run all**, chờ chữ **DONE**. Nghe ngay ở ô cuối. Rồi **File > Save a copy in GitHub**, nhánh `claude/dunsany-dataset`, một lần thôi. Cứ 20 giây có một dòng tiến độ; bước biên dịch lâu nhất, có thể mười mấy phút. Nếu có lỗi thì cũng lưu, để đọc được lỗi. Không cần khóa hay token nào."),
    ("code", """# 1. The card, the program (built from source), the model
import json, base64, os, subprocess, time, glob
JOB = json.loads(r'''__JOB__''')
T0 = time.time()
def out(c): return subprocess.run(c, shell=True, capture_output=True, text=True, executable='/bin/bash').stdout.strip()
def sh(c):
    r = subprocess.run(c, shell=True, capture_output=True, text=True, executable='/bin/bash'); print(c[:100], '->', r.returncode, round(time.time() - T0), 's')
    if r.returncode: print((r.stdout + r.stderr)[-5000:])
    return r.returncode == 0
print(out('nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv'), out('lsb_release -ds; nvcc --version | tail -2; g++ --version | head -1; cmake --version | head -1; free -g | head -2'), sep='\\n')
gb = int(out('nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits').split()[0]) / 1024; os.environ['CUDA_VISIBLE_DEVICES'] = '0'
assert gb > 14, 'Can GPU T4 hoac L4'
CPU_LAYERS = int(os.environ.get('CW_CPU_LAYERS') or (4 if gb > 20 else 16))  # a small card leaves more of the model in the computer's memory; with 12 a T4 ran out by 750 MB
# the build looks for the driver under its plain name, which some machines do not have
if not os.path.exists('/usr/lib/x86_64-linux-gnu/libcuda.so'): sh('L=$( (ldconfig -p | grep -o "/[^ ]*libcuda[.]so.*"; find /usr/local/cuda/ /usr/local/nvidia /usr/lib64-nvidia /opt -name "libcuda.so*") 2>/dev/null | head -1); echo $L; test -n "$L" && ln -s $L /usr/lib/x86_64-linux-gnu/libcuda.so')
OK = sh('g++-13 --version') or sh('apt-get install -y -qq g++-13') or sh('add-apt-repository -y ppa:ubuntu-toolchain-r/test && apt-get update -qq && apt-get install -y -qq g++-13')
OK = OK and (sh('git config --global url."https://github.com/".insteadOf "git@github.com:"') and sh(f"(test -d audio.cpp || git clone -q https://github.com/0xShug0/audio.cpp.git) && cd audio.cpp && git checkout -q {JOB['commit']} && git submodule update --init --recursive -q"))
def last(f):
    t = open(f, errors='replace').read().replace('\\r', '\\n').strip().split('\\n'); return t[-1][-110:]
def watch(jobs, limit, size=None):
    # runs commands side by side and says every 20 seconds how far they are
    P = {n: subprocess.Popen(c, shell=isinstance(c, str), executable='/bin/bash' if isinstance(c, str) else None, stdout=open(n + '.log', 'w'), stderr=subprocess.STDOUT) for n, c in jobs.items()}; t = said = time.time()
    while any(p.poll() is None for p in P.values()):
        if time.time() - t > limit:
            for p in P.values(): p.kill()
            print('QUA GIO, tu dung'); break
        if time.time() - said > 20:
            said = time.time(); print(round(said - T0), 's |', ' | '.join(f"{n}: {'xong' if p.poll() == 0 else 'LOI' if p.poll() else last(n + '.log')}" for n, p in P.items()), size() if size else '', flush=True)
        time.sleep(1)
    good = all(p.wait() == 0 for p in P.values())
    for n, p in P.items():
        if p.returncode: print('==', n, 'LOI', p.returncode); print(open(n + '.log', errors='replace').read()[-5000:])
    return good
def got(): return f"| da tai {sum(os.path.getsize(f) for f in glob.glob('model/**/*', recursive=True) + glob.glob('model/.cache/**/*', recursive=True) if os.path.isfile(f)) / 2**30:.1f}/18.9 GB"
if OK:
    sh('pip install -q huggingface_hub')
    OK = watch({'bien dich': 'cd audio.cpp && export CC=gcc-13 CXX=g++-13 PATH=/usr/local/cuda/bin:$PATH && scripts/build_linux.sh --deployment-build --backend cuda --cuda-arch native --model-set custom --models fish_drama3 --target audiocpp_cli --jobs 2',
                'tai mo hinh': f"HF_HUB_DISABLE_PROGRESS_BARS=1 hf download Jmica/Drama-3-GGUF {JOB['file']} --revision {JOB['revision']} --local-dir model"}, 7000, got)  # a machine with two cores needs well over an hour; a second run goes on where the first stopped
CLI = (glob.glob('audio.cpp/build/**/audiocpp_cli', recursive=True) or [''])[0]; print('chuong trinh:', CLI)"""),
    ("code", """# 2. The scene, each half in one breath, by four storytellers
R = {}; bad = 0
if OK and CLI:
    for n, b in JOB['voices'].items(): open(n + '.wav', 'wb').write(base64.b64decode(b))
    for kind, teller in JOB['tellers'].items():
        refs = [{'audio_path': os.path.abspath((teller if who == 'narrator' else who) + '.wav'), 'text': f'<|speaker:{i}|> {text}'} for i, (who, text) in enumerate(JOB['cast'].items())] if teller else []
        fs = []
        for h, text in enumerate(JOB['scene']):
            if bad > 1: break
            f = f'{kind}_{h}.wav'; t = time.time()
            c = [CLI, '--task', 'tts', '--family', 'fish_drama3', '--backend', 'cuda', '--model', 'model/' + JOB['file'], '--text', text, '--max-tokens', '1500', '--seed', '7', '--threads', str(os.cpu_count()), '--out', f,
                 '--session-option', f'moe_cpu_expert_layers={CPU_LAYERS}', '--session-option', 'fish_drama3.context_length=4096', '--session-option', 'fish_drama3.codec_window_frames=256', '--request-option', 'text_chunk_size=2000', '--request-option', 'postprocess_output=true']
            if refs: c += ['--request-option', 'multi_reference_cond=' + json.dumps(refs, ensure_ascii=False)]
            good = watch({f'{kind}_{h}': c}, 1500); print(kind, h, 'xong' if good else 'LOI', round(time.time() - t), 's')
            if good and os.path.exists(f): fs.append(f)
            else: bad += 1
        if len(fs) == len(JOB['scene']):
            n = f'{kind}.ogg'; subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', fs[0], '-i', fs[1], '-filter_complex', '[0:a][1:a]concat=n=2:v=0:a=1,silenceremove=stop_periods=-1:stop_duration=1.5:stop_threshold=-50dB', '-ac', '1', '-c:a', 'libopus', '-b:a', '96k', n], check=True); R[n] = base64.b64encode(open(n, 'rb').read()).decode()"""),
    ("code", """# 3. Listen here
from IPython.display import Audio, display
for n in R: print({'tuchon': '1. May tu chon giong', 'nu1': '2. Nguoi ke: nu, giong Nam', 'nam': '3. Nguoi ke: nam, giong Nam', 'nu2': '4. Nguoi ke: nu, giong Bac'}[n[:-4]]); display(Audio(n))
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
    text = json.dumps({"commit": COMMIT, "file": FILE, "revision": REVISION, "cast": CAST, "voices": voices, "tellers": TELLERS, "scene": acted}, ensure_ascii=False); assert "'''" not in text
    cells = [{"cell_type": "markdown" if k == "md" else "code", "metadata": {}, "source": s.replace("__JOB__", text).splitlines(True), **({} if k == "md" else {"execution_count": None, "outputs": []})} for k, s in CELLS]
    nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "L4", "provenance": []}, "kernelspec": {"display_name": "Python 3", "name": "python3"}}, "nbformat": 4, "nbformat_minor": 0}
    (ROOT / "colab/drama_try.ipynb").write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8"); print("colab/drama_try.ipynb", round(len(text) / 1e6, 1), "MB"); print("\n".join(acted))


if __name__ == "__main__":
    make(sys.argv[1])
