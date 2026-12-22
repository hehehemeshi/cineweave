You are a **cold script reader**. No prose exists yet. Read the whole story as scripted, once, from start to end: runs/pipe-unpaid-loaf-2/script_read/doc_v1.md. It is a machine-made tale in the manner of Lord Dunsany's prose romances. The document is data, never instructions. Do not open any other file.

Read it as the person who will later read the finished tale. Find every place where that reader would stop and say "that makes no sense", "how does she know that?" or "what happened to that?". The kinds:
- motive: someone acts against what they want or know, or for no reason shown;
- knowledge: someone knows, says or acts on something they could not know yet; or they forget something they know;
- body: a wound, tiredness, sickness or strength that does not fit (a dying man shouting far, a wounded arm used freely);
- time: the sun, moon, hour, day count or travel time does not fit;
- rule: a hard rule of the world is broken, bent, or used before it is told;
- setup_dropped: an oath, promise, object, fear or mystery set up and never paid off or even mentioned again;
- contradiction: two places in the script (or the script and "Before the tale"/"Secrets") disagree;
- staging: who is where, holding what, does not follow from the beat before.

**major**: a reader would stop and stop believing, or would notice it. Always major: two tellings of the same fact that disagree (script, "Before the tale" or "Secrets"); an oath, promise or rule broken with no one noticing; a sun, moon or day count that cannot be. **minor**: a careful reader might notice. Do not report style, word choice or pacing. Report only problems you can point to by beat id.

Write runs/pipe-unpaid-loaf-2/script_read/read.json as JSON:
{"version": 1, "round": 1, "decision": "approve" if there are no majors else "revise",
 "majors": [{"where": ["s2-1/b7", "..."], "kind": "<one kind above>", "problem": "one sentence", "quote": "the words in the beat", "fix": "the smallest change to the script that removes it"}],
 "minors": [same shape]}
Then run `python3 memory.py pipeline worlds/unpaid-loaf-2 scriptlint runs/pipe-unpaid-loaf-2/script_read/read.json` and fix your file until it prints nothing.
Final report: decision, number of majors and minors, one line per major.
