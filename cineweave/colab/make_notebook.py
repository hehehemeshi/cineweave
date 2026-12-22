import json, sys
# python3 colab/make_notebook.py OUT.ipynb [RUN_NAME [DATA_SUBFOLDER]]
#   default: the Morris run, data files directly in My Drive/author-memory/
#   second author: python3 colab/make_notebook.py colab/train_writer_dunsany_g4.ipynb dunsany-qwen3-14b dunsany
RUN_NAME = sys.argv[2] if len(sys.argv) > 2 else 'morris-qwen3-14b'
DATA_SUB = ('/' + sys.argv[3].strip('/')) if len(sys.argv) > 3 else ''
#   Kaggle: python3 colab/make_notebook.py kaggle/dunsany/train.ipynb dunsany-qwen3-14b dunsany kaggle:DATASET_SLUG
#   (data is read from /kaggle/input/DATASET_SLUG, outputs go to /kaggle/working; see colab/KET-NOI-COLAB-KAGGLE.md)
KAGGLE = sys.argv[4].split(':', 1)[1] if len(sys.argv) > 4 and sys.argv[4].startswith('kaggle:') else None
cells = []
def md(s): cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n")})
def code(s): cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s.strip("\n")})

md("""
# author-memory: train the writer (Colab G4)

One run = one base model. Run the notebook once per model you want to compare.
Steps: 0 check GPU → 1 Drive and settings → 2 install → 3 load model → 4 baseline writing (before training)
→ 5 optional stage 1 on raw text → 6 stage 2 on card→passage pairs → 7 write the held-out cards → 8 GGUF Q6_K for the 16 GB card.

Everything is saved to Google Drive, so a dropped session loses at most the last checkpoint.
Guide in Vietnamese: `colab/HUONG-DAN-G4.md` in the repo.
""")
code("""
# 0. Check the GPU. Expect "NVIDIA RTX PRO 6000 Blackwell" and about 96 GB.
!nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
""")
code("""
# 1. Google Drive and settings. Change only this cell.
from google.colab import drive
drive.mount('/content/drive')

DRIVE_DIR   = '/content/drive/MyDrive/author-memory'      # folder you uploaded the data to
RUN_NAME    = '@RUN@'   # one name per run; outputs go to DRIVE_DIR/runs/RUN_NAME
MODEL_NAME  = 'Qwen/Qwen3-14B-Base'                        # second run: 'mistralai/Mistral-Nemo-Base-2407'
TRAIN_FILE  = f'{DRIVE_DIR}@SUB@/train_pairs.jsonl'             # {"input": card, "output": passage}
VAL_FILE    = f'{DRIVE_DIR}@SUB@/val_pairs.jsonl'               # same shape; loss measured on it after each epoch
CARDS_FILE  = f'{DRIVE_DIR}@SUB@/heldout_cards.jsonl'           # {"id", "input": card}
RAW_FILE    = f'{DRIVE_DIR}@SUB@/raw_author.txt'                # optional: the author's full books as plain text; skipped if missing
GEN_FILE    = f'{DRIVE_DIR}@SUB@/general_pairs.jsonl'           # other authors' card -> passage pairs: teaches following the card; skipped if missing

MAX_SEQ     = 4096     # tokens; card + a 2,000-word passage fits
LORA_R      = 32
EPOCHS_RAW  = 1
EPOCHS_GEN  = 1        # stage 1b: following the card, on other authors (1 since run 4: 195 author pairs now teach it too)
EPOCHS_PAIR = 3        # stage 2: the author's voice
LR          = 1e-4
BATCH       = 4
GRAD_ACC    = 2
SEED        = 3407
DRAFTS      = 5        # drafts per held-out card from the trained model; the judge picks the best one later (pipeline step 5)
QUANT       = 'q6_k'   # for a 16 GB card: a 12-14B model in Q6_K is about 10-12 GB

import os, json, hashlib, time
OUT = f'{DRIVE_DIR}/runs/{RUN_NAME}'
os.makedirs(OUT, exist_ok=True)
sha = lambda f: hashlib.sha256(open(f, 'rb').read()).hexdigest()[:16] if os.path.exists(f) else None
config = {k: v for k, v in dict(globals()).items() if k.isupper() and isinstance(v, (str, int, float))}
config['data_sha256_16'] = {f: sha(f) for f in (TRAIN_FILE, VAL_FILE, CARDS_FILE, RAW_FILE, GEN_FILE)}
config['started'] = time.strftime('%Y-%m-%d %H:%M')
json.dump(config, open(f'{OUT}/config.json', 'w'), indent=1)    # compare runs by this file
print('outputs ->', OUT)
for f, h in config['data_sha256_16'].items():
    print(f'  {f.split("/")[-1]:22} {h or "(missing)"}')    # compare with manifest.json
""")
code("""
# 2. Install. unsloth pulls transformers, peft, trl, bitsandbytes; it needs a PyTorch built for CUDA >= 12.8 on Blackwell.
!pip install -q --upgrade unsloth
import torch
print('torch', torch.__version__, 'cuda', torch.version.cuda, 'gpu', torch.cuda.get_device_name(0))
assert torch.cuda.is_available(), 'No GPU: Runtime > Change runtime type > G4'
_gb = torch.cuda.get_device_properties(0).total_memory / 2**30
GPU = torch.cuda.get_device_name(0)
if _gb >= 80:        # G4 (about 96 GB) or A100 80GB: bf16 LoRA, as planned
    FOUR_BIT = False
elif _gb >= 20:      # A100 40GB or L4 24GB: the 14B model in bf16 does not leave room to train, so QLoRA (4-bit base, same LoRA)
    FOUR_BIT, BATCH, GRAD_ACC = True, 1, 8    # same effective batch of 8
    print(f'{GPU} has {_gb:.0f} GB: training in 4-bit (QLoRA), batch 1 x 8')
elif '8B' in MODEL_NAME or '7B' in MODEL_NAME:   # T4 16GB: smoke test only (checks the notebook end to end), not a real run
    FOUR_BIT, BATCH, GRAD_ACC, MAX_SEQ = True, 1, 8, min(MAX_SEQ, 3072)
    print(f'{GPU} has {_gb:.0f} GB: SMOKE TEST with {MODEL_NAME}, 4-bit, MAX_SEQ {MAX_SEQ}. Results are not comparable with a 14B run.')
else:
    raise SystemExit(f'GPU {GPU} has only {_gb:.0f} GB: too small for a 14B model. Either switch to G4, A100 or L4 '
                     f"(Runtime > Change runtime type), or for a smoke test set MODEL_NAME = 'unsloth/Qwen3-8B-Base' in cell 1.")
BF16 = torch.cuda.is_bf16_supported()            # T4 has no bf16: it trains in fp16
DTYPE = torch.bfloat16 if BF16 else torch.float16
config.update(GPU=GPU, GPU_GB=round(_gb), FOUR_BIT=FOUR_BIT, BATCH=BATCH, GRAD_ACC=GRAD_ACC, MAX_SEQ=MAX_SEQ, BF16=BF16)
json.dump(config, open(f'{OUT}/config.json', 'w'), indent=1)
""")
code("""
# 3. Load the base model: bf16 on G4; 4-bit on A100 40 GB or L4 (set in cell 2).
from unsloth import FastLanguageModel
model, tok = FastLanguageModel.from_pretrained(MODEL_NAME, max_seq_length=MAX_SEQ, dtype=DTYPE, load_in_4bit=FOUR_BIT)
EOS = tok.eos_token
PROMPT = '### Scene card\\n{card}\\n\\n### Passage\\n'      # the same format in training and in writing

def length_words(card):
    for line in card.splitlines():
        if line.startswith('Length: about '):
            return int(line.split()[2])
    return 1000

def write(cards, tag, temperature=0.8, drafts=1):
    # Writes each card `drafts` times. write_{tag}.jsonl keeps draft 0 (comparable with a single-draft run);
    # write_{tag}_drafts.jsonl keeps all drafts for the judge to choose from.
    FastLanguageModel.for_inference(model)
    out = []
    for c in cards:
        ids = tok(PROMPT.format(card=c['input']), return_tensors='pt').to('cuda')
        n = int(length_words(c['input']) * 2.2) + 200   # 1.6x + 100 cut 7-10 of 60 drafts mid-sentence (runs 3-4)
        g = model.generate(**ids, max_new_tokens=n, do_sample=True, temperature=temperature, top_p=0.95,
                           repetition_penalty=1.05, eos_token_id=tok.eos_token_id, num_return_sequences=drafts)
        for d in range(drafts):
            text = tok.decode(g[d][ids['input_ids'].shape[1]:], skip_special_tokens=True).split('\\n###')[0].split('### Scene card')[0].strip()   # cut notes or a new card after the passage
            out.append({'id': c['id'], 'draft': d, 'model': MODEL_NAME, 'kind': tag, 'text': text})
            print(c['id'], 'draft', d, len(text.split()), 'words')
    def dump(path, rows):
        with open(path, 'w') as f:
            for x in rows:
                f.write(json.dumps(x, ensure_ascii=False) + '\\n')
    dump(f'{OUT}/write_{tag}.jsonl', [x for x in out if x['draft'] == 0])
    if drafts > 1:
        dump(f'{OUT}/write_{tag}_drafts.jsonl', out)
    return out

cards = [json.loads(l) for l in open(CARDS_FILE) if l.strip()]
print(len(cards), 'held-out cards')
""")
code("""
# 4. Baseline (pipeline step 0): the untrained model writes from the held-out cards. Skipped if already saved.
if not os.path.exists(f'{OUT}/write_base.jsonl'):
    base_out = write(cards, 'base')
    print(base_out[0]['text'][:1500])
""")
code("""
# 5-6 setup: LoRA adapters and a plain causal-LM trainer. Loss is only on the passage, not on the card.
model = FastLanguageModel.get_peft_model(model, r=LORA_R, lora_alpha=LORA_R, lora_dropout=0, bias='none',
    target_modules=['q_proj','k_proj','v_proj','o_proj','gate_proj','up_proj','down_proj'],
    use_gradient_checkpointing='unsloth', random_state=SEED)
from datasets import Dataset
from transformers import Trainer, TrainingArguments
from transformers.trainer_utils import get_last_checkpoint
import math, inspect, transformers
print('transformers', transformers.__version__)

def collate(batch):
    m = max(len(b['input_ids']) for b in batch)
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    ids  = [b['input_ids'] + [pad] * (m - len(b['input_ids'])) for b in batch]
    lab  = [b['labels'] + [-100] * (m - len(b['labels'])) for b in batch]
    att  = [[1] * len(b['input_ids']) + [0] * (m - len(b['input_ids'])) for b in batch]
    return {'input_ids': torch.tensor(ids), 'labels': torch.tensor(lab), 'attention_mask': torch.tensor(att)}

def train(ds, name, epochs, val=None):
    run_dir = f'{OUT}/ckpt_{name}'
    ev = val is not None and len(val) > 0
    steps = math.ceil(len(ds) / (BATCH * GRAD_ACC)) * epochs
    kw = dict(output_dir=run_dir, per_device_train_batch_size=BATCH, gradient_accumulation_steps=GRAD_ACC,
        num_train_epochs=epochs, learning_rate=LR, lr_scheduler_type='cosine',
        warmup_steps=max(1, round(0.05 * steps)),          # 5% warm-up, as a step count (newer transformers dropped warmup_ratio)
        bf16=BF16, fp16=not BF16,
        logging_steps=5, save_strategy='epoch', save_total_limit=epochs, seed=SEED, report_to='none',
        eval_strategy='epoch' if ev else 'no', per_device_eval_batch_size=BATCH,
        load_best_model_at_end=ev, metric_for_best_model='eval_loss' if ev else None, greater_is_better=False if ev else None,
        remove_unused_columns=False, optim='adamw_torch')
    known = set(inspect.signature(TrainingArguments.__init__).parameters)
    if 'eval_strategy' not in known and 'evaluation_strategy' in known:   # older transformers
        kw['evaluation_strategy'] = kw.pop('eval_strategy')
    missing = [k for k in kw if k not in known]
    assert not missing, f'this transformers version does not accept {missing}; send this line to Claude'
    args = TrainingArguments(**kw)
    FastLanguageModel.for_training(model)
    tr = Trainer(model=model, args=args, train_dataset=ds, eval_dataset=val if ev else None, data_collator=collate)
    last = get_last_checkpoint(run_dir) if os.path.isdir(run_dir) else None
    tr.train(resume_from_checkpoint=last)          # resumes after a dropped session
    hist = [h for h in tr.state.log_history if 'eval_loss' in h or 'loss' in h]
    json.dump(hist, open(f'{OUT}/loss_{name}.json', 'w'), indent=1)
    if ev:
        print('validation loss by epoch:', [round(h['eval_loss'], 4) for h in hist if 'eval_loss' in h],
              '| kept best:', tr.state.best_model_checkpoint)
    model.save_pretrained(f'{OUT}/lora_{name}'); tok.save_pretrained(f'{OUT}/lora_{name}')
    print('saved', f'{OUT}/lora_{name}')

def load_lora(name):
    \"\"\"After a dropped session: put the saved adapter weights back into the model.\"\"\"
    from safetensors.torch import load_file
    from peft import set_peft_model_state_dict
    path = f'{OUT}/lora_{name}/adapter_model.safetensors'
    res = set_peft_model_state_dict(model, load_file(path))
    print('loaded', path, '| unexpected keys:', len(getattr(res, 'unexpected_keys', []) or []))
""")
code("""
# 5. Optional stage 1: read the author's raw books (absorb the voice). Skipped if RAW_FILE is missing.
if os.path.exists(RAW_FILE) and not os.path.exists(f'{OUT}/lora_raw'):
    ids = tok(open(RAW_FILE, encoding='utf-8').read())['input_ids']
    step = MAX_SEQ - 1
    rows = [{'input_ids': ids[i:i+step] + [tok.eos_token_id], 'labels': ids[i:i+step] + [tok.eos_token_id]}
            for i in range(0, len(ids) - 256, step)]
    print(len(rows), 'raw chunks of', MAX_SEQ, 'tokens')
    train(Dataset.from_list(rows), 'raw', EPOCHS_RAW)
elif os.path.exists(f'{OUT}/lora_raw') and not os.path.exists(f'{OUT}/lora_gen') and not os.path.exists(f'{OUT}/lora_pairs'):
    load_lora('raw')                               # stage 1 done earlier; stage 2 continues from it
else:
    print('stage 1 skipped (no raw file, or already done)')
""")
code("""
# 5b. Stage 1b: follow the card, on other authors' pairs (not the author, not the comparison authors). Skipped if GEN_FILE is missing.
def pair_rows(path):
    rows, dropped = [], 0
    for l in open(path):
        if not l.strip(): continue
        p = json.loads(l)
        a = tok(PROMPT.format(card=p['input']))['input_ids']
        b = tok(p['output'] + EOS, add_special_tokens=False)['input_ids']
        if len(a) + len(b) > MAX_SEQ:
            dropped += 1; continue
        rows.append({'input_ids': a + b, 'labels': [-100] * len(a) + b})
    print(path.split('/')[-1], len(rows), 'pairs,', dropped, 'dropped for length')
    return rows
if os.path.exists(GEN_FILE) and not os.path.exists(f'{OUT}/lora_gen'):
    train(Dataset.from_list(pair_rows(GEN_FILE)), 'gen', EPOCHS_GEN)
elif os.path.exists(f'{OUT}/lora_gen') and not os.path.exists(f'{OUT}/lora_pairs'):
    load_lora('gen')                               # stage 1b done earlier; stage 2 continues from it
else:
    print('stage 1b skipped (no general file, or already done)')
""")
code("""
# 6. Stage 2: card -> passage pairs. Validation loss after each epoch; the best epoch is kept.
rows = pair_rows(TRAIN_FILE)
val_rows = pair_rows(VAL_FILE) if os.path.exists(VAL_FILE) else []
if not os.path.exists(f'{OUT}/lora_pairs'):
    train(Dataset.from_list(rows), 'pairs', EPOCHS_PAIR, Dataset.from_list(val_rows) if val_rows else None)
else:
    load_lora('pairs')                             # trained in an earlier session
""")
code("""
# 7. The trained model writes from the same held-out cards.
tuned_out = write(cards, 'tuned', drafts=DRAFTS)
print(tuned_out[0]['text'][:1500])
""")
code("""
# 8. Merge and quantize for the RTX 4070 Ti Super (16 GB). Builds llama.cpp the first time (several minutes).
model.save_pretrained_gguf(f'{OUT}/gguf', tok, quantization_method=QUANT)
!ls -la "{OUT}/gguf"
""")
nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"provenance": []},
      "kernelspec": {"display_name": "Python 3", "name": "python3"}, "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 0}
