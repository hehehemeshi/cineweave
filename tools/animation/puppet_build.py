"""Cắt một nhân vật từ hình vẽ có sẵn thành gói bộ phận của con rối.

    python tools/animation/puppet_build.py [be_hai_bim]

Đọc hồ sơ ở memory/cast/puppet/<id>.json (vùng cắt, đa giác bộ phận, khớp), đọc hình nguồn trong cache,
ghi các bộ phận PNG và pack.json vào cache/puppet/<id>/ rồi in ra đường dẫn. Kèm một tờ xem nhanh các bộ phận.
Hồ sơ có khoá "derive" (bố, mẹ, ông bà...) thì dựng từ gói của nhân vật gốc, xem character/derive.py.
Hồ sơ có khoá "pet" (chó, mèo bốn chân) vẽ thẳng từ hồ sơ ở từng khung, không có gói để cắt, xem character/pet.py.
"""
import json
import os
import sys

from PIL import Image

from cineweave.animation import paths
from cineweave.animation.character import derive, puppet, upper
from cineweave.animation.character.pet import Pet
from cineweave.animation.motion import adult_actions, pet_actions, puppet_actions

BG = (246, 237, 219)


def sources(spec):
    img = Image.open(paths.LEARN / "cache" / spec["source"]["image"]).convert("RGB")
    out = {}
    for name, (x0, y0, x1, y1) in spec["source"]["crops"].items():
        c = Image.new("RGB", (x1 - x0, y1 - y0), BG)                       # vùng cắt chìa ra ngoài ảnh thì đệm bằng màu giấy
        c.paste(img.crop((x0, y0, min(x1, img.width), min(y1, img.height))), (0, 0))
        out[name] = c
    return out


def pack_dir(cid):
    return str(paths.LEARN / "cache" / "puppet" / cid)


def base_pack(cid):
    """Gói của một nhân vật gốc; chưa cắt, hoặc hồ sơ mới hơn gói, thì cắt lại."""
    pack = os.path.join(pack_dir(cid), "pack.json")
    if not os.path.exists(pack) or os.path.getmtime(paths.CAST / "puppet" / f"{cid}.json") > os.path.getmtime(pack):
        main(cid)
    return puppet.load(pack_dir(cid))


def record(cid):
    return json.loads((paths.CAST / "puppet" / f"{cid}.json").read_text())


def character(cid, light=False):
    """(nhân vật vẽ được bằng render/layers, các động tác chính, các động tác thử) cho mọi loại hồ sơ. light: bớt nửa điểm ảnh, đủ cho video xem thử."""
    spec = record(cid)
    if "pet" in spec:
        return Pet(spec), pet_actions.ACTIONS, {}
    if not os.path.exists(os.path.join(pack_dir(cid), "pack.json")):
        main(cid)
    pack = puppet.load(pack_dir(cid))
    who = upper.figure(puppet.shrink(pack) if light else pack)
    return (who, adult_actions.ACTIONS, {}) if isinstance(who, upper.Grown) else (who, puppet_actions.ACTIONS, puppet_actions.EXTRA)


def main(cid="be_hai_bim"):
    spec = record(cid)
    if "pet" in spec:
        print(f"{cid}: con vật bốn chân, không cần cắt gói")
        return None
    if "derive" in spec:                                                    # nhân vật suy từ nhân vật gốc: không cắt hình, dựng lại từ gói gốc
        pack = puppet.save(derive.derive(spec, base_pack), pack_dir(cid))
    else:
        pack = puppet.build(spec, sources(spec), pack_dir(cid))
    names = list(pack["parts"])
    W, H = pack["meta"]["size"]
    s = 4
    sheet = Image.new("RGB", (len(names) * (W // s), H // s), (120, 170, 150))
    for i, n in enumerate(names):
        im = Image.fromarray(pack["parts"][n], "RGBA")
        im.putalpha(Image.fromarray((pack["parts"][n][..., 3] > 127).astype("uint8") * 255))
        sheet.paste(im.resize((W // s, H // s), Image.LANCZOS), (i * (W // s), 0), im.resize((W // s, H // s), Image.LANCZOS))
    out = paths.out(f"puppet_{cid}_parts.jpg")
    sheet.save(out, quality=90)
    print(pack_dir(cid))
    print(out)
    return pack


if __name__ == "__main__":
    main(*sys.argv[1:])
