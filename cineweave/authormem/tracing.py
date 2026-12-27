"""Tên cũ, giữ để notebook và lệnh cũ còn chạy. Mã thật: cineweave.core.tracing."""
import sys

from cineweave.core import tracing as _m

sys.modules[__name__] = _m