if KAGGLE:    # same cells, three changes: where files live, a 16 GB path for the 14B model, no GGUF step
    def swap(old, new):
        hit = [c for c in cells if old in c["source"]]
        assert len(hit) == 1, old
        hit[0]["source"] = hit[0]["source"].replace(old, new)
    swap("from google.colab import drive\ndrive.mount('/content/drive')\n", "")
    swap("DRIVE_DIR   = '/content/drive/MyDrive/author-memory'      # folder you uploaded the data to",
         "DRIVE_DIR   = '/kaggle/working'                           # outputs; the data set is mounted read-only below")
    for f in ("train_pairs.jsonl", "val_pairs.jsonl", "heldout_cards.jsonl", "raw_author.txt", "general_pairs.jsonl"):
        swap("f'{DRIVE_DIR}@SUB@/" + f + "'", "'/kaggle/input/" + KAGGLE + "/" + f + "'")
    swap("else:\n    raise SystemExit(f'GPU {GPU} has only",
         "elif _gb >= 14:      # Kaggle T4 or P100 (16 GB): 14B in 4-bit with a shorter window. NOT yet proven: watch for out-of-memory\n"
         "    FOUR_BIT, BATCH, GRAD_ACC, MAX_SEQ = True, 1, 8, min(MAX_SEQ, 3072)\n"
         "    print(f'{GPU} has {_gb:.0f} GB: 4-bit (QLoRA), batch 1 x 8, MAX_SEQ {MAX_SEQ}')\n"
         "else:\n    raise SystemExit(f'GPU {GPU} has only")
    cells[:] = [c for c in cells if "save_pretrained_gguf" not in c["source"]]   # /kaggle/working holds 20 GB only
for c in cells:
    c["source"] = c["source"].replace("@RUN@", RUN_NAME).replace("@SUB@", DATA_SUB)
json.dump(nb, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
