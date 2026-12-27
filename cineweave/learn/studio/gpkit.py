"""gpkit: draw and render 2D Grease Pencil art by code (Blender 5.3 as a Python module, headless).

2D convention: art lives on the world XZ plane. A 2D point (x, y) is world (x, 0, y).
The orthographic camera shows `frame_width` world units across (default 9), so a 1080x1920 frame
covers x in [-4.5, 4.5], y in [-8, 8] and 1 unit = 120 px. `radius` is half the line width, in units.

Every function here was run and its render looked at; see API-NOTES.md for the facts behind it.
"""
import math
import os

# Máy không có card đồ hoạ dựng hình bằng llvmpipe; trên vài bộ xử lý nó sinh lệnh máy không chạy được ("Illegal
# instruction"). Giới hạn ở tập lệnh AVX thì chạy được ở mọi máy (ảnh lệch tối đa vài mức màu ở mép nét).
os.environ.setdefault("GALLIUM_OVERRIDE_CPU_CAPS", "avx")
import shutil
import subprocess
import time

import bpy
import numpy as np

ENGINES = ("BLENDER_WORKBENCH", "BLENDER_EEVEE")
_state = {"frame_width": 9.0}


# ---------- colour ----------

def hex_rgba(h, alpha=1.0):
    """'#rrggbb' (sRGB) -> linear RGBA tuple, which is what every Blender colour property wants."""
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c) + (alpha,)


def px(n, scene=None):
    """Pixels -> world units at the current resolution (e.g. radius=px(3) is a 6 px wide line)."""
    scene = scene or bpy.context.scene
    return n * _state["frame_width"] / scene.render.resolution_x


# ---------- scene ----------

def setup_scene(width=1080, height=1920, fps=24, frames=(1, 24), frame_width=9.0,
                bg="#ffffff", engine="BLENDER_WORKBENCH", samples=8):
    """Reset Blender to an empty file and build a 2D stage. Returns the scene."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, 100
    r.fps, r.fps_base = fps, 1.0
    sc.frame_start, sc.frame_end = frames
    sc.frame_set(frames[0])
    # Standard view transform + no look: sRGB hex in == same hex in the PNG (AgX, the default, shifts colours).
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure, sc.view_settings.gamma = 0.0, 1.0
    sc.display_settings.display_device = "sRGB"
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.film_transparent = False                # True + color_mode "RGBA" gives a transparent PNG
    r.dither_intensity = 0.0                  # default 1.0 adds +-1 noise to flat colours
    # Orthographic camera on -Y looking at the XZ plane. ortho_scale spans the larger frame side.
    _state["frame_width"] = frame_width
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    cam.ortho_scale = frame_width * max(width, height) / width
    cam.clip_start, cam.clip_end = 0.1, 200.0
    ob = bpy.data.objects.new("cam", cam)
    sc.collection.objects.link(ob)
    ob.location, ob.rotation_euler = (0.0, -50.0, 0.0), (math.pi / 2, 0.0, 0.0)
    sc.camera = ob
    sc.world = bpy.data.worlds.new("world")
    background(bg, scene=sc)
    set_engine(engine, samples, scene=sc)
    return sc


def frame_bounds(scene=None):
    """(half_width, half_height) of the visible frame in world units."""
    scene = scene or bpy.context.scene
    hw = _state["frame_width"] / 2
    return hw, hw * scene.render.resolution_y / scene.render.resolution_x


def background(color, scene=None):
    """Solid background colour. Workbench reads world.color, EEVEE reads the world's Background node."""
    scene = scene or bpy.context.scene
    rgba = hex_rgba(color)
    scene.world.color = rgba[:3]
    for node in scene.world.node_tree.nodes:
        if node.type == "BACKGROUND":
            node.inputs[0].default_value = rgba
            node.inputs[1].default_value = 1.0
    scene.display.shading.background_type = "WORLD"


