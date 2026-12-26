"""Ghép khung hình 2D nhanh, thay cho Cycles. Blender vẫn giữ cảnh và mọi mốc chuyển động (cwb/flat.py); ở mỗi thời điểm, module này
đọc vị trí từng tấm phẳng, độ mờ, khẩu hình, quầng sáng... từ Blender rồi tự dán chúng chồng lên nhau bằng OpenCV.

Chỉ hiểu đúng các loại lớp mà flat.py tạo ra (tranh có độ trong suốt, quầng sáng cộng thêm, mảng một màu) và máy chiếu song song
(ortho). Gặp thứ khác thì báo lỗi Unsupported để render_flat.py quay về Cycles. Pha màu trong ánh sáng tuyến tính như Cycles."""
from collections import OrderedDict

import bpy
import cv2
import numpy as np
from mathutils import Vector


class Unsupported(Exception):
    pass


_v = np.arange(65536, dtype=np.float64) / 65535
TO_SRGB = (np.where(_v <= 0.0031308, _v * 12.92, 1.055 * _v ** (1 / 2.4) - 0.055) * 255).astype(np.float32)
_b = np.arange(256) / 255
TO_LIN = np.where(_b <= 0.04045, _b / 12.92, ((_b + 0.055) / 1.055) ** 2.4).astype(np.float32)


