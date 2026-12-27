"""Langfuse tracing for CineWeave — standard library only.

Sends traces, spans, generations and scores to a Langfuse server through its
public ingestion API (POST /api/public/ingestion), so the project keeps its
"no pip install" rule. Tracing is OFF unless these variables are set:

    LANGFUSE_HOST=http://localhost:3300
    LANGFUSE_PUBLIC_KEY=pk-lf-...
    LANGFUSE_SECRET_KEY=sk-lf-...

Every call is best-effort: a network error is swallowed and never stops the
pipeline. See observability/README.md for the local Docker server.
"""
import base64
import datetime as _dt
import json
import os
import urllib.request
import uuid

TIMEOUT = 5


def enabled():
    return bool(os.environ.get("LANGFUSE_PUBLIC_KEY") and os.environ.get("LANGFUSE_SECRET_KEY"))


def iso(t=None):
    """ISO-8601 UTC string from a datetime, an epoch float, or now."""
    if t is None:
        t = _dt.datetime.now(_dt.timezone.utc)
    elif isinstance(t, (int, float)):
        t = _dt.datetime.fromtimestamp(t, _dt.timezone.utc)
    elif t.tzinfo is None:
        t = t.astimezone()
    return t.astimezone(_dt.timezone.utc).isoformat().replace("+00:00", "Z")


def new_id(*parts):
    """Random id, or a stable one when parts are given (re-sending overwrites instead of duplicating)."""
    if parts:
        return str(uuid.uuid5(uuid.NAMESPACE_URL, "cineweave/" + "/".join(map(str, parts))))
    return str(uuid.uuid4())


class Batch:
    """Collects ingestion events and sends them in one or more requests."""

    def __init__(self):
        self.events = []

    def _add(self, kind, body, ts=None):
        self.events.append({"id": new_id(), "timestamp": iso(ts), "type": kind, "body": body})
        return body.get("id")

    def trace(self, id, name, start=None, **kw):
        body = {"id": id, "name": name, "timestamp": iso(start)}
        body.update({k: v for k, v in kw.items() if v is not None})
        return self._add("trace-create", body, start)

    def span(self, trace_id, name, start, end=None, parent=None, id=None, **kw):
        body = {"id": id or new_id(), "traceId": trace_id, "name": name, "startTime": iso(start),
                "endTime": iso(end) if end else None, "parentObservationId": parent}
        body.update(kw)
        return self._add("span-create", {k: v for k, v in body.items() if v is not None}, start)

    def generation(self, trace_id, name, start, end, model, tokens=None, parent=None, id=None,
                   input_tokens=None, output_tokens=None, **kw):
        usage = None
        if tokens is not None or input_tokens is not None:
            usage = {"input": input_tokens, "output": output_tokens, "total": tokens, "unit": "TOKENS"}
            usage = {k: v for k, v in usage.items() if v is not None}
        body = {"id": id or new_id(), "traceId": trace_id, "name": name, "startTime": iso(start),
                "endTime": iso(end), "model": model, "usage": usage, "parentObservationId": parent}
        body.update(kw)
        return self._add("generation-create", {k: v for k, v in body.items() if v is not None}, start)

    def event(self, trace_id, name, at=None, parent=None, **kw):
        body = {"id": new_id(), "traceId": trace_id, "name": name, "startTime": iso(at),
                "parentObservationId": parent}
        body.update(kw)
        return self._add("event-create", {k: v for k, v in body.items() if v is not None}, at)

    def score(self, trace_id, name, value, comment=None, observation_id=None, id=None, data_type="NUMERIC", at=None):
        body = {"id": id or new_id(trace_id, observation_id, name), "traceId": trace_id, "name": name,
                "value": value, "dataType": data_type, "comment": comment, "observationId": observation_id}
        return self._add("score-create", {k: v for k, v in body.items() if v is not None}, at)

    def flush(self, chunk=200):
        """Send everything; returns (sent, errors). Does nothing when tracing is off."""
        if not enabled() or not self.events:
            return 0, []
        sent, errors = 0, []
        for i in range(0, len(self.events), chunk):
            part = self.events[i:i + chunk]
            ok, errs = _post({"batch": part})
            sent += len(part) - len(errs)
            errors += errs
        self.events = []
        return sent, errors


