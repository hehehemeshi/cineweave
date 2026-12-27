# Grease Pencil by code: verified API notes (bpy 5.3.1, headless, no GPU)

Everything below was run in `bpy` 5.3.1 as a Python module under Mesa lavapipe and checked by reading
pixels back or looking at the render, unless it is marked **unverified**. Library: `gpkit.py`,
demo: `gpkit_demo.py` (writes `out/demo_still.png`, `out/demo.mp4`).

## 1. Units and camera

- Art lives on the world XZ plane; 2D `(x, y)` = world `(x, 0, y)`. Camera: orthographic, at
  `(0, -50, 0)`, rotation `(90°, 0, 0)`, looking along +Y.
- `ortho_scale` spans the **larger** frame side. gpkit sets `ortho_scale = frame_width * max(w, h) / w`.
- Default `frame_width = 9` at 1080x1920: x in [-4.5, 4.5], y in [-8, 8], **1 unit = 120 px**.
  `gpkit.px(n)` converts pixels to units; `gpkit.frame_bounds()` returns `(4.5, 8.0)`.
- `radius` is half the line width in world units: `radius=px(10)` measured as a 19-20 px line.

## 2. Data model (Grease Pencil v3; the old `gpencil` API is gone)

- `gp = bpy.data.grease_pencils.new(name)`, `obj = bpy.data.objects.new(name, gp)`, link to the scene.
- `layer = gp.layers.new(name)`; `drawing = layer.frames.new(n).drawing`.
- `drawing.add_strokes([n_points, ...])` appends strokes; also `remove_strokes(indices)`,
  `resize_strokes(sizes, indices)`, `reorder_strokes(new_indices)` (verified: changes stacking),
  `set_types(type, indices)` with `CATMULL_ROM | POLY | BEZIER | NURBS` (CATMULL_ROM verified:
  5 control points render as a smooth curve; BEZIER/NURBS unverified).
- `drawing.strokes[i]` and `.points[j]` are thin Python wrappers over `drawing.attributes`:

  | attribute | domain | type | meaning |
  |---|---|---|---|
  | `position` | POINT | FLOAT_VECTOR | local xyz |
  | `radius` | POINT | FLOAT | half width, world units |
  | `opacity` | POINT | FLOAT | line opacity |
  | `vertex_color` | POINT | FLOAT_COLOR | line colour override, alpha = mix (1 = replace) |
  | `cyclic` | CURVE | BOOLEAN | closed stroke |
  | `material_index` | CURVE | INT | slot in `gp.materials` |
  | `fill_id` | CURVE | INT | 0 = no fill, >0 = filled |
  | `hide_stroke` | CURVE | BOOLEAN | hide the line, keep the fill |
  | `fill_color` | CURVE | FLOAT_COLOR | fill colour override, alpha = mix |
  | `fill_opacity` | CURVE | FLOAT | fill opacity |
  | `softness` | CURVE | FLOAT | 0..1, fades the line edge |
  | `start_cap`, `end_cap` | CURVE | INT8 | 0 round, 1 flat |
  | `curve_type` | CURVE | INT8 | 0 Catmull-Rom, 1 poly (default), 2 Bezier, 3 NURBS |

- `drawing.id_data` is the GreasePencil datablock (gpkit uses it to find the material slot).
- **Gotcha: new attributes and new points start at 0.** A stroke whose `opacity` or `radius` was
  never written is invisible. The wrapper `point.opacity = 1` only fills defaults at the moment it
  creates the attribute; points added later are 0 again. `gpkit.stroke()` writes every attribute
  for every stroke.
- **Gotcha: `bpy.ops.wm.read_factory_settings` (called by `setup_scene`) kills every Python
  reference** to old materials, objects, layers (`ReferenceError: StructRNA ... has been removed`).
  Create materials after `setup_scene`.

## 3. Fills (why the first test showed no fill)

