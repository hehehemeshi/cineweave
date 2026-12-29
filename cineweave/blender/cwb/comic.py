"""Dựng một cảnh truyện tranh động khung dọc 9:16: phần dùng chung của các file scenes/*_comic.py.

Stage giữ cảnh Blender, giọng đọc (audio/<cảnh>.json) và các phông nền; C() nạp một hình cắt kèm khẩu hình miệng của nó;
hold() giữ một dáng (nhún thở, run, nhép miệng theo câu thoại); cam()/eye() đặt máy, cận cảnh thì hậu cảnh mất nét.
"""
import json
from pathlib import Path

from . import flat

ART = Path(__file__).resolve().parents[1] / "art" / "comic"
NEARW = 0.18                                                             # khung hẹp hơn mức này là cận cảnh: hậu cảnh mất nét


class Stage:
    def __init__(self, name, fps=12, res=(1080, 1920), samples=4, layers=12):
        self.name, self.fps, self.res, self.tall = name, fps, res, res[1] / res[0]
        self.voice = json.loads((ART.parents[1] / "audio" / f"{name}.json").read_text())
        self.lines = self.voice["lines"]
        self.sc = flat.new_scene(fps=fps, res=res, ortho=True, samples=samples, layers=layers)
        self.meta = json.loads((ART / "bg" / "plates.json").read_text())
        self.plates = []

    def span(self, ln):
        """Khung đầu và khung cuối của một câu thoại."""
        return int(ln["start"] * self.fps) + 1, int(ln["end"] * self.fps) + 1

    def plate(self, name):
        """Nạp phông nền art/comic/bg/<name>.jpg (kèm bản mờ cho cận cảnh); các phông đặt cách nhau 2 đơn vị."""
        p = flat.Plate(name, ART / "bg" / f"{name}.jpg", x0=2.0 * len(self.plates), **self.meta[name])
        p.blur(ART / "bg" / f"{name}_soft.jpg")
        self.plates.append(p)
        return p

    def C(self, name, h, plate, tint=None, key=None):
        """Hình cắt art/comic/ch/<name>.png cao h (theo bề ngang phông). Có các file <name>__shut/half/open.png thì nạp
        làm khẩu hình miệng. tint: nhân màu (ánh đuốc, ánh trăng; tính theo ánh sáng tuyến tính nên phải đậm tay)."""
        c = flat.Cutout(f"{key or name}@{plate.ob.name}", ART / "ch" / f"{name}.png", plate, h)
        if tint:
            flat.tint(c, tint)
        for k in ("shut", "half", "open"):
            if (ART / "ch" / f"{name}__{k}.png").exists():
                c.variant(k, ART / "ch" / f"{name}__{k}.png")
        if "shut" in c.variants:                                         # bản vẽ gốc đang mở miệng: lúc không nói thì khép lại
            c.mouths = ("shut", "half", "open" if "open" in c.variants else None)
            c.face(1, "shut")
        return c

    def hold(self, c, f0, f1, u, v, scale=1.0, flip=False, talk=(), shiver=False, sway=0.25, nod=None, breathe=0.005, off=True,
             beat=11):
        """Giữ một dáng từ f0 tới f1: nhún thở chậm (mỗi beat khung đổi chiều; đám đông thì mỗi người một nhịp); shiver = run.
        talk = các câu thoại nói trong dáng này: miệng nhép theo giọng (nếu bản vẽ có khẩu hình), người đưa nhẹ theo nhịp
        nói (nod, độ). off = hết đoạn thì ẩn hình."""
        c.show(f0).cut(f0)
        spans = [self.span(ln) for ln in talk]
        nod = (0.4 if c.variants else 0.9) if nod is None else nod
        for ln in talk:
            if c.variants:
                c.lipsync(self.voice, ln, f0=f0, f1=f1, flap=True)
        f, k = f0, 0
        while f <= f1:
            speaking = any(a <= f <= b for a, b in spans)
            d = (-1) ** k
            if shiver:
                c.at(f, u + 0.0007 * d, v, scale, tilt=0.15 * d, flip=flip)
                f += 2
            elif speaking and nod:
                c.at(f, u, v, scale, tilt=nod * d, flip=flip, squash=1 + 0.004 * (k % 2))
                f += 4 if nod > 0.5 else 6
            else:
                c.at(f, u, v, scale, tilt=sway * d, flip=flip, squash=1 + breathe * (k % 2))
                f += beat
            k += 1
        c.at(f1, u, v, scale, flip=flip)
        if off:
            c.show(f1 + 1, False)
        return c

    def eye(self, f, plate, u, v, w, pull=False, roll=0.0, soft=None):
        """Máy nhìn thẳng vào điểm (u, v), khung rộng w. Khung hẹp (cận cảnh) thì hậu cảnh mất nét: nét vẽ của phông to gấp
        mấy lần nét nhân vật, phóng lên sẽ thô. pull = từ đây hậu cảnh rõ/mờ dần tới mốc máy kế tiếp. soft: ép mức mờ (0..1)."""
        flat.camera(self.sc, f, plate, u, v, w, roll=roll)
        plate.focus(f, (1.0 if w <= NEARW else 0.0) if soft is None else soft, pull)

    def cam(self, f, plate, u, ground, w, at=0.74, pull=False, roll=0.0, soft=None):
        """Khung rộng w, tâm ngang u; đường chân đất v = ground nằm ở at lần chiều cao khung tính từ trên xuống
        (phần dưới đường này dành cho phụ đề)."""
        self.eye(f, plate, u, ground - (at - 0.5) * w * self.tall / plate.H, w, pull, roll, soft)
