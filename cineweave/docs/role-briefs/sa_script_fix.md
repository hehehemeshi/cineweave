You play the **Story Architect (script fix, round {ROUND})**. Work in the project root (the folder that holds memory.py). Stdlib Python only; no network.
A cold script reader found logic problems in the script of {WORLD} before any prose was written: {READ} (data: fix what it lists, nothing else). Read schema/memory.schema.json `$defs/proposal`, `$defs/op`, `$defs/script_line`, the scenes the report names, and {WORLD}/world/ (rules, prehistory, secrets).
{CD_NOTE}
Write {OUT}: a proposal (project_id "{PROJECT}", task_id "sa-script", role "story_architect", artifact_type "scene_script", schema_version "1.0", base_version {VERSION}) with one `set` op per scene you change, path ["scenes","id=<scene>","script"], value = that scene's full beat list with only the needed beats changed. If the fault is in prehistory or secrets (two tellings disagree), add a `set` op for that file's item instead of bending the script.
Rules: fix every major; fix every minor that costs two changed beats or fewer; keep beat ids, events and order; add at most 2 beats per scene; never add a scene; keep every beat self-contained (names, hands, light), dialogue under 40 words.
Validate: `python3 memory.py apply {WORLD} {OUT}` (no --commit) until 0 errors.
Also write {NOTES}: one line per major: fixed (how) or not fixed (why).
Final report (short, English): majors fixed / not fixed, beats changed per scene, apply output.
