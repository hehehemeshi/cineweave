---
name: new-character
description: Workflow that builds new characters (adults, old people, other children, and real four-legged dogs, cats and similar animals) that share the line style of the approved base children, then sends them through the art gate. Use when the user asks for another character, "thêm nhân vật", "dựng người lớn", "bố mẹ", "ông bà", "chó", "mèo", "con vật", a new cast member, or a variant of an existing one.
---

# New character from a base child

One JSON record per character in `cineweave/learn/memory/cast/puppet/<id>.json`, of one of two sorts:

- **A person** (`"derive"`): another child takes body, arms and legs of a base child. An adult or old person takes nothing from a child: the
  pen draws trunk, shoulders, arms and hands in every frame (`"upper"`) and legs with shoes once (`"lower"`). A child's arm made longer has no
  shoulder and no elbow (the user asked whether the parents' arms were deformed), and a child's trousers made longer turn streaky.
  Actions: `motion/puppet_actions.py` for children, `motion/adult_actions.py` for adults. Steps 1-4.
- **An animal** (`"pet"`): a real animal on four legs, drawn by the same pen, with its own actions. Step 5. The user said it in so many
  words: "chó mèo không cần nhân hóa nó lên". No clothes, no standing on two legs, no hands, no brows or lashes; a collar is fine.

For one character, work through the steps yourself. For several, start one `character-maker` agent per character (they only write
their own record), then one fresh `art-critic` per character.

## 1. Choose the base (children only)

| Need | Body and arms (`body`) | Legs (`legs`) |
|---|---|---|
| Sweater, no print | `cau_be_toc_roi` | shorts and socks: same; trousers: `cau_be_doi_mu` |
| Hoodie with pocket | `cau_be_doi_mu` | trousers: same |

## 2. Set the build

| Type (`loai`) | Heads tall | Body | `head_scale` | Eyes |
|---|---|---|---|---|
| `tre_em` child | 2.1-2.6 | base child | 1 | `scale` 1 |
| `nguoi_lon` adult | 2.7-3.6 | `upper` and `lower` copied from `bo` or `me`, then changed | 0.90-0.97 | `scale` 0.8-0.86 |
| `nguoi_gia` old person | 2.5-3.3 | as adult, `bones` 4-6 shorter, `lower.ground` 10-20 higher | 0.94-0.98 | `scale` 0.8, thin brows |

- `upper` (every key is explained at the top of `src/cineweave/animation/character/upper.py`): `shoulder` sits where the chest is widest, `bones` are upper arm
  and forearm and differ by 2-3 at most, and the hanging hand ends at the top of the thigh. The hand is about as long as from chin to
  nose; a smaller one looks deformed. The outline from collar to shoulder is nearly level, then turns down: a slope straight from
  the neck is a child's.
- Proportions of an adult come from body landmarks, not from heads tall. The first parents had tidy parts and still looked "somehow off" to the
  user: chest as narrow as their child's, arms that ended at the waist, long sweater over short legs. Place these first, then draw:
  hip joint (`lower.hip`) halfway up the figure, so chin to hip is 0.42 of chin to ground; elbow at the waist, wrist level with the hip joint, fingertips on the
  upper thigh; chest 1.2-1.7 times a base child's (father near 1.4, mother near 1.25; at 1.15 a mother still read as a child's trunk); chin to ground 1.55-2 times a child's; a
  short neck that shows; hands and feet bigger than a child's. `art_eval.py check` measures them (`nguc_nguoi_lon`, `cao_hon_tre`,
  `khop_hong_giua_nguoi`, `co_tay_ngang_hong`). Then set `margin` so the raised hands stay on the page.
- `lower.leg` draws the leg on the left of the picture with its shoe; the other one is its mirror image. Outline strokes are 3.1, details 2-2.4. `ground` is the y
  of the sole, `hip` the joint the leg turns on, `soft` and `knee` keep trousers closed at the crotch and let the knees give in a crouch (a skirt needs neither).
- Arm poses are angles of real joints (`up`, `elbow`, `hand`) plus one drawn hand (`palm`: `down` resting, `up` open, `hip` on the hip; shapes in
  `src/cineweave/animation/character/hands.py`). The elbow bends one way only. Hands on hips is `front: true`. One action keeps one hand from start to end;
  an action with the open hand never lets the arm hang against the thigh, or the palm faces the viewer oddly. An adult waves with the elbow low beside the
  body and the forearm upright; an upper arm held level with the forearm standing on it reads as plumbing.