def _post(payload):
    host = os.environ.get("LANGFUSE_HOST", "http://localhost:3300").rstrip("/")
    auth = base64.b64encode(f"{os.environ['LANGFUSE_PUBLIC_KEY']}:{os.environ['LANGFUSE_SECRET_KEY']}".encode()).decode()
    req = urllib.request.Request(host + "/api/public/ingestion", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": "Basic " + auth})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            out = json.loads(r.read() or b"{}")
        return True, out.get("errors", [])
    except Exception as e:  # never break the pipeline because of telemetry
        return False, [{"error": str(e)}]


# ---- hooks used by pipeline.py -------------------------------------------------

def _world(world_dir):
    return os.path.basename(os.path.normpath(str(world_dir)))


AGENT_OF = {  # role tag in spend.jsonl -> agent name shown in Langfuse
    "sa": "story_architect", "cd": "creative_director", "script_reader": "script_reader",
    "pick": "picker", "stitch": "stitcher", "reader": "cold_reader", "eval_comparator": "ab_comparator",
    "vd": "visual_designer", "cine_vd": "visual_designer", "cine_cd": "creative_director",
    "voiceover": "voiceover_writer",
}


def agent_of(role):
    for k in sorted(AGENT_OF, key=len, reverse=True):
        if role == k or role.startswith(k + "_") or (k in ("pick", "reader") and role.startswith(k)):
            return AGENT_OF[k]
    return role


def log_spend(world_dir, role, tokens, model="claude"):
    """One agent call finished (pipeline spend): record it as a generation with token usage."""
    if not enabled():
        return
    w, now = _world(world_dir), _dt.datetime.now(_dt.timezone.utc)
    tid = new_id("call", w, role, now.isoformat())
    b = Batch()
    b.trace(tid, f"agent:{agent_of(role)}", start=now, sessionId=w, userId="cineweave",
            tags=["cineweave", "agent", agent_of(role)], metadata={"role": role, "world": w})
    b.generation(tid, role, now, now, model=model, tokens=int(tokens), metadata={"source": "pipeline.spend"})
    b.flush()


def log_stage(world_dir, name, kind, ok, msg, t0, t1):
    """One pipeline stage ran (auto) or stopped to hand work to an agent/GPU."""
    if not enabled():
        return
    w = _world(world_dir)
    tid = new_id("run", w, _dt.datetime.fromtimestamp(t0).strftime("%Y%m%d%H%M"))
    b = Batch()
    b.trace(tid, "pipeline.run", start=t0, sessionId=w, userId="cineweave", tags=["cineweave", "pipeline"])
    b.span(tid, f"stage:{name}", t0, t1, metadata={"kind": kind, "ok": ok},
           output=str(msg)[:2000], level="DEFAULT" if ok else "WARNING")
    b.flush()


# ---- read side (used by the report's monitoring tab and the MCP server) --------

def api_get(path, **params):
    """GET a Langfuse public API endpoint; returns parsed JSON or raises."""
    import urllib.parse
    host = os.environ.get("LANGFUSE_HOST", "http://localhost:3300").rstrip("/")
    auth = base64.b64encode(f"{os.environ['LANGFUSE_PUBLIC_KEY']}:{os.environ['LANGFUSE_SECRET_KEY']}".encode()).decode()
    q = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
    req = urllib.request.Request(f"{host}{path}" + (f"?{q}" if q else ""), headers={"Authorization": "Basic " + auth})
    with urllib.request.urlopen(req, timeout=TIMEOUT * 2) as r:
        return json.loads(r.read())


def api_all(path, limit=100, max_pages=50, **params):
    """All pages of a list endpoint (traces, scores, observations)."""
    out = []
    for page in range(1, max_pages + 1):
        d = api_get(path, limit=limit, page=page, **params)
        out += d.get("data", [])
        if page >= d.get("meta", {}).get("totalPages", 1):
            break
    return out


def session_summary(session):
    """Traces, token usage, latency and scores of one session (= one story world)."""
    traces = api_all("/api/public/traces", sessionId=session)
    ids = {t["id"] for t in traces}
    scores = [s for s in api_all("/api/public/scores") if s.get("traceId") in ids]
    gens = []
    for t in traces:
        if t["name"].startswith("pipeline:"):
            gens += [o for o in api_all("/api/public/observations", traceId=t["id"], type="GENERATION")]
    by_name = {}
    for s in scores:
        b = by_name.setdefault(s["name"], {"n": 0, "sum": 0.0, "last": None, "last_at": ""})
        b["n"] += 1; b["sum"] += float(s.get("value") or 0)
        if s.get("timestamp", "") >= b["last_at"]:
            b["last"], b["last_at"] = s.get("value"), s.get("timestamp", "")
    models = {}
    for g in gens:
        u = (g.get("usage") or {}).get("total") or 0
        m = models.setdefault(g.get("model") or "?", {"calls": 0, "tokens": 0})
        m["calls"] += 1; m["tokens"] += int(u)
    return {"traces": traces, "scores": by_name, "models": models, "generations": gens}
