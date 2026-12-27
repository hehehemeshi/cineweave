"""Tên cũ, giữ để lệnh và cấu hình cũ còn chạy. Mã thật: cineweave.observability.push_full_logs."""
import sys
from pathlib import Path

_src = str(Path(__file__).resolve().parents[2] / "src")
if _src not in sys.path:
    sys.path.insert(0, _src)

if __name__ == "__main__":
    import runpy
    runpy.run_module("cineweave.observability.push_full_logs", run_name="__main__")
else:
    import importlib
    sys.modules[__name__] = importlib.import_module("cineweave.observability.push_full_logs")
