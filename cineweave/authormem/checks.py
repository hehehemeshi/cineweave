"""Tên cũ, giữ để notebook và lệnh cũ còn chạy. Mã thật: cineweave.checks.checks."""
import sys

from cineweave.checks import checks as _m

sys.modules[__name__] = _m
