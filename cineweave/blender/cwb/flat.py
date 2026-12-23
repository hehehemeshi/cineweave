"""Sân khấu 2D: tranh nền là tấm phẳng, nhân vật là hình cắt rời (PNG trong suốt), máy lia/đẩy trên tranh.

Toạ độ trên tranh nền: u từ trái (0) sang phải (1), v từ trên (0) xuống dưới (1). Bề ngang tranh = 1 đơn vị.
"""
import math

import bpy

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

    def walk(self, f0, f1, a, b, scale=(1.0, 1.0), step=4, bob=0.004, rock=1.6, flip=False):
        """Đi từ a=(u,v) tới b: trượt, nhún và lắc nhẹ theo nhịp bước (kiểu rối giấy)."""
        k = 0
        for f in list(range(f0, f1, step)) + [f1]:
            t = (f - f0) / (f1 - f0)
            s = scale[0] + (scale[1] - scale[0]) * t
            up = k % 2 == 1 and f != f1
            self.at(f, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, s, tilt=(rock if up else -rock) * (f != f1),
                    lift=bob * s * up, flip=flip)
            k += 1
        return self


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