- The arm of an adult is built like the approved arm of the base children, and is compared with it in every pose (`be goc` pictures in `4_ca_canh_tay`
  and `4_ban_tay`). Three rounds of parents were rejected ("Tay ông bố bà mẹ bị tật à", "bàn tay bị dị tật à", "tay nó vẫn cứ dị tật thế nào ấy")
  although each had more anatomy than the last. What was missing: the sleeve is a tube of its own that meets the body in a crisp armpit (`ARMPIT` in
  `upper.py`; a wide fillet there is a bat wing), and the side seam of the sweater runs up a little over the raised sleeve and tapers off, which is
  what shows that the arm is set into the body; the shading runs under the whole sleeve from armpit to cuff; a slight bend is a soft curve but a
  strong bend is a corner with one fold; the hand is the same soft, full hand the children have, joined to the cuff without a pinched wrist. The
  resting hand is traced from the children's approved resting hand and only lengthened a little: a short thumb, a gap with the curled index finger
  showing in it (`more` in `hands.py`), the longest finger, and one line for the outer two; no wider than the cuff, its base inside the cuff.
  Everything invented instead was rejected: equal parallel slits read as a comb, an egg shape divided by two or three lines as a mitten or a bear paw,
  a single pointed finger as a hoof, one line with an empty black gap as two prongs. When a part looks wrong and an approved drawing of the same part
  exists, trace that drawing first. On the hip the hand lies on the body, not beside it. A character only sets the size (`hand`, 1.4 father, 1.26
  mother). Do not build hands from blocks and capsules or turn the wrist frame by frame: the fingers become a comb and the turn makes lumps.
  `art_eval.py check` measures the armpit (`nach_gon_mot_goc`), the elbow (`khuyu_ra_khuyu`), hand width (`ban_tay_khong_nhu_ban_chan_thu`) and finger
  thickness (`ngon_tay_khong_xuc_xich`). Most arm faults are seen, not measured.
- A child scaled up still looks like a child. What says "adult": wider shoulders and chest, a real elbow, longer trunk and legs, smaller head
  and eyes, heavier brows, a grown-up haircut, and one sign readable in silhouette. A beard worked for `bo`. For `me`, long loose hair with
  a knee skirt read as an older girl; a bun, earrings, a skirt past the calf, bare ankles and flat shoes read as a mother.

## 3. Colour (children)

`recolour` replaces a patch of cloth and keeps ink, soft edges and shading. `from` is the base colour: hoodie `[126,178,212]`,
sweater `[116,166,106]`, jeans `[72,96,126]`, turn-ups `[140,164,188]`, shorts `[160,116,80]`, skin `[252,212,178]`, red shoes
`[222,90,78]`. Colours of the same warm family as the ink (skin, red, brown) leak into each other: give each its `rows`
`[y0,y1]`, and stop skin above the sock line (y = 362) or the white socks turn cream. A light cloth (yellow, khaki) only darkened gives
dirty grey-green shading: give it a warm `shade`. Skin that sits inside a recoloured collar goes first in the list. White laces and toe caps stay white by themselves. Keep skin of the family within a step of the children's.

## 4. Draw the head

Coordinates are those of the base sheet: centre line x = 136.5, chin exactly at y = 181.5, skull top near y = 20-33, face about 145 wide.
Order of commands: ears behind, skull (`name` it), markings with `clip`, `outline` of the skull again, eyes, cheeks, mouth, nose,
hair or ears in front with a `cast` shadow on the face.

- Eyes, mouth, cheeks, human ears: the ready commands `eyes`, `mouth`, `cheeks`, `ears`, `nose`. They were measured on the base children; change
  only `scale`, `gap`, `dy`, `brow`. That is what makes the cast look related.
- Hair that sits next to the children's: pointed locks along the fringe, a light rim at the top (`shade` with a lighter colour and dy +3),
  and the `gloss` command for highlights. A smooth cap with leaf-shaped highlights looked like a different artist.
- Long hair: back part in `head_back` (goes behind the body), front locks in `head`.
- No small decoration on the skull: a tuft on the outline read as a crown.
- Brows: inner end higher than the outer end. The other way round looks angry.

## 5. Animals

Copy the record of `cho_dom` (dog) or `meo_cam` (cat) and change it; every key is explained at the top of
`src/cineweave/animation/character/pet.py`. The trunk is in side view facing right, the face looks at the viewer, and the legs are
redrawn from bones in every frame, so nothing can tear at a joint. Actions are in `motion/pet_actions.py`: `idle`, `walk`, `sit`, `happy`.

- Size beside a child: about half as tall, 1.4-2 heads high with the ears, the trunk as long as the head is wide or a little longer.
- Species must read from the silhouette alone: dog = hanging ears and broad muzzle; cat = pointed ears, small muzzle, long tail; rabbit =
  two tall ears; bear = small round ears, heavy round head. Markings and whiskers only support it.
