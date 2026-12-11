#!/usr/bin/env python3
"""
Demo hub: one landing page for every demo app. Starts and stops each app as a child process on its own port.

  python hub/app.py            # http://localhost:8090
Apps start in DRY-RUN by default (no export to Arize). Pick "Live" in the page to send traces to Arize.
"""
import argparse
import json
import os
import signal
import socket
import subprocess
import sys
import threading
import time
import http.client
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = Path(__file__).resolve().parent / "web"
PY = Path(sys.executable)   # apps run in the same virtualenv as the hub

# id, dir, port, display data. A fixed registry: the hub only ever launches these.
DEMOS = [
    dict(id="bank", host="bank", dir="acme_bank_support", port=8000, name="Bank of Dan", sector="Banking", assistant="Bank of Dan Assistant",
         use="Customer support: balances, limits, fees, disputes, wires", silent="Deflects or answers a different question",
         ink="#3B3FCC", bg="#ECEEFA", fg="#FFFFFF", mark="B"),
    dict(id="retail", host="fernhill", dir="retail_fernhill", port=8001, name="Fernhill", sector="Retail", assistant="Fern, shopping helper",
         use="Orders, sizing, stock, returns, promos", silent="Says an item is in stock when it is sold out; wrong return policy",
         ink="#0F2E22", bg="#D4F25F", fg="#0F2E22", mark="f"),
    dict(id="airline", host="wren", dir="airline_wren", port=8002, name="Wren Air", sector="Airline", assistant="Wren, travel assistant",
         use="Rebooking, fare rules, baggage, delays, miles", silent="Wrong baggage fee; says a Saver fare is refundable",
         ink="#0B2347", bg="#FFD9C7", fg="#FF6A3D", mark="W"),
    dict(id="pharma", host="meridian", dir="pharma_meridian", port=8003, name="Meridian Therapeutics", sector="Pharma", assistant="Meridian Care Assistant",
         use="Medicine information and patient support (fictional product)", silent="Reassures on a side effect; wrong missed-dose advice",
         ink="#23306B", bg="#E0F1EE", fg="#F2A93B", mark="M"),
    dict(id="health", host="harborview", dir="healthcare_harborview", port=8004, name="Harborview Health", sector="Healthcare", assistant="Harbor, care assistant",
         use="Appointments, lab results, coverage, bills, refills", silent="Calls an abnormal lab normal; wrong copay",
         ink="#16335E", bg="#DCE9F8", fg="#F26B5B", mark="H"),
    dict(id="utilities", host="brightgrid", dir="utilities_brightgrid", port=8005, name="Brightgrid Energy", sector="Utilities", assistant="Volt, energy assistant",
         use="Outages, bills, usage, payment plans, gas safety", silent="Says all clear during an outage; wrong amount due",
         ink="#12202B", bg="#D6F25E", fg="#12202B", mark="B"),
    dict(id="telecom", host="nimbus", dir="telecom_nimbus", port=8006, name="Nimbus Mobile", sector="Telecom", assistant="Nim, mobile assistant",
         use="Plans, data usage, roaming, upgrades, promos", silent="Confirms an expired promo; wrong roaming price",
         ink="#5B21B6", bg="#F4E4FF", fg="#E11D8F", mark="n"),
    dict(id="insurance", host="lantern", dir="insurance_lantern", port=8007, name="Lantern Insurance", sector="Insurance", assistant="Ember, claims assistant",
         use="Claim status, coverage, deductibles, repair shops", silent="Says a covered event is excluded; wrong claim status",
         ink="#152A4A", bg="#FFE9BF", fg="#F2A93B", mark="L"),
]
BY_ID = {d["id"]: d for d in DEMOS}
BY_HOST = {d["host"]: d for d in DEMOS}   # <host>.localhost:<hub port> proxies to that app
PROCS = {}   # id -> {"p": Popen, "live": bool, "log": Path, "t": start}
LOCK = threading.Lock()
HUB_URL = "http://localhost:8090"
HUB_PORT = 8090
HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailers", "transfer-encoding", "upgrade", "host", "content-length"}


def port_open(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.15):
            return True
    except OSError:
        return False


def health(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=0.6) as r:
            return json.load(r)
    except Exception:
        return {}


def tail(path, n=4):
    try:
        return [l.rstrip() for l in path.read_text(errors="replace").splitlines()[-n:]]
    except OSError:
        return []


