"""CineWeave + Langfuse MCP server (stdio, standard library only).

Lets Claude Code (or any MCP client) read the local Langfuse monitoring data and run CineWeave's
checks as tools. Register it with the project's .mcp.json (see observability/README.md).

Tools
  langfuse_session_summary  traces / token usage per model / scores of one story world
  langfuse_list_traces      latest traces (optionally by session or name prefix)
  langfuse_get_trace        one trace: observations (name, type, model, tokens, latency) + scores
  cineweave_live_eval       run the 5 code evaluators now and push the scores to Langfuse
  cineweave_pipeline_status stage checklist + token budget of a world
  cineweave_check           schema + logic/hard-rule check of a world
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from authormem import tracing  # noqa: E402

PROTOCOL = "2024-11-05"
W = {"type": "string", "description": "world folder, e.g. worlds/elder-thirty", "default": "worlds/elder-thirty"}
TOOLS = [
    {"name": "langfuse_session_summary", "description": "Summary of one story world in Langfuse: trace counts by kind, tokens per model, slowest agent calls, all scores (count/avg/last).",
     "inputSchema": {"type": "object", "properties": {"session": {"type": "string", "default": "elder-thirty"}}}},
    {"name": "langfuse_list_traces", "description": "List recent Langfuse traces (id, name, time, latency, #observations, #scores).",
     "inputSchema": {"type": "object", "properties": {"session": {"type": "string"}, "name_prefix": {"type": "string", "description": "e.g. pipeline, writer, eval"}, "limit": {"type": "integer", "default": 20}}}},
    {"name": "langfuse_get_trace", "description": "One Langfuse trace with its observations (name, type, model, tokens, latency) and scores.",
     "inputSchema": {"type": "object", "properties": {"trace_id": {"type": "string"}}, "required": ["trace_id"]}},
    {"name": "cineweave_live_eval", "description": "Run CineWeave's code evaluators (schema, logic+hard rules, storyboard, cinematic coverage, beat coverage) now and push scores to Langfuse.",
     "inputSchema": {"type": "object", "properties": {"world": W, "run": {"type": "string", "default": "runs/pipe-elder-thirty"}}}},
    {"name": "cineweave_pipeline_status", "description": "Stage checklist and Claude-token budget of a CineWeave world.",
     "inputSchema": {"type": "object", "properties": {"world": W}}},
    {"name": "cineweave_check", "description": "Schema validation + logic / hard-rule check of a CineWeave world.",
     "inputSchema": {"type": "object", "properties": {"world": W}}},
]


def _cli(*args):
    p = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True, timeout=300)
    return (p.stdout + p.stderr).strip()


def call(name, a):
    if name == "langfuse_session_summary":
        s = tracing.session_summary(a.get("session", "elder-thirty"))
        kinds = {}
        for t in s["traces"]:
            k = t["name"].split(":")[0]; kinds[k] = kinds.get(k, 0) + 1
        slow = sorted(s["generations"], key=lambda g: -(g.get("latency") or 0))[:5]
        return {"traces": len(s["traces"]), "traces_by_kind": kinds, "tokens_by_model": s["models"],
                "slowest_agent_calls_s": {g["name"]: g.get("latency") for g in slow},
                "scores": {k: {"n": b["n"], "avg": round(b["sum"] / b["n"], 3), "last": b["last"]} for k, b in sorted(s["scores"].items())}}
    if name == "langfuse_list_traces":
        d = tracing.api_get("/api/public/traces", limit=min(int(a.get("limit", 20)), 100), sessionId=a.get("session"))["data"]
        if a.get("name_prefix"):
            d = [t for t in d if t["name"].startswith(a["name_prefix"])]
        return [{"id": t["id"], "name": t["name"], "timestamp": t["timestamp"], "latency_s": t.get("latency"),
                 "observations": len(t.get("observations", [])), "scores": len(t.get("scores", []))} for t in d]
    if name == "langfuse_get_trace":
        t = tracing.api_get(f"/api/public/traces/{a['trace_id']}")
        obs = [{"name": o["name"], "type": o["type"], "model": o.get("model"), "tokens": (o.get("usage") or {}).get("total"),
                "latency_s": o.get("latency")} for o in sorted(t.get("observations", []), key=lambda o: o.get("startTime") or "")]
        sc = [{"name": s["name"], "value": s["value"], "observation": s.get("observationId"), "comment": (s.get("comment") or "")[:200]} for s in t.get("scores", [])]
        return {"id": t["id"], "name": t["name"], "session": t.get("sessionId"), "tags": t.get("tags"), "latency_s": t.get("latency"),
                "observations": obs[:200], "scores": sc[:200]}
    if name == "cineweave_live_eval":
        return _cli("observability/live_eval.py", a.get("world", "worlds/elder-thirty"), a.get("run", "runs/pipe-elder-thirty"))
    if name == "cineweave_pipeline_status":
        return _cli("memory.py", "pipeline", a.get("world", "worlds/elder-thirty"))
    if name == "cineweave_check":
        w = a.get("world", "worlds/elder-thirty")
        return _cli("memory.py", "schema", w) + "\n" + _cli("memory.py", "check", w)
    raise ValueError(f"unknown tool {name}")


def handle(msg):
    m, mid = msg.get("method"), msg.get("id")
    if m == "initialize":
        return {"protocolVersion": msg.get("params", {}).get("protocolVersion", PROTOCOL),
                "capabilities": {"tools": {}}, "serverInfo": {"name": "cineweave-langfuse", "version": "1.0.0"}}
    if m == "tools/list":
        return {"tools": TOOLS}
    if m == "tools/call":
        p = msg.get("params", {})
        try:
            out = call(p.get("name"), p.get("arguments") or {})
            text = out if isinstance(out, str) else json.dumps(out, ensure_ascii=False, indent=1)
            return {"content": [{"type": "text", "text": text}], "isError": False}
        except Exception as e:
            return {"content": [{"type": "text", "text": f"error: {e}"}], "isError": True}
    if m == "ping":
        return {}
    if mid is not None:
        raise LookupError(m)
    return None


def main():
    for line in sys.stdin:
        if not line.strip():
            continue
        msg = json.loads(line)
        if "id" not in msg:          # notification (e.g. notifications/initialized)
            continue
        try:
            res = {"jsonrpc": "2.0", "id": msg["id"], "result": handle(msg)}
        except LookupError as e:
            res = {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601, "message": f"method not found: {e}"}}
        sys.stdout.write(json.dumps(res, ensure_ascii=False) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
