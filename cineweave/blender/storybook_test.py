"""Thử dựng từ tranh CÓ SẴN (phạm vi công cộng): ghép tranh thành lớp phẳng trong Blender, máy lia/đẩy.

    python storybook_test.py   ->  out/storybook/storybook_test.mp4

Cần thêm: pip install opencv-contrib-python-headless "rembg[cpu]"
"""
import math
import subprocess
import sys
from pathlib import Path

import bpy
import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ART, OUT = HERE / "art_pd", HERE / "out" / "storybook"
(OUT / "layers").mkdir(parents=True, exist_ok=True)
(OUT / "frames").mkdir(exist_ok=True)
FPS = 12


def prep(name, cut=False):
    """Phóng to 2 lần; nếu cut: tách nhân vật thành lớp riêng và vá chỗ trống phía sau."""
    im = cv2.imread(str(ART / f"{name}.jpg"))
    im = cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4)
    im = cv2.addWeighted(im, 1.35, cv2.GaussianBlur(im, (0, 0), 2.0), -0.35, 0)
    fig = None
    if cut:
        from rembg import new_session, remove
        a = remove(im, session=new_session("isnet-general-use"), only_mask=True)
        m = (a > 110).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(m)
        m = (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8)   # giữ mảng lớn nhất
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
        alpha = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.5)
        fig = np.dstack([im, (alpha * 255).astype(np.uint8)])
        cv2.imwrite(str(OUT / "layers" / f"{name}_fig.png"), fig)
        im = cv2.inpaint(im, cv2.dilate(m, np.ones((25, 25), np.uint8)) * 255, 9, cv2.INPAINT_TELEA)
    cv2.imwrite(str(OUT / "layers" / f"{name}_bg.png"), im)
    return im.shape[0] / im.shape[1]


def plane(name, img, x0, H, y=0.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-.5, 0, -H / 2), (.5, 0, -H / 2), (.5, 0, H / 2), (-.5, 0, H / 2)], [], [(0, 1, 2, 3)])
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
    tex.image = bpy.data.images.load(str(img))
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
    ob.location = (x0, y, 0)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 6, False
    sc.cycles.transparent_max_bounces = 8
    sc.render.resolution_x, sc.render.resolution_y, sc.render.fps = 1280, 720, FPS
    sc.view_settings.view_transform = "Standard"
    sc.world = bpy.data.worlds.new("w")
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens, cam.data.sensor_width = 50, 36
    cam.rotation_euler = (math.radians(90), 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam

    plates = {}
    for i, (n, cut) in enumerate((("illus-2", False), ("illus-10", True), ("illus-15", False))):
        H = prep(n, cut)
        plates[n] = (i * 3.0, H)
        plane(n, OUT / "layers" / f"{n}_bg.png", i * 3.0, H)
    x10, H10 = plates["illus-10"]
    # nhân vật cắt rời: đặt gần máy hơn một chút, xoay quanh bàn chân
    pivot = bpy.data.objects.new("pivot", None)
    pivot.location = (x10 + 0.27, -0.03, (0.5 - 0.80) * H10)
    sc.collection.objects.link(pivot)
    fig = plane("illus-10_fig", OUT / "layers" / "illus-10_fig.png", -0.27, H10)
    fig.location.z = -(0.5 - 0.80) * H10
    fig.parent = pivot

    def key(f, plate, u, v, w):
        """Máy nhìn vào điểm (u, v) của tranh (0-1 từ trái, từ trên), khung rộng w lần bề ngang tranh."""
        x0, H = plates[plate]
        cam.location = (x0 + u - 0.5, -w / 0.72, (0.5 - v) * H)
        cam.keyframe_insert("location", frame=f)

    key(1, "illus-2", 0.50, 0.26, 0.98);   key(54, "illus-2", 0.52, 0.56, 0.86)      # lia xuống cô bé chăn ngỗng
    key(55, "illus-10", 0.50, 0.24, 0.96); key(132, "illus-10", 0.56, 0.62, 0.80)    # từ bụi gai xuống cái giếng
    key(133, "illus-15", 0.50, 0.50, 0.98); key(192, "illus-15", 0.68, 0.40, 0.58)   # đẩy vào người mẹ bế con
    for f, a, dx in ((55, -1.5, 0.0), (80, 1.5, 0.004), (104, -0.8, 0.0), (132, 2.2, 0.006)):   # cô gái cúi nhẹ
        pivot.rotation_euler = (0, math.radians(a), 0)
        pivot.location.x = x10 + 0.27 + dx
        pivot.keyframe_insert("rotation_euler", frame=f)
        pivot.keyframe_insert("location", frame=f)
    act = cam.animation_data.action
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = "LINEAR"
    sc.frame_start, sc.frame_end = 1, 192
    for f in ([int(a) for a in sys.argv[1:]] or range(1, 193)):
        sc.frame_set(f)
        sc.render.filepath = str(OUT / "frames" / f"{f:04d}.png")
        bpy.ops.render.render(write_still=True)
    if len(sys.argv) == 1:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(OUT / "frames" / "%04d.png"),
                        "-r", "24", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
                        str(OUT / "storybook_test.mp4")], check=True)


if __name__ == "__main__":
    main()
