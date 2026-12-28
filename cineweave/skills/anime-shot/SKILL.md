---
name: anime-shot
description: Draw an anime-style character shot in code with Blender Grease Pencil, using the persisted character profiles in cineweave/learn/memory/cast and the 2.5D rig in cineweave/learn/studio (anime.py, solid.py, turn.py). Produces a pencil sketch pass and a flat-colour pass of the same animation. Use when asked to draw or animate a character at "anime quality", to make a rough/sketch pass then colour it, to reuse the Sao character at teen proportions, to add an outfit or a new shot for an existing character, or when the user says "anime", "phác thảo", "sketch", "tô màu", "quay đầu", "model sheet", "bảng xoay", "nhân vật 6 đầu".
---

# Anime shot: profile → sketch pass → colour pass

The character is not a drawing. It is a **profile** (JSON in `learn/memory/cast/`) plus a **rig** that projects
solids. Every frame is projected again from the same solids, so the head can turn to any angle and still be the
same person. A shot is a short script of keyed tracks. Both passes are emitted from one display list, so the sketch
and the colour always agree.

All paths below are relative to `cineweave/learn/`. Run Python from `studio/` with `../.venv/bin/python`.

## 1. Recall before drawing

```bash
python -m mem3 query "head turn three-quarter far eye hair follow-through" --full
```

Open the playbooks it returns (`memory/tier3/*.md`). The ones this workflow was built from:
`anime-25d-rig-sketch-to-colour`, `character-turnaround-head-hands-clothing`,
`follow-through-hair-cloth-staggered-stops`, `flat-colour-cel-shadow-coloured-line`,
`shadows-follow-light-form-cast-ground`, `blink-expression-take`.

## 2. The assets

| File | Holds | Change it when |
|---|---|---|
| `memory/cast/characters/sao_anime.json` | skull tables, face layout, hairline, bangs, locks, bone lengths, skin/hair/eye colours | the person changes |
| `memory/cast/outfits/winter_anime.json` | coat and scarf solids, belt, folds and seams in surface coordinates, scarf tails, outfit colours | the clothes change |
| `studio/solid.py` | lofts, silhouettes, facing/dark regions, capsules, asymmetric limbs (`limb2`), 2-bone IK | never per shot |
| `studio/anime.py` | head, face, hair, body drawing; display list `Art` | a drawing rule changes |
| `studio/turn.py` | one shot: tracks, hair/scarf simulation, sketch and colour emission, render | per shot (copy it) |
| `studio/preview.py` | PIL renderer for fast design checks, no Blender | never |

Units and signs (they are easy to get wrong):

- 1 unit = head height. Ground at y = 0, chin at 5.0, crown at 6.0.
- `head_yaw`, `body_yaw` positive = turns to screen right. `body_yaw` 0 faces the camera, 180 shows the back.
- Light is a direction **towards** the light in (x right, y up, z to camera). Wind likewise.
- Head coordinates: y from chin (0) to crown (1), longitude 0 = face front, +90 = the character's left side.

A new outfit is a new file in `outfits/` with a `body` block (solids) and a `palette` block; load it with
`anime.Character("sao_anime", outfit="<id>")`. A new character is a new file in `characters/` with the same keys.

## 3. Design in the fast preview first

```bash
python turn.py sheet                 # four views of the figure -> out/turn_sheet.png
python turn.py prev 1 240 30         # contact strip of the whole shot
python turn.py prev 60 96 3 --close  # head close-ups through the fast part
```

A preview frame costs about 0.4 s; a Blender frame 2–8 s. Fix shapes in the preview, then check a few stills in
Blender (`python turn.py still 100 --pass colour`), then render.

## 4. Write the shot

A shot is a set of `track([(frame, value, ease), ...])` entries in `T` (see `turn.py`): head yaw/pitch/roll, body
yaw, `twist` (rib cage against pelvis), lean, shrug, eye openness, smile, mouth, brow, gaze, camera. Rules that held up in the head-turn shot:

