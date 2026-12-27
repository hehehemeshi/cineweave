"""Tên cũ, giữ để notebook và lệnh cũ còn chạy. Mã thật: cineweave.production.cine."""
import sys

from cineweave.production import cine as _m

sys.modules[__name__] = _m
