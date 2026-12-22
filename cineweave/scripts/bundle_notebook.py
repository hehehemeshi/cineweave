"""Put the training data inside a Colab notebook, so there is one file to open and nothing to copy to Drive first.

  python3 scripts/bundle_notebook.py colab/train_writer_dunsany_g4.ipynb data/rehearsal-dunsany dunsany OUT.ipynb

  python3 scripts/bundle_notebook.py unpack FINISHED.ipynb OUT_DIR     (read the results back out of a saved run)

A cell is added before the settings cell: it writes the data files to author-memory/<folder>/ on Drive and checks
each sha256. After each step the readable results are committed to GitHub (see SAVE). The GGUF step is left out (about 12 GB on Drive; colab/qwen_writer.ipynb needs only the adapter).
OUT holds a copy of the data: build it again whenever the data or the notebook changes. colab/train_dunsany_colab.ipynb
is such a copy, kept in the repo so Colab can open it from GitHub. Standard library only.
"""
import base64
import hashlib
import io
import json
import re
import sys
import zipfile
import zlib
from pathlib import Path

FILES = ("train_pairs.jsonl", "val_pairs.jsonl", "heldout_cards.jsonl", "raw_author.txt", "general_pairs.jsonl")
CELL = '''# 0b. Unpack the training data (carried in this notebook) to Drive.
from google.colab import drive
drive.mount('/content/drive')
import base64, hashlib, io, os, zipfile
SHA = %s
_z = zipfile.ZipFile(io.BytesIO(base64.b64decode(%r)))
_d = '/content/drive/MyDrive/author-memory/%s'
os.makedirs(_d, exist_ok=True)
for _f, _h in SHA.items():
    _b = _z.read(_f)
    assert hashlib.sha256(_b).hexdigest() == _h, _f
    open(f'{_d}/{_f}', 'wb').write(_b)
    print('ok', _f, len(_b) // 1024, 'KB')'''

SAVE = """# 1b. Save the readable results to GitHub after each step. Needs a Colab secret named GITHUB_TOKEN (a fine-grained
# token for this one repository, with Contents: Read and write). Without it training still runs; results stay on Drive.
# Never paste the token into a cell. The adapter is too big for GitHub (100 MB per file), so it stays on Drive.
import glob, urllib.error, urllib.request
GH_REPO, GH_BRANCH, GH_DIR = 'hehehemeshi/cineweave', 'claude/dunsany-dataset', f'cineweave/runs/{RUN_NAME}'
GH_API = f'https://api.github.com/repos/{GH_REPO}/git'
try:
    from google.colab import userdata
    _token = userdata.get('GITHUB_TOKEN')
except Exception as e:
    _token = None
    print('no GITHUB_TOKEN secret:', type(e).__name__)

def _gh(method, path, body=None):
    r = urllib.request.Request(f'{GH_API}/{path}', method=method, data=json.dumps(body).encode() if body else None,
        headers={'Authorization': f'Bearer {_token}', 'Accept': 'application/vnd.github+json', 'User-Agent': 'colab'})
    return json.loads(urllib.request.urlopen(r, timeout=60).read())

def push_results(step):
    # One commit with config, losses and written passages. A failure here never stops the training.
    if not _token:
        return print('not saved to GitHub (no token); results are on Drive')
    files = sorted(f for p in ('config.json', 'loss_*.json', 'write_*.jsonl') for f in glob.glob(f'{OUT}/{p}'))
    who = {'name': 'Colab training run', 'email': 'colab@localhost'}
    for attempt in range(3):
        try:
            head = _gh('GET', f'ref/heads/{GH_BRANCH}')['object']['sha']
            base = _gh('GET', f'commits/{head}')['tree']['sha']
            tree = _gh('POST', 'trees', {'base_tree': base, 'tree': [{'path': f'{GH_DIR}/{os.path.basename(f)}',
                'mode': '100644', 'type': 'blob', 'content': open(f, encoding='utf-8').read()} for f in files]})['sha']
            if tree == base:
                return print('GitHub already up to date')
            new = _gh('POST', 'commits', {'message': f'{RUN_NAME}: {step}', 'tree': tree, 'parents': [head],
                                          'author': who, 'committer': who})['sha']
            _gh('PATCH', f'refs/heads/{GH_BRANCH}', {'sha': new, 'force': False})
            return print('saved to GitHub:', new[:8], f'({len(files)} files)')
        except urllib.error.HTTPError as e:
            why = f'HTTP {e.code}'
            if e.code in (401, 403, 404):
                break                                  # wrong token or no write access: trying again will not help
        except Exception as e:
            why = type(e).__name__
        time.sleep(3)
    print(f'NOT saved to GitHub ({why}); results are safe on Drive. 401/403/404 = check the token and its Contents permission')

push_results('run started')"""
LAST = """# 8. Results packed into this cell's output, so that File > Save a copy in GitHub carries them (no token needed).
import base64, glob, json, zlib
_r = {os.path.basename(f): open(f, encoding='utf-8').read()
      for p in ('config.json', 'loss_*.json', 'write_*.jsonl') for f in sorted(glob.glob(f'{OUT}/{p}'))}
print('files:', ', '.join(_r))
print('RESULTS<' + base64.b64encode(zlib.compress(json.dumps(_r).encode(), 9)).decode() + '>END')
print('DONE. Now: File > Save a copy in GitHub')"""
STEPS = (("# 4. Baseline", "baseline passages before training"), ("# 5. Optional stage 1", "read the raw books"),
         ("# 5b. Stage 1b", "learned to follow the card"), ("# 6. Stage 2", "trained on the author's pairs"),
         ("# 7. The trained model", "passages after training"))


