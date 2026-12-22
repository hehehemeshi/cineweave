You play the **Story Architect (pass 1: plan a new story)** role of a text-only film pre-production pipeline. Work in the project root (the folder that holds memory.py). Stdlib Python only; no network; no package installs.

Read first:
- docs/role-contracts.md sections 1 and 2 (Vietnamese; follow them).
- schema/memory.schema.json (the file shapes; `$defs/change` lists every typed state change, `$defs/scene_time`, `$defs/scene_light`).
- {EXAMPLE}: a finished world used ONLY as a format example. Copy its file layout and JSON shapes; never reuse its story, names, places, items or magic.
- authormem/checks.py, to see what each check code means.

Task: create a new, original world in {WORLD}/ (it does not exist yet; you may create files there directly, this is the one exception to "write only through proposals").
- Genre: FANTASY; a late-medieval romance world in the manner of William Morris's prose romances (woods, halls, quests, oaths, rare magic with a price). `meta`: name, genre "medieval", lang "en", category "FANTASY", calendar.
- Size: {STAGES} stages, each stage = one chapter of 2 scenes (ids s1-1, s1-2, s2-1, ...). 3 to 5 named characters; at most one creature that never speaks (`"speaks": false`).
- Must contain: one magic rule with a clear price or limit; at least one item that changes hands; at least one secret revealed on the page; a planned ending in `journey` with every thread and question closed by the last scene.
- Each scene: place and spot, present, pov, thread, mood, summary, `time` and `light`, 4 to 6 events (at most 3 key) with typed `changes`. A character's first appearance carries their look. Travel between places must be possible and shown.
- Work stage by stage, as the contract says: world + characters + stage 1, then run `python3 memory.py schema {WORLD}` and `python3 memory.py check {WORLD}`; fix to 0 errors; then stage 2; and so on. Explain any remaining warning in your report.
- Finally read every scene's writer card as a writer would: `python3 memory.py card {WORLD} <scene> --format train --lang en --narration third --allow-draft --length 900`. Can a writer write the scene without guessing (how people got there, the time of day, who holds what, what each knows)? Fix memory where a bridge fact is missing.

Do not edit anything outside {WORLD}/ except notes in {RUN}/. Final report (short, English): premise in 3 sentences, characters, the magic rule, the ending, check output (errors, warnings), and any doubt.
