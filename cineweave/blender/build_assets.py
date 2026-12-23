"""Dựng thư viện asset từ elements.json -> library/<id>.blend (+ ảnh xem trước library/preview/<id>.png).

    python build_assets.py            # dựng tất cả
    python build_assets.py ermyn-1    # dựng lại một asset

Chạy bằng Python có module `bpy` (pip install bpy) hoặc: blender -b -P build_assets.py -- [id...]
"""
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cwb import creatures, humanoid, props, sets, stage, toon  # noqa: E402

BUILDERS = {"humanoid": humanoid.build, "hound": creatures.build_hound, "cup": props.build_cup,
            "elder_well": sets.build_elder_well}
# vị trí máy và điểm nhìn cho ảnh xem trước, theo loại asset
PREVIEW = {"humanoid": ((1.6, -3.6, 1.25), (0, 0, 0.9), 50), "hound": ((1.5, -2.6, 0.9), (0, -0.1, 0.55), 50),
           "cup": ((0.2, -0.36, 0.2), (0, 0, 0.05), 50), "elder_well": ((-6, -24, 11), (2, 4, 1), 28)}


def build(eid, spec):
    sc = stage.new_scene(res=(640, 640) if spec["builder"] != "elder_well" else (1280, 720))
    stage.light(sc, "afternoon")
    coll = BUILDERS[spec["builder"]]({**spec, "id": eid})
    out = HERE / "library" / f"{eid}.blend"
    toon.save_asset(coll, out)
    pos, look, lens = PREVIEW[spec["builder"]]
    if spec["builder"] in ("humanoid",):
        k = spec.get("height", 1.7) / 1.7
        pos, look = tuple(v * k for v in pos), tuple(v * k for v in look)
    cam = stage.Camera(sc, "preview", lens=lens).key(1, pos, look).start(1)
    if spec["builder"] != "elder_well":
        toon.prim("grid", "floor", "#d9d3c4", coll=sc.collection, scale=(30, 30, 1), seg=2, lines=False)
    sc.render.filepath = str(HERE / "library" / "preview" / f"{eid}.png")
    bpy.ops.render.render(write_still=True)
    print(f"[asset] {eid}: {out.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    specs = {k: v for k, v in json.loads((HERE / "elements.json").read_text()).items() if not k.startswith("_")}
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    for eid in (argv or specs):
        build(eid, specs[eid])
