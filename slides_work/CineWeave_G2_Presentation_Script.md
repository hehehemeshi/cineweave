# CineWeave: Presentation Script

**Group 2 · DDM501.22**
**Deck:** CineWeave_G2_Final.pptx (29 slides)
**Target length:** about 18 minutes, plus Q&A

| Part | Slides | Speaker (suggested, swap freely) | Time |
|---|---|---|---|
| A. Problem, solution, orchestration | 1–7 | Thái Nguyễn Minh Siêu | ~4:30 |
| B. Agents, tools, use cases, results | 8–13 | Trần Hoàng Phước Nguyên | ~4:30 |
| C. Monitoring with Langfuse | 14–20 | Nguyễn Thanh Hoàng | ~4:30 |
| D. Live evaluations, limitations, wrap-up | 21–29 | Nguyễn Tấn Huy | ~4:30 |

*Stage directions are in italics. Every number below matches the slides.*

---

## Part A: Problem, Solution, Orchestration (Siêu)

### Slide 1: Title (~0:30)
Good morning, teacher and everyone. We are Group 2. Today we present **CineWeave, a modular multi-role AI filmmaking framework**. Our tagline is *one flow, four specialized roles, multiple cinematic domains*.

In one sentence: you give CineWeave a short story idea, and it returns a checked short story, a storyboard, a narrated video script and ready-to-use prompts for AI video tools. Every step is monitored in Langfuse.

### Slide 2: Section 01, Problem & Solution (~0:05)
Let's start with why this is hard.

### Slide 3: Problem Description (~1:00)
If you ask one LLM to write a film, it can write a nice scene. It cannot keep a whole film consistent.

- Across chapters, it forgets names, timelines, wounds and promises, and it breaks its own world rules.
- A film needs much more than prose: shots, camera, lighting, continuity, voice-over and timing.
- The same model writes and judges itself, so mistakes only show up at the end.
- It is hard to hold one specific literary style. Ours is William Morris's medieval romance.
- From an MLOps view, there is no reproducible state, no cost ledger and no quality measured per stage.

*Point at the KPI cards.* In our sample story, 8 scenes, 50 writing units and 97 storyboard panels must all stay consistent with 4 hard world rules.

### Slide 4: Solution (~1:00)
Our answer has four parts.

1. **A canon memory.** The story world is stored as versioned JSON with a schema: world, characters, journey, scripts and shots.
2. **A stage machine.** A 35-stage orchestrator runs the code steps itself and stops when an agent or the GPU is needed.
3. **Specialized roles.** Claude agents plan, review and design. A **Qwen3-14B model fine-tuned with LoRA** writes the prose on Colab.
4. **Gates.** Nothing enters the canon without passing checks and an approval from the Creative Director.

On top of that, Langfuse records traces, token usage and evaluation scores. The core needs no external libraries, only the Python standard library.

### Slide 5: System Architecture (~0:45)
*Follow the snake from top-left.*

The wish goes to the orchestrator. The **Story Architect** and **Creative Director** build the canon through the review gate. The **Writer** drafts the prose. The **Picker and Stitcher** edit it, and readers plus a blind A/B judge evaluate it. Then the **Visual Designer** builds the storyboard and the cinematic layer, which becomes the production pack.

Colors show roles: teal are agents, amber are gates, navy is memory, coral are outputs. The dashed band on the right is Langfuse, which collects traces and scores from every row.

### Slide 6: Orchestration Loop, custom and not ReAct (~0:45)
An important design decision: **we do not use ReAct**. We defined our own loop.

- **Decide:** code, not the LLM, picks the next stage by looking at the files on disk and the memory version.
- **Act:** a code stage runs directly. An agent stage gives a fresh agent a brief. A GPU stage runs the Colab notebook.
- **Gate:** the agent only produces a *proposal*. We dry-run it on a copy, run schema and logic checks, and then need the Creative Director's approval for that exact task.
- **Commit:** the version goes up by one, and a snapshot allows rollback.
- **Loop or stop:** at most 2 revise rounds. The run stops on logic errors or when it goes over budget.

