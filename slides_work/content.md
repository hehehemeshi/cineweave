# CineWeave — Final Slide Deck Content (English)

Conventions: **R** = `cineweave/runs/pipe-elder-thirty/` · **O** = `outputs/the-thirtieth-morning/` · **W** = `cineweave/worlds/elder-thirty/`. All paths are relative to `/home/hello/project/master/MLOPS_assignment2/`. All numbers below were read from the cited file (or recomputed from it) on 2026-12-19.

---

## 1. Title

**CineWeave – A Modular Multi-Role AI Filmmaking Framework**
*One Flow. Four Specialized Roles. Multiple Cinematic Domains.*
Group 2 · DDM501.22

- From one story wish → a checked short tale → storyboard → narrated video script → AI-video production pack
- 4 core roles: Story Architect · Creative Director · Writer · Visual Designer
- Canon memory + review gate: nothing is written to the story world without approval
- Sample run: *"The Thirtieth Morning"* (3 chapters, 8 scenes, 82 shots, ~20 min)

**KEY NUMBERS**
| Value | Source |
|---|---|
| 35 pipeline stages | `cineweave/docs/QUY-TRINH.md` |
| 82 shots / 1,225.0 s video script | `R/video/video.json` |
| 2,486,907 Claude tokens for the whole video-scope run | `R/spend.jsonl` |

**Speaker notes:** CineWeave turns a short story wish into a full pre-production package for an AI-generated film. One orchestrated flow coordinates four specialized roles over a shared, versioned "canon memory". We'll walk through the problem, our custom orchestration loop, the agents and tools, and then the measured results and evaluations of a complete sample run.

---

## 2. Team & Responsibilities *(split inferred — TO CONFIRM with the team)*

| Member | Proposed ownership |
|---|---|
| Thái Nguyễn Minh Siêu | Orchestration & canon memory: `pipeline.py` stage machine, `canon.py` propose→review→commit gate, Story Architect / Creative Director briefs |
| Trần Hoàng Phước Nguyên | Writer: Qwen3-14B + LoRA v5-unit (SFT data, Colab training & inference notebooks), picker/stitcher flow |
| Nguyễn Thanh Hoàng | Visual pipeline: Visual Designer, storyboard + `sbcheck`, cinematic layer + `cinecheck`, voice-over, video script & production pack |
| Nguyễn Tấn Huy | Evaluation & monitoring: code checks (schema/logic/hard rules), cold readers, blind A/B comparator, HTML report, Langfuse integration |

- One shared repo, one pipeline, four role owners — mirrors the "four specialized roles" tagline
- **To confirm:** swap names/areas to match who actually built what

**KEY NUMBERS**
| Value | Source |
|---|---|
| 28 role briefs in `docs/role-briefs/` | `cineweave/docs/role-briefs/` (directory listing) |
| 21 test files / 247 unit tests | `cineweave/tests/`; `python3 -m unittest discover -s tests` (run 2026-12-19, Linux: OK) |

**Speaker notes:** Each member owns one layer of the pipeline, matching the four core roles. (This split is a proposal; adjust before presenting.) Everyone contributed to the end-to-end sample run that we report later.

---

## 3. Problem Description

**Title:** *LLMs can write a scene — but not a consistent film*

- Single-prompt LLM stories drift: names, timelines, wounds, oaths and rules contradict each other across chapters
- Film pre-production needs far more structure than prose: shots, camera, lighting, continuity, voice-over, timing
- A single model is both author and judge → no independent quality gate, errors surface only at the end
- Style-specific writing (e.g. William Morris late-medieval romance) is hard to get from a general model
- MLOps gap: no reproducible run state, no cost ledger, no measured quality per stage

**Target users:** small creative teams / students producing AI short films who need a checked script + shot list + prompts, not just text.

**KEY NUMBERS** (what "consistency" must cover in the sample world)
| Value | Source |
|---|---|
| 4 hard world rules (h1–h4), checked by code | `W/world/rules.json` (`hard_rules`) |
| 59 distinct check codes in the logic checker (TRAVEL, USE_LIMIT, DEADLINE, PROTECTOR_IDLE …) | `cineweave/authormem/checks.py` |
| 8 scenes · 50 writer units · 97 storyboard panels to keep consistent | `R/units.json`, `R/storyboard.json` |

