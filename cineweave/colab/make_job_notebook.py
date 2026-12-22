"""Writes colab/write_<world>_<job>.ipynb: colab/qwen_writer.ipynb for ONE writing job, with the job inside and the
drafts carried out in the last cell's output (so nothing is uploaded or downloaded by hand).

  python3 colab/make_job_notebook.py unpaid-loaf write1
  ... run on Colab, File > Save a copy in GitHub, then:
  python3 scripts/bundle_notebook.py unpack <saved notebook> runs/pipe-unpaid-loaf
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import bundle_notebook as b  # noqa: E402

PACK = """# 5. The drafts, packed into this cell's output.
import base64, zlib
_f = f'{JOB_DIR}/%s_out.jsonl'
_r = {os.path.basename(_f): open(_f, encoding='utf-8').read()}
print('drafts:', _r[os.path.basename(_f)].count('\\n'), 'of', sum(json.loads(l)['n'] for l in open(f'{JOB_DIR}/%s_in.jsonl')))
print('RESULTS<' + base64.b64encode(zlib.compress(json.dumps(_r).encode(), 9)).decode() + '>END')
print('DONE. Now: File > Save a copy in GitHub')"""


def swap(s, a, z):
    assert s.count(a) >= 1, a
    return s.replace(a, z)


def main(world, job):
    run = ROOT / "runs" / f"pipe-{world}"
    src = run / f"{job}_in.jsonl"
    items = [json.loads(l) for l in src.read_text(encoding="utf-8").splitlines() if l.strip()]
    lora = {x["lora"] for x in items}
    assert len(lora) == 1, lora
    # the folder is named after the job's content, so drafts of an earlier version of the script are never mixed in
    folder = f"jobs/{world}-{hashlib.sha256(src.read_bytes()).hexdigest()[:8]}"
    nb = json.loads((ROOT / "colab/qwen_writer.ipynb").read_text(encoding="utf-8"))
    cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    assert len(cells) == 4
    cells[0] = swap(cells[0], "RUN = f'{DRIVE_DIR}/runs/morris-qwen3-14b-v4'\nos.makedirs(f'{RUN}/jobs', exist_ok=True)", f"JOB_DIR = f'{{DRIVE_DIR}}/{folder}'\nos.makedirs(JOB_DIR, exist_ok=True)")
    cells[0] = swap(cells[0], "f'{RUN}/jobs/*/*_in.jsonl'", f"f'{{JOB_DIR}}/{job}_in.jsonl'")
    cells[0] = swap(cells[0], "\nassert JOBS, 'nothing to do: upload <job>_in.jsonl to jobs/<world>/ on Drive'", "\nif not JOBS: print('all drafts are written already: only the last cell matters')")
    # a second Run all after everything is written goes straight to the packing cell
    cells[2] = "if JOBS:\n" + "\n".join("    " + l if l else l for l in cells[2].split("\n"))
    md = (f"# Qwen writes: {world}, {job}\n\n{len(items)} short units, {sum(x['n'] for x in items)} drafts. The job is inside this notebook.\n"
          f"Needs on Drive: `author-memory/{lora.pop()}/`.\nRuntime: L4, A100, G4 or T4 -> Run all. If the session drops, Run all again: "
          "it goes on from the last unit.\nAt the end (`DONE`): File -> Save a copy in GitHub, then Runtime -> Disconnect and delete runtime.")
    out = ROOT / "colab" / f"write_{world.replace('-', '_')}_{job}.ipynb"
    code = [b.pack(run, folder, (f"{job}_in.jsonl",)).replace("the training data", "the writing job")] + cells + [PACK % (job, job)]
    nb["cells"] = [{"cell_type": "markdown", "metadata": {}, "source": md}] + [b.code(s) for s in code]
    out.write_text(json.dumps(nb, ensure_ascii=False), encoding="utf-8")
    print(out.relative_to(ROOT), len(items), "units", sum(x["n"] for x in items), "drafts")


if __name__ == "__main__":
    main(*sys.argv[1:3])