- Eyes lead: the gaze shifts and a blink happens **during** the turn, before the head arrives.
- Overshoot the head by 5–8° then settle. The body follows later and turns less.
- Draw on twos; switch to ones only for the fast part (`ONES`). `held(f)` gives the drawing used for frame f.
- Hair locks and scarf tails are fixed-length chains that chase a target with a damped spring (softer towards the
  tip). Run the simulation once for the whole shot (`sim()`); a frame's state depends on every frame before it.
- Hold the camera still while the character moves; push in only after the look lands.
- The trunk is two masses. Give every look-back a `twist` of 9–15° so the shoulder line and the hip line are not
  parallel; the scarf and shoulders ride the rib cage, the belt, skirt and clasped hands ride the pelvis.

## 5. Render both passes

```bash
python turn.py render --pass sketch --jobs 4 --force
python turn.py render --pass colour --jobs 4 --force
python turn.py still 120 --pass film --to /path/f120.png    # film finish: one still first, always
python turn.py render --pass film --jobs 4 --force
python turn.py render --pass refine --jobs 4 --force           # third pass: coloured thin lines + cast shadows
```

Frames go to `out/turn_<pass>_frames/`, the mp4 to `out/`. A full colour render is about 50 minutes with 4 jobs;
do not edit `studio/` while it runs. Sketch pass: paper, pencil strokes at three levels (faint construction lines
drawn twice, the committed contour cut into strokes with pressure on the shadow side, a few dark accents), blue
hatching where the shadow will be, red marks for highlights. Colour pass: flat fills, one shadow tone per colour,
coloured lines whose width follows the line class and the light, no clean-up beyond that. Film pass: Grease Pencil
renders the character alone on a transparent film (`<frames>_char/`), then `studio/finish.py` composites it in
numpy over a painted, out-of-focus background (see 5c).

## 5b. Line and construction rules (from the 2026-12-26 study)

- **Line classes** (`anime.LW`): silhouette 1.0, interior form edge 0.75, detail (folds, seams, hair strands) 0.5,
  face 0.45. Never give every line one width, and never let the thickest exceed about 3x the thinnest.
- **Light on the line** (`anime.outline_weight`): a closed outline is heavier where its normal faces away from the
  light and thinner where it faces it. Keep it a pure function of pose and light and within about 1.6:1 in a
  moving shot; any per-frame randomness in the colour pass becomes flicker.
- **Tapers** (`anime.stroke_weight`): free ends taper, short entry and longer exit; an end that lands on another
  line keeps its width (`taper=(1.0, ..)`); no end below 15% of the width. Pass `zone=` for long soft tapers on
  folds and hair strands.
- **Folds have a cause and a budget**: two or three marks per zone, about ten on a thick coat. Store folds, seams
  and buttons in the garment's surface coordinates (`body.coat_folds` in the outfit) so they turn with the body.
- **Limbs are not symmetric tubes**: use `solid.limb2` with the outer and inner bulges at different heights.
- **A flying scarf tail is a ribbon with a roll angle**: it must show its back face (shadow tone) at one flip, and
  carry a fringe at the end.

## 5b2. Refine pass (third pass, 2026-12-27)

`--pass refine` keeps the approved drawings and motion and changes only line and shadow: outlines take a darkened
shadow colour of their own material (`turn.trace_colours`) at `REFINE_LINE` width; `finish.REFINE` adds cast shadows
between materials, a narrow deep tone at the occluding edge and a light wrap on the sun side only. A material casts
only onto a DIFFERENT material drawn EARLIER (`finish.order_map`); shadow colours come from the profile palette.
Do not add per-fill edge shadows (hidden construction fills show up as boxes) or hair-onto-skin cast shadows (they
leave slivers beside the drawn bang shadows). Check stills at full size in at least three poses before the full render.