**Speaker notes:** The core problem is consistency at scale: a 20-minute film has dozens of scenes and close to a hundred panels, and any LLM drifts over that length. Our approach treats the story world as a database with rules, and every role must pass gates before its output becomes canon.

---

## 4. Solutions — Overview & Architecture

**Title:** *Canon memory + stage machine + specialized roles + gates*

- **Canon memory** (`worlds/<w>/`): world, characters, journey, beat scripts, shots, keyframes, cinematic layer — versioned JSON + JSON Schema
- **Orchestrator** (`memory.py pipeline … run`): 35-stage state machine; runs code stages, stops at agent/GPU stages with a brief
- **Roles**: Claude agents (SA, CD, VD, picker, stitcher, readers) + **Qwen3-14B + LoRA v5-unit** writer on Colab
- **Gates**: proposal → dry-run on temp copy → schema + logic check → CD approve (matching task_id) → commit
- **Outputs**: tale, storyboard, video script, Kling/Seedance prompts, edit list (CSV), HTML experiment report
- Python stdlib only — no pip dependencies for the core

**Architecture (for diagram)**
```mermaid
flowchart LR
    U["User wish"] --> O["Orchestrator<br/>Claude Code + memory.py pipeline"]
    O --> SA["Story Architect"]
    SA -->|proposal| G["Gate: schema + logic<br/>(canon.apply on temp copy)"]
    G --> CD["Creative Director"]
    CD -->|revise ≤2| SA
    CD -->|approve| M[("Canon memory<br/>versioned")]
    M --> W["Writer: Qwen3-14B + LoRA<br/>(Colab GPU)"]
    W --> E["Picker + Stitcher"]
    E --> R["Cold readers + blind A/B"]
    M --> VD["Visual Designer"]
    VD --> CD
    M --> P["Storyboard → cinematic → voice-over<br/>→ video script → production pack"]
```

**KEY NUMBERS**
| Value | Source |
|---|---|
| 35 stages (17 Claude-agent, 2 GPU, 16 code) | `cineweave/docs/QUY-TRINH.md` |
| 3 quality gates: review gate, code checks, cold readers | `cineweave/docs/QUY-TRINH.md` ("Ba cổng kiểm soát chất lượng") |
| 9 canon commits in the sample run (3 story + 3 storyboard + 3 cinematic) | `W/.history/log.jsonl` |
| 3 scopes: `prose`, `storyboard`, `video` | `cineweave/README.md` |

**Speaker notes:** The heart of the solution is a versioned canon memory that every role reads from and writes to only through proposals. A deterministic Python orchestrator decides the next stage, runs code steps itself and hands briefs to agents or GPU jobs to the user. Quality is enforced by three layered gates rather than trusting any single model.

---

## 5. Orchestration Loop *(custom — not ReAct)*

**Title:** *Stage machine + Propose → Check → Review → Commit*

- **Not ReAct:** no free-form Thought→Action→Observation loop inside one agent; control flow lives in code, not in the LLM
- **Step 1 – Decide (code):** `stages()` recomputes every stage's `done` flag from artifacts on disk + memory version; first not-done stage is next
- **Step 2 – Act:** `auto` stage → Python runs it; `agent` stage → print brief, fresh Claude agent runs it; `gpu` stage → user runs Colab notebook
- **Step 3 – Gate:** agent output is a *proposal*; `canon.apply` dry-runs it on a temp copy → schema + logic checks → needs CD `approve` with matching `task_id` → commit, version +1, snapshot in `.history/`
- **Step 4 – Loop/Stop:** CD `revise` → fix brief → re-review (max 2 rounds per artifact, then escalate to user); `plan` gate stops on schema/logic errors; budget check stops when over budget
- Resumable: `pipeline WORLD` status always shows where the run stands

**ReAct vs CineWeave (contrast table)**
| | ReAct | CineWeave loop |
|---|---|---|
| Who decides next step | LLM "Thought" | Code (`stages()` in `pipeline.py`) |
| Action | Tool call chosen by LLM | Stage: code / agent brief / GPU job |
| Observation | Tool output to same LLM | Artifacts on disk + check results + CD review JSON |
| Write authority | Agent writes directly | Only via approved proposal (`canon.apply … commit`) |
| Termination | LLM says "finish" | All stages done / gate fails / ≤2 revise rounds / budget |

