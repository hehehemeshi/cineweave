"""Nơi duy nhất biết thư mục dữ liệu nằm ở đâu. Mọi mô-đun lấy đường dẫn từ đây, không tự suy từ __file__."""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
# Thư mục chứa worlds/, runs/, data/, scripts/. Đặt CINEWEAVE_HOME để trỏ sang chỗ khác.
DATA_ROOT = Path(os.environ.get("CINEWEAVE_HOME") or REPO / "cineweave")
