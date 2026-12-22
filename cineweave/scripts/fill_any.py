"""Replace {KEY} placeholders in a brief: python3 scripts/fill_any.py BRIEF KEY=VALUE ... (prints)."""
import sys
from pathlib import Path
out = Path(sys.argv[1]).read_text(encoding="utf-8")
for kv in sys.argv[2:]:
    k, _, v = kv.partition("=")
    out = out.replace("{" + k + "}", v)
print(out)