**KEY NUMBERS**
| Value | Source |
|---|---|
| Max 2 revise rounds per artifact; `MAX_SCRIPT_FIX = 2` | `cineweave/skills/cineweave/SKILL.md`; `authormem/pipeline.py:150` |
| `run()` iterates up to 30 stages per call | `authormem/pipeline.py` (`for _ in range(30)`) |
| Logic gate codes: SKILL_SOURCE, THREAT_IDLE, RULE_SETUP, DEADLINE, PROTECTOR_IDLE | `authormem/pipeline.py:32` (`LOGIC`) |
| Budget 2,600,000 tokens; 95.65% used | `R/config.json`, `R/spend.jsonl` |

**Speaker notes:** We deliberately did not use ReAct. In ReAct the model decides what to do next; here a deterministic stage machine decides, and LLM agents only produce proposals. A proposal becomes canon only after it passes schema and logic checks on a copy and the Creative Director approves it for that exact task, which makes every change auditable and reversible via rollback.

---

## 6. Agents Description

**Title:** *4 core roles + 6 supporting agents*

| Agent / role | Model | Input | Output | Gate / reviewer |
|---|---|---|---|---|
| **Story Architect (SA)** | Claude (default model) | wish.md, `view story` memory, rules | world/characters/journey; beat-script proposal; fix proposals | schema+check → CD review → commit |
| **Creative Director (CD)** | Claude (default model) | proposal + check results + memory excerpt | review JSON: approve / revise / reject + requests | must not approve while hard check errors remain |
| **Writer** | **Qwen3-14B + LoRA v5-unit** (Colab GPU); fallback Claude Sonnet (`--writer claude`) | scene cards, 3 beats per unit | 8 drafts per unit (`write1_out.jsonl`) | picker + prose_check; never writes memory |
| **Visual Designer (VD)** | Claude Sonnet | `view visual`: script, places/layout, looks, style | shots + keyframes; cinematic layer proposal | sbcheck/cinelint → CD review → commit |
| Picker | Claude Sonnet | candidates per unit | chosen draft, trim, redo flags | collect + check |
| Stitcher (editor) | Claude Sonnet | picked raw prose | seam edits, fact fixes (logged) | rules: ≤1 bridge sentence/seam, raw kept |
| Script reader (cold) | Claude default, fresh | script doc | majors/minors issues | → SA fix → CD review |
| Prose cold readers ×2 | Claude default, fresh | final tale | score /10, voice /5, issues | target ≥ 6.5 |
| Blind comparator | Claude default, fresh | 2 anonymised tales | 7-criterion rubric, winner, tension curve | key hidden in `comparator_key.json` |
| Voice-over picker | Claude Sonnet | numbered clauses | clause IDs (code builds verbatim text) | vocheck |

**KEY NUMBERS** (tokens per role, aggregated from ledger)
| Role group | Tokens | Source |
|---|---|---|
| Story Architect (sa_world + sa_outline_fix + sa_script + sa_script_fix) | 469,048 | `R/spend.jsonl` |
| Creative Director (cd_outline + cd_script + cd_script_fix + cd_vd + cine_cd) | 675,153 | `R/spend.jsonl` |
| Visual Designer (vd + vd_revise + cine_vd + cine_vd_revise) | 656,556 | `R/spend.jsonl` |
| Editors (pick1 166,879 + stitch 98,858) | 265,737 | `R/spend.jsonl` |
| Evaluators (script_reader + reader1 + reader2 + eval_comparator) | 333,313 | `R/spend.jsonl` |
| Voice-over | 87,100 | `R/spend.jsonl` |
| Writer (Qwen on Colab) — 0 Claude tokens, 400 drafts | 400 drafts | `R/write1_out.jsonl` |

**Speaker notes:** The four named roles carry the tagline; six supporting agents handle selection, editing and independent evaluation. Production roles run on Claude Sonnet, judges on the default model as fresh agents that saw nothing else, and the prose itself comes from our fine-tuned Qwen3-14B. The Creative Director is the most expensive role at about 675k tokens, which reflects how much reviewing the system does.

---

## 7. Tool Calling Description

**Title:** *Agents act through a CLI over canon memory*

Tools are shell commands (Python stdlib CLI) the orchestrator and agents invoke from Claude Code — not JSON function-calling schemas.

