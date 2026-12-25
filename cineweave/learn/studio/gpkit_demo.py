#!/usr/bin/env python3
"""gpkit demo: a bouncing ball character with a hat, 24 frames, 1080x1920.

Exercises every gpkit feature in one scene:
  gradient background, layer tint/opacity, fills under line art, line weight (taper / pressure),
  per-frame drawings on twos, a cel shadow and highlight clipped by a mask, a radial blush,
  cut-out parts on pivots (hat, pompom) with easing, layer keys, glow, blur, still + mp4.

Run:  .venv/bin/python cineweave/learn/studio/gpkit_demo.py [BLENDER_WORKBENCH|BLENDER_EEVEE] [width] [--still] [--keep]
Writes studio/out/demo_still.png and studio/out/demo.mp4.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpkit as g

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
FRAMES = 24
GROUND, R, JUMP = -4.6, 1.7, 3.4          # ground line, ball radius, jump height (world units)
INK = "#2a1b2e"


def bounce(f):
    """Frame -> (height of the ball's base above the ground, vertical stretch). One loop = 24 frames:
    4 frames on the ground (land, squash deep), 20 in the air (stretch at take-off and landing)."""
    k = (f - 1) % FRAMES
    if k >= FRAMES - 2:
        return 0.0, 0.84                   # landing
    if k < 2:
        return 0.0, 0.68                   # deepest squash
    p = (k - 2) / (FRAMES - 4)
    return JUMP * 4 * p * (1 - p), 1.0 + 0.16 * abs(1 - 2 * p)   # fastest (most stretched) near the ground


def body_shape(f):
    h, s = bounce(f)
    rx, ry = R / s, R * s                  # keep the area: wider when shorter
    return g.ellipse(0.0, GROUND + h + ry, rx, ry, n=96), rx, ry, h


def build(engine="BLENDER_WORKBENCH", width=1080):
    g.setup_scene(width, width * 16 // 9, fps=24, frames=(1, FRAMES), bg="#0d1b3a", engine=engine)
    hw, hh = g.frame_bounds()
    ink = g.material("ink", stroke=INK)
    paint = g.material("paint", stroke=None, fill="#ffffff")     # fill-only; colour given per stroke

    # --- background object (furthest): gradient sky, tinted hills, snow ground ---
    bg = g.gp_object("bg", depth=2.0)
    d = g.frame(g.layer(bg, "sky"), 1)
    g.gradient_rect(d, -hw, GROUND, hw, hh, ["#27477f", "#16284f", "#0a1330"], name="sky")
    hills = g.frame(g.layer(bg, "hills", tint="#27477f", tint_factor=0.55), 1)   # tint = haze of distance
    ridge = g.smooth([(-hw, -3.6), (-2.5, -2.4), (-0.5, -3.3), (2.0, -2.2), (hw, -3.4)], step=0.1)
    g.stroke(hills, np.vstack([ridge, [(hw, GROUND), (-hw, GROUND)]]), material=paint, cyclic=True, fill_color="#e8eef8")
    snow = g.frame(g.layer(bg, "ground"), 1)
    g.gradient_rect(snow, -hw, -hh, hw, GROUND + 0.3, ["#9fb4dc", "#eef3fb"], name="snowfield")
    top = g.smooth([(-hw, GROUND + 0.25), (-1.5, GROUND + 0.45), (1.5, GROUND + 0.2), (hw, GROUND + 0.4)], step=0.1)
    g.stroke(snow, top, radius=g.px(5), pressure=g.taper(len(top), 0.3, 0.3), material=ink, color="#7f95c4")

    # --- moon with glow (own object: effects apply to a whole object) ---
    moon = g.gp_object("moon", depth=1.0)
    ml = g.layer(moon, "moon")
    md = g.frame(ml, 1)
    g.stroke(md, g.ellipse(2.4, 5.6, 0.9), material=paint, cyclic=True, fill_color="#fff3b8")
    for x, y, r in ((-3.2, 6.6, 0.07), (-1.4, 4.9, 0.05), (0.6, 7.1, 0.06), (3.6, 3.4, 0.05), (-2.6, 2.8, 0.06)):
        g.stroke(md, g.ellipse(x, y, r, n=12), material=paint, cyclic=True, fill_color="#fff3b8")
    g.glow(moon, "#ffd76a", size=0.45, opacity=0.9, threshold=0.2, samples=16)   # 16: tiny stars, wide glow
    g.key(ml, 1, opacity=1.0, interp="SINE")       # slow twinkle on the layer
    g.key(ml, 13, opacity=0.75, interp="SINE")
    g.key(ml, FRAMES + 1, opacity=1.0)

    # --- character: one object, layers bottom -> top ---
    ch = g.gp_object("ball", depth=0.0)
    L_shadow = g.layer(ch, "ground_shadow", opacity=0.35)
    L_fill = g.layer(ch, "fill")
    L_shade = g.layer(ch, "shade")
    L_line = g.layer(ch, "line")
    L_face = g.layer(ch, "face")
    L_hat = g.layer(ch, "hat")
    L_pom = g.layer(ch, "pompom")
    g.mask(L_shade, L_fill)                # cel shadow, highlight and blush only show inside the body fill

    # ground shadow: drawn once, squeezed by a pivot while the ball is in the air
    g.stroke(g.frame(L_shadow, 1), g.ellipse(0, GROUND, R * 1.15, 0.22), material=paint, cyclic=True, fill_color="#1b2a55")
    p_shadow = g.pivot("p_shadow", (0, GROUND), [L_shadow])

    # body: a new drawing every 2nd frame ("on twos"); each holds until the next keyframe
    for f in range(1, FRAMES + 1, 2):
        pts, rx, ry, h = body_shape(f)
        cy = GROUND + h + ry
        g.stroke(g.frame(L_fill, f), pts, material=paint, cyclic=True, fill_color="#e8483f")
        sd = g.frame(L_shade, f)
        # shadow = body colour, darker, as a big ellipse pushed down-right; the mask trims it to the body
        outer = g.ellipse(0, cy, rx * 1.3, ry * 1.3, n=64)
        inner = g.ellipse(-0.42 * rx, cy + 0.38 * ry, rx * 1.12, ry * 1.12, n=64)
        k = g.stroke(sd, outer, material=paint, cyclic=True, fill_color="#b52f3c")
        g.stroke(sd, inner, material=paint, cyclic=True, fill_color="#b52f3c", fill_id=k + 1)  # same id = hole
        g.stroke(sd, g.ellipse(-0.45 * rx, cy + 0.5 * ry, 0.28 * rx, 0.16 * ry, n=24, rot=0.6), material=paint,
                 cyclic=True, fill_color="#ff8f7d")
        for sx in (-1, 1):
            g.radial_spot(sd, sx * 0.62 * rx, cy - 0.12 * ry, 0.42, [("#ffb0a0", 0.9), ("#ffb0a0", 0.0)], name="blush")
        # outline with line weight: heavier underneath, lighter on top
        a = np.linspace(0, 2 * math.pi, len(pts), endpoint=False)
        g.stroke(g.frame(L_line, f), pts, radius=g.px(7), pressure=0.75 - 0.35 * np.sin(a), material=ink, cyclic=True)
        g.key(p_shadow, f, scale=(1.0 - 0.45 * h / JUMP, 1.0), interp="CONSTANT")

    # face: cut-out layer on a pivot, drawn in the rest pose (ball standing on the ground);
    # a second drawing for the blink
    c0 = GROUND + R

    def face(drawing, closed):
        for sx in (-1, 1):
            ex, ey = sx * 0.55, c0 + 0.22
            if closed:
                lid = g.smooth([(ex - 0.2, ey), (ex, ey - 0.08), (ex + 0.2, ey)], step=0.03)
                g.stroke(drawing, lid, radius=g.px(6), pressure=g.taper(len(lid), 0.2, 0.2), material=ink)
            else:
                g.stroke(drawing, g.ellipse(ex, ey, 0.17, 0.24, n=32), radius=g.px(2), material=ink, cyclic=True,
                         fill=True, fill_color=INK)
                g.stroke(drawing, g.ellipse(ex + 0.05, ey + 0.09, 0.055, n=12), material=paint, cyclic=True,
                         fill_color="#ffffff")
            brow = g.bezier((ex - 0.25, ey + 0.4), (ex - 0.1, ey + 0.54), (ex + 0.1, ey + 0.54), (ex + 0.25, ey + 0.42))
            g.stroke(drawing, brow, radius=g.px(5), pressure=g.taper(len(brow), 0.15, 0.15), material=ink)
        smile = g.smooth([(-0.42, c0 - 0.3), (-0.2, c0 - 0.52), (0.2, c0 - 0.52), (0.42, c0 - 0.3)], step=0.03)
        g.stroke(drawing, smile, radius=g.px(7), pressure=g.taper(len(smile), 0.1, 0.1), material=ink)

    face(g.frame(L_face, 1), closed=False)
    face(g.frame(L_face, 15), closed=True)
    g.hold(L_face, 1, 19)                  # eyes open again: reuse the first drawing

    # hat: red cone + white brim, pompom on a child pivot
    hd = g.frame(L_hat, 1)
    top_y = c0 + R
    cone = g.smooth([(-1.0, top_y - 0.35), (-0.5, top_y + 0.75), (0.55, top_y + 1.35), (1.15, top_y + 1.0),
                     (0.75, top_y + 0.45), (1.0, top_y - 0.35)], closed=True, step=0.05)
    g.stroke(hd, cone, radius=g.px(6), material=ink, cyclic=True, fill=True, fill_color="#d63a3a")
    brim = g.smooth([(-1.2, top_y - 0.5), (-1.15, top_y - 0.1), (0, top_y + 0.08), (1.15, top_y - 0.1),
                     (1.2, top_y - 0.5), (0, top_y - 0.36)], closed=True, step=0.05)
    g.stroke(hd, brim, radius=g.px(6), material=ink, cyclic=True, fill=True, fill_color="#fbfbf6")
    g.stroke(g.frame(L_pom, 1), g.ellipse(1.2, top_y + 0.95, 0.32, n=32), radius=g.px(6), material=ink, cyclic=True,
             fill=True, fill_color="#fbfbf6")

    p_body = g.pivot("p_body", (0, GROUND), [L_face])                   # squash from the ground contact point
    p_hat = g.pivot("p_hat", (0, top_y - 0.3), [L_hat], parent=p_body)
    p_pom = g.pivot("p_pom", (0.75, top_y + 0.6), [L_pom], parent=p_hat)
    for f in range(1, FRAMES + 1, 2):       # keyed on the same frames as the drawings, held (CONSTANT)
        h, s = bounce(f)
        g.key(p_body, f, move=(0, h), scale=(1 / s, s), interp="CONSTANT")
    # hat lags behind the bounce; BACK overshoots, then the pompom swings on its own pivot
    g.key(p_hat, 1, rot=0, interp="BACK")
    g.key(p_hat, 7, rot=-9, interp="BEZIER")
    g.key(p_hat, 17, rot=7, interp="BEZIER")
    g.key(p_hat, FRAMES + 1, rot=0)
    g.key(p_pom, 1, rot=10, interp="BEZIER")
    g.key(p_pom, 9, rot=-35, interp="BEZIER")
    g.key(p_pom, 19, rot=30, interp="BEZIER")
    g.key(p_pom, FRAMES + 1, rot=10)
    g.on_twos(p_hat)                        # smooth curves, but sampled every 2nd frame like the drawings
    g.on_twos(p_pom)

    # --- foreground snowflakes: own object, blurred, layer slides down one loop length ---
    fg = g.gp_object("snow", depth=-1.0)
    sl = g.layer(fg, "flakes", opacity=0.9)
    sd = g.frame(sl, 1)
    rng = np.random.default_rng(7)
    loop = 4.0                              # flakes repeat every 4 units, so the fall loops
    for x, y, r in zip(rng.uniform(-hw, hw, 12), rng.uniform(0, loop, 12), rng.uniform(0.04, 0.1, 12)):
        for k in range(-3, 4):
            g.stroke(sd, g.ellipse(x, y + k * loop, r, n=10), material=paint, cyclic=True, fill_color="#ffffff")
    g.blur(fg, size=0.08)
    g.key(sl, 1, move=(0, 0), interp="LINEAR")
    g.key(sl, FRAMES + 1, move=(0.6, -loop))
    return ch


def main():
    engine = next((a for a in sys.argv[1:] if a in g.ENGINES), "BLENDER_WORKBENCH")
    width = next((int(a) for a in sys.argv[1:] if a.isdigit()), 1080)
    os.makedirs(OUT, exist_ok=True)
    build(engine, width)
    t = g.render_still(os.path.join(OUT, "demo_still.png"), 9)
    print(f"still: {t:.1f}s")
    if "--still" in sys.argv:
        return
    spf, mp4 = g.render_animation(os.path.join(OUT, "demo.mp4"), keep_frames="--keep" in sys.argv)
    print(f"animation: {spf:.1f}s per frame -> {mp4}")


if __name__ == "__main__":
    main()
