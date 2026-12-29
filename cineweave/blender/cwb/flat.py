"""Sân khấu 2D: tranh nền là tấm phẳng, nhân vật là hình cắt rời (PNG trong suốt), máy lia/đẩy trên tranh.

Toạ độ trên tranh nền: u từ trái (0) sang phải (1), v từ trên (0) xuống dưới (1). Bề ngang tranh = 1 đơn vị.
"""
import json
import math
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

from .toon import fcurves


def new_scene(fps=12, res=(1280, 720), paper=(0.86, 0.82, 0.72), ortho=False, samples=6, layers=12):
    """ortho: máy quay chiếu song song - hình cắt hiện đúng toạ độ trên tranh dù nằm ở lớp nào, và cận cảnh không bị phóng lệch
    (nên dùng cho cảnh mới). Mặc định là máy phối cảnh như các cảnh cũ.
    samples: số tia mỗi điểm ảnh; tranh phẳng không có ánh sáng nên chỉ để khử răng cưa, thời gian render tỉ lệ với nó.
    layers: số lớp trong suốt được chồng lên nhau ở một điểm (đám đông nhiều hình cắt, quầng sáng thì tăng lên)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = samples, False
    sc.render.use_persistent_data = True          # giữ tranh trong bộ nhớ giữa các khung, khỏi nạp lại
    sc.cycles.transparent_max_bounces = layers
    # không cắt ngẫu nhiên tia đi xuyên các lớp bán trong suốt: nếu không, lớp mờ (hơi nước, bóng tối phủ) lấm tấm hạt
    sc.cycles.min_transparent_bounces = layers
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.fps = fps
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("paper")
    sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (*paper, 1)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens, cam.data.sensor_width = 50, 36
    cam.data.sensor_fit = "HORIZONTAL"            # bề rộng khung hình luôn tính theo chiều ngang, kể cả khung dọc 9:16
    if ortho:
        cam.data.type = "ORTHO"
        cam.data.clip_start, cam.data.clip_end = 0.01, 20
    cam.rotation_euler = (math.radians(90), 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc


def _plane(name, img_path, w, h, origin_bottom=False):
    z0 = 0 if origin_bottom else -h / 2
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, 0, z0), (w / 2, 0, z0), (w / 2, 0, z0 + h), (-w / 2, 0, z0 + h)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    nt.nodes.clear()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(img_path))
    tex.extension = "CLIP"
    em, tr, mix = (nt.nodes.new(t) for t in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob, tex.image


class Plate:
    """Tranh nền. Nhiều tranh thì đặt cách nhau theo trục X (x0).

    Tranh nối dài cho khung dọc (tools/comic_plates.py): base = cao/rộng của phần tranh gốc, top = phần trời nối phía trên
    (theo bề ngang tranh). v vẫn tính theo phần gốc: v = 0 là mép trên của tranh gốc, v = 1 là mép dưới; phần nối thêm là
    v < 0 và v > 1 (tới v0, v1)."""

    def __init__(self, name, img_path, x0=0.0, base=None, top=0.0, **_):
        img = bpy.data.images.load(str(img_path))
        full = img.size[1] / img.size[0]
        self.H = base or full
        self.v0, self.v1 = -top / self.H, (full - top) / self.H
        self.x0 = x0
        self.ob, _ = _plane(name, img_path, 1.0, full)
        self.ob.location.x = x0
        self.ob.location.z = self.H / 2 + top - full / 2
        self.soft = None

    def xz(self, u, v):
        return self.x0 + u - 0.5, (0.5 - v) * self.H

    def veil(self, png_path, depth=-0.9):
        """Lớp phủ trong suốt cùng cỡ với tranh (bóng tối dâng lên ở mép dưới...), nằm trước cả nhân vật."""
        ob, _ = _plane(self.ob.name + "_veil", png_path, 1.0, self.ob.dimensions.z)
        ob.location = (self.x0, depth, self.ob.location.z)
        return ob

    def blur(self, img_path):
        """Thêm bản mờ của tranh (cùng khổ) để làm hậu cảnh mất nét ở các cận cảnh: focus(f, 0..1)."""
        nt = self.ob.data.materials[0].node_tree
        col = next(n for n in nt.nodes if n.type == "EMISSION").inputs["Color"]
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image, tex.extension = bpy.data.images.load(str(img_path)), "CLIP"
        self.soft = nt.nodes.new("ShaderNodeValue")
        self.soft.outputs[0].default_value = 0
        mix = nt.nodes.new("ShaderNodeMixRGB")
        nt.links.new(self.soft.outputs[0], mix.inputs["Fac"])
        nt.links.new(col.links[0].from_socket, mix.inputs[1])
        nt.links.new(tex.outputs["Color"], mix.inputs[2])
        nt.links.new(mix.outputs[0], col)
        self.soft.outputs[0].keyframe_insert("default_value", frame=1)
        self.pulls = set()
        return self

    def focus(self, f, amount, pull=False):
        """Ở khung f: hậu cảnh mờ tới mức amount (0 = nét, 1 = mờ hẳn). Đổi tức thì (dùng ở chỗ cắt cảnh);
        pull = từ khung này chuyển dần sang mức của mốc kế tiếp (máy lùi ra, hậu cảnh rõ dần)."""
        if self.soft:
            self.soft.outputs[0].default_value = amount
            self.soft.outputs[0].keyframe_insert("default_value", frame=f)
            (self.pulls.add if pull else self.pulls.discard)(int(f))
            for fc in fcurves(self.ob.data.materials[0].node_tree):
                for k in fc.keyframe_points:
                    k.interpolation = "LINEAR" if int(k.co[0]) in self.pulls else "CONSTANT"
        return self


# Khẩu hình theo âm (IPA của espeak, giọng Anh): ba mức khép / hé / mở.
_OPEN = set("aɑɐæɒʌɔɛeɜo")                                               # nguyên âm mở: hàm hạ, miệng mở
_LIPS = set("mbp")                                                       # âm hai môi: môi khép hẳn
_STRESS, _LONG, _GLUE = set("ˈˌ"), "ː", " "
_REST = 0.085                                                            # dấu câu kéo dài từ mức này (giây) là quãng nghỉ: miệng khép


def mouth_track(ph, a, b, fps, lead=0.035):
    """Khẩu hình từng khung hình (0 khép, 1 hé, 2 mở) cho các khung a..b-1, từ mốc từng âm ph = [[âm, bắt đầu, kết thúc]].

    Dấu nhấn nhập vào âm đứng sau, dấu kéo dài vào âm đứng trước; khoảng trắng giữa hai từ chia đôi cho hai âm kề bên;
    dấu câu là quãng nghỉ nếu đủ dài. Mỗi khung lấy theo các âm rơi vào khung đó (sớm hơn tiếng lead giây: miệng đi trước
    tiếng một chút như người nói thật): có nguyên âm mở thì mở, chỉ có phụ âm hay nguyên âm khép thì hé, quãng nghỉ thì
    khép. Âm hai môi (m, b, p) đủ dài thì khung trùng với nó nhiều nhất phải khép môi."""
    seg = []                                                             # [loại, bắt đầu, kết thúc]: "r" nghỉ, "s" khép môi, "h" hé, "o" mở
    carry = None
    for i, (p, t0, t1) in enumerate(ph):
        if p in _STRESS:
            carry = t0 if carry is None else carry
            continue
        if p == _LONG and seg and seg[-1][0] in "ho":
            seg[-1][2] = t1
            continue
        if carry is not None:
            t0, carry = carry, None
        nxt = ph[i + 1][0] if i + 1 < len(ph) else ""
        kind = ("g" if p == _GLUE else "s" if p in _LIPS else "o" if p in _OPEN or (p == "ə" and nxt == "ʊ") else
                "h" if p.isalpha() else "r")
        seg.append([kind, t0, t1])
    i = 0
    while i < len(seg):                                                  # dấu câu và khoảng trắng liền nhau: nghỉ nếu đủ dài
        if seg[i][0] in "gr":
            j = i
            while j < len(seg) and seg[j][0] in "gr":
                j += 1
            rest = any(x[0] == "r" for x in seg[i:j]) and seg[j - 1][2] - seg[i][1] >= _REST
            if rest or i == 0 or j == len(seg):
                seg[i:j] = [["r", seg[i][1], seg[j - 1][2]]]
            else:                                                        # chia đôi cho âm trước và âm sau
                mid = (seg[i][1] + seg[j - 1][2]) / 2
                seg[i - 1][2], seg[j][1] = mid, mid
                del seg[i:j]
                continue
        i += 1
    over = lambda x, w0, w1: max(0.0, min(x[2], w1) - max(x[1], w0))
    win = lambda f: ((f - 1) / fps + lead, f / fps + lead)
    st = []
    for f in range(a, b):
        w0, w1 = win(f)
        d = {k: sum(over(x, w0, w1) for x in seg if x[0] == k) for k in "rsho"}
        talk = d["s"] + d["h"] + d["o"]
        st.append(0 if talk < 0.02 or d["r"] > 0.6 / fps else 2 if d["o"] >= 0.022 else 1 if d["h"] >= d["s"] else 0)
    for x in seg:                                                        # m, b, p: môi phải khép ở khung trùng nhiều nhất
        if x[0] == "s" and x[2] - x[1] >= 0.04:
            f = max(range(a, b), key=lambda f: over(x, *win(f)), default=None)
            if f is not None and over(x, *win(f)) >= 0.03:
                st[f - a] = 0
    return st


class Cutout:
    """Hình cắt rời, gốc ở giữa đáy (bàn chân). height: chiều cao tính theo bề ngang tranh nền."""
    _n = 0

    def __init__(self, name, png_path, plate, height):
        img = bpy.data.images.load(str(png_path))
        self.plate = plate
        Cutout._n += 1
        self.depth = -0.004 * Cutout._n
        self.w, self.h = height * img.size[0] / img.size[1], height      # bề rộng, chiều cao (theo bề ngang tranh nền)
        self.ob, _ = _plane(name, png_path, self.w, height, origin_bottom=True)
        self.ob.location.y = self.depth
        self.mat, self.variants = self.ob.data.materials[0], {}
        self.show(1, False)

    def at(self, f, u, v, scale=1.0, tilt=0.0, flip=False, lift=0.0, squash=1.0):
        """Đặt chân tại (u, v) ở khung f. tilt: nghiêng (độ). lift: nhấc lên (đơn vị tranh)."""
        x, z = self.plate.xz(u, v)
        self.ob.location = (x, self.depth, z + lift)
        self.ob.scale = (-scale if flip else scale, 1, scale * squash)
        self.ob.rotation_euler = (0, math.radians(tilt), 0)
        for p in ("location", "scale", "rotation_euler"):
            self.ob.keyframe_insert(p, frame=f)
        return self

    def show(self, f, on=True):
        self.ob.hide_render = not on
        self.ob.keyframe_insert("hide_render", frame=f)
        return self

    def cut(self, f):
        """Gọi trước at(f, ...) ở chỗ cắt cảnh: giữ nguyên vị trí cũ tới khung f-1, để hình không trôi dần sang vị trí mới."""
        self.ob["cuts"] = [*self.ob.get("cuts", []), int(f)]
        for fc in fcurves(self.ob):
            if fc.data_path in ("location", "scale", "rotation_euler"):
                before = [k for k in fc.keyframe_points if k.co[0] < f - 1]
                if before:
                    fc.keyframe_points.insert(f - 1, max(before, key=lambda k: k.co[0]).co[1])
        return self

    def fade(self, f, k):
        """Độ đậm của hình ở khung f (1 = như bản vẽ, 0 = trong suốt), đổi dần đều giữa các mốc: hơi nước bốc lên rồi tan.
        Chỉ dùng cho hình không có biến thể (variant): face() ép mọi khoá trong vật liệu của hình về kiểu đổi tức thì."""
        nt = self.mat.node_tree
        if not hasattr(self, "_fade"):
            alp = next(n for n in nt.nodes if n.type == "MIX_SHADER").inputs[0]
            mul = nt.nodes.new("ShaderNodeMath")
            mul.operation = "MULTIPLY"
            self._fade = nt.nodes.new("ShaderNodeValue")
            nt.links.new(alp.links[0].from_socket, mul.inputs[0])
            nt.links.new(self._fade.outputs[0], mul.inputs[1])
            nt.links.new(mul.outputs[0], alp)
        self._fade.outputs[0].default_value = k
        self._fade.outputs[0].keyframe_insert("default_value", frame=f)
        for fc in fcurves(nt):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
        return self

    def variant(self, key, png_path):
        """Thêm một bản vẽ khác của cùng hình (miệng mở, mắt nhắm...), cùng kích thước ảnh. Đổi cả màu lẫn đường viền."""
        nt = self.mat.node_tree
        dye = getattr(self, "_tint", None)
        col = dye.inputs[0] if dye else next(n for n in nt.nodes if n.type == "EMISSION").inputs["Color"]
        alp = next(n for n in nt.nodes if n.type == "MIX_SHADER").inputs[0]
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image, tex.extension = bpy.data.images.load(str(png_path)), "CLIP"
        val = nt.nodes.new("ShaderNodeValue")
        val.outputs[0].default_value = 0
        for sock, out in ((col, "Color"), (alp, "Alpha")):
            mix = nt.nodes.new("ShaderNodeMixRGB")
            prev = sock.links[0].from_socket
            nt.links.new(val.outputs[0], mix.inputs["Fac"])
            nt.links.new(prev, mix.inputs[1])
            nt.links.new(tex.outputs[out], mix.inputs[2])
            nt.links.new(mix.outputs[0], sock)
        self.variants[key] = val
        val.outputs[0].keyframe_insert("default_value", frame=1)
        return self

    def face(self, f, key=None):
        """Ở khung f đổi sang biến thể key (None = bản gốc). Đổi tức thì, không chuyển mờ."""
        for k, val in self.variants.items():
            val.outputs[0].default_value = 1.0 if k == key else 0.0
            val.outputs[0].keyframe_insert("default_value", frame=f)
        for fc in fcurves(self.mat.node_tree):
            for kpnt in fc.keyframe_points:
                kpnt.interpolation = "CONSTANT"
        return self

    def talk(self, f0, f1, key="open", beat=(2, 2, 3, 2, 4, 2)):
        """Miệng mở-khép theo nhịp trong lúc nói câu thoại."""
        f, i, on = f0, 0, True
        while f < f1:
            self.face(f, key if on else None)
            f += beat[i % len(beat)]
            i, on = i + 1, not on
        return self.face(f1, None)

    def lipsync(self, voice, line, f0=None, f1=None, half=0.10, full=0.34, mouths=None, flap=False):
        """Miệng theo câu thoại. voice: nội dung audio/<cảnh>.json; line: câu thoại trong đó.

        mouths = (khép, hé, mở): tên biến thể của từng khẩu hình, None = bản vẽ gốc. Mặc định bản gốc là miệng khép;
        với bản vẽ gốc đang mở miệng thì dùng ("shut", "half", None).
        Câu có mốc từng âm (line["ph"], do tools/tts.py ghi) thì miệng theo đúng từng âm: xem mouth_track(). Không có thì
        theo độ to của giọng: flap = chia theo từng âm tiết (đỉnh âm lượng thì mở, giữa các tiếng thì hé, quãng nghỉ thì
        khép), tính theo mức to của chính câu đó; không flap thì theo ngưỡng cố định half/full.
        Chỉ đặt khoá trong [f0, f1] (mặc định cả câu), để hai hình của cùng nhân vật chia nhau một câu."""
        shut, mid, wide = mouths or getattr(self, "mouths", (None, "half", "open"))
        have = lambda k: k is None or k in self.variants
        fps, hz, env = bpy.context.scene.render.fps, voice["env_hz"], voice["env"]
        a, b = int(line["start"] * fps) + 1, int(line["end"] * fps) + 2
        cut = lambda f: env[int((f - 1) / fps * hz):max(int(f / fps * hz), int((f - 1) / fps * hz) + 1)] or [0]
        if line.get("ph"):
            st = mouth_track(line["ph"], a, b, fps)
            x = [max(cut(f)) for f in range(a, b)]                    # chỗ thật sự không có tiếng (âm cuối câu ngân dài,
            ref = sorted(x)[int(len(x) * 0.9)] or 1.0                 # quãng lặng giữa hai ý): miệng khép
            i = 0
            while i < len(x):
                j = i
                while j < len(x) and (x[j] < 0.05 * ref) == (x[i] < 0.05 * ref):
                    j += 1
                if x[i] < 0.05 * ref and (j - i >= 2 or i == 0 or j == len(x)):
                    st[i:j] = [0] * (j - i)
                i = j
            st.append(0)
        elif flap:
            x = [sum(cut(f)) / len(cut(f)) for f in range(a, b)]
            ref = sorted(x)[int(len(x) * 0.9)] or 1.0
            n = [t / ref for t in x]
            peak = lambda i: n[i] >= (n[i - 1] if i else 0) and n[i] >= (n[i + 1] if i + 1 < len(n) else 0)
            st = [0 if t < 0.22 else 2 if t >= 0.62 or (t >= 0.36 and peak(i)) else 1 for i, t in enumerate(n)]
            i = 0
            while i < len(st):                                        # không giữ một khẩu hình quá 4 khung liền
                j = i
                while j < len(st) and st[j] == st[i]:
                    j += 1
                if st[i] and j - i > 4:
                    k = (min if st[i] == 2 else max)(range(i + 1, j - 1), key=lambda q: n[q])
                    st[k] = 3 - st[i]
                    j = k + 1
                i = j
            st.append(0)
        else:
            st = [0 if f == b else 2 if max(cut(f)) > full else 1 if max(cut(f)) > half else 0 for f in range(a, b + 1)]
        last = "?"
        for f in range(max(a, f0 or a), min(b, f1 or b) + 1):
            key = (shut, mid, wide)[st[f - a]]
            if not have(key):                                         # thiếu khẩu hình hé: chỉ mở ở đỉnh từng tiếng, còn lại khép
                key = wide if st[f - a] == 2 and have(wide) else shut
            if key != last:
                self.face(f, key)
                last = key
        return self.face(min(b, f1 or b) + 1, shut)

    def blink(self, *frames, key="blink", hold=2):
        for f in frames:
            self.face(f, key).face(f + hold, None)
        return self

    def walk(self, f0, f1, a, b, scale=(1.0, 1.0), step=4, bob=0.004, rock=1.6, flip=False, stride=0.0, swing=0.0):
        """Đi từ a=(u,v) tới b: trượt, nhún và lắc nhẹ theo nhịp bước (kiểu rối giấy).

        stride, swing (độ): với Puppet, hai chân bước so le và hai tay đánh ngược chân."""
        k = 0
        for f in list(range(f0, f1, step)) + [f1]:
            t = (f - f0) / (f1 - f0)
            s = scale[0] + (scale[1] - scale[0]) * t
            up = k % 2 == 1 and f != f1
            self.at(f, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, s, tilt=(rock if up else -rock) * (f != f1),
                    lift=bob * s * up, flip=flip)
            if (stride or swing) and hasattr(self, "pose"):
                d = (1 if up else -1) * (f != f1)
                have = self.axis
                self.pose(f, **{n: v for n, v in (("leg_L", stride * d), ("leg_R", -stride * d), ("shin_L", -stride * 0.4 * d),
                                                  ("shin_R", stride * 0.4 * d), ("arm_L", -swing * d), ("arm_R", swing * d),
                                                  ("head", -rock * 0.6 * d)) if n in have})
            k += 1
        return self


# Xương của rối giấy: tên -> (khớp đầu, khớp cuối, xương cha, bán kính ảnh hưởng tính theo chiều cao hình, kéo dài)
BONES = {
    "spine": ("hip", "neck", None, 0.11, 1.0),
    "head": ("neck", "nose", "spine", 0.085, 2.3),
    "arm_R": ("shoulder_R", "elbow_R", "spine", 0.035, 1.0), "forearm_R": ("elbow_R", "hand_R", "arm_R", 0.035, 1.5),
    "arm_L": ("shoulder_L", "elbow_L", "spine", 0.035, 1.0), "forearm_L": ("elbow_L", "hand_L", "arm_L", 0.035, 1.5),
    "leg_R": ("hip_R", "knee_R", None, 0.05, 1.0), "shin_R": ("knee_R", "foot_R", "leg_R", 0.05, 1.15),
    "leg_L": ("hip_L", "knee_L", None, 0.05, 1.0), "shin_L": ("knee_L", "foot_L", "leg_L", 0.05, 1.15),
}


class Puppet(Cutout):
    """Hình cắt rời gập được ở khớp. Cần file <hình>.rig.json (toạ độ khớp, do tools/rig_cutouts.py ghi).

    pose(f, head=5, forearm_R=-20, ...): xoay xương (độ, dương = ngược chiều kim đồng hồ trên hình) ở khung f.
    variant(tên, png) + face(f, tên): đổi sang bản vẽ khác của cùng hình (miệng mở, mắt nhắm) ở khung f.
    """

    def __init__(self, name, png_path, plate, height, grid=0.012, only=None):
        img = bpy.data.images.load(str(png_path))
        rig = json.loads(Path(str(png_path)[:-4] + ".rig.json").read_text())
        W, H = rig["size"]
        self.plate = plate
        Cutout._n += 1
        self.depth = -0.004 * Cutout._n
        w = height * W / H
        kp = {n: Vector(((x / W - 0.5) * w, 0, (1 - y / H) * height)) for n, (x, y) in rig["kp"].items()}
        kp["hip"] = (kp["hip_L"] + kp["hip_R"]) / 2
        bones = {n: b for n, b in BONES.items() if (only is None or n in only) and b[0] in kp and b[1] in kp}
        radius = {n: rig.get("radius", {}).get(n, b[3]) for n, b in bones.items()}

        # lưới
        nx, nz = max(int(w / (height * grid)), 4), int(1 / grid)
        verts = [((i / nx - 0.5) * w, 0, j / nz * height) for j in range(nz + 1) for i in range(nx + 1)]
        faces = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i)
                 for j in range(nz) for i in range(nx)]
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        uv = me.uv_layers.new()
        for lp in me.loops:
            x, _, z = verts[lp.vertex_index]
            uv.data[lp.index].uv = (x / w + 0.5, z / height)
        flat_ob, _ = _plane(name + "_m", png_path, w, height, origin_bottom=True)
        self.mat = flat_ob.data.materials[0]
        me.materials.append(self.mat)
        bpy.data.objects.remove(flat_ob)
        self.mesh = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(self.mesh)

        # khung xương
        arm = bpy.data.objects.new(name + "_rig", bpy.data.armatures.new(name + "_rig"))
        bpy.context.scene.collection.objects.link(arm)
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.mode_set(mode="EDIT")
        seg = {}
        for n, (a, b, parent, _, ext) in bones.items():
            eb = arm.data.edit_bones.new(n)
            eb.head, eb.tail = kp[a], kp[a] + (kp[b] - kp[a]) * ext
            if (eb.tail - eb.head).length < 1e-4:
                eb.tail = eb.head + Vector((0, 0, 0.01 * height))
            seg[n] = (eb.head.copy(), eb.tail.copy())
            if parent in bones:
                eb.parent = arm.data.edit_bones[parent]
        eb = arm.data.edit_bones.new("still")                        # xương đứng yên, giữ phần hình ở xa các khớp
        eb.head, eb.tail = (0, 0, 0), (0, 0, 0.05 * height)
        bpy.ops.object.mode_set(mode="OBJECT")
        arm.data.bones.update()
        self.axis = {n: (arm.data.bones[n].matrix_local.to_3x3().inverted() @ Vector((0, 1, 0))).normalized() for n in bones}
        for pb in arm.pose.bones:
            pb.rotation_mode = "QUATERNION"

        # trọng số: mỗi đỉnh theo xương gần nhất, giảm dần theo khoảng cách; ở xa mọi xương thì đứng yên
        groups = {n: self.mesh.vertex_groups.new(name=n) for n in bones}
        still = self.mesh.vertex_groups.new(name="still")
        for i, v in enumerate(verts):
            p = Vector(v)
            ws = {}
            for n, (h, t) in seg.items():
                d = t - h
                k = max(0.0, min(1.0, (p - h).dot(d) / d.length_squared))
                dist = (p - (h + d * k)).length / height
                ws[n] = math.exp(-(dist / radius[n]) ** 2)
            tot = sum(ws.values()) + 0.02
            for n, x in ws.items():
                if x / tot > 0.004:
                    groups[n].add([i], x / tot, "REPLACE")
            still.add([i], 0.02 / tot, "REPLACE")
        self.mesh.parent = arm
        self.mesh.modifiers.new("rig", "ARMATURE").object = arm
        self.ob, self.arm = arm, arm
        arm.location.y = self.depth
        self.variants = {}
        self.show(1, False)

    def show(self, f, on=True):
        self.mesh.hide_render = not on
        self.mesh.keyframe_insert("hide_render", frame=f)
        return self

    def pose(self, f, **rot):
        for n, deg in rot.items():
            pb = self.arm.pose.bones[n]
            pb.rotation_quaternion = Quaternion(self.axis[n], math.radians(-deg))
            pb.keyframe_insert("rotation_quaternion", frame=f)
        return self

    def rest(self, f, *names):
        return self.pose(f, **{n: 0 for n in (names or self.axis)})

    def nod(self, voice, line, amount=4.0, bone="head"):
        """Đầu gật nhẹ theo nhịp giọng nói (cho hình không có biến thể miệng)."""
        fps, hz, env = bpy.context.scene.render.fps, voice["env_hz"], voice["env"]
        a, b = int(line["start"] * fps) + 1, int(line["end"] * fps) + 2
        self.pose(a - 2, **{bone: 0})
        for f in range(a, b, 3):
            i0 = int((f - 1) / fps * hz)
            v = sum(env[i0:i0 + 6]) / 6
            self.pose(f, **{bone: amount * (v * 2.2 - 0.45)})
        return self.pose(b + 3, **{bone: 0})


def tint(cutout, rgb):
    """Nhân màu một hình cắt (ánh hoàng hôn, ánh lửa) mà không đụng tới tranh nền."""
    nt = cutout.mat.node_tree
    em = next(n for n in nt.nodes if n.type == "EMISSION")
    mul = nt.nodes.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = rgb
    nt.links.new(em.inputs["Color"].links[0].from_socket, mul.inputs[0])
    nt.links.new(mul.outputs[0], em.inputs["Color"])
    cutout._tint = mul
    return cutout


def mark(plate, u, v, w, h, color, f_on, name="mark", f_off=None, depth=-0.001):
    """Một vệt màu nhỏ trên tranh nền (vết khắc, giọt nước...), hiện ra từ khung f_on (tới f_off nếu có).
    depth: -0.001 là sát tranh nền (sau nhân vật); âm hơn mọi hình cắt thì nằm trước tất cả (chớp sáng cả khung)."""
    x, z = plate.xz(u, v)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    nt.nodes.clear()
    em, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    em.inputs["Color"].default_value = (*color, 1)
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = (x, depth, z)
    ob.hide_render = True
    ob.keyframe_insert("hide_render", frame=1)
    ob.hide_render = False
    ob.keyframe_insert("hide_render", frame=f_on)
    if f_off:
        ob.hide_render = True
        ob.keyframe_insert("hide_render", frame=f_off)
    return ob


class Glow:
    """Quầng sáng cộng thêm lên tranh (đuốc, bếp lửa): đĩa tròn bán kính r, sáng nhất ở tâm, tắt dần ra mép.

    depth: -0.0015 = nằm sát tranh nền, sau nhân vật (ánh sáng hắt lên tường, lên cỏ); âm hơn các hình cắt = quầng trước
    ngọn lửa. flicker(f0, f1): bập bùng; at(f, u, v): dời theo người cầm đuốc; show(f, on)."""
    _n = 0

    def __init__(self, plate, u, v, r, color=(1.0, 0.55, 0.16), strength=0.5, depth=-0.0015, name="glow"):
        Glow._n += 1
        self.plate, self.depth, self.strength = plate, depth - 0.00001 * Glow._n, strength
        name = f"{name}{Glow._n}"
        me = bpy.data.meshes.new(name)
        me.from_pydata([(-r, 0, -r), (r, 0, -r), (r, 0, r), (-r, 0, r)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new()
        for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[i].uv = c
        m = bpy.data.materials.new(name)
        try:
            m.use_nodes = True
        except Exception:
            pass
        nt = m.node_tree
        nt.nodes.clear()
        N = nt.nodes.new
        co, sub, ln = N("ShaderNodeTexCoord"), N("ShaderNodeVectorMath"), N("ShaderNodeVectorMath")
        sub.operation, ln.operation = "SUBTRACT", "LENGTH"
        sub.inputs[1].default_value = (0.5, 0.5, 0.0)
        fall, sq, mul = N("ShaderNodeMath"), N("ShaderNodeMath"), N("ShaderNodeMath")
        fall.operation, fall.use_clamp = "MULTIPLY_ADD", True               # 1 - 2 * khoảng cách tới tâm
        fall.inputs[1].default_value, fall.inputs[2].default_value = -2.0, 1.0
        sq.operation, mul.operation = "POWER", "MULTIPLY"
        sq.inputs[1].default_value = 2.0
        self.val = N("ShaderNodeValue")
        self.val.outputs[0].default_value = strength
        em, tr, add, out = N("ShaderNodeEmission"), N("ShaderNodeBsdfTransparent"), N("ShaderNodeAddShader"), N("ShaderNodeOutputMaterial")
        em.inputs["Color"].default_value = (*color, 1)
        L = nt.links.new
        L(co.outputs["UV"], sub.inputs[0]); L(sub.outputs[0], ln.inputs[0]); L(ln.outputs["Value"], fall.inputs[0])
        L(fall.outputs[0], sq.inputs[0]); L(sq.outputs[0], mul.inputs[0]); L(self.val.outputs[0], mul.inputs[1])
        L(mul.outputs[0], em.inputs["Strength"]); L(tr.outputs[0], add.inputs[0]); L(em.outputs[0], add.inputs[1])
        L(add.outputs[0], out.inputs["Surface"])
        me.materials.append(m)
        self.ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(self.ob)
        self.at(1, u, v)
        self.show(1, False)

    def at(self, f, u, v, scale=1.0):
        x, z = self.plate.xz(u, v)
        self.ob.location = (x, self.depth, z)
        self.ob.scale = (scale, 1, scale)
        for p in ("location", "scale"):
            self.ob.keyframe_insert(p, frame=f)
        return self

    def show(self, f, on=True):
        self.ob.hide_render = not on
        self.ob.keyframe_insert("hide_render", frame=f)
        return self

    def cut(self, f):
        """Gọi trước at(f, ...) ở chỗ cắt cảnh: giữ vị trí cũ tới khung f-1 (như Cutout.cut)."""
        self.ob["cuts"] = [*self.ob.get("cuts", []), int(f)]
        for fc in fcurves(self.ob):
            if fc.data_path in ("location", "scale"):
                before = [k for k in fc.keyframe_points if k.co[0] < f - 1]
                if before:
                    fc.keyframe_points.insert(f - 1, max(before, key=lambda k: k.co[0]).co[1])
        return self

    def level(self, f, k=1.0):
        self.val.outputs[0].default_value = self.strength * k
        self.val.outputs[0].keyframe_insert("default_value", frame=f)
        return self

    def flicker(self, f0, f1, seed=0, step=3, depth=0.28):
        """Bập bùng: độ sáng đổi ngẫu nhiên quanh mức gốc (±depth), mỗi step khung một mốc."""
        import random
        rnd = random.Random(seed * 7919 + Glow._n)
        for f in range(f0, f1 + 1, step):
            self.level(f, 1 - depth + 2 * depth * rnd.random())
        return self


def camera(sc, f, plate, u, v, w, linear=True, roll=0.0):
    """Máy nhìn vào điểm (u, v) của tranh, khung hình rộng w lần bề ngang tranh. roll: nghiêng máy (độ)."""
    cam = sc.camera
    cam.rotation_euler = (math.radians(90), math.radians(roll), 0)
    cam.keyframe_insert("rotation_euler", frame=f)
    x, z = plate.xz(u, v)
    r = sc.render
    hv = w * r.resolution_y / r.resolution_x / 2 / plate.H                 # nửa chiều cao khung, tính theo v
    v0, v1 = getattr(plate, "v0", 0.0), getattr(plate, "v1", 1.0)
    if u - w / 2 < -1e-4 or u + w / 2 > 1 + 1e-4 or v - hv < v0 - 1e-4 or v + hv > v1 + 1e-4:
        print(f"!! khung {f}: máy nhìn ra ngoài tranh {plate.ob.name}: u {u - w / 2:.3f}..{u + w / 2:.3f}, v {v - hv:.3f}..{v + hv:.3f} "
              f"(tranh: v {v0:.3f}..{v1:.3f})")
    if cam.data.type == "ORTHO":
        cam.location = (x, -3.0, z)
        cam.data.ortho_scale = w
        cam.data.keyframe_insert("ortho_scale", frame=f)
    else:
        cam.location = (x, -w / 0.72, z)
    cam.keyframe_insert("location", frame=f)
    if linear:
        for fc in fcurves(cam) + fcurves(cam.data):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def smooth(sc):
    """Làm mềm mọi chuyển động đã đặt mốc, để render được ở các thời điểm lẻ giữa hai khung (30 hình/giây thay vì 12).

    Đường cong bậc ba đi qua đúng các mốc (kiểu PCHIP: không vọt quá mốc nào): máy và hình tăng, giảm tốc êm ở chỗ đổi hướng
    hay dừng lại. Chỗ cắt cảnh (hai mốc máy cách nhau một khung; hoặc Cutout.cut) thì nhảy tức thì, không lướt qua ở giữa.
    Trả về danh sách khung mở đầu các cú cắt máy."""
    cam = sc.camera
    jumps = set()

    def run(fc, cuts):
        ks = sorted(fc.keyframe_points, key=lambda k: k.co[0])
        if len(ks) < 2 or ks[0].interpolation == "CONSTANT" and all(k.interpolation == "CONSTANT" for k in ks):
            return
        x, y = [k.co[0] for k in ks], [k.co[1] for k in ks]
        n = len(ks)
        hop = [x[i + 1] - x[i] <= 1.01 if cuts is None else (x[i + 1] - x[i] <= 1.01 and round(x[i + 1]) in cuts) for i in range(n - 1)]
        for i in range(n - 1):                                            # chuyển động đi tới sát cú cắt, không khựng ở khung cuối của shot
            if hop[i]:
                x[i] = x[i + 1] - 0.02
                ks[i].co[0] = x[i]
        d = [0.0 if hop[i] else (y[i + 1] - y[i]) / max(x[i + 1] - x[i], 1e-6) for i in range(n - 1)]
        for i in range(n):
            le = i > 0 and not hop[i - 1]
            ri = i < n - 1 and not hop[i]
            if le and ri:                                                 # mốc giữa: trung bình điều hoà; đổi chiều hay dừng lại thì bằng 0
                a, b, ha, hb = d[i - 1], d[i], x[i] - x[i - 1], x[i + 1] - x[i]
                w1, w2 = 2 * hb + ha, hb + 2 * ha
                m = 0.0 if a * b <= 0 else (w1 + w2) / (w1 / a + w2 / b)
            else:
                m = d[i - 1] if le else d[i] if ri else 0.0
            k = ks[i]
            if k.interpolation == "CONSTANT" and cuts is not None:
                continue
            k.interpolation = "CONSTANT" if i < n - 1 and hop[i] else "BEZIER"
            k.handle_left_type = k.handle_right_type = "FREE"
            hl, hr = (x[i] - x[i - 1]) / 3 if i else 1.0, (x[i + 1] - x[i]) / 3 if i < n - 1 else 1.0
            k.handle_left, k.handle_right = (x[i] - hl, y[i] - m * hl), (x[i] + hr, y[i] + m * hr)

    for own in (cam, cam.data):
        for fc in fcurves(own):
            ks = sorted(fc.keyframe_points, key=lambda k: k.co[0])
            jumps |= {round(b.co[0]) for a, b in zip(ks, ks[1:]) if b.co[0] - a.co[0] <= 1.01}
            run(fc, None)
    for ob in bpy.data.objects:
        if ob == cam:
            continue
        cuts = set(ob.get("cuts", [])) | jumps
        for fc in fcurves(ob):
            if fc.data_path != "hide_render":
                run(fc, cuts)
    for m in bpy.data.materials:
        if m.node_tree:
            for fc in fcurves(m.node_tree):
                run(fc, jumps)
    return sorted(jumps)
