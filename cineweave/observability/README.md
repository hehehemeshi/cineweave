# Langfuse monitoring for CineWeave

A local Langfuse v2 server (web + Postgres, about 230 MB RAM). Local keys only, no cloud account needed.

## 1. Start the server

```bash
cd cineweave/observability
docker compose -p cineweave-langfuse up -d
# UI:    http://localhost:3300
# login: admin@cineweave.local / cineweave123   (org "DDM501.22 Group 2", project "CineWeave")
```

Stop the server with `docker compose -p cineweave-langfuse down`. Add `-v` to also delete its data.

## 2. Turn tracing on

The keys are created when the server starts:

```bash
export LANGFUSE_HOST=http://localhost:3300
export LANGFUSE_PUBLIC_KEY=pk-lf-cineweave-local
export LANGFUSE_SECRET_KEY=sk-lf-cineweave-local
```

When these variables are unset, tracing does nothing and the pipeline runs as before. Telemetry errors never stop a run.

## 3. What gets sent

| Source | Langfuse object |
|---|---|
| `memory.py pipeline W run` | trace `pipeline.run`, with one span per stage (auto stages, plus each hand-off to an agent or GPU) |
| `memory.py pipeline W spend ROLE N` | trace `agent:<agent>`, with one generation that carries the token usage |
| `python3 observability/replay_run.py runs/pipe-<w>` | trace `pipeline:<w>`: 9 phase spans → one generation per agent call (brief as input, artifact as output, tokens) + LLM-judge scores. Also 50 traces `writer:<unit>`, each with 8 Qwen drafts and the picker's scores |
| `python3 observability/live_eval.py worlds/<w> runs/pipe-<w>` | trace `eval:<w>`: runs 5 code evaluators now (schema, logic + hard rules, sbcheck, cinecheck, beat coverage) and adds `quality_gate_pass` |

The client is `authormem/tracing.py`. It uses only the standard library and posts to `/api/public/ingestion`.

IDs are deterministic, so running the replay again updates the existing trace instead of making a duplicate.

## 4. Monitoring tab in the report dashboard

With the `LANGFUSE_*` variables set, build the report:

```bash
python3 memory.py pipeline worlds/elder-thirty reporthtml
```

The report gets a section called **"10. Giám sát (Langfuse)"**. It is read from the Langfuse API at build time and shows:
- traces grouped by kind
- tokens per model
- the slowest agent calls
- every score, with its count, average and last value
- the latest live eval

The output goes to `upload-g4/report/<world>/index.html`. If the variables are not set, the section prints how to turn tracing on.

## 5. MCP server for Claude Code

`observability/cineweave_mcp.py` is an MCP server that runs over stdio and uses only the standard library. The project's `.mcp.json` (at the repo root) registers it as `cineweave-langfuse`.

The first time you start `claude` in this folder, approve the server, then check it with `claude mcp list`.

Tools:

| Tool | What it does |
|---|---|
| `langfuse_session_summary` | Traces by kind, tokens per model, slowest calls and all scores for one world |
| `langfuse_list_traces` | Latest traces, filtered by session or name prefix |
| `langfuse_get_trace` | One trace with its observations (model, tokens, latency) and scores |
| `cineweave_live_eval` | Runs the 5 code evaluators and pushes their scores to Langfuse |
| `cineweave_pipeline_status` | Stage checklist and token budget |
| `cineweave_check` | Schema check plus logic and hard-rule checks |

Example question to Claude Code: *"use cineweave-langfuse to show the 5 slowest agent calls of elder-thirty and run live eval"*.

## 6. Limits of the replayed data

- The ledger (`spend.jsonl`) stores only total tokens per call. There is no input/output split, so Langfuse shows a cost of $0.
- Timings in the replay come from the ledger's minute stamps. Writer draft times are spread evenly over the Colab window.
- Runs that are traced live get exact stage times.
