"""Tên cũ. Mã thật: cineweave.learning.crawl."""
import sys

from cineweave.learning import crawl as _m

if __name__ == "__main__":
    _m.main()
else:
    sys.modules[__name__] = _m