- A stroke is filled only when its **`fill_id` attribute is > 0**. Default is 0 = no fill.
- `MaterialGPencilStyle.show_fill` / `show_stroke` are deprecated in 5.3 ("expected to be removed
  in Blender 6.0") and **ignored by the renderer**: with both False the line and fill still drew.
  Line off = per-stroke `hide_stroke = True`. `gpkit.material()` records the intent on the
  material (custom props `gpkit_line`, `gpkit_fill`) and `gpkit.stroke()` applies it per stroke.
- Strokes sharing one `fill_id` are one fill; overlaps become holes (even-odd). Verified: ring,
  and the crescent cel shadow in the demo. gpkit gives each filled stroke its own id (index + 1)
  unless `fill_id=` is passed.
- Concave polygons fill correctly. An open stroke with a fill is closed by a straight edge (no line
  on that edge). A self-crossing semi-transparent line does not darken where it overlaps itself.
- Colours: material `color` (line) and `fill_color`; per stroke `fill_color` and per point
  `vertex_color` replace them when alpha is 1, so one fill-only material plus `fill_color=` per
  stroke is enough for a whole palette. Material alpha, `opacity` (line only) and `fill_opacity`
  (fill only) all work.
- Line joins are round. Caps are round or flat.

## 4. Draw order

`gp.stroke_depth_order = '2D'` (it is the default; gpkit sets it anyway):

1. **Objects**: the one nearer the camera (smaller world Y) is on top. Equal depth is not a rule to
   rely on (first-created was on top): give every object its own `depth`.
2. **Layers**: later-created = higher = on top. `gp.layers` iterates bottom to top.
   `layers.move_top(l)`, `move_bottom(l)`, `move(l, 'UP'|'DOWN')` verified.
3. **Strokes in a layer**: later on top. Each stroke paints its fill, then its line, and a later
   stroke's fill covers an earlier stroke's line.

To keep fills under line art: fill shapes in a lower layer (or earlier in the layer), lines in a
layer above. Stack used in the demo: `fill` -> `shade` (masked by `fill`) -> `line` -> `face`.

`'3D'` mode with everything at the same depth drew earlier strokes' lines through later fills, even
across layers. Do not use it for flat art.

How a `fill_id` group stacks relative to strokes between its members: **unverified**.

## 5. Masks (cel shadow clipped inside a shape): supported

```python
shade.use_masks = True
m = shade.mask_layers.add(fill_layer)   # m.invert, m.hide
```

- The layer shows only where the mask layer painted something (fills and lines). Both engines.
- A **hidden mask layer disables the clipping** (the layer then shows completely).
- `invert=True` shows the layer only outside the mask. Two masks on one layer = union.
- Masks work between layers of the same object only.
- Colours in a masked layer were exact with dithering off.

## 6. Colour management

- Colour properties are **linear** floats: convert sRGB hex with `gpkit.hex_rgba`.
- Default view transform is **AgX**: `#ff8822` came out `#d28345`. With `view_transform='Standard'`,
  `look='None'` the PNG has the exact hex. Filmic not measured.
- **Lights**: `layer.use_lights` and `object.use_grease_pencil_lights` both default to True; with
  both on and no lamp, `#ff8822` rendered as `#333319`. Either one off gives exact colours;
  gpkit turns both off.
- `render.dither_intensity` defaults to 1.0 and adds +-1 noise per channel; 0.0 gives one exact
  value per flat area (gpkit sets 0; raise it if a gradient bands).
- Background: Workbench reads `world.color`, EEVEE reads the world's Background node (default grey
  if you only set `world.color`). `gpkit.background()` sets both.
- Alpha blending happens in linear light: 50 % red over white is `#ffbcbc`, not `#ff8080`.
- Transparent output: `render.film_transparent = True` + `image_settings.color_mode = 'RGBA'`
  gives alpha 0 where nothing is drawn.
- mp4: ffmpeg needs `-vf scale=out_color_matrix=bt709:out_range=tv` plus bt709 tags; decoded
  frames then match the PNG within 2/255.

## 7. Frames and animation

- A keyframe's drawing shows from its frame until the next keyframe of that layer ("on twos" = a
  new drawing every 2nd frame). Before the first keyframe the layer shows nothing
  (`get_frame_at` returns None). An empty keyframe hides the layer from there.
- `layer.frames.copy(src, dst, instance_drawing=True)` reuses one drawing (`user_count` 2).
- Layer transform: `layer.translation / rotation / scale` (about the object origin) and
  `layer.opacity` take `layer.keyframe_insert(prop, frame=n)`. F-curves live on the GreasePencil
  datablock with paths like `layers["name"].translation`.
- Blender 5 actions are layered: `action.layers[i].strips[j].channelbags[k].fcurves`;
  `action.fcurves` does not exist.
- Interpolation is per keyframe point and governs the segment to the next key:
  `CONSTANT, LINEAR, BEZIER, SINE, QUAD, CUBIC, QUART, QUINT, EXPO, CIRC, BACK, BOUNCE, ELASTIC`
  (CONSTANT, LINEAR, BEZIER checked by evaluating curves; BACK and SINE run in the demo but
  their curve shape was not measured; the rest unverified). New keys are BEZIER.