### Slide 7: Why not ReAct? (~0:30)
This table summarizes the difference.

In ReAct the LLM decides the next step, writes directly and decides when to finish. In CineWeave, **code decides**, agents can only write **through an approved proposal**, and the run ends by clear rules. Every change can be audited and rolled back.

Now I hand over to Nguyên for the agents and tools.

---

## Part B: Agents, Tools, Use Cases, Results (Nguyên)

### Slide 8: Agents Description (~1:00)
We have **4 core roles and 6 supporting agents**.

- **Story Architect** builds the world and the beat script, using 469 thousand tokens.
- **Creative Director** reviews everything and is the most expensive role at 675 thousand tokens. That shows how much reviewing the system does.
- **Writer** is our fine-tuned Qwen3-14B. It produced 400 drafts on Colab and used no Claude tokens.
- **Visual Designer** creates shots, keyframes and the cinematic layer, using 657 thousand tokens.
- The supporting agents are the picker, stitcher, cold script reader, two cold readers, a blind A/B comparator and a voice-over writer.

The judges are always **fresh agents** that saw nothing else, so they judge without bias from the authors.

### Slide 9: Tool Calling (~0:50)
Agents don't get free write access. They act through a **small command-line tool over the canon memory**.

- `schema` and `check` validate the memory. Today the result is 0 schema errors, 0 logic errors and 2 warnings.
- `view` gives an agent read-only context.
- `apply --commit` is the **only write path**. It refuses to write without a matching approval, and all 9 commits went through it.
- `sbcheck` and `cinecheck` check the storyboard and the cinematic coverage.
- The Colab notebook runs the Qwen writer.
- The new `tracing.py` sends everything to Langfuse.

So the tools themselves are the safety boundary.

### Slide 10: Use Case 1, Wish to World & Script (~0:40)
This sequence diagram shows how canon is built.

The user gives a wish. The Story Architect proposes the world, code checks it on a copy, and the Creative Director reviews it. In our run, the outline needed **6 changes** and the script needed **2** before approval. Only then is memory committed with a new version.

### Slide 11: Use Case 2, Drafts to Production (~0:45)
This is the production path.

Qwen writes **8 drafts for each of 50 units**. Claude picks the best one and stitches the scenes, and every change is logged. Readers and the blind comparator score the tale. The Visual Designer goes through the same review loop: **28 change requests** in round 1, then approved. At the end we get the video script, the production prompts and an HTML report.

### Slide 12: Results of the Sample Run (~0:40)
*Walk through the cards left to right.*

Our sample run is called *The Thirtieth Morning*.

- 400 drafts, and 0 of 50 units needed a second round
- a 6,892-word tale
- 97 storyboard panels with 0 errors
- 82 shots, or 20 minutes 25 seconds of video
- 112 planned AI-video generations

The whole run used **95.7% of the 2.6 million token budget**.

### Slide 13: Where the Tokens Go (~0:30)
On the left, reviewing is the main cost: the Creative Director and Visual Designer together use more than half the tokens. On the right is the cumulative curve. The flat part is the Qwen writing phase on Colab, which costs no Claude tokens.

Now Hoàng will show how we monitor all of this with Langfuse.

---

## Part C: Monitoring with Langfuse (Hoàng)

### Slide 14: Section 02, Monitoring with Langfuse (~0:05)
Let's look at observability.

### Slide 15: Langfuse Integration: How It Works (~1:00)
- We **self-host Langfuse with Docker**, using only the web server and Postgres. It needs about 230 MB of RAM, local keys and no cloud account.
- We wrote `tracing.py`, a small client that **uses only the Python standard library**, so the project still needs no pip install.
- **Live hooks:** every pipeline stage becomes a span, and every agent call becomes a generation with its token usage.
- `replay_run.py` loads a finished run into Langfuse, and `live_eval.py` runs our evaluators and pushes their scores.
- It is **safe by default**. It is off unless the keys are set, a network error never stops the pipeline, and all 247 tests still pass.

In total we have **52 traces, 455 observations, 211 scores and 0 ingestion errors**.

### Slide 16: Dashboard (~0:50)
*Follow the numbered markers.*

