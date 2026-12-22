"""Writes colab/qwen_writer.ipynb (and the same cells as colab/qwen_writer.py), the GPU stage of the pipeline
(authormem/pipeline.py). For every job file runs/RUN/jobs/<world>/<job>_in.jsonl that has no complete
<job>_out.jsonl, it loads the Morris LoRA once and writes n drafts per item (continuing the item's prefix if any).
Items: {id, card, prefix, length, n, temperature}. Output lines: {id, k, text}. Resumes after a dropped session.
No Claude, no API keys, no tokens.
  python3 colab/make_writer_notebook.py colab/qwen_writer.ipynb
"""
import json, sys
from pathlib import Path
cells = []
def md(s): cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n")})
def code(s): cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s.strip("\n")})

md("""
# author-memory pipeline: Qwen writes (GPU stage)

Needs in `My Drive/author-memory/runs/morris-qwen3-14b-v4/`: `lora_pairs/` and `config.json` (from training), and
`jobs/<world>/<job>_in.jsonl`; the adapter the jobs name (default v5-unit: `runs/morris-qwen3-14b-v5-unit/lora_unit/`) (made by `memory.py pipeline WORLD run`). Any GPU of 15 GB or more (T4, L4, A100, G4).
Runtime -> Run all. Every unfinished job is done; if the session drops, Run all again: it resumes.
Output next to each input: `<job>_out.jsonl`.
""")
code("""
# 1. Folders. On Colab: Google Drive. Elsewhere (RunPod, vast.ai): $AM_DIR or /workspace/author-memory.
import os, json, time, hashlib, glob
try:
    from google.colab import drive
    drive.mount('/content/drive')
    DRIVE_DIR = '/content/drive/MyDrive/author-memory'
except ImportError:
    DRIVE_DIR = os.environ.get('AM_DIR', '/workspace/author-memory')
RUN = f'{DRIVE_DIR}/runs/morris-qwen3-14b-v4'
os.makedirs(f'{RUN}/jobs', exist_ok=True)   # the job folder; the adapter each job names is checked in cell 3
def todo():
    out = []
    for fin in sorted(glob.glob(f'{RUN}/jobs/*/*_in.jsonl')):
        fout = fin.replace('_in.jsonl', '_out.jsonl')
        items = [json.loads(l) for l in open(fin) if l.strip()]
        if not items or any('card' not in x for x in items):
            print('SKIP (not a writer job: no card):', fin.split('/jobs/')[1], '- move it out of jobs/')
            continue
        have = {}
        if os.path.exists(fout):
            for l in open(fout):
                if l.strip():
                    i = json.loads(l)['id']; have[i] = have.get(i, 0) + 1
        left = [x for x in items if have.get(x['id'], 0) < x['n']]
        print(fin.split('/jobs/')[1], hashlib.sha256(open(fin, 'rb').read()).hexdigest()[:12], f'{len(items) - len(left)}/{len(items)} items done')
        if left:
            out.append((fout, left))
    return out
JOBS = todo()
assert JOBS, 'nothing to do: upload <job>_in.jsonl to jobs/<world>/ on Drive'
""")
code("""
# 2. Install.
!pip install -q --upgrade unsloth
import torch
print('torch', torch.__version__, 'gpu', torch.cuda.get_device_name(0))
_gb = torch.cuda.get_device_properties(0).total_memory / 2**30
assert _gb >= 14.5, f'{_gb:.0f} GB is too small for the 14B model: choose T4, L4, A100 or G4'
""")
code("""
# 3. Load the base model with the adapter named in the jobs, in the SAME precision the adapter was measured in:
#    bf16 on cards of 80 GB or more (G4, A100-80GB, H100), else 4-bit - the rule of colab/train_unit_g4.ipynb.
from unsloth import FastLanguageModel
# pipeline config "lora": v4 -> runs/morris-qwen3-14b-v4/lora_pairs, v5-unit -> runs/morris-qwen3-14b-v5-unit/lora_unit
LORAS = {x.get('lora', 'runs/morris-qwen3-14b-v4/lora_pairs') for _, items in JOBS for x in items}
assert len(LORAS) == 1, f'jobs ask for different adapters {LORAS}: move one job out of jobs/ and run it in another session'
LORA = f'{DRIVE_DIR}/{LORAS.pop()}'
assert os.path.exists(f'{LORA}/adapter_model.safetensors'), f'missing {LORA}/adapter_model.safetensors'
FOUR_BIT = _gb < 80
model, tok = FastLanguageModel.from_pretrained(LORA, max_seq_length=4096,
    dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16, load_in_4bit=FOUR_BIT)
FastLanguageModel.for_inference(model)
PROMPT = '### Scene card\\n{card}\\n\\n### Passage\\n'      # the same format as in training
EOS = tok.eos_token_id
print('adapter:', LORA, '|', '4-bit' if FOUR_BIT else 'bf16', '| eos:', tok.eos_token, EOS)
""")
code("""
# 4. Write. Each item's drafts go to the output file in ONE write, so a dropped session never leaves half a line.
#    Resume: an item that already has some drafts gets only the missing ones, numbered on from what is there.
#    Each line: {id, k, eos, text}; eos=False means the draft hit the token limit instead of stopping by itself.
CHUNK = 8                        # drafts per generate call (round 2 asks 16: two calls)
def have_k(fout):
    got = {}
    if os.path.exists(fout):
        for l in open(fout):
            try:
                i = json.loads(l)['id']
            except (ValueError, KeyError):
                continue          # a broken line from an older notebook: ignored here, reported by Claude locally
            got[i] = got.get(i, 0) + 1
    return got
t0 = time.time()
for fout, items in JOBS:
    got = have_k(fout)
    for x in items:
        head = PROMPT.format(card=x['card']) + (x['prefix'] + '\\n\\n' if x.get('prefix') else '')
        ids = tok(head, return_tensors='pt').to('cuda')
        n0 = ids['input_ids'].shape[1]
        start, lines = got.get(x['id'], 0), []
        while start + len(lines) < x['n']:
            m = min(CHUNK, x['n'] - start - len(lines))
            g = model.generate(**ids, max_new_tokens=int(x['length'] * 2.0) + 120, do_sample=True,
                               temperature=x.get('temperature', 0.8), top_p=0.95, repetition_penalty=1.05,
                               eos_token_id=EOS, pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else EOS,
                               num_return_sequences=m)
            for row in g:
                out = row[n0:]
                stopped = bool((out == EOS).any())
                text = tok.decode(out, skip_special_tokens=True).split('\\n###')[0].split('### Scene card')[0].strip()
                lines.append(json.dumps({'id': x['id'], 'k': start + len(lines), 'eos': stopped, 'text': text},
                                        ensure_ascii=False))
        with open(fout, 'a') as f:
            f.write('\\n'.join(lines) + '\\n')
            f.flush(); os.fsync(f.fileno())
        print(x['id'], f"{start + len(lines)}/{x['n']} drafts,", sum('"eos": true' in l for l in lines), 'stopped by eos,',
              f'{time.time() - t0:.0f}s')
    print('job done ->', fout)
left = todo()
assert not left, 'some items are still missing drafts: Run all again'
""")
nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"provenance": []},
      "kernelspec": {"display_name": "Python 3", "name": "python3"}, "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 0}
json.dump(nb, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
script = ["# Generated by colab/make_writer_notebook.py from the notebook cells. Run: AM_DIR=/workspace/am python3 qwen_writer.py"]
for c in cells:
    if c["cell_type"] == "code":
        script.append("\n".join(l for l in c["source"].split("\n") if not l.lstrip().startswith("!pip")))
Path(sys.argv[1]).with_suffix(".py").write_text("\n\n".join(script) + "\n")
print("wrote", sys.argv[1], "and", Path(sys.argv[1]).with_suffix(".py"))
