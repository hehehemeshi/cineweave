"""Danh mục asset dùng lại được: nhân vật, trang phục, biểu cảm, bối cảnh, đạo cụ. Hồ sơ nằm ở memory/cast/, mã vẽ ở
cast.py, sets.py, props.py.

    python assets.py list        liệt kê mọi asset: loại, tên gọi trong code, tên, hàm vẽ
    python assets.py sheet       bảng hình bối cảnh và đạo cụ -> out/assets_sheet.jpg   (nhân vật: python cast.py sheet sao)
"""
import json
import os
import subprocess
import sys

from cineweave.animation.character import cast

from cineweave.animation import paths as _paths
USE = {"character": 'cast.load("{id}", "<trang phục>")', "outfit": 'cast.load("<nhân vật>", "{id}")',
       "emotions": 'acting.face(ch, "<biểu cảm>")', "set": 'sets.load("{id}")', "prop": "props.py"}
PANELS = [("set", "Bối cảnh winter_night · không cột đèn", 'sets.load("winter_night", lamp=None)'),
          ("set_lamp", "Bối cảnh winter_night · có cột đèn", 'sets.load("winter_night", lamp=(2.4, 0.45))'),
          ("snowman_sad", "Đạo cụ snowman · buồn, run", "props.snowman_state()"),
          ("snowman_happy", "Đạo cụ snowman · vui, có khăn", "props.snowman_state(mood=1, scarf=1, arms=1, blush=1, shiver=0)")]


def records():
    out = []
    for p in sorted(cast.CAST.glob("*/*.json")) + sorted(cast.CAST.glob("*.json")):
        out.append(json.loads(p.read_text()))
    return out


def still(panel, path):
    from cineweave.animation.film import film
    from cineweave.animation.core import gpkit as gk
    from cineweave.animation.stage import props
    from cineweave.animation.stage import sets
    lamp = None if panel == "set" else (2.4, 0.45)
    st = film.Stage(sets.load("winter_night", lamp=lamp), [1], (540, 960), 4)
    close = panel.startswith("snowman")
    st.begin(1, (0.0, 2.6, 7.6) if close else (0.0, 3.6, 17.8))
    if close:
        state = props.snowman_state() if panel == "snowman_sad" else props.snowman_state(mood=1, scarf=1, arms=1, blush=1, shiver=0)
        st.prop(0.0, 0.10, lambda pen: props.draw_snowman(pen, state, 1))
    gk.render_still(path, 1)


def sheet():
    from PIL import Image, ImageDraw, ImageFont
    paths = []
    for panel, _, _ in PANELS:
        p = _paths.out(os.path.join("assets", panel + ".png"))
        subprocess.run([sys.executable, "-m", "cineweave.animation.film.assets", "still", panel, p], check=True, stdout=subprocess.DEVNULL)
        paths.append(p)
    tw, th = 405, 720
    W, H = len(PANELS) * (tw + 24) + 24, th + 200
    im = Image.new("RGB", (W, H), "#f3ead8")
    dr = ImageDraw.Draw(im)
    big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
    bold = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 19)
    reg = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 14)
    dr.text((W / 2, 46), "Bối cảnh và đạo cụ dùng lại · memory/cast/sets, memory/cast/props", fill="#3a2030", font=big, anchor="mm")
    for i, ((panel, title, code), p) in enumerate(zip(PANELS, paths)):
        x, y = 24 + i * (tw + 24), 96
        im.paste(Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS), (x, y))
        dr.rectangle([x, y, x + tw - 1, y + th - 1], outline="#3a2030", width=2)
        dr.text((x + 2, y + th + 12), title, fill="#3a2030", font=bold)
        dr.text((x + 2, y + th + 44), code if len(code) < 46 else code[:code.index("(") + 1] + "\n    " + code[code.index("(") + 1:],
                fill="#4a3a40", font=reg)
    dst = _paths.out("assets_sheet.jpg")
    im.save(dst, quality=90)
    return dst


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "list":
        for r in records():
            print(f"{r['kind']:10s} {r['id']:16s} {r.get('name', ''):38s} {USE.get(r['kind'], '').format(id=r['id'])}")
    elif cmd == "still":
        still(sys.argv[2], sys.argv[3])
    elif cmd == "sheet":
        print(sheet())
