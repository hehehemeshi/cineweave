"""Story memory for an author-style writer. Standard library only.

One module per responsibility:
  base    constants and errors
  loader  read a world from its small files; list its parts
  state   replay the journey into state tables
  checks  hard and soft checks
  card    cut and render a scene card
  draft   cheap checks on a written scene
  report  state tables for a human reader
  cli     command line
  craft   where a world is thin as a story, against the choices in authors/craft/
  genre   pick the world's genre pack (packs/wuxia.py, packs/medieval.py, packs/faery.py) from meta.genre
"""
from .base import *      # noqa: F401,F403
from .genre import *     # noqa: F401,F403
from .loader import *    # noqa: F401,F403
from .state import *     # noqa: F401,F403
from .checks import *    # noqa: F401,F403
from .card import *      # noqa: F401,F403
from .draft import *     # noqa: F401,F403
from .report import *    # noqa: F401,F403
