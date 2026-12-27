"""Tên cũ, giữ để notebook và lệnh cũ còn chạy. Mã thật: cineweave.reporting.report_html."""
import sys

from cineweave.reporting import report_html as _m

sys.modules[__name__] = _m
