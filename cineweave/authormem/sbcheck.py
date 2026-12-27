"""Tên cũ, giữ để notebook và lệnh cũ còn chạy. Mã thật: cineweave.checks.sbcheck."""
import sys

from cineweave.checks import sbcheck as _m

sys.modules[__name__] = _m
