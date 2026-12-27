"""Tên cũ, giữ để notebook và lệnh cũ còn chạy. Mã thật: cineweave.memory.genre."""
import sys

from cineweave.memory import genre as _m

sys.modules[__name__] = _m
