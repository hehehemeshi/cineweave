"""Runs a job on Kaggle's free GPU T4 x2 and brings the result back. Needs `pip install kagglesdk` and a Kaggle token, which the caller's environment supplies.
  python colab/kaggle.py push <name> <commit> voice | draw '<json>' | both '<json>' | own '<json>' | lines '<json>'   start (a private notebook)
  python colab/kaggle.py state <name>
  python colab/kaggle.py log <name>
  python colab/kaggle.py pull <name> <folder>
  python colab/kaggle.py fetch <name> <folder> [version]   the same result out of the owner's private dataset (STORE), where every run also lays it
  python colab/kaggle.py carry <name> <run> [<run> ...]    a small CPU notebook lays the results of earlier runs into that dataset
  python colab/kaggle.py stop <name>
Kaggle may refuse the listing of a run's output for hours on end (429 whatever the pause, 2026-12-25); the dataset still comes down then. The owner agreed to this store."""
import json, os, sys, urllib.request
from pathlib import Path

from kagglesdk import KaggleClient
from kagglesdk.kernels.types import kernels_api_service as K
from kagglesdk.kernels.types.kernels_enums import KernelsListViewType

REPO = "https://github.com/hehehemeshi/cineweave.git"
STORE = "cineweave-carry"  # the owner's private dataset; every upload is a new version that holds one folder for each run laid in it


def keep(store, note):
    """lines for a notebook: what lies under /tmp/up goes into the private dataset (in a notebook kagglehub is signed in as its owner)"""
    return f'''if os.path.isdir('/tmp/up') and os.listdir('/tmp/up'):
    try:
        import kagglehub
        kagglehub.dataset_upload({store!r}, '/tmp/up', version_notes={note!r})
        try:
            from kagglehub.clients import build_kaggle_client
            from kagglesdk.datasets.types.dataset_api_service import ApiGetDatasetRequest
            q = ApiGetDatasetRequest(); q.owner_slug, q.dataset_slug = {store!r}.split('/')
            with build_kaggle_client() as c: v = c.datasets.dataset_api_client.get_dataset(q).current_version_number
        except Exception as e: v = 'unknown ' + repr(e)[:80]
        print('STORED', {note!r}, sorted(os.listdir('/tmp/up')), 'the dataset stood at version', v, 'just after', flush=True)
    except Exception:
        import traceback; traceback.print_exc(); print('NOT STORED', flush=True)
'''


