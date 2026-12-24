"""Sân khấu 2D: tranh nền là tấm phẳng, nhân vật là hình cắt rời (PNG trong suốt), máy lia/đẩy trên tranh.

Toạ độ trên tranh nền: u từ trái (0) sang phải (1), v từ trên (0) xuống dưới (1). Bề ngang tranh = 1 đơn vị.
"""
import json
import math
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

from .toon import fcurves


def new_scene(fps=12, res=(1280, 720), paper=(0.86, 0.82, 0.72)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 6, False
    sc.cycles.transparent_max_bounces = 12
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
    """Tranh nền. Nhiều tranh thì đặt cách nhau theo trục X (x0)."""

    def __init__(self, name, img_path, x0=0.0):
        img = bpy.data.images.load(str(img_path))
        self.H = img.size[1] / img.size[0]
        self.x0 = x0
        self.ob, _ = _plane(name, img_path, 1.0, self.H)
        self.ob.location.x = x0

    def xz(self, u, v):
        return self.x0 + u - 0.5, (0.5 - v) * self.H


class Cutout:
    """Hình cắt rời, gốc ở giữa đáy (bàn chân). height: chiều cao tính theo bề ngang tranh nền."""
    _n = 0

    def __init__(self, name, png_path, plate, height):
        img = bpy.data.images.load(str(png_path))
        self.plate = plate
        Cutout._n += 1
        self.depth = -0.004 * Cutout._n
        self.ob, _ = _plane(name, png_path, height * img.size[0] / img.size[1], height, origin_bottom=True)
        self.ob.location.y = self.depth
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
        for fc in fcurves(self.ob):
            if fc.data_path in ("location", "scale", "rotation_euler"):
                before = [k for k in fc.keyframe_points if k.co[0] < f - 1]
                if before:
                    fc.keyframe_points.insert(f - 1, max(before, key=lambda k: k.co[0]).co[1])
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

    def variant(self, key, png_path):
        nt = self.mat.node_tree
        base = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
        em = next(n for n in nt.nodes if n.type == "EMISSION")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image, tex.extension = bpy.data.images.load(str(png_path)), "CLIP"
        val, mix = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeMixRGB")
        val.outputs[0].default_value = 0
        prev = em.inputs["Color"].links[0].from_socket
        nt.links.new(val.outputs[0], mix.inputs["Fac"])
        nt.links.new(prev, mix.inputs[1])
        nt.links.new(tex.outputs["Color"], mix.inputs[2])
        nt.links.new(mix.outputs[0], em.inputs["Color"])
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

    def lipsync(self, voice, line, f0=None, f1=None, half=0.10, full=0.34):
        """Miệng theo độ to của giọng. voice: nội dung audio/<cảnh>.json; line: câu thoại trong đó.

        Chỉ đặt khoá trong [f0, f1] (mặc định cả câu), để hai hình của cùng nhân vật chia nhau một câu."""
        fps, hz, env = bpy.context.scene.render.fps, voice["env_hz"], voice["env"]
        a, b = int(line["start"] * fps) + 1, int(line["end"] * fps) + 2
        last = "?"
        for f in range(max(a, f0 or a), min(b, f1 or b) + 1):
            i0, i1 = int((f - 1) / fps * hz), max(int(f / fps * hz), int((f - 1) / fps * hz) + 1)
            v = max(env[i0:i1] or [0]) if f < b else 0
            key = "open" if v > full else "half" if v > half else None
            if key not in self.variants:
                key = "open" if key and "open" in self.variants else None
            if key != last:
                self.face(f, key)
                last = key
        return self.face(min(b, f1 or b) + 1, None)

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

    def blink(self, *frames, key="blink", hold=2):
        for f in frames:
            self.face(f, key).face(f + hold, None)
        return self


def tint(cutout, rgb):
    """Nhân màu một hình cắt (ánh hoàng hôn, ánh lửa) mà không đụng tới tranh nền."""
    ob = getattr(cutout, "mesh", None) or cutout.ob
    nt = ob.data.materials[0].node_tree
    tex = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    em = next(n for n in nt.nodes if n.type == "EMISSION")
    mul = nt.nodes.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = rgb
    nt.links.new(tex.outputs["Color"], mul.inputs[0])
    nt.links.new(mul.outputs[0], em.inputs["Color"])
    return cutout


def mark(plate, u, v, w, h, color, f_on, name="mark"):
    """Một vệt màu nhỏ trên tranh nền (vết khắc, giọt nước...), hiện ra từ khung f_on."""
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
    ob.location = (x, -0.001, z)
    ob.hide_render = True
    ob.keyframe_insert("hide_render", frame=1)
    ob.hide_render = False
    ob.keyframe_insert("hide_render", frame=f_on)
    return ob


def camera(sc, f, plate, u, v, w, linear=True):
    """Máy nhìn vào điểm (u, v) của tranh, khung hình rộng w lần bề ngang tranh."""
    cam = sc.camera
    x, z = plate.xz(u, v)
    cam.location = (x, -w / 0.72, z)
    cam.keyframe_insert("location", frame=f)
    if linear:
        for fc in fcurves(cam):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