| Tool (command / module) | Purpose | Example |
|---|---|---|
| `memory.py pipeline W new / run / spend` | Create run; run all auto stages until next agent/GPU stage; log tokens | `python3 memory.py pipeline worlds/elder-thirty run` |
| `memory.py pipeline W` (status) | Show stage checklist, next step, tokens vs budget | prints `[x] plan auto … next: …` |
| `memory.py schema W` | Validate every memory file against `schema/memory.schema.json` | → `0 lỗi schema` (0 errors) |
| `memory.py check W` (`authormem/checks.py`, `hard_rules.py`) | Logic + hard-rule checks over the whole journey | → `0 errors, 2 warnings` (PROTECTOR_IDLE, DEADLINE) |
| `memory.py view W story N / visual <scene>` | Read-only memory view for an agent's context | `view worlds/elder-thirty visual s2-2` |
| `memory.py apply W P --review R --commit` (`authormem/canon.py`) | Dry-run proposal on temp copy; commit only with matching approve | rejects with `REVIEW` / `STALE` / `SCHEMA` errors |
| `memory.py card` (`card.py`) | Build writer scene cards for Qwen | `card --format train` |
| `memory.py storyboard` / `sbcheck` (`sbcheck.py`) | Assemble storyboard; check continuity (screen side, time, speech lines…) | 97 panels, 0 errors, 11 warnings |
| `pipeline W cinelint / cineblanks / cinepatch` (`cine.py`) | Lint / skeleton / merge of the cinematic layer | `cinelint 3 cine_ch3.proposal.json` |
| `pipeline W cinecheck` (`cinecheck.py`) | Coverage of the cinematic checklist per aspect | Acting 77/82 = 94% |
| `pipeline W scriptlint` (`scriptread.py`) | Build script doc for cold reader; lint its review | `script_read/doc_v1.md` |
| `pipeline W voapply / vocheck` | Build verbatim voice-over from clause IDs; verify | 961 VO words |
| `colab/qwen_writer.ipynb` (`qwen_writer.py`) | Qwen3-14B + LoRA v5-unit drafting on GPU ≥15 GB | `write1_in.jsonl` (50) → `write1_out.jsonl` (400) |
| `scripts/beat_rescue.py pack/pick/apply` | Round-3 rescue for units missing a beat | not needed in sample run |
| `pipeline W reporthtml` (`report_html.py`) | Build HTML experiment report (inline SVG) | `08-bao-cao-thuc-nghiem/bao-cao.html` |

**KEY NUMBERS**
| Value | Source |
|---|---|
| 13 top-level CLI sub-commands | `cineweave/authormem/cli.py` (`add_parser`) |
| 11 storyboard check codes | `cineweave/authormem/sbcheck.py` |
| 0 schema errors, 0 check errors, 2 logic warnings (re-run 2026-12-19) | `memory.py schema/check worlds/elder-thirty` |

**Speaker notes:** Instead of giving agents arbitrary write access, every action goes through a small CLI over the canon memory. Read tools (view, schema, check) are free; the only write path is `apply --commit`, which refuses to write without an approving review for the same task. This makes the tools themselves the safety boundary.

---

## 8. Use Case Flows (Sequence Diagrams)

### UC1 — User wish → world + script with CD review loop → memory commit

```mermaid
sequenceDiagram
    actor User
    participant O as Orchestrator (Claude Code + pipeline)
    participant SA as Story Architect
    participant CD as Creative Director
    participant G as Gate (canon.apply + checks)
    participant M as Canon Memory
    User->>O: wish.md + pipeline new --scope video
    O->>SA: brief sa_world.md
    SA->>M: bootstrap world, characters, journey
    O->>CD: brief cd_outline.md
    CD-->>O: outline.r1 = revise (6 requests)
    O->>SA: sa_outline_fix.md → CD approves outline
    O->>SA: brief sa_script.md
    SA-->>O: sa_script.proposal.json
    O->>G: dry-run on temp copy (schema + logic)
    G-->>CD: 0 errors, 0 warnings
    CD-->>O: script.r1 revise (2) → approve
    O->>G: apply --review --commit (task_id match)
    G->>M: commit, version +1, snapshot .history/
    O-->>User: plan gate OK → next: script_read
```

### UC2 — Script → Qwen drafts → pick/stitch → cold readers → storyboard/VD review → video script & production pack

