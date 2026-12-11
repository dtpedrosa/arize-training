#!/usr/bin/env sh
# Upload each vertical's Prompt Hub prompt (v1.0 + v2.0) and eval dataset to your Arize space.
# Needs: ARIZE_SPACE_ID in .env and the `ax` CLI authenticated (ax profiles create).
# Creates new assets by name; re-running against existing names may fail or duplicate.
set -eu
cd "$(dirname "$0")/.."
PY="$(pwd)/.venv/bin/python"
for d in retail_fernhill airline_wren pharma_meridian healthcare_harborview utilities_brightgrid telecom_nimbus insurance_lantern; do
  echo "== $d"
  (cd "$d" && "$PY" generator.py prompts --upload && "$PY" generator.py dataset --upload)
done
