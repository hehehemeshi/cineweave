"""Tên cũ, giữ để notebook và lệnh cũ còn chạy. Mã thật: cineweave.production.videoscript."""
import sys

from cineweave.production import videoscript as _m

sys.modules[__name__] = _m
