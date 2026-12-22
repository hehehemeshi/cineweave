"""Fill a role brief template for one world and chapter. Prints the brief."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from authormem.loader import load_world, scenes  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("brief"); ap.add_argument("--world", required=True); ap.add_argument("--chapter", type=int, required=True)
ap.add_argument("--run", required=True); ap.add_argument("--prose", default="")
a = ap.parse_args()
w = load_world(a.world)
ch = next(c for c in w["journey"]["chapters"] if c["n"] == a.chapter)
ids = ch["scenes"]
stages = sorted({f"{a.world}/journey/stage-{st['n']:02d}.json" for st, sc in scenes(w) if sc["id"] in ids})
silent = [c["id"] for c in w["characters"] if c.get("speaks") is False]
lang = {"en": "English", "vi": "Vietnamese"}[w["canon"].get("meta", {}).get("lang", "en")]
out = Path(a.brief).read_text(encoding="utf-8")
for k, v in {"WORLD": a.world, "CHAPTER": str(a.chapter), "SCENES": ", ".join(ids), "RUN": a.run,
             "PROSE": a.prose, "STAGE_FILES": ", ".join(stages), "SILENT": ", ".join(silent) or "(none)",
             "LANG": lang}.items():
    out = out.replace("{" + k + "}", v)
left = [x for x in ("{WORLD}", "{CHAPTER}", "{RUN}") if x in out]
if left:
    sys.exit(f"chưa điền: {left}")
print(out)