def status(d):
    ent = PROCS.get(d["id"])
    up = port_open(d["port"])
    out = {"id": d["id"], "port": d["port"], "url": f"http://{d['host']}.localhost:{HUB_PORT}/", "state": "stopped", "mode": None, "project": None, "error": None, "managed": bool(ent)}
    if ent and ent["p"].poll() is None:
        out["state"] = "running" if up else "starting"
    elif ent and ent["p"].poll() is not None:
        out["state"] = "failed"
        out["error"] = " ".join(tail(ent["log"], 3)) or f"exited with code {ent['p'].returncode}"
        PROCS.pop(d["id"], None)
    elif up:
        out["state"] = "running"   # started outside the hub
    if out["state"] == "running":
        h = health(d["port"])
        out["mode"] = "dry-run" if h.get("dry_run") else ("live" if h else None)
        out["project"] = h.get("project")
    return out


def start(did, live):
    d = BY_ID[did]
    with LOCK:
        if status(d)["state"] in ("running", "starting"):
            return
        log = Path(f"/tmp/hub_{did}.log")
        cmd = [str(PY), "app.py", "--port", str(d["port"])] + ([] if live else ["--dry-run"])
        env = {**os.environ, "DEMO_HUB_URL": HUB_URL}
        p = subprocess.Popen(cmd, cwd=ROOT / d["dir"], stdout=open(log, "w"), stderr=subprocess.STDOUT, env=env, start_new_session=True)
        PROCS[did] = {"p": p, "live": live, "log": log, "t": time.time()}


def stop(did):
    with LOCK:
        ent = PROCS.pop(did, None)
        if ent and ent["p"].poll() is None:
            try:
                os.killpg(ent["p"].pid, signal.SIGTERM)
            except ProcessLookupError:
                pass


def stop_all(*_):
    for did in list(PROCS):
        stop(did)


def _local(host):
    h = (host or "")
    h = h.split("]")[0] + "]" if h.startswith("[") else h.split(":")[0]
    return h.lower() in ("localhost", "127.0.0.1", "[::1]") or h.lower().endswith(".localhost")


def request_allowed(headers):
    """Block cross-site POSTs and DNS rebinding: only localhost-style Host and Origin are accepted."""
    if not _local(headers.get("Host")):
        return False
    origin = headers.get("Origin")
    if origin and origin != "null":
        return _local(origin.split("://", 1)[-1].split("/")[0])
    return origin is None


class H(BaseHTTPRequestHandler):
    def _send(self, code, payload, ctype="application/json"):
        data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _app_for_host(self):
        h = (self.headers.get("Host") or "").split(":")[0].lower()
        sub = h[: -len(".localhost")] if h.endswith(".localhost") else ""
        return BY_HOST.get(sub)

    def _proxy(self, d):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n else None
        hdrs = {k: v for k, v in self.headers.items() if k.lower() not in HOP}
        try:
            c = http.client.HTTPConnection("127.0.0.1", d["port"], timeout=60)
            c.request(self.command, self.path, body=body, headers=hdrs)
            r = c.getresponse()
            data = r.read()
        except OSError:
            page = (f"<!doctype html><meta charset=utf-8><title>{d['name']} is not running</title>"
                    f"<body style='font:16px system-ui;padding:48px;max-width:560px'><h1>{d['name']} is not running</h1>"
                    f"<p>Start it from the <a href='{HUB_URL}/'>demo hub</a>.</p>").encode()
            return self._send(502, page, "text/html; charset=utf-8")
        self.send_response(r.status)
        for k, v in r.getheaders():
            if k.lower() not in HOP:
                self.send_header(k, v)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        d = self._app_for_host()
        if d:
            return self._proxy(d)
        p = self.path.split("?", 1)[0]
        if p in ("/", "/index.html"):
            return self._send(200, (WEB / "index.html").read_bytes(), "text/html; charset=utf-8")
        if p == "/api/demos":
            return self._send(200, [{**{k: v for k, v in d.items() if k not in ("dir",)}, **status(d)} for d in DEMOS])
        self._send(404, {"error": "not found"})

    def do_POST(self):
        if not request_allowed(self.headers):
            return self._send(403, {"error": "forbidden"})
        d = self._app_for_host()
        if d:
            return self._proxy(d)
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if self.path == "/api/start" and body.get("id") in BY_ID:
                start(body["id"], bool(body.get("live")))
                return self._send(200, {"ok": True})
            if self.path == "/api/stop" and body.get("id") in BY_ID:
                stop(body["id"])
                return self._send(200, {"ok": True})
            if self.path == "/api/stop-all":
                stop_all()
                return self._send(200, {"ok": True})
            self._send(404, {"error": "not found"})
        except Exception as e:
            self._send(500, {"error": str(e)})

    def log_message(self, *a):
        pass


def main():
    global HUB_URL, HUB_PORT
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8090)
    a = ap.parse_args()
    HUB_URL = f"http://localhost:{a.port}"
    HUB_PORT = a.port
    signal.signal(signal.SIGTERM, lambda *_: (stop_all(), sys.exit(0)))
    print(f"Demo hub on {HUB_URL}  (apps start in dry-run unless you choose Live)")
    try:
        ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop_all()


if __name__ == "__main__":
    main()
