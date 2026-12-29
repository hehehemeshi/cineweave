---
name: art-eval
description: Art guardrail for cineweave/learn characters and shots - measures every frame, has a fresh critic agent look at each region against the standard, and keeps a gate closed until both pass. Use before showing the user any character, motion preview or film still, after every art fix, when adding a character, or when the user says "kiểm mỹ thuật", "đánh giá hình", "guardrail", "eval art", "soi lỗi vẽ".
---

# Art gate

The maker never judges their own drawing. Two independent checks do, and `gate` refuses until both agree:

| Check | Who | What it catches |
|---|---|---|
| Measured | `art_checks.py` through `tools/animation/art_eval.py check` | an adult without shoulders, an arm that bends like a hose, motion that stops and starts or runs below 60 fps, a limb that changes size, a one-frame pop, loose bits, uneven line weight or ink, proportions wrong for the age, sliding feet, cropped figure |
| Judged | the `art-critic` agent (`.claude/agents/art-critic.md`) | every arm walked joint by joint, face, hands, joins, silhouette, whether it reads as the right person or animal, whether it matches the base children |

The standard is one file, `cineweave/learn/memory/art_standard.json`: every rule says which verdict of the user it comes from.

## Run it

From the repository root, with `.venv/bin/python`:

1. `tools/animation/art_eval.py check <id>`: measures every frame and writes the ten review sheets (one to three minutes, uses all cores, so one
   character at a time). Limb thickness, reach and hand size are measured on people only; for an animal these rules are left out, so only
   the critic guards its legs. `measure` and `sheets` do the halves alone. Open the sheets yourself first.
2. Fix every line marked `CHẶN` before calling the critic; its time is worth more than the machine's.
3. Start a **new** `art-critic` agent (if this session does not list that type, a general-purpose agent told to follow
   `.claude/agents/art-critic.md`). Prompt: the folder, the type (`loai` in the record), the path for its JSON, a scratch folder. Nothing about what
   changed, what was wrong before, or how you feel about it. Never re-use the critic of an earlier round.
4. `tools/animation/art_eval.py record <id> <report.json>`, then `tools/animation/art_eval.py gate <id>`.
5. Gate closed: fix the listed faults, go back to 1. The report is tied to a fingerprint of the parts and the engine, so any change
   closes the gate again. If three rounds do not open it, tell the user what still fails instead of sending it as finished.
6. Gate open: send it, and say in the message what the critic still lists as noticeable or minor.

An open gate means "worth the user's time". Only the user approves.

## Learn from the verdict

When the user answers, run `tools/animation/art_eval.py verdict <id> dat|chua_dat "<their words>"` and fill in `aspect` (the regions
the words are about). Then `tools/animation/art_eval.py calibrate` re-measures every judged version and shows where the machine
disagrees with the user:

- user rejected, machine passed: if the fault can be measured, add a rule to `art_standard.json` with their words as `why`; if not,
  add it to "Faults this user has rejected before" in the agent file.
- user approved, machine blocked: the limit is too tight; loosen it to fit the approved version.

Every rule carries a `region`, and `calibrate` compares a verdict only with the rules of the regions in its `aspect`: "Tay đạt" says nothing about
frame rate. A gate that was open when the user rejected something is a fault of the gate. Fix it first, prove with `calibrate` that the
rejected version is now blocked, and only then redraw. (The father and mother of 2026-12-29: gate open, user "Tay ông bố bà mẹ bị tật à".)

Never loosen a limit to let your own new drawing through.

## For film shots

`measure` works on characters. For a rendered shot, give the critic the stills as single images plus the reference sheet
`cineweave/learn/cache/refs/` (git-ignored) and use the same report; the gate command does not cover shots yet.
