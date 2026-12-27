"""Tên cũ, giữ để notebook và lệnh cũ còn chạy. Mã thật: cineweave.core.base."""
import sys

from cineweave.core import base as _m

sys.modules[__name__] = _m
