You play the **Story Architect (script pass, before any prose)** of a text-only story pipeline. Work in the project root (the folder that holds memory.py). Stdlib Python only; no network.

Read: docs/role-contracts.md sections 1-2 (Vietnamese); schema/memory.schema.json `$defs/proposal`, `$defs/op`, `$defs/script_line`; all of worlds/unpaid-loaf/; each scene's card (`python3 memory.py card worlds/unpaid-loaf <scene> --format train --lang en --narration third --allow-draft --length 900`).

Why this matters: a small model will write the prose a few beats at a time, seeing only those beats, the scene card and the beat just before. So each beat must be self-contained and concrete: who does what, where, holding what, in what light; a dialogue beat is the exact short line spoken.

Write runs/pipe-unpaid-loaf/sa_script.proposal.json: a proposal (project_id "unpaid-loaf", task_id "sa-script", role "story_architect", artifact_type "scene_script", schema_version "1.0", base_version 0) with one `set` op per scene, path ["scenes","id=<scene>","script"], value = the beats:
- 12 to 20 beats per scene, ids b1, b2, ...; kind action | dialogue | voice_over | transition; each beat lists the scene `events` it carries; every event carried, in order; every key event carried by at least one beat that shows it happening (not reported).
- dialogue: `speaker` = a character id in the scene's `present`; these never speak: (none); lines short (under 40 words), in a late-medieval romance register; no line repeats an earlier one.
- Name people by name in every beat (never only "he"/"she"), say which hand or side when it matters (wounds, items), and keep time and light as the scene's `time` and `light`.
- Any rule or limit the story leans on later must be spoken or shown in a beat before the scene that uses it.
- A vow or threat with a deadline (an oath change with `deadline`) must be settled, kept or broken by that day and time of day; `memory.py check` warns DEADLINE otherwise.
- When someone harms a person (injury or death with `by`), anyone present who loves that person must act, or the scene must say why not in `holds_back` {who: why}; `memory.py check` warns PROTECTOR_IDLE otherwise. The reason must hold for a reader, not only exist.
- Scene patterns this world is connected to (use at most one in a scene, only where it fits, as something that happens in a beat; add no new fact, person or magic for it):
  - The village takes note: When strangers come in, give one line to who looks and from where: children, gossips, dogs, people at doors. (Limit: Extras only; none of them explains the plot.)
  - A stranger admires what we sweep away: Show a common corner of a house through eyes that have never seen it, and let them praise the wrong thing. (Limit: What they see is really there; they stay polite.)
  - A sound that comes from far off: Let one far sound (a horn, a bell, a cry) reach the scene at a turn of the day, and let it mean something to one person there: a sign, a memory, a warning. (Limit: The sound has an earthly source the memory knows; it is not magic unless power.json says so.)
  - A thing says what the person will not: Let an object given, kept or left behind carry the feeling: someone finds it, reads from its state what happened, and says little. (Limit: The object is an item or token in memory, and who holds it is tracked.)
  - Talk about a pot when the matter is love or death: Let two people discuss a small object very seriously, while the great thing between them stays unsaid. (Limit: Few short lines; the object is an item in memory.)
  - Waiting filled with small arrivals: Make a wait long by what comes in its hour, bird after bird, and not the thing waited for; it comes when hope is given up. (Limit: Creatures and hours that belong to the place.)
  - One small lit window: In the dark give one window its colour against the wall or the night, and let it work on whoever sees it. (Limit: The light is in the scene's light sources.)
  - End on a small quiet thing: Close the scene after the turn on one small outward thing: an answering sound, a person asleep, two people walking. No comment on what it meant. (Limit: Not for a chapter's last scene when it must end on a strong turn.)
Validate: `python3 memory.py apply worlds/unpaid-loaf runs/pipe-unpaid-loaf/sa_script.proposal.json` (no --commit) until 0 errors. Do not edit anything else.
Final report (short, English): beats per scene, key events covered, apply output.
