"""Runs a job on Kaggle's free GPU T4 x2 and brings the result back. Needs `pip install kagglesdk` and a Kaggle token, which the caller's environment supplies.
  python colab/kaggle.py push <name> <commit> voice | draw '<json>' | both '<json>' | own '<json>' | lines '<json>'   start (a private notebook)
  python colab/kaggle.py state <name>
  python colab/kaggle.py log <name>
  python colab/kaggle.py pull <name> <folder>
  python colab/kaggle.py stop <name>"""
import json, os, sys, urllib.request
from pathlib import Path

from kagglesdk import KaggleClient
from kagglesdk.kernels.types import kernels_api_service as K
from kagglesdk.kernels.types.kernels_enums import KernelsListViewType

REPO = "https://github.com/hehehemeshi/cineweave.git"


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
            r.text = f"""import subprocess, sys
print(subprocess.run('nvidia-smi -L; free -g | head -2; df -h /tmp /kaggle/working; nvcc --version | tail -2; g++ --version | head -1', shell=True, capture_output=True, text=True).stdout, flush=True)
subprocess.run(['git', 'clone', '-q', '--filter=blob:none', '--no-checkout', {REPO!r}, '/tmp/cw'], check=True)
subprocess.run(['git', '-C', '/tmp/cw', 'checkout', '-q', {commit!r}], check=True)
sys.exit(subprocess.run([sys.executable, '-u', '/tmp/cw/cineweave/colab/kaggle_job.py', *{job!r}]).returncode)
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
        elif what == "stop":
            print("open the notebook on kaggle.com and press Cancel run:", f"https://www.kaggle.com/code/{user}/{slug}")


main(*sys.argv[1:])