- Stepped F-curve modifier (`fc.modifiers.new('STEPPED')`, `frame_step`, `frame_offset`) holds a
  smooth curve on twos/threes: verified by evaluating the curve.
- **Pivots**: `layer.parent = empty` makes the layer follow an Empty and Blender stores the inverse
  of the empty's world matrix at that moment, so the art stays in place and then rotates/scales
  about the empty. **Call `bpy.context.view_layer.update()` after placing the empty and before
  assigning the parent**, otherwise the inverse is identity and the art jumps by the pivot's
  position. `gpkit.pivot()` does this; chains via `empty.parent` render correctly.
- 2D counter-clockwise rotation by `a` is `rotation_euler = (0, -a, 0)`; 2D scale is `(sx, 1, sy)`.

## 8. Effects

Shader effects belong to an **object**, not a layer: `obj.shader_effects.new(name, type)`. Anything
that glows or blurs needs its own object. All timings are extra time per frame at 1080x1920.

| effect | result | size unit |
|---|---|---|
| `FX_GLOW` | works, both engines | `size` in **pixels** (resolution dependent); gpkit converts from world units |
| `FX_BLUR` | works, both engines | `size` in **1/1000 world unit** (300 gave a 37 px soft edge at 120 px/unit) |
| `FX_SHADOW` | works (offset 200 = 0.2 unit); its `blur` unverified | as blur |
| `FX_COLORIZE` | works (SEPIA) | - |
| `FX_WAVE` | changes the render; look not examined | - |
| `FX_RIM`, `FX_PIXEL` | **no visible change** in my test, cause unknown | - |
| `FX_SWIRL`, `FX_FLIP` | not tested | - |

- Glow `samples`: 4 shows a dot grid around small shapes, 8 is clean for large shapes, 16 for tiny
  ones. `use_glow_under=True` keeps the art's own colour; False washes the glow colour over it.
- Cost per object with an effect, at 8 line samples: glow or blur with 4 effect samples about
  +1.3 to 1.5 s, 8 about +2.3 s, 16 about +4 s. It scales with the line `samples` (draft: +0.2 s).
- Layer `opacity`, `tint_color` + `tint_factor`, `blend_mode` ADD and MULTIPLY render (HARDLIGHT,
  SUBTRACT, DIVIDE unverified). MULTIPLY also darkens the background behind the layer.
- Stroke `softness` gives soft-edged lines with no effect cost.
- Compositor: `scene.compositing_node_group = bpy.data.node_groups.new('c', 'CompositorNodeTree')`
  with `CompositorNodeRLayers -> CompositorNodeGlare -> NodeGroupOutput` (output socket added via
  `tree.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')`) rendered a
  bloom headless in both engines. Glare settings are node inputs (`Type`, `Threshold`, `Size`, ...).
  The scene attribute already warns it will be removed in 6.0. Not wrapped in gpkit.

### Gradient fills

- `fill_style = 'GRADIENT'`, `gradient_type = 'LINEAR' | 'RADIAL'`. In 5.3 the colours come from
  the material's **ColorRamp `grease_pencil.gradient`**, mixed with `fill_color` by `mix_factor`
  (default 0.5; 0 = ramp only). `mix_color` is not what you see.
- Placement is per stroke: origin = the stroke's **first point**, axis = its **first segment**.
  Linear: `t = 0.5 + (x + texture_offset.x) / texture_scale.x`. Radial: radius = `scale / 2`,
  centre = first point minus `texture_offset` (y to the left of the first segment).
  `texture_angle` not characterised.
- The ramp blends in linear light; `gradient_material` resamples to 9 stops so it matches an sRGB
  gradient (`#ff0000 -> #0000ff` midpoint measured `#7f007f`).
- Ramp alpha works: `radial_spot(..., [("#ffb0a0", 0.9), ("#ffb0a0", 0.0)])` is a soft blush.
- Gradient inside an arbitrary shape: `gradient_rect` in its own layer, `mask()` it by the shape.

## 9. Render settings and timings

- GP renders headless in `BLENDER_WORKBENCH` and `BLENDER_EEVEE`; for the demo scene the two PNGs
  were **pixel-identical**. Workbench is faster. `CYCLES` can be selected but was not tested.
