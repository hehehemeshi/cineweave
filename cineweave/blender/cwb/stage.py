"""Sân khấu: thiết lập cảnh quay, ánh sáng theo giờ, nạp asset từ thư viện, diễn viên, máy quay."""
import math
import random
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

from .toon import fcurves, rgb

LIB = Path(__file__).resolve().parent.parent / "library"
OFFSTAGE = (0, 0, -60)

# Giờ trong ngày = preset ánh sáng áp lên CÙNG một bối cảnh.
# sun_from: hướng mặt trời (độ, 0 = đông/+X, 90 = bắc/+Y); elev: độ cao; ambient: màu nền nhân vào mọi vật liệu.
LIGHTS = {
    "afternoon": dict(sun_from=215, elev=38, sun="#fff1d6", power=2.1, ambient="#b9bfc4",
                      sky_top="#6fa9e0", sky_low="#e6f1df"),
    "dawn": dict(sun_from=10, elev=9, sun="#ffc9a0", power=1.7, ambient="#9a98b4",
                 sky_top="#7f93cf", sky_low="#f9cfb0"),
    "evening": dict(sun_from=178, elev=6, sun="#ff8a4a", power=1.9, ambient="#8d7790",
                    sky_top="#39457d", sky_low="#f39455"),
    "midnight": dict(sun_from=140, elev=50, sun="#9db4e8", power=0.7, ambient="#3d4668",
                     sky_top="#0d1230", sky_low="#27305a"),
}


def new_scene(fps=12, res=(1280, 720), samples=12):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.max_bounces = 0
    sc.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    r.resolution_x, r.resolution_y = res
    r.resolution_percentage = 100
    r.fps = fps
    r.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "Standard"
    try:
        sc.view_settings.look = "None"
    except Exception:
        pass
    # nét viền kiểu vẽ tay
    r.use_freestyle = True
    r.line_thickness_mode = "ABSOLUTE"
    r.line_thickness = 1.5
    vl = sc.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("cw")
    ls.select_silhouette = ls.select_border = True
    ls.select_crease = True
    fs.crease_angle = math.radians(120)
    ls.select_by_face_marks = True
    ls.face_mark_negation = "EXCLUSIVE"
    ls.face_mark_condition = "ONE"
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("cw_line")
    st = ls.linestyle
    st.color = rgb("#2b2320")[:3]
    st.thickness = 1.6
    return sc


def light(sc, preset):
    p = LIGHTS[preset]
    sc["cw_ambient"] = list(rgb(p["ambient"]))[:3]
    sun = bpy.data.objects.get("cw_sun")
    if sun is None:
        sun = bpy.data.objects.new("cw_sun", bpy.data.lights.new("cw_sun", "SUN"))
        sc.collection.objects.link(sun)
    a, e = math.radians(p["sun_from"]), math.radians(p["elev"])
    travel = -Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
    sun.rotation_euler = travel.to_track_quat("-Z", "Y").to_euler()
    sun.data.energy = p["power"]
    sun.data.color = rgb(p["sun"])[:3]
    sun.data.angle = 0.0
    w = sc.world or bpy.data.worlds.new("cw_world")
    sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -0.02, 0.55
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = rgb(p["sky_low"])
    ramp.color_ramp.elements[1].color = rgb(p["sky_top"])
    lp = nt.nodes.new("ShaderNodeLightPath")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(lp.outputs["Is Camera Ray"], bg.inputs["Strength"])   # trời chỉ để nhìn, không chiếu sáng
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _load(asset_id, link):
    path = LIB / f"{asset_id}.blend"
    with bpy.data.libraries.load(str(path), link=link) as (src, dst):
        dst.collections = [asset_id]
    return dst.collections[0]


def link_set(sc, asset_id):
    """Bối cảnh tĩnh: LINK (không sao chép). Sửa file asset thì mọi cảnh quay đổi theo."""
    coll = _load(asset_id, link=True)
    inst = bpy.data.objects.new(asset_id, None)
    inst.instance_type = "COLLECTION"
    inst.instance_collection = coll
    sc.collection.objects.link(inst)
    return inst


