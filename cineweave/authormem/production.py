"""Tên cũ, giữ để notebook và lệnh cũ còn chạy. Mã thật: cineweave.production.production."""
import sys

from cineweave.production import production as _m

sys.modules[__name__] = _m
