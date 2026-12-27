"""Tên cũ, giữ để notebook và lệnh cũ còn chạy. Mã thật: cineweave.writing.assemble."""
import sys

from cineweave.writing import assemble as _m

sys.modules[__name__] = _m
