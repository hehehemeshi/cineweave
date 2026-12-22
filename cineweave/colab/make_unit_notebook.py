"""Writes colab/train_unit_g4.ipynb: plan 04 / S1. Continues the Morris LoRA v4 on UNIT pairs
(pipeline card of 2-4 events + optional prefix -> Morris's own unit text, then EOS), then writes the
tale-e2e round-1 cards (4 drafts each) for measuring by code (scripts/sft_units.py measure).
No Claude, no API keys, no tokens.
  python3 colab/make_unit_notebook.py colab/train_unit_g4.ipynb
"""
import json
import sys
from pathlib import Path

cells = []


def md(s): cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n")})


def code(s): cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s.strip("\n")})


md("""
# Morris writer v5-unit: teach the pipeline's unit card (plan 04, S1)

Needs in `My Drive/author-memory/`:
- `runs/morris-qwen3-14b-v4/lora_pairs/` (the current writer, from training run 4)
- `sft-unit/train_unit_pairs.jsonl`, `sft-unit/val_unit_pairs.jsonl`, `sft-unit/eval_cards.jsonl` (upload the folder `upload-g4/sft-unit/`)

Runtime: G4 (or A100). Runtime -> Run all. Outputs go to `runs/morris-qwen3-14b-v5-unit/`:
`lora_unit/` (the new writer), `loss_unit.json`, `eval_out.jsonl` (4 drafts for each of the 48 tale-e2e cards).
If the session drops, Run all again: training resumes from the last epoch, writing resumes from the last card.
""")
code("""
# 1. Folders and settings. Change only this cell.
import os, json, time, hashlib, math
try:
    from google.colab import drive
    drive.mount('/content/drive')
    DRIVE_DIR = '/content/drive/MyDrive/author-memory'
except ImportError:
    DRIVE_DIR = os.environ.get('AM_DIR', '/workspace/author-memory')
V4      = f'{DRIVE_DIR}/runs/morris-qwen3-14b-v4/lora_pairs'
DATA    = f'{DRIVE_DIR}/sft-unit'
OUT     = f'{DRIVE_DIR}/runs/morris-qwen3-14b-v5-unit'
MODEL_NAME = 'Qwen/Qwen3-14B-Base'
MAX_SEQ = 2048          # card + 300-word prefix + a 250-word unit fits
LORA_R  = 32            # must match v4
EPOCHS  = 2
LR      = 5e-5          # half of v4's 1e-4: keep the voice, learn the length and the stop
BATCH, GRAD_ACC, SEED = 4, 2, 3407
DRAFTS  = 4
for f in [V4, f'{DATA}/train_unit_pairs.jsonl', f'{DATA}/val_unit_pairs.jsonl', f'{DATA}/eval_cards.jsonl']:
    assert os.path.exists(f), f'missing {f}'
os.makedirs(OUT, exist_ok=True)
sha = lambda f: hashlib.sha256(open(f, 'rb').read()).hexdigest()[:16]
config = {k: v for k, v in dict(globals()).items() if k.isupper() and isinstance(v, (str, int, float))}
config['data_sha256_16'] = {n: sha(f'{DATA}/{n}') for n in ('train_unit_pairs.jsonl', 'val_unit_pairs.jsonl', 'eval_cards.jsonl')}
config['started'] = time.strftime('%Y-%m-%d %H:%M')
json.dump(config, open(f'{OUT}/config.json', 'w'), indent=1)
print(json.dumps(config['data_sha256_16'], indent=1))   # compare with upload-g4/sft-unit/report.json
""")
code("""
# 2. Install.
!pip install -q --upgrade unsloth
import torch
_gb = torch.cuda.get_device_properties(0).total_memory / 2**30
GPU = torch.cuda.get_device_name(0)
FOUR_BIT = _gb < 80
if FOUR_BIT:
    assert _gb >= 20, f'{GPU} has {_gb:.0f} GB: use G4, A100 or L4'
    BATCH, GRAD_ACC = 1, 8
BF16 = torch.cuda.is_bf16_supported()
DTYPE = torch.bfloat16 if BF16 else torch.float16
print(GPU, f'{_gb:.0f} GB', '4-bit' if FOUR_BIT else 'bf16')
""")
code("""
# 3. Base model + the v4 adapter, made trainable (same LoRA shape as v4).
from unsloth import FastLanguageModel
from safetensors.torch import load_file
from peft import set_peft_model_state_dict
model, tok = FastLanguageModel.from_pretrained(MODEL_NAME, max_seq_length=MAX_SEQ, dtype=DTYPE, load_in_4bit=FOUR_BIT)
model = FastLanguageModel.get_peft_model(model, r=LORA_R, lora_alpha=LORA_R, lora_dropout=0, bias='none',
    target_modules=['q_proj','k_proj','v_proj','o_proj','gate_proj','up_proj','down_proj'],
    use_gradient_checkpointing='unsloth', random_state=SEED)
res = set_peft_model_state_dict(model, load_file(f'{V4}/adapter_model.safetensors'))
print('v4 loaded; unexpected keys:', len(getattr(res, 'unexpected_keys', []) or []))
EOS = tok.eos_token
PROMPT = '### Scene card\\n{card}\\n\\n### Passage\\n'      # the pipeline's format (colab/qwen_writer.ipynb)
def head(x):
    return PROMPT.format(card=x['input'] if 'input' in x else x['card']) + (x['prefix'] + '\\n\\n' if x.get('prefix') else '')
""")
code("""
# 4. Train on unit pairs. Loss only on the unit text (+ EOS): the model learns to write these events and stop.
from datasets import Dataset
from transformers import Trainer, TrainingArguments
from transformers.trainer_utils import get_last_checkpoint
def rows(path):
    out, dropped = [], 0
    for l in open(path):
        if not l.strip(): continue
        p = json.loads(l)
        a = tok(head(p))['input_ids']
        b = tok(p['output'] + EOS, add_special_tokens=False)['input_ids']
        if len(a) + len(b) > MAX_SEQ: dropped += 1; continue
        out.append({'input_ids': a + b, 'labels': [-100] * len(a) + b})
    print(path.split('/')[-1], len(out), 'pairs,', dropped, 'dropped for length')
    return out
def collate(batch):
    m = max(len(b['input_ids']) for b in batch)
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    return {'input_ids': torch.tensor([b['input_ids'] + [pad] * (m - len(b['input_ids'])) for b in batch]),
            'labels': torch.tensor([b['labels'] + [-100] * (m - len(b['labels'])) for b in batch]),
            'attention_mask': torch.tensor([[1] * len(b['input_ids']) + [0] * (m - len(b['input_ids'])) for b in batch])}
tr_rows, va_rows = rows(f'{DATA}/train_unit_pairs.jsonl'), rows(f'{DATA}/val_unit_pairs.jsonl')
if not os.path.exists(f'{OUT}/lora_unit'):
    steps = math.ceil(len(tr_rows) / (BATCH * GRAD_ACC)) * EPOCHS
    args = TrainingArguments(output_dir=f'{OUT}/ckpt_unit', per_device_train_batch_size=BATCH, gradient_accumulation_steps=GRAD_ACC,
        num_train_epochs=EPOCHS, learning_rate=LR, lr_scheduler_type='cosine', warmup_steps=max(1, round(0.05 * steps)),
        bf16=BF16, fp16=not BF16, logging_steps=5, save_strategy='epoch', save_total_limit=EPOCHS, seed=SEED, report_to='none',
        eval_strategy='epoch', per_device_eval_batch_size=BATCH, load_best_model_at_end=True,
        metric_for_best_model='eval_loss', greater_is_better=False, remove_unused_columns=False, optim='adamw_torch')
    FastLanguageModel.for_training(model)
    t = Trainer(model=model, args=args, train_dataset=Dataset.from_list(tr_rows), eval_dataset=Dataset.from_list(va_rows), data_collator=collate)
    # validation loss of v4 itself, before any unit training: the baseline for the numbers below
    print('v4 val loss before training:', round(t.evaluate()['eval_loss'], 4))
    last = get_last_checkpoint(f'{OUT}/ckpt_unit') if os.path.isdir(f'{OUT}/ckpt_unit') else None
    t.train(resume_from_checkpoint=last)
    hist = [h for h in t.state.log_history if 'eval_loss' in h or 'loss' in h]
    json.dump(hist, open(f'{OUT}/loss_unit.json', 'w'), indent=1)
    print('val loss by epoch:', [round(h['eval_loss'], 4) for h in hist if 'eval_loss' in h], '| kept:', t.state.best_model_checkpoint)
    model.save_pretrained(f'{OUT}/lora_unit'); tok.save_pretrained(f'{OUT}/lora_unit')
else:
    res = set_peft_model_state_dict(model, load_file(f'{OUT}/lora_unit/adapter_model.safetensors'))
    print('lora_unit already trained; loaded')
""")
code("""
# 5. Write the 48 tale-e2e round-1 cards, DRAFTS each, with the pipeline's settings. Saved after every card.
FastLanguageModel.for_inference(model)
cards = [json.loads(l) for l in open(f'{DATA}/eval_cards.jsonl') if l.strip()]
fout = f'{OUT}/eval_out.jsonl'
done = {json.loads(l)['id'] for l in open(fout)} if os.path.exists(fout) else set()
t0 = time.time()
for x in cards:
    if x['id'] in done: continue
    ids = tok(head(x), return_tensors='pt').to('cuda')
    g = model.generate(**ids, max_new_tokens=int(x['length'] * 2.0) + 120, do_sample=True, temperature=0.8, top_p=0.95,
                       repetition_penalty=1.05, eos_token_id=tok.eos_token_id, num_return_sequences=DRAFTS)
    with open(fout, 'a') as f:
        for k in range(DRAFTS):
            out_ids = g[k][ids['input_ids'].shape[1]:]
            stopped = bool((out_ids == tok.eos_token_id).any())
            text = tok.decode(out_ids, skip_special_tokens=True).split('\\n###')[0].split('### Scene card')[0].strip()
            f.write(json.dumps({'id': x['id'], 'k': k, 'eos': stopped, 'text': text}, ensure_ascii=False) + '\\n')
    print(x['id'], f'{time.time() - t0:.0f}s')
print('done ->', fout, '| download it to upload-g4/sft-unit/eval_out.jsonl')
""")

nb = {"cells": cells, "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"},
      "accelerator": "GPU", "colab": {"gpuType": "G4"}}, "nbformat": 4, "nbformat_minor": 5}
out = Path(sys.argv[1] if len(sys.argv) > 1 else "colab/train_unit_g4.ipynb")
out.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
print("wrote", out)