## 5b3. A second shot on the same character (2026-12-27: `studio/greet.py`, wave at dusk)

- A new shot is a small file that loads its OWN copy of `turn.py` (`importlib`, another module name) and replaces the
  acting (`T`, `pose_at`, `gust`, `ONES`), `WIND`, `NAME`, `SCRIPT`, the scene colour set (`PAL_LOOK`) and the
  compositing look (`LOOK`). Never patch the imported `turn` module itself; never name a shot after a stdlib module.
- Free arm: `POSE["arms"] = {side: dict(w=wrist, hint=elbow direction, flop=wrist bend, hd_mix, top, palm)}`.
  `top` draws the whole arm after scarf and head, before the front locks. Elbow about 35 degrees below the shoulder.
- Raise from behind the back: wrist goes round the hip first, elbow leads, hand droops then snaps upright, overshoot,
  settle. Wave: 16-frame cycle, hand lags the forearm by 3 frames at 1.75 times the angle, body counters 2 frames late.
  Eyes turn before the head.
- Dusk under warm lamps is a derived colour SET (`finish.scene_palette(pal, finish.DUSK_SET)`) plus `finish.DUSK`
  compositing colours and `world="dusk"`: lit tones take the lamp colour, shadows go cooler and darker, but skin
  shadows stay rosy. Lamp cores are covering discs, halos are additive RGB layers.
- Commands: `python greet.py prev 1 240 13`, `python greet.py still 128 --pass refine --to x.png`,
  `python greet.py render --pass refine --jobs 4 --force`.
- LIGHT CHECK before any shading (the first version of this shot was rejected on 2026-12-28 as fake, shadows not
  matching reality): list the light sources visible in the frame and where they stand relative to the character; the
  drawing's key light direction is (lamp position - face). To light a face from the front, put a visible lamp in front
  (`finish.NEAR_LAMP`, `world="dusk_lamp"`); never light from a source the picture does not show. A near lamp falls
  off with distance (`finish.DUSK_LAMP["lamp"]`); lamps behind give thin rims only (`rims`).
  `GREET_LOOK=front|lamp|back` selects the lighting set-up; `lamp` is the default.
- Figure (rejected on 2026-12-28 as "not much like a person"; she picked every region and realistic proportions):
  use the `sao_film` profile with the `winter_film` outfit (head scaled 0.84, about 7 heads; arm root joined to the
  torso with a sleeve seam instead of an outlined ball; shoulder lifts with a raised arm; flat scarf band that shows
  the neck, one scarf end with a knot hanging down the chest). `GREET_CHAR=sao_anime` rebuilds the old 6-head figure.
  The turn shot keeps `sao_anime`.
- Film face and hair live in the profile under `face.film` (`bang_cast` narrow fringe shadow, `nose_side`,
  `nose_base`, `tufts` on the 3D hair shell) and `body.neck_light` (lit side + jaw drop shadow on the neck). Keep tufts
  uneven left to right: a symmetric pair at the crown reads as horns. Profiles without `face.film` draw as before.
- SELF-REVIEW LOOP before anything is sent (from `studio/`):
  `../.venv/bin/python review.py run greet 40,96,128,220 --out <dir> [--stills <dir with f<N>.png>]` measures the
  figure against `memory/cast/style_spec.json` (head units) and cuts every region at native pixel size. Open EACH crop,
  answer that region's questions, then `review.py verdict <dir> <region|all> pass|fail "note"` and
  `review.py close <dir>` (exit 1 while a number is out of range, a region is unseen or failed). Tell the user which
  regions you failed yourself. When she names a new fault, add it as a question to that region in the spec.
- 60 fps: add `--fps 60` to `range`, `render` or `encode`; every output frame is its own drawing. Rendering is CPU
  only (compositing is 90% of the time), about 2.7 GB RAM per job.

## 5c. Detail and film finish (from the second 2026-12-26 study)

