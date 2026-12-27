"""Tên cũ. Mã thật: cineweave.animation.film.film. Lệnh cũ `python film.py <phim> <việc>` vẫn chạy."""
import sys

if __name__ == "__main__":
    import runpy
    runpy.run_module("cineweave.animation.film.film", run_name="__main__")
else:
    from cineweave.animation.film import film as _m
    sys.modules[__name__] = _m