- Muzzle: one smooth light patch around the mouth (two overlapping ovals leave corners), nose at y = 133-145 with a short line down to
  the mouth. Whiskers start at the muzzle, below the blush.
- Legs: hind knee forward and hock back, front leg nearly straight when standing. `bones` a little longer than the distance from joint to ankle,
  or the leg goes stiff; much longer and the animal crouches. The two far legs take a darker colour (`far`).
- Thigh outline: `fade` lets it appear gradually on the trunk. Without it the leg looks glued on; a fade that is too long loses the haunch.
- `belly: [x, y, r]` in the sitting (and standing) pose closes the hole between trunk and thigh. In `sit` give the first `spine` disc almost the
  radius of the thigh, or the back shows a step where they meet. `hind.bones_sit` shorter than `bones` drops the knee, and `fade_sit` starting above
  the thigh lets its whole arc show: without them the sitting hind leg is a straight post beside the front legs.
- The front paws stay on the same spot when it sits down: `sit.feet.front` equals `stand.feet.front`. Watch the frames between standing and sitting
  (sheet `10_cho_noi`): both critics once blocked a dog and a cat whose belly disc showed as a lump half way down.
- `Sheet.weld` in `ink.py` rounds the hollow where a leg leaves the trunk and redraws the shared outline in one stroke. It takes a hollow
  whole or not at all; a weld cut off by a window leaves a notch that flashes for one frame.
- Far legs: a sliver only 1-3 units wide beside the near leg reads as a black slab; `_tidy` hides those. A leg in the air may not reach beyond its bones.
- Walk: hind foot, then the front foot of the same side 0.18 of a cycle later (`LAG`); a foot on the ground moves back at constant speed. `STRIDE`, `LIFT` and `BACK` are
  chosen together: a long stride and a high lift make the legs of a pair pass each other within one frame, so the animal never looks three-legged (tested).
  A lifted paw hangs toe-down until just before it lands; kept flat, it sits on the other paw like a double sole. In a hop the hind legs push back, then all four tuck.
  `STRIDE` and the length of the action give the speed at which a background must scroll: 2 x STRIDE units per 0.64 of a cycle.

## 6. Build, look, gate

From the repository root with `.venv/bin/python`:

1. `tools/animation/puppet_build.py <id>`
2. `tools/animation/art_eval.py check <id>` and open every sheet it writes to `cineweave/learn/studio/out/eval/<id>/`
3. Fix, repeat until no `CHẶN` and nothing you would have to explain away.
4. Fresh `art-critic`, `record`, `gate`: see the skill `art-eval`.
5. Gate open: `tools/animation/puppet_actions.py <id>` exports the action strips and a preview at 60 fps (`FPS` in `motion/puppet_actions.py`; the user
   asked for it, do not go below). Send it to the user; only they approve.
6. Several characters done: `tools/animation/cast_preview.py [ids] [--still]` puts them side by side at one scale (picture and a 12 s video in one take;
   `--at 1.5 8.2` draws only those seconds, to look before the long render).
7. Write their verdict down with `art_eval.py verdict`.

## Motion

Write a new action as smooth curves over one cycle: sines, or `flow(t, keys)` from `motion/puppet_actions.py`, which rounds every key. No `if t < ...`
branches and no ease that stops at each key: that is what "chưa mượt" meant. Forearm follows upper arm, hand follows forearm. A longer
arm needs a longer cycle, or the hand jumps too far between two frames. The gate measures all of it (`step`, `kink`, `fps`).

Then `motion/follow.py` makes it soft, for every action of every character, through `puppet_build.character()`: shoulder first, elbow later, hand last;
hair, skirt, strings, ears and tail swing after the body. Do not write that swing into the action by hand. A new character with anything that
hangs (hair, bun, ponytail, skirt, scarf, strings, earrings) needs it listed under `"sway"` in its record, or the gate closes on `phan_mem_lay`: 60
frames a second of a doll glued together still looked stiff to the user. Strand: `at` root, `tip`, `poly` region, `fade`; skirt: `rows` waist to hem. A new
action also goes into `SHOW`, the 12 s take that joins the actions; its joins are where hands change shape, see sheet `10_cho_noi`.
A new hand drawing needs its bones in `character/hands.py` (`BONES`, or `KID_BONES` for cut-out children): without them the fingers cannot travel to
their new place. The gate counts fingers in every frame of the change (`doi_tay_van_dem_duoc_ngon`).

## Limits

People: front view only, no blinking, one mouth. Animals: trunk in side view facing right (mirror the picture to face left), blinking but one
mouth. Birds, fish, very long necks and very heavy animals need a new skeleton in `pet.py`, not just a new record.
