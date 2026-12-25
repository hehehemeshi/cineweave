"""Chạy một đợt vẽ trên GPU của Kaggle và lấy tranh về, không cần thao tác tay trên trang Kaggle.

    python tools/kaggle_art.py push <file.py>     # file ghép bằng tools/comic_jobs.py --kaggle -> phiên bản mới của kernel, chạy 2xT4
    python tools/kaggle_art.py status             # trạng thái lần chạy mới nhất (RUNNING, COMPLETE, ERROR...)
    python tools/kaggle_art.py fetch <thư mục>    # lần chạy đã xong: đọc nhật ký, ghép lại tranh thành <thư mục>/<tên>.jpg

Biến môi trường: KAGGLE_KERNEL = "<tài khoản>/<tên kernel>" (kernel riêng tư, kiểu script) và KAGGLE_API_TOKEN (khoá API).

Tranh đi theo nhật ký của lần chạy: design/colab/cell.py in từng bản vẽ thành các dòng "IMG|tên|số thứ tự|base64" rồi
"END|tên|độ dài" (JPEG chất lượng 95). Lý do: lệnh liệt kê tệp kết quả của Kaggle (ListKernelSessionOutput) hay trả 429 suốt
nhiều giờ sau khi chạy xong, còn lệnh đọc nhật ký thì không. Bản PNG gốc vẫn nằm trong mục Output của kernel.
Chỉ gọi fetch khi status đã hết RUNNING: fetch tự kiểm tra và không đọc nhật ký của lần chạy đang dở.
"""
import base64
import os
import re
import sys
from pathlib import Path

from kagglesdk import KaggleClient
from kagglesdk.kernels.types.kernels_api_service import (ApiGetKernelSessionLogsStreamRequest, ApiGetKernelSessionStatusRequest,
                                                         ApiSaveKernelRequest)


def client():
    return KaggleClient(api_token=os.environ["KAGGLE_API_TOKEN"]).kernels.kernels_api_client


def kernel():
    user, slug = os.environ["KAGGLE_KERNEL"].split("/")
    return user, slug


def status(api):
    r = ApiGetKernelSessionStatusRequest()
    r.user_name, r.kernel_slug = kernel()
    s = api.get_kernel_session_status(r)
    return str(s.status).split(".")[-1], s.failure_message


def push(api, path):
    user, slug = kernel()
    r = ApiSaveKernelRequest()
    r.slug, r.new_title, r.text = f"{user}/{slug}", slug, Path(path).read_text()
    r.language, r.kernel_type, r.is_private = "python", "script", True
    r.enable_gpu, r.enable_internet, r.machine_shape = True, True, "NvidiaTeslaT4"
    o = api.save_kernel(r)
    print("phiên bản", o.version_number, o.error or "")
    return 1 if o.error else 0


def fetch(api, out):
    st, why = status(api)
    print("trạng thái", st, why or "")
    if st in ("RUNNING", "QUEUED", "NEW"):
        return 2
    r = ApiGetKernelSessionLogsStreamRequest()
    r.user_name, r.kernel_slug = kernel()
    text = api.get_kernel_session_logs_stream(r).content.decode("utf8", "replace")
    parts, done = {}, dict(re.findall(r"END\|([\w-]+)\|(\d+)", text))
    for name, i, data in re.findall(r"IMG\|([\w-]+)\|(\d+)\|([A-Za-z0-9+/=]+)", text):
        parts.setdefault(name, {})[int(i)] = data
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "log.txt").write_text("\n".join(re.findall(r'"data":"(\[ *\d+s\][^"]*)', text)).replace("\\n", ""))
    ok = []
    for name, p in parts.items():
        s = "".join(p[k] for k in sorted(p))
        if name in done and len(s) == int(done[name]) and sorted(p) == list(range(len(p))):
            (out / f"{name}.jpg").write_bytes(base64.b64decode(s))
            ok.append(name)
        else:
            print("  thiếu dòng:", name, len(s), "/", done.get(name))
    print(len(ok), "bản vẽ:", " ".join(ok))
    return 0 if ok and len(ok) == len(parts) else 1


if __name__ == "__main__":
    cmd, api = sys.argv[1], client()
    if cmd == "status":
        print(*status(api))
    else:
        sys.exit({"push": push, "fetch": fetch}[cmd](api, sys.argv[2]))
