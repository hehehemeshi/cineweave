"""Writes colab/revise_writer.ipynb: pipeline step 5b on Colab. Loads the trained adapter of a run, reads
revise_in.jsonl (made by scripts/revise.py plan) and writes n continuations per item to revise_out.jsonl.
  python3 colab/make_revise_notebook.py colab/revise_writer.ipynb [JOB]
JOB names the files: JOB_in.jsonl -> JOB_out.jsonl (default revise). An item with an empty prefix is a fresh
draft, so the same notebook also writes new drafts without training. Items may set their own temperature.
"""
import json, sys
JOB = sys.argv[2] if len(sys.argv) > 2 else 'revise'
cells = []
def md(s): cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n")})
def code(s): cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s.strip("\n")})

md("""
# author-memory: revise drafts (pipeline step 5b)

No training. Loads the adapter a training run saved (`runs/RUN_NAME/lora_pairs`), then for each item of
`revise_in.jsonl` continues the kept beginning of a draft `n` times. Output: `revise_out.jsonl` in the same folder.
Any GPU with 15 GB or more (T4, L4, A100, G4); 14B in 4-bit needs about 10 GB plus room to write. About 30-45 minutes on L4, two to three times longer on T4.
""")
code(f"""
# 1. Drive and settings. Change only RUN_NAME if needed.
from google.colab import drive
drive.mount('/content/drive')
DRIVE_DIR = '/content/drive/MyDrive/author-memory'
RUN_NAME  = 'morris-qwen3-14b-v4'
OUT       = f'{{DRIVE_DIR}}/runs/{{RUN_NAME}}'
MAX_SEQ   = 4096
JOB       = '{JOB}'
import os, json, hashlib
IN_FILE = f'{{OUT}}/{{JOB}}_in.jsonl'
assert os.path.exists(f'{{OUT}}/lora_pairs'), f'no trained adapter in {{OUT}}/lora_pairs'
assert os.path.exists(IN_FILE), f'upload {{JOB}}_in.jsonl to {{OUT}}/ first'
print(f'{{JOB}}_in.jsonl', hashlib.sha256(open(IN_FILE, 'rb').read()).hexdigest()[:16])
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
# 3. Load the base model with the trained adapter (4-bit, as in training on L4 / A100 40 GB).
from unsloth import FastLanguageModel
cfg = json.load(open(f'{OUT}/config.json'))
model, tok = FastLanguageModel.from_pretrained(f'{OUT}/lora_pairs', max_seq_length=MAX_SEQ,
    dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16, load_in_4bit=True)
FastLanguageModel.for_inference(model)
print('loaded adapter from', f'{OUT}/lora_pairs', '| trained on', cfg.get('GPU'), '4-bit' if cfg.get('FOUR_BIT') else 'bf16')
PROMPT = '### Scene card\\n{card}\\n\\n### Passage\\n'      # the same format as in training
""")
code("""
# 4. Write n texts per item (continuing the kept beginning, if any). Saved after every item, so a dropped session resumes.
OUT_FILE = f'{OUT}/{JOB}_out.jsonl'
done = set()
if os.path.exists(OUT_FILE):
    done = {json.loads(l)['id'] for l in open(OUT_FILE) if l.strip()}
items = [json.loads(l) for l in open(IN_FILE) if l.strip()]
for x in items:
    if x['id'] in done:
        continue
    head = PROMPT.format(card=x['card']) + (x['prefix'] + '\\n\\n' if x['prefix'] else '')
    ids = tok(head, return_tensors='pt').to('cuda')
    left = max(150, x['length'] - len(x['prefix'].split()))
    g = model.generate(**ids, max_new_tokens=int(left * 2.2) + 200, do_sample=True, temperature=x.get('temperature', 0.8), top_p=0.95,
                       repetition_penalty=1.05, eos_token_id=tok.eos_token_id, num_return_sequences=x['n'])
    with open(OUT_FILE, 'a') as f:
        for k in range(x['n']):
            text = tok.decode(g[k][ids['input_ids'].shape[1]:], skip_special_tokens=True)
            text = text.split('\\n###')[0].split('### Scene card')[0].strip()
            f.write(json.dumps({'id': x['id'], 'k': k, 'text': text}, ensure_ascii=False) + '\\n')
            print(x['id'], 'continuation', k, len(text.split()), 'words')
print('done ->', OUT_FILE)
""")
nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"provenance": []},
      "kernelspec": {"display_name": "Python 3", "name": "python3"}, "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 0}
json.dump(nb, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
