"""Hard rules checked by code (2026-12-17).

A hard rule in world/rules.json has free text, printed on every card. It may also carry `check`: a list of
small, genre-free tests the code runs while replaying the journey. A rule whose text says more than its tests
can say keeps a `note` saying which part is not checked.

Kinds (each item is {"kind": ..., ...}):
  skill_users   {skill, who?: [ids], faction?, house?, gender?, max_age?, max_users?}
                only these people may use the skill (every condition given must hold); max_age is the
                user's age on the scene's day (age_at_start + days since start / days_per_year); max_users
                caps how many different people use it over the whole tale.
  skill_limit   {skill, times, per_days, per?: "world" | "user"}
                at most `times` uses in any `per_days` days, counted over everyone (default) or per user.
  use_brings    {skill, change, on?: "user" | "any"}
                every scene in which the skill is used must also carry a change of that type
                (injury, cost_paid, look...) on the user (default) or on anyone.
  no_revival    {}
                a dead character never changes back to another status.
  no_skill_with {field}
                no skill in the world may set this field (e.g. "magic" in a world without magic).
  forbid_change {change, match?: {field: value}}
                no event may carry a change of this type whose fields equal `match`.

Errors use the code HARD_RULE and name the rule id. A rule without `check` gives the warning
HARD_RULE_UNCHECKED, so the gap stays visible. `"check": []` with a `note` declares that code cannot check
the rule (memory has no field for it); it gives no warning.
"""
KINDS = {"skill_users", "skill_limit", "use_brings", "no_revival", "no_skill_with", "forbid_change"}
NEEDS_SKILL = {"skill_users", "skill_limit", "use_brings"}


def rules(world):
    return world.get("canon", {}).get("hard_rules", [])


def _changes(sc):
    return [c for ev in sc.get("events", []) for c in ev.get("changes", [])]


def _age(world, ch, day):
    if ch.get("age_at_start") is None:
        return None
    start = world["journey"].get("start_day", 0)
    per_year = world.get("canon", {}).get("meta", {}).get("calendar", {}).get("days_per_year") or 360
    return ch["age_at_start"] + (day - start) / per_year


def static_checks(world, ix, err, warn):
    """Shape of each check, references, and the checks that need no replay."""
    for r in rules(world):
        rid = r.get("id", "?")
        checks = r.get("check")
        if checks is None:
            warn("HARD_RULE_UNCHECKED", rid, f"luật cứng chưa có phép kiểm bằng code: {r.get('text', '')[:80]}")
            continue
        if checks == []:            # declared: code cannot check it; the note says why
            if not r.get("note"):
                err("HARD_RULE", rid, "check rỗng phải có note nói vì sao code không kiểm được")
            continue
        if not isinstance(checks, list):
            err("HARD_RULE", rid, "check phải là một danh sách")
            continue
        for c in checks:
            k = c.get("kind")
            if k not in KINDS:
                err("HARD_RULE", rid, f"kiểu kiểm không có: {k} ({', '.join(sorted(KINDS))})")
                continue
            if k in NEEDS_SKILL and c.get("skill") not in ix["skills"]:
                err("HARD_RULE", rid, f"không có kỹ năng {c.get('skill')}")
            if k == "skill_limit" and not (isinstance(c.get("times"), int) and c["times"] > 0
                                           and isinstance(c.get("per_days"), (int, float)) and c["per_days"] > 0):
                err("HARD_RULE", rid, "skill_limit cần times và per_days lớn hơn 0")
            if k == "skill_users":
                for cid in c.get("who", []):
                    if cid not in ix["chars"]:
                        err("HARD_RULE", rid, f"không có nhân vật {cid}")
                if c.get("faction") and c["faction"] not in ix["factions"]:
                    err("HARD_RULE", rid, f"không có thế lực {c['faction']}")
            if k == "use_brings" and not c.get("change"):
                err("HARD_RULE", rid, "use_brings cần change")
            if k == "forbid_change" and not c.get("change"):
                err("HARD_RULE", rid, "forbid_change cần change")
            if k == "no_skill_with":
                for s in ix["skills"].values():
                    if s.get(c.get("field")):
                        err("HARD_RULE", s["id"], f"phạm luật {rid}: kỹ năng có {c['field']} ({r.get('text', '')[:60]})")


