#!/usr/bin/env sh
# One-command setup: virtualenv, dependencies, .env, and a health check.
# Safe to re-run. macOS or Linux (on Windows use WSL).
set -eu
cd "$(dirname "$0")"

pick_python() {
  for c in python3.13 python3.12 python3.11 python3.10 python3; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)' 2>/dev/null; then
      echo "$c"; return 0
    fi
  done
  return 1
}

if ! PYBIN=$(pick_python); then
  echo "Error: Python 3.10 or newer is required. Install it (https://www.python.org/downloads/ or 'brew install python') and re-run ./setup.sh" >&2
  exit 1
fi

if [ ! -x .venv/bin/python ]; then
  echo "Creating .venv with $($PYBIN -V)"
  if command -v uv >/dev/null 2>&1; then uv venv --python "$PYBIN" .venv; else "$PYBIN" -m venv .venv; fi
fi

echo "Installing dependencies"
if command -v uv >/dev/null 2>&1; then
  uv pip install --quiet --python .venv/bin/python -r requirements.txt
else
  .venv/bin/python -m pip install --quiet --upgrade pip
  .venv/bin/python -m pip install --quiet -r requirements.txt
fi

if [ ! -f .env ]; then cp .env.example .env; echo "Created .env (add your Arize keys later; dry run needs none)"; fi

.venv/bin/python scripts/doctor.py
echo
echo "Next: make hub    (opens the demo hub at http://localhost:8090)"
