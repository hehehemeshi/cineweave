"""Đường dẫn dữ liệu của phần hoạt hình. Mã không tự suy từ __file__ hay thư mục đang đứng."""
import os

from cineweave.core.paths import DATA_ROOT, REPO

LEARN = DATA_ROOT / "learn"                 # ghi chú, bộ nhớ, mẫu đã giao
CAST = LEARN / "memory" / "cast"            # hồ sơ nhân vật, trang phục, biểu cảm, bối cảnh, đạo cụ
OUT = LEARN / "studio" / "out"              # khung hình và video dựng ra (không commit)
FILMS = REPO / "films"                      # mỗi phim một tệp


def out(name=""):
    """Đường dẫn tuyệt đối tới một tệp kết quả; tạo thư mục cha nếu chưa có."""
    p = OUT / name
    os.makedirs(p.parent if name else p, exist_ok=True)
    return str(p)