The user's yardstick is anime feature-film finish. Use films only as a measure of finish and detail density; the
character design stays original.

- **Four tones per colour** `[base, shade, light, deep]`; `anime.tones()` derives the missing ones. Deep shadow
  (`art.shade(..., tone="sh2")`) only where a surface is both turned from the light and covered by a layer above:
  under the scarf ring on the dark side, hugging an arm that crosses the torso, under the jaw, on the iris under the
  lid. Keep it small or the figure turns heavy.
- **Eyes are a stack of closed flat shapes** clipped to the iris and to the eye opening: white, lid shadow on the
  white, iris, lower crescent, brighter core, short rays in the lower half, pupil halo, dark rim, lid shadow, pupil,
  three catch lights (big one toward the key light, same side on both eyes). Lashes are one filled shape that
  thickens outward and carries three tufts; brows are tapered shapes.
- **Hair in three levels**: masses carry the simulation; add thin bang strands between wide ones, split tips,
  paired interior strand lines, a few lines on the cap along the growth direction, about three strays. The gloss is
  groups of thin streaks along the strands, never one zig-zag band. Everything is fixed on the solids.
- **Thick cloth has few folds, so construction carries the detail**: yoke, vent, flap pockets with stitching, belt
  loops, belt buckle, buttons with a fixed glint. Knit gets a few broken rib lines that follow the form; fur is a
  closed silhouette of uneven tufts with a pale outline. No highlights on wool, knit or fur.
- **Interior lines take the deep-shadow colour of their own area** (`coat_trace`, `scarf_trace`); silhouette and
  lashes stay dark.
- **Hands**: a mitten is a palm box, a finger block folding at the knuckle row (half the hand) and a thumb tube
  leaving the palm edge at mid height. Bare hand about 0.52 head heights on this rig.
- **Finish order in `finish.composite`**: soft blush, skin tint on hair near the face, hair gradient, ambient
  multiply from the background's mean colour, soft cool shadow on the far edge and toward the frame bottom, warm
  lit side, light wrap, rim on the sun side only, three-layer glow on drawn highlights, merge, three snow depths,
  diffusion and bloom, S-curve, vignette, grain. Options live in `finish.DEFAULT`.
- The first composite was over-processed (white halo all round, burnt face, coarse grain). Check a still at full
  size after any change to `finish.DEFAULT`; keep wrap near 0.10, diffusion near 0.09, bloom threshold at 0.93.
- Grain and snow are seeded by frame number, so the same frame composites identically; do not add unseeded noise.

## 5d. Face construction (from the user's 2026-12-26 review of version 3)

The user checks the face against academic construction. Before adding detail to a face, overlay the construction
lines (centre line, brow, eye, nose and mouth lines) on a front, a 25 degree and a 43 degree head and read them.

- Brow, nose base and chin divide the face in thirds; the mouth slit sits one third of the way from nose to chin;
  the eyes are wider than tall and one eye apart.
- In three-quarter view every feature hangs on the centre line. The nose tip crosses the centre line toward the
  far side and the nose line is the far edge of the bridge. The mouth wraps round the jaw arch
  (`face.mouth.wrap`), so its far half is shorter than its near half; a mouth symmetric about the centre line is
  wrong. The peak of each upper lid moves toward the facing direction and back toward the gaze.
- Brows sit on the face surface (`BROW_LIFT`); lifted forward they slide off the eyes when the head turns.
- The far outline dips at the eye socket and fills at the cheek (`head.relief`).

