#!/usr/bin/env python3
"""
Bank of Dan web app + backend. The UI (web/index.html) is the only thing that generates traces:

  * Assistant chat      -> POST /api/chat         (one trace per question, always answered)
  * Traffic simulator   -> POST /api/load/start   then repeated POST /api/load/next
                           (N traces, all HTTP 200, exactly 20% are non-answers)

Each request is emitted as an OpenInference trace to Arize via generator.create_trace().
No evaluations are attached. Ground truth for each load run is saved locally in runs/.

  python app.py            # http://localhost:8000, traces -> project "Bank of Dan"
  python app.py --dry-run  # no export to Arize (for local testing)
"""

import argparse
import csv
import json
import os
import random
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import generator as g

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _core import currency, guard  # shared display-currency helper (USD source text)

HERE = Path(__file__).parent
WEB = HERE / "web"
RUNS_DIR = HERE / "runs"
LOCK = threading.Lock()
RUNS = {}
STATE = {"tracer": None, "provider": None}


def _scenario(row, failed=False, mode="", answer=None, user="cust_ui"):
    return {"row": row, "failed": failed, "fail_mode": mode,
            "final_answer": answer if answer is not None else row["answer"], "user_id": user}


def emit(scenario, session_id):
    with LOCK:  # g.* uses the global random module; keep it single-threaded
        res = g.create_trace(STATE["tracer"], scenario, session_id)
    return res


def handle_chat(body):
    idx = int(body.get("index", 0)) % len(g.QUERY_BANK)
    row = g.QUERY_BANK[idx]
    sc = currency.localize_obj(_scenario(row), body.get("currency"))
    res = emit(sc, body.get("session_id") or f"session_{uuid.uuid4().hex[:8]}")
    return {"status": 200, "answer": sc["final_answer"], "trace_id": res["trace_id"]}


def handle_load_start(body):
    count = max(1, min(int(body.get("count", 200)), 2000))
    with LOCK:
        scenarios = g.build_scenarios(count, seed=int(time.time()))
    scenarios = [currency.localize_obj(x, body.get("currency")) for x in scenarios]
    run_id = uuid.uuid4().hex[:8]
    RUNS[run_id] = {"scenarios": scenarios, "i": 0, "results": [], "session": None, "left": 0}
    return {"run_id": run_id, "total": count}


def handle_load_next(body):
    run = RUNS.get(body.get("run_id"))
    if not run:
        return {"error": "unknown run"}, 404
    n = max(1, min(int(body.get("n", 1)), 10))
    items = []
    for _ in range(n):
        if run["i"] >= len(run["scenarios"]):
            break
        sc = run["scenarios"][run["i"]]
        if run["left"] == 0:
            run["session"], run["left"] = f"session_{random.randint(100000, 999999)}", random.randint(1, 3)
        run["left"] -= 1
        res = emit(sc, run["session"])
        run["i"] += 1
        run["results"].append({**res, "session_id": run["session"], "question": sc["row"]["question"],
                               "http_status": 200, "answered": not sc["failed"], "fail_mode": sc["fail_mode"]})
        items.append({"question": sc["row"]["question"], "answer": sc["final_answer"],
                      "status": 200, "trace_id": res["trace_id"]})
    done = run["i"] >= len(run["scenarios"])
    out = {"sent": run["i"], "total": len(run["scenarios"]), "done": done, "items": items}
    if done:
        if STATE["provider"] is not None:
            STATE["provider"].force_flush(timeout_millis=60000)
        RUNS_DIR.mkdir(exist_ok=True)
        path = RUNS_DIR / f"run_{body['run_id']}_ground_truth.csv"
        with path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(run["results"][0]))
            w.writeheader()
            w.writerows(run["results"])
        out["http_200"] = len(run["results"])
        out["ground_truth_file"] = str(path.relative_to(HERE))
    return out


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, payload, ctype="application/json"):
        data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.path = self.path.split("?", 1)[0]
        if self.path in ("/", "/index.html"):
            return self._send(200, (WEB / "index.html").read_bytes(), "text/html; charset=utf-8")
        if self.path in ("/core/currency.js", "/core/resize.js"):
            return self._send(200, (HERE.parent / "_core" / "web" / self.path[6:]).read_bytes(), "application/javascript; charset=utf-8")
        if self.path == "/api/questions":
            return self._send(200, [{"index": i, "question": q["question"]} for i, q in enumerate(g.QUERY_BANK)])
        if self.path == "/api/health":
            return self._send(200, {"ok": True, "project": os.environ.get("UI_PROJECT"), "dry_run": STATE["provider"] is None})
        self._send(404, {"error": "not found"})

    def do_POST(self):
        if not guard.request_allowed(self.headers):
            return self._send(403, {"error": "forbidden"})
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if self.path == "/api/chat":
                return self._send(200, handle_chat(body))
            if self.path == "/api/load/start":
                return self._send(200, handle_load_start(body))
            if self.path == "/api/load/next":
                res = handle_load_next(body)
                return self._send(*((res[1], res[0]) if isinstance(res, tuple) else (200, res)))
            self._send(404, {"error": "not found"})
        except Exception as e:  # keep the UI informative
            self._send(500, {"error": str(e)})

    def log_message(self, *a):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--project-name", default=os.environ.get("ARIZE_UI_PROJECT_NAME", "Bank of Dan"))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    os.environ["UI_PROJECT"] = a.project_name

    from opentelemetry import trace
    if a.dry_run:
        from opentelemetry.sdk.trace import TracerProvider
        trace.set_tracer_provider(TracerProvider())
    else:
        for var in ("ARIZE_SPACE_ID", "ARIZE_API_KEY"):
            if not os.environ.get(var):
                raise SystemExit(f"Error: {var} is not set (see .env.example).")
        STATE["provider"] = g._register_tracer(a.project_name)
    STATE["tracer"] = trace.get_tracer("bank-of-dan-ui")
    print(f"Bank of Dan app on http://localhost:{a.port}  (project: {a.project_name}, dry_run={a.dry_run})")
    ThreadingHTTPServer(("127.0.0.1", a.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
