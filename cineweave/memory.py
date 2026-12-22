#!/usr/bin/env python3
"""Entry point. The code lives in the authormem package, one module per responsibility."""
import sys

from authormem import *          # noqa: F401,F403  (so `import memory` still exposes everything)
from authormem.cli import main

if __name__ == "__main__":
    sys.exit(main())
