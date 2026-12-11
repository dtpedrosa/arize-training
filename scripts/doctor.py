"""Environment check. Run: make doctor   (or .venv/bin/python scripts/doctor.py)
Exit code 1 only for problems that block dry-run use; missing Arize credentials are warnings."""
import importlib.util
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORTS = {8090: "hub", 8000: "bank", 8001: "retail", 8002: "airline", 8003: "pharma", 8004: "health",
         8005: "utilities", 8006: "telecom", 8007: "insurance"}
bad = warn = 0


def ok(m): print(f"  ok    {m}")
def note(m):
    global warn; warn += 1; print(f"  WARN  {m}")
def fail(m):
    global bad; bad += 1; print(f"  FAIL  {m}")


print("Demo suite doctor")
if sys.version_info >= (3, 10): ok(f"Python {sys.version.split()[0]}")
else: fail(f"Python {sys.version.split()[0]} is too old, need 3.10+")

if sys.prefix != sys.base_prefix: ok("running inside a virtualenv")
else: note("not inside .venv. Use .venv/bin/python, or run: make setup")

for mod, pkg in [("arize.otel", "arize-otel"), ("opentelemetry.sdk.trace", "opentelemetry-sdk"),
                 ("openinference.semconv.trace", "openinference-semantic-conventions"), ("dotenv", "python-dotenv")]:
    try:
        found = importlib.util.find_spec(mod) is not None
    except ModuleNotFoundError:
        found = False
    ok(pkg) if found else fail(f"missing {pkg}. Run: make setup")

env = ROOT / ".env"
vals = {}
if env.exists():
    for line in env.read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1); vals[k.strip()] = v.strip()
    ok(".env found")
else:
    note(".env missing. Run: make setup")
have_keys = all(vals.get(k) for k in ("ARIZE_SPACE_ID", "ARIZE_API_KEY")) or all(os.environ.get(k) for k in ("ARIZE_SPACE_ID", "ARIZE_API_KEY"))
if have_keys: ok("ARIZE_SPACE_ID and ARIZE_API_KEY are set (Live mode available)")
else: note("Arize credentials not set. Dry run works; set them in .env to send traces (Live mode)")

ax = shutil.which("ax")
if ax:
    ok("ax CLI found")
    r = subprocess.run([ax, "profiles", "list"], capture_output=True, text=True)
    if r.returncode == 0: ok("ax profile configured")
    else: note("no ax profile. Run: ax profiles create")
else:
    note("ax CLI not installed (only needed to upload prompts and datasets). Install: uv tool install arize-ax-cli")

busy = []
for port, name in PORTS.items():
    with socket.socket() as s:
        s.settimeout(0.2)
        if s.connect_ex(("127.0.0.1", port)) == 0: busy.append(f"{port} ({name})")
ok("ports 8000-8007 and 8090 are free") if not busy else note("already in use: " + ", ".join(busy) + ". Fine if the hub is already running.")

print()
print("Ready." if not bad else f"{bad} problem(s) to fix above.", f"{warn} warning(s)." if warn else "")
sys.exit(1 if bad else 0)
