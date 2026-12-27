"""Old import name, kept as a forwarding layer. The code now lives in the layered package `cineweave`
(src/cineweave: core -> memory -> checks -> writing -> production -> pipeline / reporting).

Story memory for an author-style writer. Standard library only.

One module per responsibility:
  base    constants and errors
  loader  read a world from its small files; list its parts
  state   replay the journey into state tables
  checks  hard and soft checks
  card    cut and render a scene card
  draft   cheap checks on a written scene
  report  state tables for a human reader
  cli     command line
  genre   pick the world's genre pack (packs/wuxia.py, packs/medieval.py) from meta.genre
"""
import sys as _sys
from pathlib import Path as _Path

try:
    import cineweave.core  # noqa: F401
except ImportError:                               # gói chưa được cài (pip install -e .): tự thêm src/ vào đường tìm
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "src"))
    for _k in [k for k in _sys.modules if k == "cineweave" or k.startswith("cineweave.")]:
        del _sys.modules[_k]

from .base import *      # noqa: F401,F403
from .genre import *     # noqa: F401,F403
from .loader import *    # noqa: F401,F403
from .state import *     # noqa: F401,F403
from .checks import *    # noqa: F401,F403
from .card import *      # noqa: F401,F403
from .draft import *     # noqa: F401,F403
from .report import *    # noqa: F401,F403
