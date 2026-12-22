"""Writes colab/qwen_instruct_jobs.ipynb: runs Qwen3-14B (instruct, no LoRA, thinking off) on every
jobs_instruct/<world>/<job>_in.jsonl on Drive whose <job>_out.jsonl is not complete. Items: {id, messages, n,
temperature, max_new_tokens, ...}. Output lines: {id, k, text}. Used for plan 04 / S2 (voice-over by clause numbers).
No Claude, no API keys, no tokens.
  python3 colab/make_instruct_notebook.py colab/qwen_instruct_jobs.ipynb
"""
import json
import sys
from pathlib import Path

cells = []


def md(s): cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n")})


def code(s): cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s.strip("\n")})


md("""
# Qwen3-14B instruct jobs (plan 04, S2: voice-over)

Put each job file at `My Drive/author-memory/jobs_instruct/<world>/<job>_in.jsonl`
(for example `jobs_instruct/tale-e2e/vo_qwen_in.jsonl` from `upload-g4/pipeline/tale-e2e/`).
Any GPU of 24 GB or more (L4, A100, G4). Runtime -> Run all. Resumes after a dropped session.
Output next to each input: `<job>_out.jsonl`. Download it to `runs/pipe-<world>/video/` and tell Claude.
""")
code("""
# 1. Folders.
import os, json, time, glob, hashlib
try:
    from google.colab import drive
    drive.mount('/content/drive')
    DRIVE_DIR = '/content/drive/MyDrive/author-memory'
except ImportError:
    DRIVE_DIR = os.environ.get('AM_DIR', '/workspace/author-memory')
MODEL_NAME = 'Qwen/Qwen3-14B'      # the instruct model; no Morris LoRA for this job
def todo():
    out = []
    for fin in sorted(glob.glob(f'{DRIVE_DIR}/jobs_instruct/*/*_in.jsonl')):
        fout = fin.replace('_in.jsonl', '_out.jsonl')
        items = [json.loads(l) for l in open(fin) if l.strip()]
        have = {}
        if os.path.exists(fout):
            for l in open(fout):
                if l.strip():
                    i = json.loads(l)['id']; have[i] = have.get(i, 0) + 1
        left = [x for x in items if have.get(x['id'], 0) < x.get('n', 1)]
        print(fin.split('/jobs_instruct/')[1], hashlib.sha256(open(fin, 'rb').read()).hexdigest()[:12], f'{len(items) - len(left)}/{len(items)} done')
        if left: out.append((fout, left))
    return out
JOBS = todo()
assert JOBS, 'nothing to do: upload <job>_in.jsonl to jobs_instruct/<world>/ on Drive'
""")
code("""
# 2. Install and load (bf16 when the card has room, else 4-bit).
!pip install -q --upgrade unsloth
import torch
from unsloth import FastLanguageModel
_gb = torch.cuda.get_device_properties(0).total_memory / 2**30
model, tok = FastLanguageModel.from_pretrained(MODEL_NAME, max_seq_length=12288,
    dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16, load_in_4bit=_gb < 40)
FastLanguageModel.for_inference(model)
print('loaded', MODEL_NAME, f'{_gb:.0f} GB')
""")
code("""
# 3. Run. Thinking is off (enable_thinking=False): the answer is JSON only. Saved after every item.
t0 = time.time()
for fout, items in JOBS:
    for x in items:
        prompt = tok.apply_chat_template(x['messages'], tokenize=False, add_generation_prompt=True, enable_thinking=False)
        ids = tok(prompt, return_tensors='pt').to('cuda')
        n = x.get('n', 1)
        g = model.generate(**ids, max_new_tokens=x.get('max_new_tokens', 800), do_sample=True,
                           temperature=x.get('temperature', 0.3), top_p=0.9, num_return_sequences=n)
        with open(fout, 'a') as f:
            for k in range(n):
                text = tok.decode(g[k][ids['input_ids'].shape[1]:], skip_special_tokens=True).strip()
                f.write(json.dumps({'id': x['id'], 'k': k, 'text': text}, ensure_ascii=False) + '\\n')
        print(x['id'], n, 'answers', f'{time.time() - t0:.0f}s')
    print('job done ->', fout)
todo()
""")
nb = {"cells": cells, "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"}, "accelerator": "GPU"},
      "nbformat": 4, "nbformat_minor": 5}
out = Path(sys.argv[1] if len(sys.argv) > 1 else "colab/qwen_instruct_jobs.ipynb")
out.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
print("wrote", out)
