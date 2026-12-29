"""Vật liệu cel-shading, khối cơ bản và khớp. Mọi thứ tạo qua bpy.data (không cần giao diện)."""
import math

import bmesh
import bpy


def rgb(h):
    """'#rrggbb' (sRGB) -> RGBA tuyến tính cho Blender."""
    h = h.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


def mat(hexcol, flat=False):
    """Vật liệu 2 tông: nền phẳng (nhân với scene['cw_ambient']) + mảng sáng Toon theo đèn mặt trời.

    flat=True: chỉ màu phẳng, không nhận sáng (nước, mây, mắt).
    """
    name = f"cw_{'flat' if flat else 'toon'}_{hexcol.lstrip('#')}"
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    nt.nodes.clear()
    col = rgb(hexcol)
    m.diffuse_color = col
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    amb = nt.nodes.new("ShaderNodeAttribute")
    amb.attribute_type = "VIEW_LAYER"
    amb.attribute_name = "cw_ambient"
    mul = nt.nodes.new("ShaderNodeMixRGB")
    mul.blend_type = "MULTIPLY"
    mul.inputs["Fac"].default_value = 1.0
    mul.inputs["Color1"].default_value = col
    nt.links.new(amb.outputs["Color"], mul.inputs["Color2"])
    nt.links.new(mul.outputs["Color"], em.inputs["Color"])
    if flat:
        em.inputs["Strength"].default_value = 1.3
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        return m
    toon = nt.nodes.new("ShaderNodeBsdfToon")
    toon.inputs["Color"].default_value = col
    toon.inputs["Size"].default_value = 0.62
    toon.inputs["Smooth"].default_value = 0.03
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(em.outputs["Emission"], add.inputs[0])
    nt.links.new(toon.outputs["BSDF"], add.inputs[1])
    nt.links.new(add.outputs["Shader"], out.inputs["Surface"])
    return m


def joint(name, parent=None, loc=(0, 0, 0), coll=None):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_size = 0.05
    ob.location = loc
    ob.parent = parent
    if coll:
        coll.objects.link(ob)
    return ob


def prim(kind, name, color, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), parent=None,
         coll=None, seg=16, r1=1.0, r2=1.0, top=False, lines=True, flat=False, smooth=None,
         mesh=None):
    """Tạo một khối. kind: sphere | ico | cube | cone (r1 đáy, r2 đỉnh) | grid.

    top=True: gốc nằm ở đỉnh, khối kéo xuống -Z (dùng cho tay chân treo từ khớp).
    lines=False: Freestyle không vẽ nét cho khối này.
    """
    if mesh is None:
        bm = bmesh.new()
        if kind == "sphere":
            bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(6, seg // 2 + 2), radius=1)
        elif kind == "ico":
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
        elif kind == "cube":
            bmesh.ops.create_cube(bm, size=2)
        elif kind == "cone":
            bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=2)
        elif kind == "grid":
            bmesh.ops.create_grid(bm, x_segments=seg, y_segments=seg, size=1)
        else:
            raise ValueError(kind)
        if top:
            bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, -1))
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        if smooth is None:
            smooth = kind in ("sphere", "ico", "cone")
        if smooth:
            mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        if not lines:
            no_lines(mesh)
        mesh.materials.append(mat(color, flat=flat))
    ob = bpy.data.objects.new(name, mesh)
    ob.location = loc
    ob.scale = scale
    ob.rotation_euler = [math.radians(a) for a in rot]
    ob.parent = parent
    if coll:
        coll.objects.link(ob)
    return ob


def no_lines(mesh):
    a = mesh.attributes.get("freestyle_face") or mesh.attributes.new("freestyle_face", "BOOLEAN", "FACE")
    a.data.foreach_set("value", [True] * len(mesh.polygons))


def fcurves(ob):
    ad = ob.animation_data
    if not ad or not ad.action:
        return []
    a = ad.action
    try:
        return list(a.fcurves)
    except AttributeError:
        out = []
        for layer in a.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out += list(cb.fcurves)
        return out


def loop(ob):
    """Lặp vô hạn mọi đường cong chuyển động của ob (dùng cho khói, lá lay trong asset)."""
    for fc in fcurves(ob):
        fc.modifiers.new("CYCLES")


def new_collection(name):
    old = bpy.data.collections.get(name)
    if old:
        bpy.data.collections.remove(old)
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def save_asset(coll, path):
    """Ghi riêng collection này (và mọi thứ nó cần) ra một file .blend, đánh dấu là asset."""
    coll.asset_mark()
    bpy.data.libraries.write(str(path), {coll}, fake_user=True, compress=True)
