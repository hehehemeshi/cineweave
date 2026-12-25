"""Chạy một đợt vẽ trên GPU của Kaggle và lấy tranh về, không cần thao tác tay trên trang Kaggle.

    python tools/kaggle_art.py push <file.py>          # file ghép bằng tools/comic_jobs.py --kaggle -> phiên bản mới của kernel, chạy 2xT4
    python tools/kaggle_art.py status [số]             # trạng thái của một phiên bản (RUNNING, COMPLETE, ERROR...); bỏ số = bản mới nhất
    python tools/kaggle_art.py fetch <thư mục> [số]    # lần chạy đã xong: đọc nhật ký, ghép lại tranh thành <thư mục>/<tên>.jpg
    python tools/kaggle_art.py peek <thư mục> [số]     # lần chạy còn đang chạy: nghe nhật ký một lúc, lấy các bản vẽ đã xong
    python tools/kaggle_art.py quota                   # quỹ giờ GPU trong tuần của tài khoản: đã dùng, còn lại, lúc cấp lại

Mỗi lần push là một phiên bản mới và một lần chạy riêng; hai phiên bản chạy song song được (Kaggle cho mỗi tài khoản hai
phiên GPU cùng lúc), khi đó phải nêu số phiên bản lúc hỏi trạng thái và lúc lấy tranh.
Trước khi push nên xem quota: quỹ giờ GPU dùng chung cho mọi notebook của tài khoản (một đợt 17 bản vẽ chạy chừng 2 giờ 20
phút), cấp lại vào 0 giờ UTC thứ bảy. Phiên đang chạy lúc quỹ cạn thì vẫn chạy tiếp, còn push mới thì phải đợi quỹ. Gọi dày
quá (vài lần trong mười phút) thì Kaggle trả 429 cho cả status lẫn peek một lúc: giãn ra rồi gọi lại, lần chạy không sao cả.

Biến môi trường: KAGGLE_KERNEL = "<tài khoản>/<tên kernel>" (kernel riêng tư, kiểu script) và KAGGLE_API_TOKEN (khoá API).

Tranh đi theo nhật ký của lần chạy: design/colab/cell.py in từng bản vẽ thành các dòng "IMG|tên|số thứ tự|base64" rồi
"END|tên|độ dài" (JPEG chất lượng 95). Lý do: lệnh liệt kê tệp kết quả của Kaggle (ListKernelSessionOutput) hay trả 429 suốt
nhiều giờ sau khi chạy xong, còn lệnh đọc nhật ký thì không. Bản PNG gốc vẫn nằm trong mục Output của kernel.
fetch chỉ đọc nhật ký của lần chạy đã xong (lúc ấy Kaggle trả cả tệp nhật ký). Lần chạy còn dở thì Kaggle phát nhật ký
thành dòng sự kiện và giữ kết nối tới khi chạy xong, nên một lệnh đọc thường sẽ treo: peek đọc kiểu nghe dòng, hết thời
gian thì ngắt, rồi ghép những bản vẽ đã nhận đủ dòng.
"""
import base64
import os
import re
import sys
import time
from pathlib import Path

from kagglesdk import KaggleClient
from kagglesdk.kernels.types.kernels_api_service import (ApiGetAcceleratorQuotaStatisticsRequest, ApiGetKernelSessionLogsStreamRequest,
                                                         ApiGetKernelSessionStatusRequest, ApiSaveKernelRequest)
from requests.exceptions import HTTPError


def client():
    return KaggleClient(api_token=os.environ["KAGGLE_API_TOKEN"]).kernels.kernels_api_client


def kernel():
    user, slug = os.environ["KAGGLE_KERNEL"].split("/")
    return user, slug


def status(api, version=None):
    r = ApiGetKernelSessionStatusRequest()
    r.user_name, r.kernel_slug = kernel()
    if version:
        r.version_label = f"v{version}"
    s = api.get_kernel_session_status(r)
    return str(s.status).split(".")[-1], s.failure_message