1. The 7-day window covers the run and today's live evaluation.
2. 52 traces: one pipeline run, 50 writer units and one live evaluation.
3. Token usage by model: 2.29 million for Claude Sonnet and 192 thousand for the judges.
4. Cost shows zero on purpose. Our ledger only has total tokens per call, so we did not invent a price split.
5. 211 scores from code checks and LLM judges.

### Slide 17: Dashboard Latencies (~0:30)
Latency shows where wall-clock time goes. The whole pipeline took 4 hours 10 minutes. The slowest agent calls were the Stitcher and Picker at about 12 minutes. The slowest phase was the Qwen writer on Colab at almost 2 hours.

*Be honest:* for this replayed run, the times are rebuilt from the ledger's minute stamps. New runs traced live get exact times.

### Slide 18: Trace Tree of One Run (~0:50)
This is the most useful view: **one trace is one pipeline run**.

1. The session is the story world, and the total is 2.49 million tokens over 40 agent calls.
2. Tags show the mode.
3. The input is the user's wish and the output is the final tale.
4. Run-level scores include budget, quality gate and schema or logic results.
5. The tree has **9 phase spans**.
6. Inside them, **each agent call is a generation** with its brief, its artifact and its tokens. The review score is attached exactly to the call it judges. For example, the Creative Director's outline review: 6 requests, then 0, revise, then approve.

### Slide 19: Traces List & Writer Trace (~0:30)
On the left is the list of all traces in the session. On the right is one writer unit: the scene card goes in, the 8 Qwen drafts come out, and the picker's verdict is attached as scores. We can filter units that had problems or missing beats.

### Slide 20: Langfuse in Our Dashboard + MCP Server (~0:40)
Langfuse is not just a separate website.

- **Dashboard tab:** our experiment report now has a tab called "Giám sát (Langfuse)". When the report is built, it reads traces, tokens per model, the slowest agent calls and all scores directly from the Langfuse API. These are the same numbers: 52 traces, 211 scores, 2.49 million tokens, and the quality gate passes.
- **MCP server:** we wrote a small MCP server that uses only the standard library. It gives Claude Code 6 tools: 3 to read Langfuse (session summary, list traces, get a trace) and 3 to run our checks (live eval, pipeline status, schema plus logic check).

This means an agent can monitor the system itself. It can ask "which calls were slowest?", or run the live evaluation and read the scores back, without opening any UI.

Now Huy will present the live evaluations.

---

## Part D: Live Evaluations, Limitations, Wrap-up (Huy)

### Slide 21: Section 03, Live Evaluations with Langfuse (~0:05)
Monitoring tells us what happened. Evaluation tells us how good it was.

### Slide 22: Evaluators, Metrics and Results (~1:00)
We evaluate **at every gate, not only at the end**. There are two kinds.

**Code evaluators** run live:
- schema errors: 0
- logic errors and warnings: 0 and 2
- storyboard errors, warnings and panels: 0, 11 and 97
- cinematic coverage: 100% on 9 aspects, 94% on acting
- missing beats: 0
- overall quality gate: pass

**LLM judges:**
- the picker flagged 16 units, but no unit needed a redo
- the Creative Director made 40 requests in round 1, and everything was approved in round 2
- the cold script reader found 4 major issues, then 2
- the cold prose readers gave 6 out of 10
- the blind A/B comparator scored 8 versus 6

Each one is a named score in Langfuse.

### Slide 23: Live Evaluation Trace (~0:45)
This trace was created **live** today.

1. The 5 evaluators finished in 0.47 seconds.
2. The quality gate passes.
3. Most interesting: the **logic evaluator flags DEADLINE and PROTECTOR_IDLE**. A deadline is missed, and a father watches his son being poisoned without acting. These are the same plot holes our cold readers complained about. The original run's cached gate missed them, and live evaluation catches them.
4. Acting coverage at 94% is the only cinematic aspect below 100%.
5. All metrics also come out as one JSON for dashboards or alerts.

