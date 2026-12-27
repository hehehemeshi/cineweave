"""Tên cũ, giữ để notebook và lệnh cũ còn chạy. Mã thật: cineweave.memory.state."""
import sys

from cineweave.memory import state as _m

sys.modules[__name__] = _m
