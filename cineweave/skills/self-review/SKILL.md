---
name: self-review
description: Review your own rendered drawing or animation frames before a person sees them, as a fixed loop of measure, look at each region at full size, write a verdict per criterion, fix, and stop after a few rounds; and keep a memory of what the reviewer rejected so the same fault is not sent twice. Uses cineweave/learn/studio/review.py, the measurable style spec in cineweave/learn/memory/cast/style_spec.json and the review log cineweave/learn/memory/reviews.jsonl. Use before sending any still, sheet or video from cineweave/learn, after the user says a drawing "looks fake", "does not look like a person", "còn lệch", "chưa đạt", "không giống người", when asked to "tự soi", "tự kiểm", "self-review", "QA the frames", or when building an agent that must judge its own images.
---

> The numeric gate and my own region verdicts are not enough: on 2026-12-28 a film that passed both was rejected for basic
> drawing mistakes, and a fresh critic agent then listed 21. Before handing stills or a film over, also run an independent
> critic: give it only the frames (no hypothesis), make it crop at 2x and list defects first with a hard cap on tool calls,
> fix the worst items, and tell the reviewer which ones remain.

# Self-review: measure → look per region → verdict → fix → hand over

A drawing is not checked by glancing at the whole frame. Small faults (a ball-shaped knot, a stray shadow wedge, a
tube arm) are invisible in a thumbnail and are exactly what the reviewer sees first. The loop below is fixed; do
not skip steps because the frame "looks fine".

## 1. Before drawing: read what was rejected before

```bash
cd cineweave/learn/studio
../.venv/bin/python review.py history greet
```

`memory/reviews.jsonl` holds one record per judged version: the reviewer's words verbatim, the regions, the cause
that was found, the fix, and whether the reviewer accepted the fix (`fix_accepted`: null until she says so). Read
the records for the regions you are about to touch. A fix that she has not accepted is a candidate, not a rule.

## 2. Measure first (gate)

```bash
../.venv/bin/python review.py run greet 40,96,128,220 --out <dir> [--stills <dir with f<N>.png>]
```

- Proportions are measured on the character profile in **head units** against `memory/cast/style_spec.json`
  (heads tall, shoulder width, shoulder slope, elbow at the waist, wrist at half height, arm taper, hand size, neck
  width, scarf width) and per frame (neck visible between chin and scarf).
- Any number out of range is fixed BEFORE looking. Do not argue with a failed number by eye.
- The unit tests in `learn/tests/test_learn.py` (draw order, light direction against the visible light source,
  frame-to-frame pops) are part of this gate.

## 3. Look at every region at native pixel size

`review.py run` cuts each frame into `neck_scarf`, `shoulders_torso`, `arms_hands`, `face_hair` plus the whole
frame, at the frame's own pixel size. Open EACH crop file. A sheet of several frames scaled down does not count:
four 1080x1920 frames tiled into one image reach the viewer at about two-thirds scale or less.

For each crop answer the region's questions from the spec (they are printed in `review.json`, with the past
rejections for that region next to them), then record one verdict per region:

```bash
../.venv/bin/python review.py verdict <dir> shoulders_torso pass "arm root joins the coat; raised shoulder lifts"
../.venv/bin/python review.py verdict <dir> arms_hands fail "raised arm is still an even tube"
../.venv/bin/python review.py verdict <dir> face_hair unknown "cannot tell whether the accepted style still reads"
```

- `pass` needs one line of evidence seen in the crop. `fail` names the fault. `unknown` means you could not tell:
  take one closer crop; if still unknown it goes to the person.
- Judge from the image and the questions only, not from what you intended to draw.
- After a fix, look again at the fixed region AND its neighbours (a repaired shoulder can break the sleeve).

## 4. Close, or go round again

```bash
../.venv/bin/python review.py close <dir>      # exit 1 while a number fails or a region is unseen, failed or unknown
```

- At most 3 fix rounds per key frame. If the same criteria fail two rounds running, stop: you are stuck.
- On the cap or when stuck, hand over the best round with the list of what still fails. Never relabel it as passed.
- Fix by changing profile or outfit values where a parameter exists; change drawing code only when none does. New
  behaviour goes behind a profile key so accepted characters and shots do not change.

## 5. Hand over to the person

The person is the final reviewer of appeal, style, acting and timing; no checklist settles those. Send: the
before/after sheet, the full-size crops that matter, which regions you failed or left unknown yourself, and ONE
question she can answer with a tap. Do not start a long render before she approves the stills.

## 6. After her answer: write it down

- Append a record to `memory/reviews.jsonl`: her words verbatim, regions (closed list: the region names above),
  cause found, fix, what turned out NOT to be the cause.
- If she names a new fault, add it as a question to that region in `style_spec.json` (and a measure with a range
  and a fault name if it can be measured). The spec is the project's own: numbers and questions, never a copy of
  someone else's artwork.
- Set `fix_accepted` to true only when she accepts the version that contains the fix; only then may the fix become
  a playbook step or a default.
- When she only says "still wrong" with no detail, show a sheet of labelled variants to pick from.

## Why (sources)

`learn/notes/doc-agent-vision-critique-loop.json` (evaluator loop, rubric judging, crops, stop rules),
`doc-agent-memory-reusable-skills.json` (episodes → lessons → rules only after acceptance),
`doc-drawabox-construction-style-spec.json` (measurable construction rules, named faults).
