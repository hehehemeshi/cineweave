"""Tên cũ. Mã thật: cineweave.memory.packs."""
import sys

from cineweave.memory import packs as _m
from cineweave.memory.packs import medieval, wuxia  # noqa: F401

sys.modules[__name__] = _m
