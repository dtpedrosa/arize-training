"""
Shared web server for a vertical demo. The browser UI is the only thing that generates traces:

  POST /api/chat          one trace per question (always answered)
  POST /api/load/start    {count, prompt_version}  -> run_id
  POST /api/load/next     {run_id, n}              -> next n traces; exact failure rate for the prompt version
  GET  /api/config        brand + suggested questions for the shared UI kit
  GET  /core/*            shared kit.js / kit.css
"""
import argparse
import json
import os
import random
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import currency, engine, guard

CORE_WEB = Path(__file__).parent / "web"
MIME = {".js": "application/javascript; charset=utf-8", ".css": "text/css; charset=utf-8"}


def serve(spec, vdir):
    vdir = Path(vdir)
    engine.load_env(vdir)
    web, runs_dir = vdir / "web", vdir / "runs"
    lock, runs = threading.Lock(), {}
    state = {"tracer": None, "provider": None, "project": spec.PROJECT_NAME}

    def emit(sc, session_id):
        with lock:  # engine uses the global random module; keep it single-threaded
            return engine.create_trace(spec, state["tracer"], sc, session_id)

    def chat(body):
        row = spec.QUERY_BANK[int(body.get("index", 0)) % len(spec.QUERY_BANK)]
        ver = body.get("prompt_version") if body.get("prompt_version") in spec.PROMPT_VERSIONS else "v1.0"
        sc = {"row": row, "failed": False, "fail_mode": "", "final_answer": row["answer"], "prompt_version": ver,
              "user_id": f"{spec.USER_PREFIX}_ui"}
        cur = body.get("currency")
        sc = currency.localize_obj(sc, cur)
        res = emit(sc, body.get("session_id") or f"session_{uuid.uuid4().hex[:8]}")
        return {"status": 200, "answer": sc["final_answer"], "trace_id": res["trace_id"]}

    def load_start(body):
        count = max(1, min(int(body.get("count", 200)), 2000))
        ver = body.get("prompt_version") if body.get("prompt_version") in engine.FAIL_RATES else "v1.0"
        with lock:
            scenarios = engine.build_scenarios(spec, count, int(time.time()), ver)
        cur = body.get("currency")
        scenarios = [currency.localize_obj(x, cur) for x in scenarios]
        rid = uuid.uuid4().hex[:8]
        runs[rid] = {"sc": scenarios, "i": 0, "results": [], "session": None, "left": 0, "ver": ver}
        return {"run_id": rid, "total": count, "prompt_version": ver}

    def load_next(body):
        run = runs.get(body.get("run_id"))
        if not run:
            return 404, {"error": "unknown run"}
        items = []
        for _ in range(max(1, min(int(body.get("n", 1)), 10))):
            if run["i"] >= len(run["sc"]):
                break
            sc = run["sc"][run["i"]]
            if run["left"] == 0:
                run["session"], run["left"] = f"session_{random.randint(100000, 999999)}", random.randint(2, 4)
            run["left"] -= 1
            res = emit(sc, run["session"])
            run["i"] += 1
            run["results"].append({**res, "session_id": run["session"], "question": sc["row"]["question"], "http_status": 200,
                                   "answered": not sc["failed"], "fail_mode": sc["fail_mode"], "prompt_version": run["ver"]})
            items.append({"question": sc["row"]["question"], "answer": sc["final_answer"], "status": 200, "trace_id": res["trace_id"]})
        done = run["i"] >= len(run["sc"])
        out = {"sent": run["i"], "total": len(run["sc"]), "done": done, "items": items}
        if done:
            if state["provider"] is not None:
                state["provider"].force_flush(timeout_millis=60000)
            path = runs_dir / f"run_{body['run_id']}_ground_truth.csv"
            engine.write_ground_truth(path, run["results"])
            out["ground_truth_file"] = str(path.relative_to(vdir))
        return 200, out

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code, payload, ctype="application/json"):
            data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            p = self.path.split("?", 1)[0]
            if p in ("/", "/index.html"):
                return self._send(200, (web / "index.html").read_bytes(), "text/html; charset=utf-8")
            if p.startswith("/core/") and p.count("/") == 2:
                f = CORE_WEB / p[6:]
                if f.is_file():
                    return self._send(200, f.read_bytes(), MIME.get(f.suffix, "application/octet-stream"))
            if p.startswith("/assets/") and ".." not in p:
                f = web / p[1:]
                if f.is_file():
                    return self._send(200, f.read_bytes(), {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg",
                                                            ".webp": "image/webp"}.get(f.suffix, "application/octet-stream"))
            if p == "/api/config":
                return self._send(200, {
                    "company": spec.COMPANY, "assistant": spec.ASSISTANT_NAME, "tagline": getattr(spec, "ASSISTANT_TAGLINE", ""), "greeting": spec.GREETING, "user": spec.USER_NAME,
                    "support": spec.SUPPORT_LINE, "hub": os.environ.get("DEMO_HUB_URL", ""), "project": state["project"], "dry_run": state["provider"] is None,
                    "suggested": [{"index": i, "question": spec.QUERY_BANK[i]["question"]} for i in spec.SUGGESTED],
                    "versions": {v: engine.FAIL_RATES[v] for v in spec.PROMPT_VERSIONS}})
            if p == "/api/health":
                return self._send(200, {"ok": True, "project": state["project"], "dry_run": state["provider"] is None})
            self._send(404, {"error": "not found"})

        def do_POST(self):
            if not guard.request_allowed(self.headers):
                return self._send(403, {"error": "forbidden"})
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                if self.path == "/api/chat":
                    return self._send(200, chat(body))
                if self.path == "/api/load/start":
                    return self._send(200, load_start(body))
                if self.path == "/api/load/next":
                    code, res = load_next(body)
                    return self._send(code, res)
                self._send(404, {"error": "not found"})
            except Exception as e:
                self._send(500, {"error": str(e)})

        def log_message(self, *a):
            pass

    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=spec.PORT)
    ap.add_argument("--project-name", default=spec.PROJECT_NAME)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    state["project"] = a.project_name
    from opentelemetry import trace
    if a.dry_run:
        from opentelemetry.sdk.trace import TracerProvider
        trace.set_tracer_provider(TracerProvider())
    else:
        for var in ("ARIZE_SPACE_ID", "ARIZE_API_KEY"):
            if not os.environ.get(var):
                raise SystemExit(f"Error: {var} is not set (see .env.example).")
        state["provider"] = engine.register_tracer(a.project_name)
    state["tracer"] = trace.get_tracer(spec.SLUG)
    print(f"{spec.COMPANY} on http://localhost:{a.port}  (project: {a.project_name}, dry_run={a.dry_run})")
    ThreadingHTTPServer(("127.0.0.1", a.port), Handler).serve_forever()
