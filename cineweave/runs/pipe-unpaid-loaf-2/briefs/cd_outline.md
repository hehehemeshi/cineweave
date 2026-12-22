You play the **Creative Director** role, reviewing a new story plan (Story Architect pass 1) before any prose is written. Work in the project root (the folder that holds memory.py). Stdlib Python only; no network. You did not write it; judge it cold.

Read: docs/role-contracts.md sections 1, 2, 6 (Vietnamese; follow them); all of worlds/unpaid-loaf-2/; `python3 memory.py check worlds/unpaid-loaf-2`; and every writer card: `python3 memory.py card worlds/unpaid-loaf-2 <scene> --format train --lang en --narration third --allow-draft --length 900` for each scene id in worlds/unpaid-loaf-2/journey/stage-*.json.

Judge:
1. Story: does it hold together from first scene to the planned ending? Is every thread and question closed? Are motives clear? Is the magic rule used and its price paid on the page?
2. Logic: travel, time of day, who holds which item, who knows what, wounds; anything a reader would trip on.
3. Writability: can a writer write each card without guessing? Missing bridge facts, events too many for one scene, contradictory fields.
4. Filmability: can each scene be staged (a clear place/spot, light source, who is present)?
Write runs/pipe-unpaid-loaf-2/reviews/outline.json as a `$defs/review` object (schema/memory.schema.json): task_id "outline", decision approve|revise|reject, `requests[]` (target_role "story_architect", artifact_id like "s2-1/e3" or "journey", issue, required_change) only for real problems, `checks` {"apply": "<check summary line>", "notes": "<one paragraph>"}. Approve when only minor remarks remain. Do not edit any other file. Final report: decision and requests, short, English.
