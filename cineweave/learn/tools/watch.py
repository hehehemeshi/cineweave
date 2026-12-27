"""Tên cũ. Mã thật: cineweave.learning.watch."""
import sys

from cineweave.learning import watch as _m

if __name__ == "__main__":
    _m.main()
else:
    sys.modules[__name__] = _m
