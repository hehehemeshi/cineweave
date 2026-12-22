"""Put the training data inside a Colab notebook, so there is one file to open and nothing to copy to Drive first.

  python3 scripts/bundle_notebook.py colab/train_writer_dunsany_g4.ipynb data/rehearsal-dunsany dunsany OUT.ipynb

A cell is added before the settings cell: it writes the data files to author-memory/<folder>/ on Drive and checks
each sha256. The GGUF step is left out (about 12 GB on Drive; colab/qwen_writer.ipynb needs only the adapter).
OUT holds a copy of the data: build it again whenever the data or the notebook changes. colab/train_dunsany_colab.ipynb
is such a copy, kept in the repo so Colab can open it from GitHub. Standard library only.
"""
import base64
import hashlib
import io
import json
import sys
import zipfile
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


def bundle(notebook, data, folder):
    nb, buf, sha = json.loads(Path(notebook).read_text(encoding="utf-8")), io.BytesIO(), {}
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_LZMA) as z:
        for f in FILES:
            b = (Path(data) / f).read_bytes()
            sha[f] = hashlib.sha256(b).hexdigest()
            z.writestr(f, b)
    src = CELL % (json.dumps(sha), base64.b64encode(buf.getvalue()).decode(), folder)
    cells = [c for c in nb["cells"] if "save_pretrained_gguf" not in "".join(c["source"])]
    at = next(i for i, c in enumerate(cells) if "DRIVE_DIR   =" in "".join(c["source"]))
    cells.insert(at, {"cell_type": "code", "execution_count": None, "metadata": {"cellView": "form"}, "outputs": [],
                      "source": src.splitlines(keepends=True)})
    nb["cells"] = cells
    return nb


if __name__ == "__main__":
    book, data, folder, out = sys.argv[1:]
    Path(out).write_text(json.dumps(bundle(book, data, folder), ensure_ascii=False), encoding="utf-8")
    print(out, Path(out).stat().st_size // 1024, "KB")