```mermaid
sequenceDiagram
    actor User
    participant O as Orchestrator
    participant Q as Qwen3-14B+LoRA (Colab)
    participant E as Picker + Stitcher
    participant RD as Cold readers + A/B
    participant VD as Visual Designer
    participant CD as Creative Director
    O->>O: pack: 50 units → write1_in.jsonl
    O->>User: GPU stage: run qwen_writer.ipynb
    User->>Q: upload jobs, Run all
    Q-->>O: write1_out.jsonl (400 drafts)
    O->>E: pick1 brief → 0/50 redo (write2 skipped)
    E-->>O: stitch: 4 seam edits, 25 fact fixes
    O->>RD: tale.md → readers 6/10, 6/10; A/B 8 vs 6
    O->>VD: vd brief per chapter (shots + keyframes)
    VD-->>CD: proposals ch1–ch3
    CD-->>VD: round 1 revise (28 requests) → approve
    O->>O: vd_commit → storyboard + sbcheck (97 panels)
    VD-->>CD: cinematic layer → approve (ch3 after 1 revise)
    O->>O: voiceover → video: 82 shots, 1,225 s
    O-->>User: production pack (112 generations) + HTML report
```

**KEY NUMBERS**
| Value | Source |
|---|---|
| Outline: 6 requests r1 → approve; Script: 2 requests r1 → approve | `R/reviews/outline.r1.json`, `outline.json`, `script.r1.json`, `script.json` |
| Script commits v1→v3 (8, 12, 28 ops) | `W/.history/log.jsonl` |
| VD round-1 requests 7 + 10 + 11 = 28 → 0 | `R/reviews/vd_ch{1,2,3}.round1.json` |
| `short2.json` = `{}` → write2 skipped | `R/pick/short2.json`, `R/write2_in.jsonl` (empty) |

**Speaker notes:** UC1 shows how canon is built: the Story Architect proposes, code checks it on a copy, the Creative Director reviews, and only then is memory committed with a new version. UC2 is the production path: Qwen drafts eight versions per unit, Claude picks and stitches with every change logged, independent readers score, and the visual layer goes through the same CD review loop before the video script and production prompts are assembled.

---

## 9. Results — Sample Run *"The Thirtieth Morning"* (2026-12-17)

**Title:** *One full video-scope run, end to end*

| Metric | Value | Source |
|---|---|---|
| Chapters / scenes | 3 / 8 | `R/config.json`; `O/00-thanh-pham/video-script.json` |
| Writer units / Qwen drafts | 50 / 400 (8 per unit) | `R/units.json`; `R/write1_out.jsonl` |
| Drafts ending naturally (EOS) | 349 / 400 = 87.2% | `R/write1_out.jsonl` (`eos`) |
| Units missing / flagged / redone in round 2 | 0 / 0 / 0 | `R/collect.json`; `R/write2_in.jsonl` empty |
| Seams / seam edits / fact fixes / issues left | 42 / 4 / 25 / 8 | `R/collect.json`; `R/stitch.json` |
| Tale length | 6,892 words | `R/prose_check.json` (sum of `words`) |
| Storyboard panels / errors / warnings | 97 / 0 / 11 (ch1 24, ch2 35, ch3 38) | `R/storyboard.json` |
| Beats without a shot | 0 | `R/visual.json` |
| Video script | 82 shots · 1,225.0 s (20 min 25 s) · 961 VO words | `R/video/video.json` |
| Production plan | 112 generations · 22 elements | `O/07-san-xuat/generations.json` |
| Est. Kling 3.0 cost (1 take, 720p) | 7,352 credits (1080p+audio: 14,705) | `O/07-san-xuat/chi-phi.md` |
| Canon commits | 9 (story v3 + 6 visual/cinematic) | `W/.history/log.jsonl` |
| Claude tokens | 2,486,907 / 2,600,000 (95.65%), 40 ledger records, 20 roles | `R/spend.jsonl`; `R/config.json` |
| Logged wall-clock window | 09:33 → 13:40 (≈4 h 07 m of agent completions) | `R/spend.jsonl` (`at`) |

**Chart idea:** horizontal bar of tokens per role (20 bars) or per role-group (CD 675k, VD 657k, SA 469k, Evaluators 333k, Editors 266k, VO 87k).

**Speaker notes:** The sample run produced a complete package: a 6.9k-word tale, 97 storyboard panels, and an 82-shot, 20-minute narrated video script with 112 planned AI-video generations. The fine-tuned writer needed no second round, and the whole run fit inside the 2.6M-token budget at about 96% usage — though the budget had to be raised three times along the way.

