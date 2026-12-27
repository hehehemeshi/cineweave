"""Tên cũ, giữ để notebook và lệnh cũ còn chạy. Mã thật: cineweave.reporting.report."""
import sys

from cineweave.reporting import report as _m

sys.modules[__name__] = _m
