"""Tên cũ, giữ để notebook và lệnh cũ còn chạy. Mã thật: cineweave.pipeline.cli."""
import sys

from cineweave.pipeline import cli as _m

sys.modules[__name__] = _m