def quota(api):
    o = api.get_accelerator_quota_statistics(ApiGetAcceleratorQuotaStatisticsRequest())
    q = o.gpu_quota
    cut = lambda t: "%d giờ %02d phút" % divmod(int(abs(t.total_seconds())) // 60, 60)
    left = q.total_time_allowed - q.time_used
    print("GPU: đã dùng", cut(q.time_used), "trên", cut(q.total_time_allowed), "| còn" if left.total_seconds() >= 0 else "| đã vượt", cut(left),
          "| các phiên đang chạy còn được chạy tối đa", cut(q.time_reserved), "| cấp lại lúc", o.quota_refresh_time, "UTC")
    return 0


def push(api, path):
    user, slug = kernel()
    r = ApiSaveKernelRequest()
    r.slug, r.new_title, r.text = f"{user}/{slug}", slug, Path(path).read_text()
    r.language, r.kernel_type, r.is_private = "python", "script", True
    r.enable_gpu, r.enable_internet, r.machine_shape = True, True, "NvidiaTeslaT4"
    o = api.save_kernel(r)
    print("phiên bản", o.version_number, o.error or "")
    return 1 if o.error else 0


def unpack(text, out):
    """Ghép các bản vẽ nằm trong nhật ký text thành <out>/<tên>.jpg; ghi phần chữ của nhật ký vào <out>/log.txt."""
    text = text.replace("\\/", "/")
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


def logs_request(version=None):
    r = ApiGetKernelSessionLogsStreamRequest()
    r.user_name, r.kernel_slug = kernel()
    if version:
        r.version_label = f"v{version}"
    return r


def fetch(api, out, version=None):
    st, why = status(api, version)
    print("trạng thái", st, why or "")
    if st in ("RUNNING", "QUEUED", "NEW"):
        return 2
    return unpack(api.get_kernel_session_logs_stream(logs_request(version)).content.decode("utf8", "replace"), out)


def peek(api, out, version=None, seconds=75, idle=25):
    """Nghe nhật ký của lần chạy đang dở tối đa seconds giây (hoặc tới khi im idle giây), rồi ghép các bản vẽ đã nhận đủ."""
    c = api._client
    c._init_session()
    req = c._prepare_request("kernels.KernelsApiService", "GetKernelSessionLogsStream", logs_request(version))
    opts = c._session.merge_environment_settings(req.url, {}, None, None, None)
    resp = c._session.send(req, stream=True, timeout=(20, idle), **{k: v for k, v in opts.items() if k != "stream"})
    print("HTTP", resp.status_code, resp.headers.get("Content-Type"))
    resp.raise_for_status()
    got, t0 = [], time.time()
    try:
        for chunk in resp.iter_content(1 << 16):
            got.append(chunk)
            if time.time() - t0 > seconds:
                break
    except Exception as e:                                 # im quá idle giây, hoặc máy chủ ngắt: lấy phần đã nhận
        print("ngắt:", type(e).__name__)
    resp.close()
    text = b"".join(got).decode("utf8", "replace")
    print(f"nhận {len(text) / 1e6:.2f} MB trong {time.time() - t0:.0f} giây")
    code = unpack(text, out)
    (Path(out) / "stream.txt").write_text(re.sub(r"[A-Za-z0-9+/=]{200,}", "<...>", text))     # dòng sự kiện, bỏ phần ảnh
    return code


if __name__ == "__main__":
    cmd, api = sys.argv[1], client()
    try:
        if cmd == "status":
            print(*status(api, *sys.argv[2:3]))
        else:
            sys.exit({"push": push, "fetch": fetch, "peek": peek, "quota": quota}[cmd](api, *sys.argv[2:4]))
    except HTTPError as e:                                 # 404: kernel hoặc số phiên bản không có; 429: Kaggle bắt chờ
        print("Kaggle trả lỗi", e.response.status_code, "chờ " + e.response.headers["Retry-After"] + " giây" if "Retry-After" in e.response.headers else "",
              "(không có kernel hay phiên bản ấy)" if e.response.status_code == 404 else "")
        sys.exit(3)