### Slide 24: Scores Table (~0:20)
The Scores view is our evaluation log. Each score is linked to its trace, has a name and a numeric value, and the comment holds the evidence, like "77 of 82 shots". Across many runs this becomes a quality time series.

### Slide 25: Evaluation Results (~0:30)
On the left: relative quality clearly improved. In the blind comparison the new tale beat the earlier one **8 to 6** and won 6 of 7 criteria, losing only on coherence. But the absolute reader score is **6.0, below our 6.5 target**.

On the right: the review loop works. 40 change requests in round 1 went to 0 in round 2, and all 6 gates were approved.

### Slide 26: Cinematic Coverage (~0:15)
Coverage checks that each shot specifies emotion, face, acting, costume, set, weather, light, lens, sound and transition. 9 of 10 aspects are at 100%, and acting is at 94%. It checks that each field is present, not the visual quality.

### Slide 27: Limitations (~0:45)
We want to be honest.

- The quality target was missed: readers gave 6.0 against a 6.5 target.
- The A/B result comes from one judge with no human raters.
- The cached gate missed 2 logic warnings. Gates must re-run when the checker changes, not only when the memory changes.
- Telemetry for the sample run is replayed, with total tokens only and no cost.
- The writer depends on Colab and on a LoRA adapter.
- It is pre-production only: no video is rendered yet, and only one genre has been measured.

### Slide 28: Future Work (~0:30)
- Make gates checker-aware and fix the 2 open warnings.
- Use 2 to 3 judges with swapped order, plus human raters.
- Trace everything live in Langfuse, with real token splits, latencies and cost, and add LLM-as-judge evaluators there.
- Add more genres.
- Render the 112 planned shots and add text-to-speech for the 961-word voice-over.

### Slide 29: Thank You (~0:10)
That's CineWeave. Thank you for listening. We are happy to take your questions.

---

## Q&A Preparation

**Q1. Why didn't you use ReAct or an agent framework?**
We need determinism and auditability. In ReAct the LLM chooses the next step and can write directly. In our loop, code picks the stage, agents only propose, and writing needs schema and logic checks plus an approval for the exact task. This makes runs resumable, reviewable and reversible.

**Q2. Is the Langfuse data real or simulated?**
It is real data from the 17/12 run, *replayed* into Langfuse: tokens, briefs, artifacts and review results all come from the run files. Two things are reconstructed. Timings come from the ledger's minute stamps, and the writer's draft times are spread over the Colab window. The live evaluation trace was run live today. New runs are traced live through the hooks in `pipeline run` and `spend`.

**Q3. Why is the cost $0?**
Our token ledger records only the total per call, with no input/output split. Claude prices differ for input and output tokens, so applying one price would invent numbers. In future work we will use provider-reported usage.

**Q4. Why Qwen plus LoRA instead of Claude for writing?**
The goal is a specific literary voice, William Morris. A LoRA fine-tune on his style gives that voice cheaply, with 400 drafts and 0 Claude tokens. If no GPU is available, a Claude writer is available as a fallback.

**Q5. How do you know the A/B judge is fair?**
It is blind: the tales were renamed A and B in random order, and the key was kept separately. Still, it is one judge and one order, which we list as a limitation. Next we will add 2 to 3 judges with swapped order, plus human raters.

**Q6. What does "live evaluation" mean here?**
`live_eval.py` re-runs 5 deterministic evaluators on the current memory in under half a second and pushes the scores to Langfuse. It can run after every commit or in CI. LLM-judge scores are attached to the agent calls that produced them.

**Q7. What happens if Langfuse is down?**
Nothing breaks. Tracing is off unless the keys are set, and any network error is swallowed. All 247 unit tests pass with the hooks in place.

**Q8. What is the MCP server for?**
It turns monitoring into tools an agent can call. Through MCP, Claude Code can read Langfuse traces and scores and trigger live evaluation, so the orchestrator or a reviewer agent can react to metrics. It runs locally over stdio with no cloud keys.

**Q9. How much does one run cost?**
In tokens, about 2.49 million Claude tokens (95.7% of a 2.6 million budget), plus about 2 hours of Colab GPU for the writer. The production plan estimates the Kling credits for the 112 generations separately.
