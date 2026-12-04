#!/usr/bin/env bash
# Local SLO check: starts the application on this computer (python -m shopping --demo, simulated cluster), runs scripts/load.py in GREEN and
# in RED and writes the unedited output to docs/evidence/slo-local-<date>.txt.
# THIS IS A LOCAL RUN, NOT THE CLUSTER: one process, SQLite in memory, no pod limits, no network between client and server.
#   scripts/slo-local.sh [--rps 20] [--duration 30]
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
RPS=20; DURATION=30
while [ $# -gt 0 ]; do case "$1" in --rps) RPS="$2"; shift ;; --duration) DURATION="$2"; shift ;; *) echo "unknown option $1"; exit 2 ;; esac; shift; done
PORT=${SLO_PORT:-18090}; BASE="http://127.0.0.1:$PORT"; TOKEN=demo-ops-token
OUT="docs/evidence/slo-local-$(date +%F).txt"
export PYTHONPATH=src SHOPPING_FEED=controlled SHOPPING_CLUSTER=fake
python3 -m shopping --demo --port "$PORT" --interval 3600 > /tmp/slo-local-app.log 2>&1 &
APP=$!
trap 'kill $APP 2>/dev/null' EXIT
for _ in $(seq 1 60); do curl -sf "$BASE/health/ready" >/dev/null 2>&1 && break; sleep 0.5; done
setsig() { curl -s -X PUT -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -d "$1" "$BASE/ops/simulation" >/dev/null; curl -s -X POST -H "Authorization: Bearer $TOKEN" "$BASE/ops/step" >/dev/null; }
mode() { curl -s "$BASE/status" | python3 -c "import json,sys; print(json.load(sys.stdin)['mode'])"; }
{
  echo "SLO under load, LOCAL RUN (not the Kubernetes cluster)"
  echo "date (UTC): $(date -u +%Y-%m-%dT%H:%M:%SZ)   commit: $(git rev-parse --short HEAD 2>/dev/null || echo unknown)"
  echo "Note: one process on this computer (python -m shopping --demo, simulated cluster, SQLite in memory); client and server share the CPU."
  echo "      The energy signal is SIMULATED. The numbers show that the application keeps its p95 limit in GREEN and RED on this machine;"
  echo "      they say nothing about the cluster (pod limits, network, PostgreSQL). Machine: $(python3 -c 'import os,platform; print(platform.machine(), os.cpu_count(), "CPUs, Python", platform.python_version())')"
  echo
  echo "### GREEN (simulated signal 120 gCO2e/kWh, 0.10 EUR/kWh, renewable)"
  setsig '{"intensity":120,"price":0.10,"renewable":true}'; echo "mode: $(mode)"
  python3 scripts/load.py --base "$BASE" --rps "$RPS" --duration "$DURATION" --label GREEN; echo "[exit code: $?]"
  echo
  echo "### RED (simulated signal 520 gCO2e/kWh, 0.35 EUR/kWh, not renewable)"
  setsig '{"intensity":520,"price":0.35,"renewable":false}'; echo "mode: $(mode)"
  python3 scripts/load.py --base "$BASE" --rps "$RPS" --duration "$DURATION" --label RED; echo "[exit code: $?]"
  echo
  echo "### metrics after the runs (HTTP histogram, 5xx share)"
  curl -s -H "Authorization: Bearer $TOKEN" "$BASE/metrics" | grep -E '^shopping_http_request_duration_seconds_count' | grep -v '/metrics'
} 2>&1 | tee "$OUT"
echo "written to $OUT"