def set_engine(engine="BLENDER_WORKBENCH", samples=8, scene=None):
    """Choose the render engine and the line quality. samples = Grease Pencil supersampling per
    pixel (1..64): 1 is a fast draft with slightly stepped edges, 8 is final quality, more gains
    nothing visible. The engines' own sample counts do not touch Grease Pencil, so they are set
    to their minimum."""
    scene = scene or bpy.context.scene
    assert engine in ENGINES, engine
    scene.render.engine = engine
    scene.grease_pencil_settings.aa_samples = samples
    scene.display.render_aa = "OFF"               # Workbench
    scene.display.shading.light = "FLAT"
    scene.eevee.taa_render_samples = 1            # EEVEE


# ---------- objects, layers, frames ----------

def gp_object(name, depth=0.0, scene=None):
    """New Grease Pencil object. depth is world Y: larger = further from the camera = drawn behind."""
    scene = scene or bpy.context.scene
    gp = bpy.data.grease_pencils.new(name)
    gp.stroke_depth_order = "2D"          # order = layer order, then stroke order; not distance
    ob = bpy.data.objects.new(name, gp)
    scene.collection.objects.link(ob)
    ob.location.y = depth
    ob.use_grease_pencil_lights = False   # with lights on and no lamp in the scene colours go dark
    return ob


def layer(obj, name, opacity=1.0, tint=None, tint_factor=1.0, blend="REGULAR"):
    """New layer on top of the existing ones. tint is a hex colour mixed over strokes and fills."""
    lay = obj.data.layers.new(name)
    lay.use_lights = False
    lay.opacity = opacity
    lay.blend_mode = blend
    if tint:
        lay.tint_color, lay.tint_factor = hex_rgba(tint)[:3], tint_factor
    return lay


def frame(lay, n):
    """Drawing of the keyframe at frame n (created empty if missing). It shows until the next keyframe."""
    for f in lay.frames:
        if f.frame_number == n:
            return f.drawing
    return lay.frames.new(n).drawing


def hold(lay, src, dst):
    """Show again at frame dst the same drawing as keyframe src (shared, not copied)."""
    return lay.frames.copy(src, dst, instance_drawing=True).drawing


def mask(lay, by, invert=False):
    """Clip `lay` to the painted area (fills and lines) of layer `by`. `by` must stay visible."""
    lay.use_masks = True
    m = lay.mask_layers.add(by)
    m.invert = invert
    return m


# ---------- materials ----------