- Eye shape (the user's second review: "the eyes and brows are not drawn right"): the open eye is an almond whose
  upper and lower lids are separate curves meeting at both corners (`LID_UP`, `LID_LO`), not an oval with blunt
  ends. The upper lash line is one solid stroke, thin at the inner corner, thickest in the outer third, ending in
  a tapered wing with at most two small lashes; the lower lid is a wedge on the outer third only. Brows are thin
  arched strokes, peak at about 60% of their length.
- Film eye, not TV moe eye (third review, "the eyes are still not right"): opening height about 0.55 to 0.6 of its
  width, eyes one eye apart, a ROUND iris about 60% of the eye width with white on both sides, upper lid over the
  top of the iris. The iris is a disc that turns with the gaze, not with the face: `iris_aspect` keeps it round on
  screen when the character looks at the camera from a three-quarter head. The upper lash line is the darkest
  stroke on the face; two highlights at most. Shade shapes must have no holes (`Art.shade` keeps the outer ring
  only, so a closed iris rim darkens the whole iris).
- Face shape must fit the feature size (fourth review: "the eyes are right but the face proportions are wrong", she
  picked "face too wide" and "lower face too long"). Head width about 0.73 of head height, face about four eyes
  wide at eye level, nose base to chin about 1.4 times eye to nose base, brow to nose base equal to nose base to
  chin, convex egg-shaped jaw instead of a straight V. Send a front and three-quarter construction overlay.
- Measure before sending (`far/near eye width` about 0.7 at 40 degrees; chin on the centre line).

## 5e. Long hair as parent and child locks

- Each back lock keeps its body; in the lower half two child locks grow out of it and fan in a V beside the parent
  tip, with different lengths (`anime.lock_children`). The hem reads as staggered tips, not one wedge.
- A dark inner lock is drawn under each parent first and shows only in the gaps between tips.
- An upper lock casts a narrow shadow on the locks under it; the hair mass casts a shadow on coat and scarf.
- Every added shape (child lock, inner lock, shadow) must start tapered from zero. A square start shows up as a
  staircase on the outline. Check the hair edge in a Blender still, not only in the preview.

## 6. Drawing rules learned the hard way

- **Hair cap and free locks must read as one mass.** Fill the gap between the cap silhouette and the lock roots
  (morphological closing), taper lock roots to almost nothing over their first quarter, and do not outline the cap
  where a lock continues it. Otherwise a step appears on the silhouette.
- **Never let a gap-fill cross the face.** Subtract the skull outline from any fill that joins locks behind the head.
- **Shadow edges from a quad mesh are stair-stepped.** Smooth every dark region (close, then open) and drop
  fragments below a minimum area before drawing it.
- **Features sit on a flatter mask than the skull**, and the mask's curvature grows towards profile. With the true
  skull curvature the far eye collapses at three-quarter view; with a fixed flat mask the face slides off in profile.
- **Skip what is seen edge-on.** A bang patch whose normal is under about 0.45 towards the camera gets no edge lines
  and no shade strip; it would draw as two coincident strokes.
- **A limb the same colour as the body needs a cast shadow** on the body (shift the limb shape along the light,
  clip to the torso), or it reads as a seam. Split the limb's own shade at the elbow along the bisector, never with
  the round cap of a capsule.
- **Profile needs a nose and a dip at the eyes** in the skull's front table; a flat front reads as a mask.
- **Ears are a plate on the side of the skull, layered by view.** Top at the brow line, lobe at the nose base, about
  half as wide as tall, attached just behind the middle of the head in profile. Far-side ear goes before the head
  fill; near ear seen from behind goes under the hair; near ear seen from the front or side goes after the back
  locks (hair tucked behind it) minus the side lock and temple bangs, which grow in front of it. With long hair
  falling over the ear, a profile is only a slab of hair with the jaw sticking out.
- **Mittens are a round body with a short thumb lobe.** Narrow at the wrist, widest at the knuckles, domed tip built
  from enough slices that the outline does not facet; thumb about a quarter of the body length, joined by a web. A
  long straight thumb reads as a pointing finger.
- **Taper the shadow band along a limb at every end** (shoulder, elbow, wrist). Cut square, it reads as a rectangle
  pasted on the sleeve.
- **Under the ear, skin runs from the jaw into the neck.** Keep the hairline at ear-lobe height until well behind the
  ear, and never let a hair gap-fill (a morphological closing) bridge across skin: on skin, fill only at the edge of
  the hair cap. Check a head turn frame by frame with each hair layer in its own colour and once with hair hidden.
- **A limb that passes from behind the body to in front is split per point, not ordered whole.** Ordering a whole
  forearm by its midpoint makes forearm and hand jump behind the torso in a single frame of a turn. Cut it where it
  crosses the body-axis plane, keep the hand with the wrist, and leave the cut edge without an outline. To find such
  layer jumps, measure each part's visible area (after later shapes cover it) frame by frame and look for sudden drops.
- **Half-open eye frames need the brows already lifting**, and the lids should open in about two frames; a half-lidded
  eye under a low brow reads as a glare.
- **Hair on the skull needs a crown.** Parting lines start around one whorl point at the top back, ease onto their
  meridians, run in groups of uneven length and never meet. Hair shadows follow each lock; a big shadow shape cut
  across the locks reads as a black block.
- **Leave room on the side the character faces** and check the widest frame (hair and scarf blown out) against the
  frame edge, not only the first frame.

## 7. Self-review before anyone sees it

Look at full-size frames, not thumbnails, and at dense frames through the fastest part.

- [ ] Same person at every angle: eye size, hairline, bang count, head/body ratio.
- [ ] Far eye narrower than the near eye, both on the same height line; mouth off-centre towards the far side.
- [ ] No step, hole or stray stroke on the hair silhouette in any frame.
- [ ] Every shadow is on the side away from the light, in one tone, with a clean edge.
- [ ] Arms: bone lengths constant, elbow bends the right way, hands not swallowed by the body.
- [ ] Hair and scarf lag the head, overshoot once, settle; they do not stretch.
- [ ] Nothing important touches the frame edge; no frame where the face is blank.
- [ ] Sketch and colour passes show the same drawing at the same frame.
- [ ] Shoulder line and hip line not parallel in the look-back; the coat has a waist; sleeve edges not mirrored.
- [ ] Folds can be counted, sit at bends and pulls, and turn with the body.
- [ ] Line width varies with role and light; face lines are the thinnest; free ends taper; no width popping
      between neighbouring frames.

Then record the run, so the memory learns from it:

```bash
python -m mem3 practice --task "<what was drawn>" --used sk:... pb:... as:character:sao_anime \
    --outcome win|mixed|fail --note "<what worked, what did not>"
```

## Limits today

- Between 2026-12-26 and 2026-12-27 the user accepted the 10 s turn shot part by part (eyes, face proportions, ears and
  hair, hands and clothes, head turn, motion) and then the refine pass. That is acceptance of this shot, not of
  feature-film finish, which remains her stated target and is not reached.
- No legs or feet in the anime rig (shots are framed from the thigh up). No ears, no fingers.
- Hair: back locks now fork into child locks over a dark inner layer, but the crown is still one flat mass with a
  few streaks, bangs are not grouped into three masses round a parting, and locks do not twist.
- Shadows are computed from the solids, not designed shapes; shadow colours are not hue-shifted per base colour.
- The painted background is noise and primitives that only hold up out of focus.
- Compositing is done in sRGB, with a single-stage rim and no lens fringe.
- Lines: no ink pools at junctions, no broken (lost-and-found) contour on the lit side yet.
- No deltoid or trapezius mass (the scarf hides it); the clasped hands have no gripping and held roles.
- The 10 s shot is rendered in three passes (sketch, film, refine) and checked for pop frames; hair is still a flat
  mass with few locks and the coat has few folds.
- The result is generated Grease Pencil, not a hand-posable `.blend` rig.
- Video lessons cannot be downloaded from a cloud session (YouTube asks for a sign-in). Learn from written sources
  through the reader brief (`briefs/reader.md`), or have the user supply transcripts.