def attach(sc, asset_id, parent, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Gắn đạo cụ vào một bộ phận (ví dụ bàn tay)."""
    inst = link_set(sc, asset_id)
    inst.parent = parent
    inst.location = loc
    inst.rotation_euler = [math.radians(a) for a in rot]
    return inst


class Actor:
    """Diễn viên: APPEND asset rồi đặt khoá chuyển động lên các khớp. Góc tính bằng độ (XYZ)."""

    def __init__(self, sc, asset_id):
        self.id = asset_id
        coll = _load(asset_id, link=False)
        sc.collection.children.link(coll)
        self.o = {o.name.split("/", 1)[1]: o for o in coll.all_objects}
        self.root = self.o["root"]
        self.loc = Vector(OFFSTAGE)
        self.heading = 0.0
        self.pose = {k: (0.0, 0.0, 0.0) for k in self.o
                     if self.o[k].type == "EMPTY" and k not in ("root", "hips", "sword", "body")
                     and not k.startswith("hand")}
        self.hips_z = self.o["hips"].location.z if "hips" in self.o else None
        self._hips0 = self.hips_z
        self._mouth0 = tuple(self.o["mouth"].scale) if "mouth" in self.o else None
        self._eye0 = tuple(self.o["eye.L"].scale) if "eye.L" in self.o else None

    # --- trạng thái
    def set(self, loc=None, heading=None, drop=None, **joints):
        """joints: tên khớp dùng '_' thay '.', ví dụ shoulder_R=(-70, 0, 20). drop: hạ hông (m) để quỳ/ngồi."""
        if loc is not None:
            self.loc = Vector(loc) if len(loc) == 3 else Vector((*loc, 0))
        if heading is not None:
            self.heading = heading
        if drop is not None:
            self.hips_z = self._hips0 - drop
        for k, v in joints.items():
            k = k.replace("_", ".")
            assert k in self.pose, f"{self.id}: không có khớp {k}"
            self.pose[k] = tuple(v)
        return self

    def key(self, f, **changes):
        """Đặt khoá toàn bộ tư thế tại khung f."""
        self.set(**changes)
        if not getattr(self, "carried", False):
            self.root.location = self.loc
            self.root.rotation_euler = (0, 0, math.radians(self.heading))
            self.root.keyframe_insert("location", frame=f)
            self.root.keyframe_insert("rotation_euler", frame=f)
        if self.hips_z is not None:
            self.o["hips"].location.z = self.hips_z
            self.o["hips"].keyframe_insert("location", frame=f)
        for k, v in self.pose.items():
            self.o[k].rotation_euler = [math.radians(a) for a in v]
            self.o[k].keyframe_insert("rotation_euler", frame=f)
        return self

    def cut(self, f, **changes):
        """Chuyển cảnh: giữ tư thế cũ tới f-1 rồi nhảy sang tư thế mới ở f."""
        self.key(f - 1)
        return self.key(f, **changes)

    def exit(self, f):
        return self.cut(f, loc=OFFSTAGE)

    def walk(self, f0, f1, to, stride=0.62, swing=26, arms=True, step=2, stop=True):
        """Đi thẳng tới điểm `to`, chân (và tay) đánh theo chu kỳ bước."""
        a = self.loc.copy()
        b = Vector((*to, 0)) if len(to) == 2 else Vector(to)
        d = b - a
        self.heading = math.degrees(math.atan2(d.y, d.x)) + 90
        dist = d.length
        base = dict(self.pose)
        for f in list(range(f0, f1, step)) + [f1]:
            t = (f - f0) / max(1, f1 - f0)
            ph = getattr(self, "_phase", 0.0) + t * dist / stride * math.pi
            last = stop and f == f1
            s = math.sin(ph) * (0 if last else 1)
            self.loc = a + d * t
            self.pose["hip.L"] = (-swing * s, 0, 0)
            self.pose["hip.R"] = (swing * s, 0, 0)
            self.pose["knee.L"] = (max(0, -math.cos(ph)) * swing * 1.3 * (not last), 0, 0)
            self.pose["knee.R"] = (max(0, math.cos(ph)) * swing * 1.3 * (not last), 0, 0)
            if arms:
                for side, sg in (("L", 1), ("R", -1)):
                    bx, by, bz = base[f"shoulder.{side}"]
                    if abs(bx) < 15:                    # tay đang tự do thì mới đánh
                        self.pose[f"shoulder.{side}"] = (bx + sg * swing * 0.7 * s, by, bz)
            self.loc.z = a.z + d.z * t + abs(math.sin(ph)) * 0.025
            self.key(f)
        self._phase = 0.0 if stop else ph
        for k in ("shoulder.L", "shoulder.R"):
            self.pose[k] = base[k]
        return self

    def carry(self, by, loc, z_axis, front):
        """Được bế: gắn vào một khớp của diễn viên khác. z_axis: hướng trục thân, front: hướng mặt (hệ của khớp)."""
        z = Vector(z_axis).normalized()
        y = -(Vector(front) - Vector(front).dot(z) * z).normalized()
        x = y.cross(z)
        m = Matrix((x, y, z)).transposed()
        self.root.parent = by
        self.root.location = loc
        self.root.rotation_euler = m.to_euler()
        self.carried = True
        return self

    def reach(self, side, target):
        """Đưa bàn tay tới một điểm trong không gian (IK 2 khúc, giải tích). Gọi sau key() của tư thế thân."""
        bpy.context.view_layer.update()
        sh, el = self.o[f"shoulder.{side}"], self.o[f"elbow.{side}"]
        ua, fa = -el.location.z, -self.o[f"hand.{side}"].location.z + 0.04
        base = sh.parent.matrix_world @ Matrix.Translation(sh.location)
        p = base.inverted() @ Vector(target)
        s = base.to_scale().x
        dist = min(p.length, (ua + fa) * 0.995)
        cg = (ua * ua + fa * fa - dist * dist) / (2 * ua * fa)
        b = math.pi - math.acos(max(-1, min(1, cg)))
        h0 = Vector((0, -fa * math.sin(b), -ua - fa * math.cos(b)))
        e = h0.rotation_difference(p).to_euler()
        self.pose[f"shoulder.{side}"] = tuple(math.degrees(a) for a in e)
        self.pose[f"elbow.{side}"] = (-math.degrees(b), 0, 0)
        return self

    # --- mặt
    def talk(self, f0, f1, seed=1):
        m = self.o["mouth"]
        rnd = random.Random(seed)
        x, y, z = self._mouth0
        m.scale = self._mouth0
        m.keyframe_insert("scale", frame=f0 - 1)
        for f in range(f0, f1, 2):
            op = rnd.choice((0.6, 1.8, 2.8, 3.4, 1.0))
            m.scale = (x * rnd.uniform(0.65, 1.0), y, z * op)
            m.keyframe_insert("scale", frame=f)
        m.scale = self._mouth0
        m.keyframe_insert("scale", frame=f1)

    def blink(self, *frames):
        for s in ("L", "R"):
            e = self.o[f"eye.{s}"]
            x, y, z = self._eye0
            for f in frames:
                for ff, zz in ((f - 1, z), (f, z * 0.12), (f + 1, z)):
                    e.scale = (x, y, zz)
                    e.keyframe_insert("scale", frame=ff)

    def eyes(self, f, openness):
        """Mở mắt 1.0, nhắm 0.1; dùng cho ánh mắt 'xa xăm', mệt."""
        for s in ("L", "R"):
            e = self.o[f"eye.{s}"]
            x, y, z = self._eye0
            e.scale = (x, y, z * openness)
            e.keyframe_insert("scale", frame=f)


class Camera:
    def __init__(self, sc, name, lens=35, fstop=None):
        self.sc = sc
        self.ob = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        self.ob.data.lens = lens
        self.tgt = bpy.data.objects.new(name + "_target", None)
        sc.collection.objects.link(self.ob)
        sc.collection.objects.link(self.tgt)
        c = self.ob.constraints.new("TRACK_TO")
        c.target = self.tgt
        c.track_axis, c.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
        if fstop:
            self.ob.data.dof.use_dof = True
            self.ob.data.dof.focus_object = self.tgt
            self.ob.data.dof.aperture_fstop = fstop

    def key(self, f, pos, look, linear=False):
        self.ob.location, self.tgt.location = pos, look
        self.ob.keyframe_insert("location", frame=f)
        self.tgt.keyframe_insert("location", frame=f)
        if linear:
            for o in (self.ob, self.tgt):
                for fc in fcurves(o):
                    for kp in fc.keyframe_points:
                        kp.interpolation = "LINEAR"
        return self

    def start(self, f):
        """Máy này bắt đầu ghi từ khung f (marker gắn camera -> tự chuyển máy khi render)."""
        m = self.sc.timeline_markers.new(self.ob.name, frame=f)
        m.camera = self.ob
        if self.sc.camera is None:
            self.sc.camera = self.ob
        return self