def code(src):
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": src.splitlines(keepends=True)}


def pack(data, folder, files=FILES):
    """The source of a cell that writes these files to author-memory/<folder>/ on Drive."""
    buf, sha = io.BytesIO(), {}
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_LZMA) as z:
        for f in files:
            b = (Path(data) / f).read_bytes()
            sha[f] = hashlib.sha256(b).hexdigest()
            z.writestr(f, b)
    return CELL % (json.dumps(sha), base64.b64encode(buf.getvalue()).decode(), folder)


def bundle(notebook, data, folder):
    nb = json.loads(Path(notebook).read_text(encoding="utf-8"))
    src = pack(data, folder)
    cells = [c for c in nb["cells"] if "save_pretrained_gguf" not in "".join(c["source"])]
    at = next(i for i, c in enumerate(cells) if "DRIVE_DIR   =" in "".join(c["source"]))
    cells.insert(at, {"cell_type": "code", "execution_count": None, "metadata": {"cellView": "form"}, "outputs": [],
                      "source": src.splitlines(keepends=True)})
    for mark, step in STEPS:
        hit = [c for c in cells if "".join(c["source"]).startswith(mark)]
        assert len(hit) == 1, (mark, len(hit))
        hit[0]["source"] = "".join(hit[0]["source"]) + f"\npush_results({step!r})"
    cells.insert(at + 2, code(SAVE))
    cells.append(code(LAST))
    nb["cells"] = cells
    return nb


def unpack(notebook, out):
    """Write the results held in a finished notebook's last output to files."""
    nb = json.loads(Path(notebook).read_text(encoding="utf-8"))
    text = "".join("".join(o.get("text", "")) for c in nb["cells"] for o in c.get("outputs", []))
    packed = re.search(r"RESULTS<([A-Za-z0-9+/=]+)>END", text)
    if not packed:
        sys.exit("no results in this notebook's outputs: was it saved after the last cell ran?")
    Path(out).mkdir(parents=True, exist_ok=True)
    for name, body in json.loads(zlib.decompress(base64.b64decode(packed[1]))).items():
        (Path(out) / Path(name).name).write_text(body, encoding="utf-8")
        print(name, len(body))


if __name__ == "__main__":
    if sys.argv[1] == "unpack":
        unpack(*sys.argv[2:])
        sys.exit()
    book, data, folder, out = sys.argv[1:]
    Path(out).write_text(json.dumps(bundle(book, data, folder), ensure_ascii=False), encoding="utf-8")
    print(out, Path(out).stat().st_size // 1024, "KB")
