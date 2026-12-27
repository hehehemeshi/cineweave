"""Tên cũ. Mã thật: cineweave.learning.mem3."""
import sys

from cineweave.learning import mem3 as _m
from cineweave.learning.mem3 import consolidate, gnn, models, retrieve, store  # noqa: F401

for _n in ("consolidate", "gnn", "models", "retrieve", "store"):
    sys.modules[__name__ + "." + _n] = getattr(_m, _n)
sys.modules[__name__] = _m