- The only quality knob that matters for lines is
  **`scene.grease_pencil_settings.aa_samples`** (GP supersampling, default 8). Workbench
  `display.render_aa` and EEVEE `taa_render_samples` do not change GP pixels (EEVEE 1 vs 64 samples
  identical) and only cost time; gpkit sets them to minimum.
  `antialias_threshold_render` (default 0.25): 0 gives harder, more stepped edges; 1.0 looks like
  the default. `render.filter_size` 0.5 is crisper than the default 1.5.
- Seconds per frame, 1080x1920, 200 strokes / 13.4k points (fill + shade + line layers), 4 cores:

  | line samples | Workbench | + mask | + mask + glow object | EEVEE | + mask | + mask + glow object |
  |---|---|---|---|---|---|---|
  | 1 (draft) | 0.32 | 0.33 | 0.49 | 0.89 | 1.03 | 1.12 |
  | 4 | 0.76 | 0.90 | 1.59 | 1.37 | 1.47 | 2.19 |
  | 8 (default) | 1.37 | 1.64 | 2.92 | 2.02 | 2.28 | 3.62 |
  | 16 | 2.55 | 3.00 | 5.74 | 3.54 | 4.07 | 7.05 |

  The glow column used 4 effect samples. 8 vs 32 line samples differ by about 0.5/255 on average
  and look the same in 4x crops; 1 has slightly stepped edges.
- Time follows pixels x samples far more than stroke count: 1000 strokes / 60k points built in
  0.5 s and rendered in 2.3 s at 8 samples (Workbench).
- Demo scene (3 objects, mask, glow with 16 samples, blur with 4): 7.5 s per frame at 1080x1920
  in Workbench; the EEVEE still took 8.9 s against 8.0 s.
- `bpy.ops.render.render(animation=True)` was no faster than a `frame_set` + `write_still` loop
  (1.82 vs 1.81 s per frame); gpkit uses the loop.
- `render_animation(step=2)` renders every 2nd frame and copies it: correct only when the whole
  scene is on twos.
- Point spacing: `step=0.05` units (6 px) is smooth; 0.15 is acceptable; 0.5 shows corners.

## 10. What does not work / traps, in one place

- Fill needs `fill_id > 0`; material `show_fill` / `show_stroke` do nothing.
- Unset `opacity` / `radius` are 0 = invisible stroke.
- AgX (default) and GP lights (default on) both change your colours.
- Workbench and EEVEE read the background colour from different places.
- Hidden mask layer = no clipping.
- `layer.parent` without a prior `view_layer.update()` moves the art.
- Glow size is pixels, blur/shadow size is 1/1000 world unit.
- Effects are per object; masks are per object.
- `FX_RIM` and `FX_PIXEL` showed nothing.
- `taper()` is for open strokes: on a cyclic stroke both thin ends meet at the seam. Give closed
  outlines a periodic pressure instead (the demo uses `0.75 - 0.35 * sin(angle)`).

## 11. Checked after the second reading round (names came from Blender's source, then run here in bpy 5.3.1)

- `frame.keyframe_type`: `KEYFRAME` (default), `BREAKDOWN`, `MOVING_HOLD`, `EXTREME`, `JITTER`, `GENERATED`. Settable;
  useful to tag key poses, breakdowns and holds in a scripted pose table.
- `layer.frames.move(5, 9)` moves a drawing to another frame number; `layer.frames.remove(9)` deletes it. Retiming
  does not need the drawing to be rebuilt.
- `gp.layer_groups.new("grp")` then `gp.layers.new("b", set_active=False, layer_group=grp)` puts a layer in a group
  (`layer.parent_group`).
- `drawing.add_strokes([3])` gave points with radius 0.01 and opacity 1.0 here, not 0. Section 10 still stands as the
  safe rule (write every attribute), because other creation paths were measured at 0.
- A new stroke's `curve_type` is 1 (poly).
- `stroke.add_points(n)` / `stroke.remove_points(n)` work on an existing stroke.
- Present but not exercised: `layer.radius_offset`, `layer.viewlayer_render`, `layer.use_viewlayer_masks`,
  `layer.parent_bone`, `layer.lock_frame`, `drawing.set_vertex_weights`, `drawing.vertex_group_assign`,
  `drawing.curve_offsets`.
- `layer.blend_mode` items: `REGULAR`, `HARDLIGHT`, `ADD`, `SUBTRACT`, `MULTIPLY`, `DIVIDE`.