def replay_checker(world, ix, err_at):
    """Return hook(sc, st) to call on entering each scene (before its changes apply)."""
    live = [(r, c) for r in rules(world) if isinstance(r.get("check"), list)
            for c in r["check"] if c.get("kind") in KINDS]
    if not live:
        return lambda sc, st: None
    uses = {}          # (rule id, i, key) -> [days]
    users = {}         # (rule id, i) -> set of people
    dead = set()

    def hook(sc, st):
        w, day = sc["id"], st["day"]
        for i, (r, c) in enumerate(live):
            rid, k, say = r["id"], c["kind"], r.get("text", "")[:70]
            bad = lambda msg: err_at(w, f"phạm luật {rid} ({say}): {msg}")
            used = [u for u in sc.get("uses_skills", []) if u["skill"] == c.get("skill")]
            if k == "skill_users":
                for u in used:
                    ch = ix["chars"].get(u["who"], {})
                    if c.get("who") and u["who"] not in c["who"]:
                        bad(f"{u['who']} không được dùng {c['skill']}")
                    if c.get("faction") and ch.get("faction") != c["faction"]:
                        bad(f"{u['who']} không thuộc {c['faction']}")
                    if c.get("house") and ch.get("house") != c["house"]:
                        bad(f"{u['who']} không thuộc dòng {c['house']}")
                    if c.get("gender") and ch.get("gender") != c["gender"]:
                        bad(f"{u['who']} không phải {c['gender']}")
                    age = _age(world, ch, day)
                    if c.get("max_age") is not None and age is not None and age >= c["max_age"]:
                        bad(f"{u['who']} đã {int(age)} tuổi, luật đòi dưới {c['max_age']}")
                    users.setdefault((rid, i), set()).add(u["who"])
                if c.get("max_users") and len(users.get((rid, i), ())) > c["max_users"]:
                    bad(f"{len(users[(rid, i)])} người dùng {c['skill']}, tối đa {c['max_users']}")
            elif k == "skill_limit":
                for u in used:
                    key = (rid, i, u["who"] if c.get("per") == "user" else "*")
                    recent = [d for d in uses.get(key, []) if day - d < c["per_days"]]
                    if len(recent) + 1 > c["times"]:
                        last = max(recent)
                        bad(f"{c['skill']} dùng lại sau {day - last} ngày; tối đa {c['times']} lần trong {c['per_days']} ngày")
                    uses.setdefault(key, []).append(day)
            elif k == "use_brings":
                chg = [x for x in _changes(sc) if x.get("type") == c["change"]]
                for u in used:
                    if c.get("on", "user") == "user":
                        ok = any(x.get("who") == u["who"] for x in chg)
                    else:
                        ok = bool(chg)
                    if not ok:
                        bad(f"{u['who']} dùng {c['skill']} mà cảnh không có thay đổi {c['change']}"
                            + (" trên người dùng" if c.get("on", "user") == "user" else ""))
            elif k == "no_revival":
                for x in _changes(sc):
                    if x.get("type") == "status":
                        if x["who"] in dead and x.get("to") != "dead":
                            bad(f"{x['who']} đã chết mà được đổi thành '{x.get('to')}'")
                for cid in sc.get("present", []):
                    if cid in dead:
                        bad(f"{cid} đã chết mà còn có mặt")
            elif k == "forbid_change":
                for x in _changes(sc):
                    if x.get("type") == c["change"] and all(x.get(f) == v for f, v in c.get("match", {}).items()):
                        bad(f"có thay đổi bị cấm: {x}")
        # deaths take effect after the scene
        for x in _changes(sc):
            if x.get("type") == "status" and x.get("to") == "dead":
                dead.add(x["who"])

    return hook


def coverage(world):
    """Rows (id, text, kinds, note) for a report of which rules code checks."""
    return [(r.get("id"), r.get("text", ""), [c.get("kind") for c in r.get("check", []) or []], r.get("note", ""))
            for r in rules(world)]
