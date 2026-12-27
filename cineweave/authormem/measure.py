"""Tên cũ, giữ để notebook và lệnh cũ còn chạy. Mã thật: cineweave.checks.measure."""
import sys

from cineweave.checks import measure as _m

sys.modules[__name__] = _m
