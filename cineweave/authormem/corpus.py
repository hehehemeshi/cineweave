"""Tên cũ, giữ để notebook và lệnh cũ còn chạy. Mã thật: cineweave.memory.corpus."""
import sys

from cineweave.memory import corpus as _m

sys.modules[__name__] = _m
