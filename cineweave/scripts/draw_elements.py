"""Draw loose elements to start a new tale from, one per group. Same seed, same draw.
  python3 scripts/draw_elements.py dunsany --seed 3
  python3 scripts/draw_elements.py dunsany --seed 3 --only far_law price love yule"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from authormem import authors  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("author")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    for name, option in authors.draw(a.author, a.seed, a.only):
        print(f"- {name}: {option}")