def material(name, stroke="#000000", fill=None, alpha=1.0):
    """Grease Pencil material. stroke/fill are hex or None. In 5.3 a material cannot switch its line
    or fill off (show_stroke/show_fill are dead), so the choice is stored on the material and
    applied per stroke by stroke(): fill -> fill_id, no stroke -> hide_stroke."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        bpy.data.materials.create_gpencil_data(mat)
    g = mat.grease_pencil
    g.color = hex_rgba(stroke or "#000000", alpha)
    g.fill_color = hex_rgba(fill or "#000000", alpha)
    g.fill_style = "SOLID"
    mat["gpkit_line"], mat["gpkit_fill"] = stroke is not None, fill is not None
    return mat


def gradient_material(name, colors, length=1.0, kind="LINEAR", center=(0.0, 0.0), steps=9):
    """Fill-only gradient material. colors: 2+ hex colours, evenly spaced; a colour may be
    (hex, alpha). The gradient is placed per stroke: LINEAR starts at the stroke's FIRST point and
    runs along its FIRST segment for `length` units; RADIAL is centred `center` away from the first
    point (x along the first segment, y to its left) with radius `length`. Past the end the last
    colour continues. The ramp is resampled to `steps` stops so that it blends like an sRGB
    (CSS/Photoshop) gradient; Blender itself blends in linear light."""
    mat = material(name, stroke=None, fill="#000000")
    g = mat.grease_pencil
    g.fill_style, g.gradient_type = "GRADIENT", kind
    g.mix_factor = 0.0                    # 0 = ramp only; otherwise fill_color is mixed in
    cols = [(c, 1.0) if isinstance(c, str) else c for c in colors]
    srgb = np.array([[int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)] + [a] for c, a in cols])
    t = np.linspace(0, 1, max(steps, len(cols)))
    samp = np.stack([np.interp(t, np.linspace(0, 1, len(cols)), srgb[:, j]) for j in range(4)], axis=1)
    lin = np.where(samp > 0.04045, ((samp + 0.055) / 1.055) ** 2.4, samp / 12.92)
    ramp = g.gradient
    while len(ramp.elements) < len(t):
        ramp.elements.new(0.5)
    for e, pos, rgb, a in zip(ramp.elements, t, lin, samp[:, 3]):
        e.position, e.color = pos, (*rgb[:3], a)
    if kind == "LINEAR":                  # t = 0.5 + (x + offset_x) / scale_x, x measured from the first point
        g.texture_scale, g.texture_offset = (length, length), (-0.5 * length, 0.0)
    else:                                 # radius = scale / 2, centre = first point - offset
        g.texture_scale, g.texture_offset = (2 * length, 2 * length), (-center[0], -center[1])
    return mat


def gradient_rect(drawing, x0, y0, x1, y1, colors, name="gradient", horizontal=False, **kw):
    """Rectangle filled with a linear gradient: bottom to top, or left to right if horizontal.
    For a gradient inside any other shape, put this in its own layer and mask() it by the shape."""
    mat = gradient_material(name, colors, length=(x1 - x0) if horizontal else (y1 - y0))
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)] if horizontal else [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
    return stroke(drawing, pts, material=mat, cyclic=True, **kw)


def radial_spot(drawing, cx, cy, radius, colors, name="spot", **kw):
    """Soft round spot: radial gradient from colors[0] at the centre to colors[-1] at `radius`.
    Give the last colour alpha 0, e.g. ("#ff8888", 0.0), for a blush / light pool that fades out."""
    mat = gradient_material(name, colors, length=radius, kind="RADIAL", center=(radius, radius))
    x0, y0, x1, y1 = cx - radius, cy - radius, cx + radius, cy + radius
    return stroke(drawing, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], material=mat, cyclic=True, **kw)


def _slot(gp, mat):
    mat = mat or bpy.data.materials.get("gpkit_ink") or material("gpkit_ink")   # default: black line
    i = gp.materials.find(mat.name)
    if i < 0:
        gp.materials.append(mat)
        i = len(gp.materials) - 1
    return i


# ---------- strokes ----------

_POINT = (("position", "FLOAT_VECTOR", "vector"), ("radius", "FLOAT", "value"), ("opacity", "FLOAT", "value"),
          ("vertex_color", "FLOAT_COLOR", "color"))
_CURVE = (("cyclic", "BOOLEAN"), ("material_index", "INT"), ("fill_id", "INT"), ("hide_stroke", "BOOLEAN"),
          ("softness", "FLOAT"), ("start_cap", "INT8"), ("end_cap", "INT8"), ("fill_opacity", "FLOAT"),
          ("fill_color", "FLOAT_COLOR"))


def stroke(drawing, points, radius=0.03, pressure=None, material=None, cyclic=False, fill=None,
           line=None, opacity=1.0, color=None, fill_color=None, fill_opacity=1.0, fill_id=None,
           softness=0.0, flat_caps=False):
    """Add one stroke; returns its index in the drawing.

    points: (n, 2) 2D points. radius: half width in world units, times pressure (None, a number
    per point, or use taper()). material: from material(); its stroke/fill choice is the default
    for line/fill (no material: black line). color / fill_color: hex that replaces the material
    colour for this stroke only. opacity is the line's, fill_opacity the fill's. A fill closes an
    open stroke with a straight edge. fill_id: strokes sharing one id are filled together and
    overlaps become holes (even-odd). softness 0..1 fades the line edge. Later strokes cover
    earlier ones, fill and line together.
    """
    pts = np.asarray(points, dtype=np.float32).reshape(-1, 2)
    n = len(pts)
    gp, at = drawing.id_data, drawing.attributes
    if line is None:
        line = bool(material.get("gpkit_line", True)) if material else True
    if fill is None:
        fill = bool(material.get("gpkit_fill", False)) if material else False
    drawing.add_strokes([n])
    k = len(drawing.curve_offsets) - 2
    start = drawing.curve_offsets[k].value
    # New attributes and new points start at 0 (opacity 0 = invisible), so every stroke writes them all.
    pos = np.zeros((n, 3), np.float32)
    pos[:, 0], pos[:, 2] = pts[:, 0], pts[:, 1]
    rad = np.full(n, radius, np.float32) * (1.0 if pressure is None else np.asarray(pressure, np.float32))
    vcol = np.zeros((n, 4), np.float32)
    if color:
        vcol[:] = hex_rgba(color)          # alpha 1 = replace the material colour completely
    for (name, dtype, field), vals in zip(_POINT, (pos, rad, np.full(n, opacity, np.float32), vcol)):
        a = at.get(name) or at.new(name, dtype, "POINT")
        dim = vals.shape[1] if vals.ndim > 1 else 1
        buf = np.empty(len(a.data) * dim, np.float32)
        a.data.foreach_get(field, buf)
        buf[start * dim:] = vals.ravel()
        a.data.foreach_set(field, buf)
    fid = 0
    if fill:
        fid = fill_id if fill_id is not None else k + 1
    cap = 1 if flat_caps else 0
    cvals = (cyclic, _slot(gp, material), fid, not line, softness, cap, cap, fill_opacity,
             hex_rgba(fill_color) if fill_color else (0.0, 0.0, 0.0, 0.0))
    for (name, dtype), v in zip(_CURVE, cvals):
        a = at.get(name) or at.new(name, dtype, "CURVE")
        if dtype == "FLOAT_COLOR":
            a.data[k].color = v
        else:
            a.data[k].value = v
    drawing.tag_positions_changed()
    return k


# ---------- paths ----------

def smooth(points, closed=False, step=0.05):
    """Catmull-Rom spline through the given 2D points, sampled about every `step` units."""
    p = np.asarray(points, dtype=float)
    n = len(p)
    idx = (lambda i: i % n) if closed else (lambda i: min(max(i, 0), n - 1))
    out = []
    for i in range(n if closed else n - 1):
        p0, p1, p2, p3 = p[idx(i - 1)], p[idx(i)], p[idx(i + 1)], p[idx(i + 2)]
        m = max(2, int(math.ceil(np.linalg.norm(p2 - p1) / step)))
        t = np.linspace(0, 1, m, endpoint=False)[:, None]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    if not closed:
        out.append(p[-1:])
    return np.concatenate(out)


def bezier(p0, c1, c2, p3, n=24):
    """Cubic Bezier from p0 to p3 with control points c1, c2, as n 2D points."""
    t = np.linspace(0, 1, n)[:, None]
    p0, c1, c2, p3 = (np.asarray(v, float) for v in (p0, c1, c2, p3))
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t ** 2 * c2 + t ** 3 * p3


def resample(points, step=0.05, closed=False):
    """Polyline -> points evenly spaced by about `step` along its length (keeps both ends)."""
    p = np.asarray(points, dtype=float)
    if closed:
        p = np.vstack([p, p[:1]])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    m = max(2, int(round(d[-1] / step)) + 1)
    s = np.linspace(0, d[-1], m)
    out = np.stack([np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])], axis=1)
    return out[:-1] if closed else out


def taper(n, start=0.15, end=0.15, power=1.0, peak=0.5):
    """Pressure profile for line weight: `start` at the first point, 1.0 at `peak` (0..1 along the
    stroke), `end` at the last point. power < 1 keeps the line fat longer, > 1 thins it sooner."""
    t = np.linspace(0, 1, n)
    up = np.sin(np.clip(t / max(peak, 1e-6), 0, 1) * math.pi / 2) ** power
    down = np.sin(np.clip((1 - t) / max(1 - peak, 1e-6), 0, 1) * math.pi / 2) ** power
    return np.where(t <= peak, start + (1 - start) * up, end + (1 - end) * down)


def ellipse(cx, cy, rx, ry=None, n=64, rot=0.0):
    """Closed ellipse as n 2D points (use cyclic=True)."""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    x, y = rx * np.cos(a), (ry if ry is not None else rx) * np.sin(a)
    c, s = math.cos(rot), math.sin(rot)
    return np.stack([cx + x * c - y * s, cy + x * s + y * c], axis=1)


def rect(x0, y0, x1, y1):
    """Axis-aligned rectangle as 4 2D points, counter-clockwise from (x0, y0) (use cyclic=True)."""
    return np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], float)


# ---------- cut-out animation ----------

def pivot(name, at=(0.0, 0.0), layers=(), parent=None, scene=None):
    """Empty at 2D point `at`. Layers given here follow it, so rotating or scaling the empty turns
    them about that point. parent: another pivot, for chains (shoulder -> elbow -> hand)."""
    scene = scene or bpy.context.scene
    e = bpy.data.objects.new(name, None)
    scene.collection.objects.link(e)
    e.location = (at[0], 0.0, at[1])
    bpy.context.view_layer.update()       # the parent-inverse below is taken from current world matrices
    if parent is not None:
        e.parent = parent
        e.matrix_parent_inverse = parent.matrix_world.inverted()
    for lay in layers:
        lay.parent = e                    # Blender stores the inverse of the empty's matrix: art stays put
    e["gpkit_rest"] = (at[0], at[1])     # key(move=...) is an offset from here
    return e


def _fcurves(idblock):
    ad = idblock.animation_data
    if not ad or not ad.action:
        return []
    return [fc for lay in ad.action.layers for st in lay.strips for cb in st.channelbags for fc in cb.fcurves]


def key(target, frame_number, move=None, rot=None, scale=None, opacity=None, interp="BEZIER"):
    """Keyframe a pivot/object or a layer at a frame. move: 2D offset from the rest position
    (layers: from 0,0). rot: degrees, counter-clockwise. scale: number or (sx, sy).
    opacity: layers only. interp: how the value travels to the NEXT key: CONSTANT (hold), LINEAR,
    BEZIER (ease in/out), or an easing such as BACK, BOUNCE, ELASTIC, SINE, QUAD, CUBIC."""
    is_layer = isinstance(target, bpy.types.GreasePencilLayer)
    loc, rotp = ("translation", "rotation") if is_layer else ("location", "rotation_euler")
    paths = []
    if move is not None:
        rx, ry = (0.0, 0.0) if is_layer else target.get("gpkit_rest", (0.0, 0.0))
        cur = getattr(target, loc)
        setattr(target, loc, (rx + move[0], cur[1], ry + move[1]))
        paths.append(loc)
    if rot is not None:
        setattr(target, rotp, (0.0, -math.radians(rot), 0.0))
        paths.append(rotp)
    if scale is not None:
        sx, sy = (scale, scale) if isinstance(scale, (int, float)) else scale
        target.scale = (sx, 1.0, sy)
        paths.append("scale")
    if opacity is not None:
        target.opacity = opacity
        paths.append("opacity")
    for p in paths:
        target.keyframe_insert(p, frame=frame_number)
    full = {target.path_from_id(p) for p in paths}
    for fc in _fcurves(target.id_data):
        if fc.data_path in full:
            for kp in fc.keyframe_points:
                if abs(kp.co[0] - frame_number) < 0.5:
                    kp.interpolation = interp
            fc.update()


def on_twos(idblock, step=2):
    """Make every animation curve of an object / grease pencil datablock update only every `step`
    frames (stepped F-curve modifier): smooth keys, but movement held on twos like the drawings."""
    for fc in _fcurves(idblock):
        m = next((m for m in fc.modifiers if m.type == "STEPPED"), None) or fc.modifiers.new("STEPPED")
        m.frame_step = step
        m.frame_offset = bpy.context.scene.frame_start


# ---------- effects (per object, so give glowing / blurred things their own gp_object) ----------

def glow(obj, color="#ffffff", size=0.3, opacity=1.0, threshold=0.0, under=True, blend="REGULAR",
         samples=8, scene=None):
    """Halo around everything in the object that is brighter than `threshold`. size in world units
    (Blender wants pixels: converted with the current resolution, so set the resolution first).
    under=True keeps the art itself untouched; False also washes the glow colour over it.
    samples: 8 is smooth for big shapes; tiny shapes with a wide glow show a dot grid, use 16."""
    scene = scene or bpy.context.scene
    fx = obj.shader_effects.new("glow", "FX_GLOW")
    fx.mode, fx.threshold = "LUMINANCE", threshold
    fx.glow_color, fx.opacity, fx.blend_mode = hex_rgba(color)[:3], opacity, blend
    s = size * scene.render.resolution_x / _state["frame_width"]
    fx.size, fx.samples, fx.use_glow_under = (s, s), samples, under
    return fx


def blur(obj, size=0.1, samples=4):
    """Gaussian blur of the whole object. size in world units: the soft edge is about that wide."""
    fx = obj.shader_effects.new("blur", "FX_BLUR")
    s = size * 1000.0                     # FX_BLUR size is in 1/1000 world units with this camera
    fx.size, fx.samples = (s, s), samples
    return fx


# ---------- render ----------

def render_still(path, frame_number=None, scene=None):
    """Render one frame to a PNG. Returns seconds taken."""
    scene = scene or bpy.context.scene
    if frame_number is not None:
        scene.frame_set(frame_number)
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.abspath(path)
    t = time.time()
    bpy.ops.render.render(write_still=True)
    return time.time() - t


def encode_frames(frames_dir, mp4_path, fps, start, end, crf=18):
    """Encode frames_dir/f0001.png... (start..end) to an H.264 yuv420p mp4 with ffmpeg."""
    # Convert to BT.709 and tag it, otherwise players show slightly shifted colours.
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", f"{fps:g}", "-start_number", str(start),
                    "-i", os.path.join(frames_dir, "f%04d.png"), "-frames:v", str(end - start + 1),
                    "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                    "-crf", str(crf), "-movflags", "+faststart", os.path.abspath(mp4_path)], check=True)
    return os.path.abspath(mp4_path)


def render_animation(mp4_path, frames_dir=None, start=None, end=None, step=1, crf=18, keep_frames=False,
                     scene=None):
    """Render frames start..end to PNGs, then encode an H.264 yuv420p mp4 with ffmpeg.
    step=2 renders every 2nd frame and repeats it: half the time, right only when everything in
    the scene is on twos. Returns (seconds per frame, mp4 path)."""
    scene = scene or bpy.context.scene
    start = scene.frame_start if start is None else start
    end = scene.frame_end if end is None else end
    mp4_path = os.path.abspath(mp4_path)
    frames_dir = os.path.abspath(frames_dir or os.path.splitext(mp4_path)[0] + "_frames")
    os.makedirs(frames_dir, exist_ok=True)
    t = time.time()
    for f in range(start, end + 1):
        path = os.path.join(frames_dir, f"f{f:04d}.png")
        if (f - start) % step == 0:
            render_still(path, f, scene)
            last = path
        else:
            shutil.copyfile(last, path)
    spf = (time.time() - t) / (end - start + 1)
    encode_frames(frames_dir, mp4_path, scene.render.fps / scene.render.fps_base, start, end, crf)
    if not keep_frames:
        for f in range(start, end + 1):
            os.remove(os.path.join(frames_dir, f"f{f:04d}.png"))
        if not os.listdir(frames_dir):
            os.rmdir(frames_dir)
    return spf, mp4_path