---

## 10. Live Evaluations (evaluators, metrics, results)

**Title:** *Code checks + LLM judges at every gate*

| # | Evaluator | Type | Metric | Scale | Result (sample run) | Source |
|---|---|---|---|---|---|---|
| E1 | Schema validator | code | schema errors | count, target 0 | **0** | `memory.py schema` (re-run); `R/plan.json` |
| E2 | Logic / hard-rule checker (h1–h4, 59 codes) | code | errors / warnings | count | **0 errors / 2 warnings** (re-run) | `memory.py check worlds/elder-thirty` |
| E2a | ↳ DEADLINE | code | oath resolved after deadline | flag | **1 hit** — s3-2: deadline day 602 dawn, resolved afternoon | same |
| E2b | ↳ PROTECTOR_IDLE | code | loved one present & idle during harm | flag | **1 hit** — s3-1: Ragnald present while Odric poisons Wulfric | same |
| E3 | Proposal gate (`canon.apply`) | code | commits with matching approve | pass/fail | **9/9 commits** via gate | `W/.history/log.jsonl` |
| E4 | Draft collector | code | missing / flagged units | count / 50 | **0 / 0** | `R/collect.json` |
| E5 | Prose check | code | unknown names, 1st-person, modern words, card leaks | count | 0 unknown, 1 scene 1st-person (s2-2), 5 modern words, 0 leaks | `R/prose_check.json` |
| E6 | Visual gate | code | beats without shot | count | **0** | `R/visual.json` |
| E7 | Storyboard check (`sbcheck`) | code | errors / warnings | count | **0 / 11** (7 SPEECH_NO_LINE, 1 COUNT, 1 OTS_SIDE, 1 TIME_BACK, 1 TIME_IN_SHOT) | `R/storyboard.json` |
| E8 | Cinematic coverage (`cinecheck`) | code | have/of per aspect | %, gap if <70% | **9 aspects 100%, Acting 77/82 = 94%** | `R/video/cinecheck.json` |
| E9 | CD review rounds | LLM judge | decision + #requests per task | approve/revise | 8 tasks; 6 needed 1 revise round, 2 approved first pass; **40 requests** (outline 6, script 2, VD 7+10+11, cine-ch3 4); 0 hit the 2-round cap | `R/reviews/*.json` |
| E10 | Cold script reader | LLM judge | majors / minors | count | Round 1: **4 majors / 4 minors**; Round 2: **2 / 6**; fix reviews: 3 then 2 requests → approve | `R/script_read/read_r1.json`, `read_r2.json`, `review_r*.json` |
| E11 | Prose cold readers ×2 | LLM judge | overall score; voice | /10 (target 6.5); /5 | **6, 6 → mean 6.0** (target not met); voice 3/5, 3/5 | `R/readers/prose1.md`, `prose2.md` |
| E12 | Blind A/B comparator | LLM judge | overall; 7-criterion rubric; winner | /10; 1–5 each | **New 8 vs old 6**, winner = new; wins 6/7 (hook 4–2, stakes 5–4, climaxes 5–3, reversals 5–4, pacing 4–3, payoff 5–4), loses coherence 3–4; climax count 4 vs 2; tension peaks 9, 9, 10 | `R/eval/comparator.json`, `comparator_key.json` |
| E13 | Budget compliance | code | tokens / budget | % | **95.65%** (2,486,907 / 2,600,000) | `R/spend.jsonl`, `R/config.json` |

**Langfuse mapping (for the Monitoring/Live Eval slides):** each row above → one Langfuse *score* (name = evaluator ID, value = metric, comment = source file) attached to the run trace; stages → spans; agent roles → observations with token usage from `spend.jsonl`. *(Screenshots pending: Langfuse v2 compose file exists at `cineweave/observability/docker-compose.yml`; telemetry from the 17/12 run would be historical replay, not live.)*

**Speaker notes:** Evaluation happens at every gate, not only at the end. Cheap deterministic code checks catch format and rule violations, while independent LLM judges — fresh agents that saw nothing else — catch logic and quality problems the code can't, such as the 28 storyboard issues the CD found. The headline: the new tale beat the earlier one 8 to 6 in a blind comparison, but absolute reader scores stayed at 6.0, below our 6.5 target.

---

## 11. Limitations (honest)

