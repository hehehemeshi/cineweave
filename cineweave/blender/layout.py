"""Xuất KHUNG PHỐI CẢNH cho hoạ sĩ / model ảnh: Blender chỉ lo bố cục, tranh do model ảnh vẽ MỘT LẦN.

    python layout.py s1_1        ->  layout/s1-1/<shot>/
        bg_line.png    nét phối cảnh của bối cảnh, không có nhân vật   (đầu vào ControlNet lineart)
        bg_depth.png   bản đồ độ sâu của bối cảnh, gần = trắng          (đầu vào ControlNet depth)
        blockout.png   bản dựng khối có nhân vật                         (chỉ để tham khảo vị trí, cỡ người)
        figures.json   mỗi nhân vật: khung bao trên màn hình (0-1, gốc trên-trái) và cỡ so với khung hình
    Shot có máy chuyển động được xuất ở khung đầu (a) và khung cuối (b).
"""
import importlib
import json
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cwb.toon import fcurves  # noqa: E402


def override(name, depth=None):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1, 1, 1, 1)
    if depth:
        cd = nt.nodes.new("ShaderNodeCameraData")
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = depth
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 1.0, 0.0
        nt.links.new(cd.outputs["View Z Depth"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def white_world(sc, on, color=(1, 1, 1, 1)):
    bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    if not hasattr(white_world, "links"):
        white_world.links = [(l.from_socket, l.to_socket) for l in sc.world.node_tree.links
                             if l.to_node == bg]
    for l in list(sc.world.node_tree.links):
        if l.to_node == bg:
            sc.world.node_tree.links.remove(l)
    if on:
        bg.inputs["Color"].default_value = color
        bg.inputs["Strength"].default_value = 1.0
    else:
        for a, b in white_world.links:
            sc.world.node_tree.links.new(a, b)


def bbox(sc, cam, coll):
    pts = []
    for o in coll.all_objects:
        if o.type == "MESH":
            pts += [world_to_camera_view(sc, cam, o.matrix_world @ Vector(c)) for c in o.bound_box]
    xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
    if max(zs) <= 0 or max(xs) < 0 or min(xs) > 1 or max(ys) < 0 or min(ys) > 1:
        return None
    return dict(x0=round(min(xs), 3), y0=round(1 - max(ys), 3), x1=round(max(xs), 3), y1=round(1 - min(ys), 3),
                height_frac=round(max(ys) - min(ys), 3), distance_m=round(sum(zs) / len(zs), 2))


def main(scene):
    mod = importlib.import_module(f"scenes.{scene}")
    sc = mod.build()
    vl = sc.view_layers[0]
    actors = [c for c in sc.collection.children]
    cams = {m.name: m.camera for m in sc.timeline_markers}
    line, depth = override("cw_line_only"), override("cw_depth", depth=(1.0, 45.0))
    for name, f0, f1 in mod.SHOTS:
        cam = cams[name]
        moving = any(len(fc.keyframe_points) > 1 for o in (cam, cam.constraints[0].target) for fc in fcurves(o))
        for tag, f in ((("a", f0), ("b", f1)) if moving else (("", f0 + (f1 - f0) // 2),)):
            out = HERE / "layout" / mod.NAME / name
            out.mkdir(parents=True, exist_ok=True)
            sc.camera = cam
            sc.frame_set(f)
            dof = cam.data.dof.use_dof
            cam.data.dof.use_dof = False

            def shot(fn, mat=None, people=True, lines=True, white=False, sky=(1, 1, 1, 1)):
                for c in actors:
                    c.hide_render = not people
                vl.material_override = mat
                sc.render.use_freestyle = lines
                white_world(sc, white, sky)
                sc.render.filepath = str(out / f"{fn}{'_' + tag if tag else ''}.png")
                bpy.ops.render.render(write_still=True)

            shot("blockout")
            shot("bg_line", mat=line, people=False, white=True)
            shot("bg_depth", mat=depth, people=False, lines=False, white=True, sky=(0, 0, 0, 1))
            white_world(sc, False)
            cam.data.dof.use_dof = dof
            figs = {c.name: b for c in actors if (b := bbox(sc, cam, c))}
            (out / f"figures{'_' + tag if tag else ''}.json").write_text(
                json.dumps(dict(shot=name, frame=f, lens_mm=cam.data.lens, figures=figs), indent=1))
            print(name, tag, f, list(figs))


if __name__ == "__main__":
    main(sys.argv[1])
