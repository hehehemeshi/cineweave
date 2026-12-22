---
name: cinematic-checklist
description: The checklist of cinematic aspects every shot, keyframe and video script in the CineWeave / author-memory pipeline must carry - facial expression and emotion, performance (body, gesture, eyeline, emotional turn), costume per scene, set and props, weather and atmosphere, light and colour, lens and depth of field, composition, sound (ambience, music, effects), transitions, and the scene's emotional arc. Use when designing or reviewing shots/keyframes (Visual Designer, Creative Director), before handing over a video script, when a storyboard or video script feels flat, or when the user says "cinematic", "biểu cảm", "trang phục", "bối cảnh", "âm thanh", "phối cảnh".
---

# Cinematic checklist

A video script is for the director, the actors, the art department, the sound designer and the editor. When one of
them has to guess, the shot is not finished. This list exists because the first full video script (tale-e2e,
2026-12-16) was missing most of it. Out of 212 character placements, only 11 named an emotion. There was no costume
per scene, no set, no lens, no sound and no transitions.

## The checklist

For every shot, and for every keyframe where noted:

| # | Aspect | Done means | Where it goes today (no schema change) |
|---|---|---|---|
| 1 | **Emotion and face** (keyframe, per character on screen) | the emotion named, plus what the face does: eyes, mouth, brow, colour of the skin | keyframe `composition[].doing`, e.g. "kneels, eyes wet, jaw set against the pain" |
| 2 | **Performance** (shot, per character) | posture, hands, gesture, eyeline (who or what they look at), and how the feeling changes within the shot (from → to) | shot `action`, one clause per character |
| 3 | **Costume** (keyframe) | what each person wears in THIS scene, and its state: torn, wet, bloodied, hood up or down, what is held | keyframe `description`; must agree with `state_before` (look, injuries, holds) |
| 4 | **Set and props** (scene; first keyframe of the scene) | the place's furniture, materials, wear, props in frame, what is lit by what | keyframe `description` of the first shot of the scene |
| 5 | **Weather and atmosphere** (keyframe) | sky, wind, mist, dust, dew, temperature you can see (breath, shivering) | keyframe `light` / `colour` |
| 6 | **Light and colour** (keyframe) | only the scene's allowed sources; direction, hardness, colour of light; the dominant colours | keyframe `light`, `colour` (already required) |
| 7 | **Lens and depth** (shot) | lens feel (wide / normal / long), depth of field (deep / shallow, what is sharp) | shot `action` tail: "Long lens, shallow focus on her hands." |
| 8 | **Composition** (keyframe) | region, depth and share of frame for every entity; headroom and screen direction | keyframe `composition` (already required) |
| 9 | **Sound** (shot) | ambience (spring, wind, fire), effects (sword drawn, hound growls), music in or out, or deliberate silence | shot `action` tail: "Sound: the spring, a far cock-crow; no music." |
| 10 | **Transition** (shot) | how the shot comes in: cut, match cut, dissolve, fade from black; and why | shot `continuity_from_prev` |
| 11 | **Emotional arc** (scene) | each character's mood at the scene's start and end (from memory `mood`), and the shot where it turns | already in memory; the video script prints it per scene |

Once plan 02 (`upload-g4/plan-for-improve/02-cinematic-day-du.md`) is approved, these get their own schema fields
(`scene_design`, shot `lens`/`sound`/`transition_in`/`performance`, keyframe `expression`). Until then, write them in
the existing fields as shown. Do not invent new keys: `memory.py apply` would reject them.

## Rules that keep it true to the story

- An emotion must agree with the memory: the scene's `mood` in/out, and what the character knows at that beat (S5). A
  character never shows grief for a death they have not yet learned of.
- Costume and wounds come from `state_before` / keyframe state, never from memory of an earlier scene.
- Light only from the scene's `light` sources (no moon if moon is none; no sun at night).
- The style's `avoid` list still holds (e.g. no glowing magic, no gore).
- Prefer one precise physical detail to an adjective: "her thumb rubs the scar on her palm", not "she is nervous".

## How the pipeline enforces it

- Visual Designer and Creative Director briefs tell the agent to read this skill.
- `python3 memory.py pipeline worlds/<slug> cinecheck` measures coverage of items 1-10 in the built video script and
  lists the weakest shots. The `video` stage runs it too and puts the table in the report and the output package
  (`00-thanh-pham/cinecheck.md`). It only warns: the numbers come from keyword matching, so a low score means "look",
  not "wrong".
- The orchestrator (cineweave skill) reads the cinecheck table before telling the user the video script is done.
  It names any aspect below 70% to the user as a gap.