1. **Quality target missed:** prose readers 6 / 6 (mean 6.0) < 6.5 target; shared complaints: Hulmar–Wynna backstory contradictions, Ragnald watching his son drink poison, dawn deadline vs afternoon healing. *(R/readers/, R/report_notes.json)*
2. **Weak judge statistics:** A/B result from a single comparator agent, one order, no human raters, no confidence interval; tales differ in both plot and pipeline, and the "blind" judge can guess which is the sequel. *(R/report_notes.json `limits`)*
3. **Stale gate missed 2 logic warnings:** `plan.json` says ok with `logic: []`, but today's checker reports DEADLINE (s3-2) and PROTECTOR_IDLE (s3-1) — gate cache keyed on memory version only, not checker version. *(R/plan.json vs `memory.py check`)*
4. **Coherence vs tension trade-off:** more reversals → coherence 3/5 vs 4/5 for the older tale. *(R/eval/comparator.json)*
5. **Colab/LoRA dependency:** writer needs Qwen3-14B + LoRA v5-unit adapter on the team Drive (not in the repo) and a ≥15 GB GPU; fallback is Claude Sonnet writer. *(cineweave/README.md)*
6. **Thin telemetry:** token ledger is manual (from agent notifications), totals only — no input/output/cache split, no per-call latency, no USD cost; resumed agents logged as context growth; model IDs empty in commit history; budget raised 3× (1.5M → 2.0M → 2.4M → 2.6M). *(R/spend.jsonl, R/spend_note.json, W/.history/log.jsonl, R/config.json)*
7. **Pre-production only:** output is a script + 112 planned generations; no rendered video/audio in the package; coverage % measures field/keyword presence, not visual quality; 11 storyboard warnings remain. *(O/07-san-xuat/, R/storyboard.json)*
8. **Single domain tested:** LoRA trained on William Morris medieval romance; "multiple cinematic domains" supported by genre packs but not yet measured end-to-end. *(cineweave/skills/cineweave/SKILL.md)*
9. **Reproducibility nits:** 247/247 tests pass on Linux (re-run 2026-12-19), but a prior Windows audit had 3 errors in `test_pick_context` (POSIX path regex); README still says 228 tests; fact fixes reported as 21 in `06-danh-gia/ket-qua.md` vs 25 in `stitch.json`; resume uses file mtimes. *(Gap analysis; tests; O/06-danh-gia/ket-qua.md)*

**KEY NUMBERS**
| Value | Source |
|---|---|
| Readers mean 6.0 vs target 6.5 | `R/report.md` |
| 2 logic warnings missed by cached plan gate | `R/plan.json`; `memory.py check` |
| Budget raised 3 times | `R/config.json` (`budget_note`) |

**Speaker notes:** We want to be upfront about what doesn't work yet. Absolute quality is still below target, and our evaluation relies on a handful of LLM judges without human raters. The most instructive failure is that our own new logic checks find two problems the cached gate let through, which shows why gates must be re-run when the checker changes, not only when the memory changes.

---

## 12. Future Work

- **Close the logic gap:** fingerprint canon + schema + checker version for gate caching; fix DEADLINE / PROTECTOR_IDLE via SA proposal → CD review → re-write affected units
- **Stronger evaluation:** 2–3 independent comparators with swapped A/B order; add human raters; report N and variance
- **Full Langfuse observability:** live traces per stage/agent/tool span, scores per evaluator, real token/latency/cost from provider instead of manual ledger
- **Script reader upgrade:** mandatory 3-sentence chronological retelling of the backstory, checked against every line of dialogue
- **Multi-domain:** train/plug LoRA adapters for other genres (e.g. wuxia pack exists in tests) and compare with the same rubric
- **Beyond pre-production:** call Kling/Seedance on the 112-generation plan, add TTS for the 961-word voice-over, assemble the final cut from `dung-phim.csv`

**KEY NUMBERS**
| Value | Source |
|---|---|
| 4 recommendations from the experiment report | `R/report_notes.json` (`recommendations`) |
| 112 generations ready to render | `O/07-san-xuat/generations.json` |

**Speaker notes:** Next steps follow directly from the limitations: make the gates checker-aware, strengthen the judges, and replace the manual ledger with real Langfuse telemetry. Longer term we want to prove the "multiple cinematic domains" claim with more adapters and to actually render the planned 112 shots into a finished film.
