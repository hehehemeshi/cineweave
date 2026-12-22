"""Writes colab/train_dunsany_round2.ipynb: the second training round of the Dunsany writer, data inside.
It is colab/train_unit_g4.ipynb (what Morris v5-unit was trained with) with the Dunsany adapter and data; the first-round
adapter writes the same test cards before training, and the last cell carries the results out.

  AUTHOR=dunsany python3 scripts/sft_units.py assemble    (and eval), then
  python3 colab/make_unit_dunsany.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import bundle_notebook as b  # noqa: E402

FILES = ("train_unit_pairs.jsonl", "val_unit_pairs.jsonl", "eval_cards.jsonl")
MD = """# Dunsany writer, round 2: short units

Teaches the writer to tell exactly the events of a short card and stop at the asked length. Every target is Dunsany's own text.
Needs on Drive: `author-memory/runs/dunsany-qwen3-14b/lora_pairs/` (round 1). The data is in this notebook.
Runtime: A100 (or G4, L4) -> Run all. If the session drops, Run all again. At the end: File -> Save a copy in GitHub.
Output: `runs/dunsany-qwen3-14b-v2-unit/lora_unit/`; round 1 is not changed."""
SWAPS = (("runs/morris-qwen3-14b-v4/lora_pairs", "runs/dunsany-qwen3-14b/lora_pairs"), ("{DRIVE_DIR}/sft-unit'", "{DRIVE_DIR}/sft-unit-dunsany'"),
         ("runs/morris-qwen3-14b-v5-unit", "runs/dunsany-qwen3-14b-v2-unit"))
WRITE = """# 3b. Writing, used before and after training. Saved after every card; a card already written is skipped.
def write(tag, drafts):
    FastLanguageModel.for_inference(model)
    fout, t0 = f'{OUT}/write_{tag}.jsonl', time.time()
    done = {json.loads(l)['id'] for l in open(fout)} if os.path.exists(fout) else set()
    for x in [json.loads(l) for l in open(f'{DATA}/eval_cards.jsonl') if l.strip()]:
        if x['id'] in done: continue
        ids = tok(head(x), return_tensors='pt').to('cuda')
        n0 = ids['input_ids'].shape[1]
        g = model.generate(**ids, max_new_tokens=int(x['length'] * 2.2) + 120, do_sample=True, temperature=0.8, top_p=0.95,
                           repetition_penalty=1.05, eos_token_id=tok.eos_token_id, num_return_sequences=drafts)
        lines = []
        for k in range(drafts):
            stopped = bool((g[k][n0:] == tok.eos_token_id).any())
            text = tok.decode(g[k][n0:], skip_special_tokens=True).split('\\n###')[0].split('### Scene card')[0].strip()
            lines.append(json.dumps({'id': x['id'], 'draft': k, 'eos': stopped, 'text': text}, ensure_ascii=False) + '\\n')
        with open(fout, 'a') as f:
            f.write(''.join(lines))
        print(tag, x['id'], f'{time.time() - t0:.0f}s')
if not os.path.exists(f'{OUT}/lora_unit'):
    write('round1', 3)          # the first-round writer on the same cards: the fair comparison"""


def main():
    nb = json.loads((ROOT / "colab/train_unit_g4.ipynb").read_text(encoding="utf-8"))
    src = ["".join(c["source"]) for c in nb["cells"][1:]]
    assert len(src) == 5 and src[4].startswith("# 5. Write")
    for a, z in SWAPS:
        assert a in src[0], a
        src[0] = src[0].replace(a, z)
    src = [s.replace("v4 val loss", "round 1 val loss").replace("v4 loaded", "round 1 adapter loaded") for s in src]
    data = b.pack(ROOT / "data/sft-unit-dunsany", "sft-unit-dunsany", FILES)
    cells = [data] + src[:3] + [WRITE, src[3], "# 5. The round-2 writer on the same cards.\nwrite('round2', 3)", b.LAST.replace("# 8.", "# 6.")]
    nb["cells"] = [{"cell_type": "markdown", "metadata": {}, "source": MD}] + [b.code(s) for s in cells]
    out = ROOT / "colab/train_dunsany_round2.ipynb"
    out.write_text(json.dumps(nb, ensure_ascii=False), encoding="utf-8")
    print(out, out.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
