"""Tên cũ, giữ để notebook và lệnh cũ còn chạy. Mã thật: cineweave.memory.loader."""
import sys

from cineweave.memory import loader as _m

sys.modules[__name__] = _m
