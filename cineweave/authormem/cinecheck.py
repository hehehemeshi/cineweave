"""Tên cũ, giữ để notebook và lệnh cũ còn chạy. Mã thật: cineweave.checks.cinecheck."""
import sys

from cineweave.checks import cinecheck as _m

sys.modules[__name__] = _m