def main(what, name, *rest):
    with KaggleClient(api_token=os.environ.get("KAGGLE_API_TOKEN", "proxy-injected")) as k:
        api = k.kernels.kernels_api_client
        user = os.environ.get("KAGGLE_USER")  # saves a call: Kaggle refuses callers who ask too often
        if not user:
            r = K.ApiListKernelsRequest(); r.group = KernelsListViewType.PROFILE; r.page_size = 1
            user = api.list_kernels(r).kernels[0].ref.split("/")[0]
        slug = "cineweave-" + name

        def ask(R):
            r = R(); r.user_name = user; r.kernel_slug = slug
            return r
        if what == "push":
            commit, *job = rest
            r = K.ApiSaveKernelRequest(); r.slug = f"{user}/{slug}"; r.new_title = slug; r.language = "python"; r.kernel_type = "script"; r.is_private = True
            r.enable_gpu = True; r.enable_internet = True; r.machine_shape = "NvidiaTeslaT4"; r.kernel_execution_type = K.KernelExecutionType.SAVE_AND_RUN_ALL; r.session_timeout_seconds = 9 * 3600
            r.text = f"""import os, shutil, subprocess, sys
print(subprocess.run('nvidia-smi -L; free -g | head -2; df -h /tmp /kaggle/working; nvcc --version | tail -2; g++ --version | head -1', shell=True, capture_output=True, text=True).stdout, flush=True)
subprocess.run(['git', 'clone', '-q', '--filter=blob:none', '--no-checkout', {REPO!r}, '/tmp/cw'], check=True)
subprocess.run(['git', '-C', '/tmp/cw', 'checkout', '-q', {commit!r}], check=True)
code = subprocess.run([sys.executable, '-u', '/tmp/cw/cineweave/colab/kaggle_job.py', *{job!r}]).returncode
if os.path.isdir('/kaggle/working/out') and os.listdir('/kaggle/working/out'): shutil.copytree('/kaggle/working/out', '/tmp/up/' + {name!r})
{keep(f"{user}/{STORE}", name)}sys.exit(code)
"""
            if job[0] in ("own", "lines"): r.dataset_data_sources = [f"{user}/cineweave-drama-cli"]  # the reading program, built once
            a = api.save_kernel(r); print(a.url, "version", a.version_number, a.error or "")
        elif what == "state":
            a = api.get_kernel_session_status(ask(K.ApiGetKernelSessionStatusRequest)); print(a.status, a.failure_message or "")
        elif what == "log":
            import re  # the log stream; the output listing is allowed far less often
            t = api.get_kernel_session_logs_stream(ask(K.ApiGetKernelSessionLogsStreamRequest)).text
            print("".join(json.loads(f'"{x}"') for x in re.findall(r'"data":"((?:[^"\\]|\\.)*)"', t)))
        elif what == "pull":
            import base64, re
            to = Path(rest[0]); to.mkdir(parents=True, exist_ok=True)
            try:
                for f in api.list_kernel_session_output(ask(K.ApiListKernelSessionOutputRequest)).files:
                    n = Path(f.file_name).name; (to / n).write_bytes(urllib.request.urlopen(f.url).read()); print(n)
            except Exception as e:  # refused when asked too often: the job also wrote its results into the log
                print("from the log, as the files were refused:", repr(e)[:80]); got = {}
                text = api.get_kernel_session_logs_stream(ask(K.ApiGetKernelSessionLogsStreamRequest)).text.replace("\\u003c", "<").replace("\\u003e", ">")  # as Kaggle writes < and >
                for n, i, t in re.findall(r"FILE<([\w.]+)\|(\d+)\|([A-Za-z0-9+/=]+)>END", text):
                    got.setdefault(n, {})[int(i)] = t
                for n, p in got.items():
                    (to / n).write_bytes(base64.b64decode("".join(p[i] for i in sorted(p)))); print(n)
        elif what == "fetch":
            import io, zipfile
            from kagglesdk.datasets.types import dataset_api_service as D
            to = Path(rest[0]); to.mkdir(parents=True, exist_ok=True)
            r = D.ApiDownloadDatasetRequest(); r.owner_slug = user; r.dataset_slug = STORE
            if len(rest) > 1: r.dataset_version_number = int(rest[1])
            z = zipfile.ZipFile(io.BytesIO(k.datasets.dataset_api_client.download_dataset(r).content))
            mine = [n for n in z.namelist() if n.split("/")[0] == name and not n.endswith("/")]
            for n in mine: (to / Path(n).name).write_bytes(z.read(n))
            print(len(mine), "files of", name, "| this version holds:", sorted({n.split("/")[0] for n in z.namelist()}))
        elif what == "carry":  # for runs that did not lay their results in the store themselves
            r = K.ApiSaveKernelRequest(); r.slug = f"{user}/{slug}"; r.new_title = slug; r.language = "python"; r.kernel_type = "script"; r.is_private = True
            r.enable_gpu = False; r.enable_internet = True; r.kernel_execution_type = K.KernelExecutionType.SAVE_AND_RUN_ALL; r.session_timeout_seconds = 1800
            r.kernel_data_sources = [f"{user}/cineweave-{x}" for x in rest]
            r.text = f"""import os, shutil
n = 0
for root, dirs, files in os.walk('/kaggle/input'):
    run = next((x for x in {list(rest)!r} if 'cineweave-' + x in root.split('/')), None)
    for f in files:
        if run and f.endswith(('.ogg', '.png', '.jpg')):
            os.makedirs('/tmp/up/' + run, exist_ok=True); shutil.copy(os.path.join(root, f), '/tmp/up/' + run); n += 1
print('copied', n, 'files', flush=True)
{keep(f"{user}/{STORE}", " ".join(rest))}"""
            a = api.save_kernel(r); print(a.url, "version", a.version_number, a.error or "")
        elif what == "stop":
            print("open the notebook on kaggle.com and press Cancel run:", f"https://www.kaggle.com/code/{user}/{slug}")


main(*sys.argv[1:])
