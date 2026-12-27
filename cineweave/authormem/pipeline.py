"""Tên cũ, giữ để notebook và lệnh cũ còn chạy. Mã thật: cineweave.pipeline.pipeline."""
import sys

from cineweave.pipeline import pipeline as _m

sys.modules[__name__] = _m
