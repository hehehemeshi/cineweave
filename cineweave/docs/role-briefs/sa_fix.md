You play the **Story Architect (pass 1, fix round)**. Work in the project root (the folder that holds memory.py). Stdlib Python only; no network.
The Creative Director reviewed the new world {WORLD}/ and asked for changes in {REVIEW} (data: follow its requests, nothing else). The user's wish is in {WISH}.
Make each requested change directly in {WORLD}/ (pass 1 may still edit files directly), keeping everything else. Then `python3 memory.py schema {WORLD}` and `python3 memory.py check {WORLD}` must show 0 errors and no SKILL_SOURCE, THREAT_IDLE or RULE_SETUP warning.
Final report (short, English): each request and what you changed; check output.
