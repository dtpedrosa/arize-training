#!/usr/bin/env sh
# Offline self-test of every vertical: failure rates, mode coverage, span structure. No network, no credentials.
set -eu
cd "$(dirname "$0")/.."
PY=.venv/bin/python
for d in retail_fernhill airline_wren pharma_meridian healthcare_harborview utilities_brightgrid telecom_nimbus insurance_lantern; do
  $PY -m _core.selftest "$d" | tail -1
done
