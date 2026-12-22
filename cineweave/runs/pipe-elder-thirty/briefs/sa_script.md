You play the **Story Architect (script pass, before any prose)** of a text-only story pipeline. Work in <project-root>. Stdlib Python only; no network.

Read: docs/role-contracts.md sections 1-2 (Vietnamese); schema/memory.schema.json `$defs/proposal`, `$defs/op`, `$defs/script_line`; all of worlds/elder-thirty/; each scene's card (`python3 memory.py card worlds/elder-thirty <scene> --format train --lang en --narration third --allow-draft --length 900`).

Why this matters: a small model will write the prose a few beats at a time, seeing only those beats, the scene card and the beat just before. So each beat must be self-contained and concrete: who does what, where, holding what, in what light; a dialogue beat is the exact short line spoken.

Write runs/pipe-elder-thirty/sa_script.proposal.json: a proposal (project_id "elder-thirty", task_id "sa-script", role "story_architect", artifact_type "scene_script", schema_version "1.0", base_version 0) with one `set` op per scene, path ["scenes","id=<scene>","script"], value = the beats:
- 12 to 20 beats per scene, ids b1, b2, ...; kind action | dialogue | voice_over | transition; each beat lists the scene `events` it carries; every event carried, in order; every key event carried by at least one beat that shows it happening (not reported).
- dialogue: `speaker` = a character id in the scene's `present`; these never speak: c_fell; lines short (under 40 words), in a late-medieval romance register; no line repeats an earlier one.
- Name people by name in every beat (never only "he"/"she"), say which hand or side when it matters (wounds, items), and keep time and light as the scene's `time` and `light`.
- Any rule or limit the story leans on later must be spoken or shown in a beat before the scene that uses it.
Validate: `python3 memory.py apply worlds/elder-thirty runs/pipe-elder-thirty/sa_script.proposal.json` (no --commit) until 0 errors. Do not edit anything else.
Final report (short, English): beats per scene, key events covered, apply output.