class Texture:
    """Một tấm tranh, tuyến tính 16 bit, màu đã nhân độ đục; kèm các bản thu nhỏ một nửa liên tiếp."""

    def __init__(self, path):
        im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        if im is None:
            raise Unsupported(f"không đọc được {path}")
        im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR) if im.ndim == 2 else im
        self.alpha = im.shape[2] == 4
        rgb = TO_LIN[im[..., :3]]
        if self.alpha:
            a = im[..., 3].astype(np.float32)[..., None] / 255
            rgb = np.concatenate([rgb * a, a], 2)
        self.h, self.w = im.shape[:2]
        self.lv = [(rgb * 65535 + 0.5).astype(np.uint16)]

    def level(self, k):
        while len(self.lv) <= k and min(self.lv[-1].shape[:2]) > 8:
            a = self.lv[-1]
            self.lv.append(cv2.resize(a, (max(a.shape[1] // 2, 1), max(a.shape[0] // 2, 1)), interpolation=cv2.INTER_AREA))
        return self.lv[min(k, len(self.lv) - 1)]

    def warp(self, m, size):
        """m: ma trận 2x3 từ toạ độ tranh (0..1, gốc trên trái) tới điểm ảnh khung hình. Trả về float32 (0..1), có kênh đục nếu có."""
        den = max(np.hypot(m[0, 0], m[1, 0]) / self.w, np.hypot(m[0, 1], m[1, 1]) / self.h)          # điểm ảnh ra trên một điểm tranh
        lod = max(np.log2(1 / max(den, 1e-6)) - 0.6, 0.0)                                             # hơi nghiêng về phía nét
        k = int(lod)
        out = self._one(k, m, size)
        t = lod - k
        if t > 0.02:                                                                                  # pha hai cỡ kề nhau, để khi máy lùi dần độ nét không nhảy bậc
            out = cv2.addWeighted(out, 1 - t, self._one(k + 1, m, size), t, 0)
        return out

    def _one(self, k, m, size):
        a = self.level(k)
        s = np.array([[1 / a.shape[1], 0, 0.5 / a.shape[1]], [0, 1 / a.shape[0], 0.5 / a.shape[0]], [0, 0, 1]])
        q = m @ s
        q[:, 2] -= 0.5
        return cv2.warpAffine(a, q, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT if self.alpha else cv2.BORDER_REPLICATE).astype(np.float32) * (1 / 65535)


class Fast:
    def __init__(self, sc, room=5e9):
        if sc.camera.data.type != "ORTHO":
            raise Unsupported("máy phối cảnh")
        self.sc, self.tex, self.room = sc, OrderedDict(), room
        r = sc.render
        self.W, self.H = (round(x * r.resolution_percentage / 100) for x in (r.resolution_x, r.resolution_y))
        self.noise = np.random.default_rng(1).uniform(0, 1, (self.H, self.W, 1)).astype(np.float32)      # làm tròn ngẫu nhiên cố định: vùng tối không thành bậc
        self.layers = []
        for ob in sc.collection.all_objects:
            if ob.type == "MESH":
                self.layers.append((ob, *self._read(ob)))

    def _read(self, ob):
        nt = ob.data.materials[0].node_tree
        kinds = {n.type for n in nt.nodes}
        em = next(n for n in nt.nodes if n.type == "EMISSION")
        if "ADD_SHADER" in kinds:
            lk = em.inputs["Strength"].links[0].from_node
            val = next(l.from_node for i in lk.inputs for l in i.links if l.from_node.type == "VALUE")
            return "glow", em, val
        if "MIX_SHADER" in kinds:
            mix = next(n for n in nt.nodes if n.type == "MIX_SHADER")
            return "image", em.inputs["Color"], mix.inputs[0]
        if kinds == {"EMISSION", "OUTPUT_MATERIAL"}:
            return "flat", em, None
        raise Unsupported(f"vật liệu lạ ở {ob.name}: {kinds}")

    def _texture(self, node):
        path = bpy.path.abspath(node.image.filepath)
        if path in self.tex:
            self.tex.move_to_end(path)
        else:
            self.tex[path] = Texture(path)
            while len(self.tex) > 1 and sum(l.nbytes for t in self.tex.values() for l in t.lv) > self.room:
                self.tex.popitem(last=False)
        return self.tex[path]

    def _mixfac(self, node):
        i = node.inputs["Fac"]
        return i.links[0].from_node.outputs[0].default_value if i.links else i.default_value

    def _parts(self, sock):
        """Chuỗi nốt màu -> [(nốt tranh, phần góp)], nhân màu."""
        n = sock.links[0].from_node
        if n.type == "TEX_IMAGE":
            return [(n, 1.0)], np.ones(3, np.float32)
        if n.type == "VECT_MATH" and n.operation == "MULTIPLY":
            p, t = self._parts(n.inputs[0])
            return p, t * np.array(n.inputs[1].default_value[:3], np.float32)[::-1]
        if n.type in ("MIX_RGB", "MIX"):
            f = self._mixfac(n)
            if f < 1e-4:
                return self._parts(n.inputs[1])
            if f > 1 - 1e-4:
                return self._parts(n.inputs[2])
            (a, t), (b, _) = self._parts(n.inputs[1]), self._parts(n.inputs[2])
            return [(x, k * (1 - f)) for x, k in a] + [(x, k * f) for x, k in b], t
        raise Unsupported(f"nốt màu lạ {n.type}")

    def _fade(self, sock):
        n = sock.links[0].from_node
        k = 1.0
        while n.type == "MATH" and n.operation == "MULTIPLY":
            k *= n.inputs[1].links[0].from_node.outputs[0].default_value
            n = n.inputs[0].links[0].from_node
        return k

    def frame(self):
        """Khung hình ở thời điểm hiện tại của cảnh (đã frame_set): ảnh BGR uint8."""
        sc, W, H = self.sc, self.W, self.H
        cam = sc.camera
        view, px = cam.matrix_world.inverted(), W / cam.data.ortho_scale
        bg = sc.world.node_tree.nodes["Background"].inputs["Color"].default_value
        can = np.empty((H, W, 3), np.float32)
        can[:] = (bg[2], bg[1], bg[0])
        todo = [l for l in self.layers if not l[0].hide_render]
        todo.sort(key=lambda l: -l[0].matrix_world.translation.y)
        for ob, kind, x, y in todo:
            vs = ob.data.vertices
            p = [view @ (ob.matrix_world @ Vector(vs[i].co)) for i in (3, 2, 0)]                       # trên trái, trên phải, dưới trái
            q = [np.array([W / 2 + a.x * px, H / 2 - a.y * px]) for a in p]
            corners = np.array([q[0], q[1], q[2], q[1] + q[2] - q[0]])
            x0, y0 = np.maximum(np.floor(corners.min(0)) - 1, 0).astype(int)
            x1, y1 = np.minimum(np.ceil(corners.max(0)) + 1, (W, H)).astype(int)
            if x1 <= x0 or y1 <= y0:
                continue
            m = np.stack([q[1] - q[0], q[2] - q[0], q[0] - (x0, y0)], 1)                               # (u, v) -> điểm ảnh trong ô
            roi, size = can[y0:y1, x0:x1], (int(x1 - x0), int(y1 - y0))
            if kind == "image":
                k = self._fade(y)
                if k < 1e-3:
                    continue
                parts, tint = self._parts(x)
                im = None
                for node, w in parts:
                    a = self._texture(node).warp(m, size)
                    im = a * w if im is None and w != 1 else a if im is None else im + a * w
                rgb = im[..., :3] * (tint * k)
                if im.shape[2] == 4:
                    roi *= 1 - im[..., 3:] * k
                    roi += rgb
                else:
                    inside = self._inside(m, size)
                    roi[inside] = roi[inside] * (1 - k) + rgb[inside]
            elif kind == "glow":
                s = y.outputs[0].default_value
                inv = np.linalg.inv(np.vstack([m, [0, 0, 1]]))
                gx, gy = np.arange(size[0], dtype=np.float32) + 0.5, np.arange(size[1], dtype=np.float32)[:, None] + 0.5
                u, v = inv[0, 0] * gx + inv[0, 1] * gy + inv[0, 2] - 0.5, inv[1, 0] * gx + inv[1, 1] * gy + inv[1, 2] - 0.5
                g = np.clip(1 - 2 * np.sqrt(u * u + v * v), 0, 1) ** 2 * s
                c = x.inputs["Color"].default_value
                roi += g[..., None].astype(np.float32) * np.array((c[2], c[1], c[0]), np.float32)
            else:
                c = x.inputs["Color"].default_value
                roi[self._inside(m, size)] = (c[2], c[1], c[0])
        lin = (np.clip(can, 0, 1) * 65535).astype(np.uint16)
        return (TO_SRGB[lin] + self.noise).astype(np.uint8)

    def _inside(self, m, size):
        if abs(m[0, 1]) + abs(m[1, 0]) < 1e-3:
            x0, x1 = sorted((m[0, 2], m[0, 2] + m[0, 0]))
            y0, y1 = sorted((m[1, 2], m[1, 2] + m[1, 1]))
            return np.s_[max(round(y0), 0):max(round(y1), 0), max(round(x0), 0):max(round(x1), 0)]
        poly = np.array([m[:, 2], m[:, 2] + m[:, 0], m[:, 2] + m[:, 0] + m[:, 1], m[:, 2] + m[:, 1]])
        z = np.zeros((size[1], size[0]), np.uint8)
        cv2.fillPoly(z, [np.round(poly).astype(np.int32)], 1)
        return z > 0
