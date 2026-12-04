#!/usr/bin/env bash
# One command for the video: builds, creates the kind cluster, deploys, opens the port-forwards and walks through
# GREEN -> RED -> GREEN, printing proof at every step. The whole output is saved unedited to docs/evidence/demo-<date>.txt (--local: demo-local-dryrun-<date>.txt).
#
#   scripts/record-demo.sh [--pause] [--with-ollama] [--no-build] [--keep] [--local] [--load] [--load-in-cluster]
#
#   --pause        wait for Enter before every step, so you can comment while recording
#   --with-ollama  the same scenario with real local models (also runs scripts/ollama-evidence.sh; output in docs/evidence/ollama-<date>.txt)
#   --no-build     reuse the image and the cluster that already exist (faster second take)
#   --keep         do not stop the port-forwards at the end (Grafana and Prometheus stay open for the video)
#   --load         during the RED phase run scripts/load.py (default 20 requests/s for 60 s; LOAD_RPS and LOAD_SECONDS change it), write its result into the
#                  evidence and check that p95 stays within the SLO (2 s, NFR-01). On a cluster the state of the autoscaler is printed before, during and after.
#   --load-in-cluster  during the RED phase run the Kubernetes Job deploy/k8s/jobs (scripts/load.py INSIDE the cluster against the Service shopping-api; defaults
#                  40 requests/s for 180 s with a 30 s ramp; LOAD_IC_RPS, LOAD_IC_SECONDS and LOAD_IC_RAMP change them). Every 15 s the script writes
#                  `kubectl get hpa` and `kubectl get pods -l app.kubernetes.io/name=shopping-api -o wide`, and at the end the log of the Job. The check
#                  "HPA scaled up DURING the load and the new replica served requests" needs at least 2 different pods in the X-Served-By distribution.
#                  Not available with --local (reported as SKIP). The plain --load (through a port-forward to one pod) is unchanged.
#   --local        dry run WITHOUT a cluster: starts the application on this computer (simulated cluster). Pods do not move, so
#                  the checks that need a real cluster are reported as SKIP, never as PASS.
#
# The energy signal is SIMULATED (PUT /ops/simulation); emissions are ESTIMATES. Ports: API 8080, Grafana 3000, Prometheus 9090.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
ROOT="$(pwd)"

PAUSE=0; OLLAMA=0; BUILD=1; KEEP=0; LOCAL=0; LOAD=0; LOAD_IC=0
LOAD_IC_RPS="${LOAD_IC_RPS:-40}"; LOAD_IC_SECONDS="${LOAD_IC_SECONDS:-180}"; LOAD_IC_RAMP="${LOAD_IC_RAMP:-30}"
LOAD_RPS="${LOAD_RPS:-20}"; LOAD_SECONDS="${LOAD_SECONDS:-60}"
for a in "$@"; do
  case "$a" in
    --pause) PAUSE=1 ;; --with-ollama) OLLAMA=1 ;; --no-build) BUILD=0 ;; --keep) KEEP=1 ;; --local) LOCAL=1 ;; --load) LOAD=1 ;; --load-in-cluster) LOAD_IC=1 ;;
    -h|--help) sed -n '2,22p' "$0"; exit 0 ;;
    *) echo "unknown option: $a (see --help)"; exit 2 ;;
  esac
done
[ "$LOCAL" = 1 ] && [ "$OLLAMA" = 1 ] && { echo "--local and --with-ollama cannot be combined (no cluster, no models)"; exit 2; }

export API_PORT=8080 GRAFANA_PORT="${GRAFANA_PORT:-3000}" PROM_PORT="${PROM_PORT:-9090}"
# shellcheck source=scripts/demo-lib.sh
. "$ROOT/scripts/demo-lib.sh"
log()  { printf '\n[%s] %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*"; }      # plain text: the evidence file stays readable
ok()   { printf '  OK   %s\n' "$*"; }
hpa_has_reading() { [ -n "$(kubectl -n "$NS" get hpa shopping-api -o jsonpath='{.status.currentMetrics[0].resource.current.averageUtilization}' 2>/dev/null)" ]; }
show_hpa() {   # show_hpa <label>: kubectl get hpa and the API pods (cluster only)
  [ "$LOCAL" = 1 ] && return 0
  echo "  --- $1 at $(date '+%Y-%m-%d %H:%M:%S') ---"
  echo "  kubectl -n $NS get hpa:"; kubectl -n "$NS" get hpa 2>&1 | sed 's/^/    /'
  echo "  API pods:"; kubectl -n "$NS" get pods -l app.kubernetes.io/name=shopping-api -o wide 2>&1 | sed 's/^/    /'
}
wait_hpa_reading() { local end=$((SECONDS + $1)); while [ $SECONDS -lt $end ]; do hpa_has_reading && return 0; sleep 3; done; return 1; }

DATE="$(date +%F)"
EVID="$ROOT/docs/evidence"; mkdir -p "$EVID"
OUTFILE="$EVID/demo-$DATE.txt"
[ "$OLLAMA" = 1 ] && OUTFILE="$EVID/demo-ollama-$DATE.txt"
[ "$LOCAL" = 1 ] && OUTFILE="$EVID/demo-local-dryrun-$DATE.txt"   # a dry run is not the cluster evidence
# never overwrite earlier evidence from the same day
if [ -e "$OUTFILE" ]; then OUTFILE="${OUTFILE%.txt}-$(date +%H%M%S).txt"; fi
exec > >(tee "$OUTFILE") 2>&1

APP_PID=""
stop_all() { cleanup; [ -n "$APP_PID" ] && kill "$APP_PID" 2>/dev/null; return 0; }
trap stop_all EXIT

# ------------------------------------------------------------------ 1. tools
log "Step 1: checking the tools"
MISSING=()
command -v curl >/dev/null 2>&1 || MISSING+=("curl")
[ "$LOAD" = 1 ] && { command -v python3 >/dev/null 2>&1 || MISSING+=("python3 (needed by --load: scripts/load.py)"); }
if [ "$LOCAL" = 1 ]; then
  command -v python3 >/dev/null 2>&1 || MISSING+=("python3")
else
  for t in docker kind kubectl; do command -v "$t" >/dev/null 2>&1 || MISSING+=("$t"); done
  if command -v docker >/dev/null 2>&1 && ! docker info >/dev/null 2>&1; then MISSING+=("docker (installed, but the Docker daemon is not running: start Docker Desktop)"); fi
fi
if [ "${#MISSING[@]}" -gt 0 ]; then
  echo "  MISSING:"; printf '    - %s\n' "${MISSING[@]}"
  cat <<'HELP'
  How to install:
    macOS:    brew install --cask docker && brew install kind kubectl
    Windows:  install Docker Desktop (WSL 2 integration on), then in the WSL terminal: see docs/DEMO.md (kind, kubectl)
    Linux:    https://kind.sigs.k8s.io/docs/user/quick-start/#installation and https://kubernetes.io/docs/tasks/tools/
  Nothing was changed. Install the missing tools and run the script again.
HELP
  exit 1
fi
ok "all tools found ($( [ "$LOCAL" = 1 ] && echo "local mode: curl, python3" || echo "docker, kind, kubectl, curl"))"
echo "  date: $DATE   mode: $([ "$LOCAL" = 1 ] && echo "LOCAL dry run, simulated cluster" || echo "kind cluster")   ollama: $OLLAMA   load: $LOAD"
echo "  The energy signal in this recording is SIMULATED; all gCO2e values are ESTIMATES."

# ------------------------------------------------------------------ 2. system up
if [ "$LOCAL" = 1 ]; then
  log "Step 2: starting the application locally (simulated cluster: pods do not really move)"
  SHOPPING_FEED=controlled SHOPPING_CLUSTER=fake NODE_NAME=standard-1 POD_NAME=local-worker-simulated SHOPPING_ROLE=all \
  SHOPPING_INITIAL_POLICY='{"dwell_minutes": 0, "consecutive": 1}' SHOPPING_MODE_CACHE_SECONDS=1 PYTHONPATH="$ROOT/src" \
    python3 -m shopping --demo --port "$API_PORT" --interval 3 >/dev/null 2>&1 &
  APP_PID=$!
else
  if [ "$BUILD" = 1 ]; then
    log "Step 2a: building the image (docker build -q)"
    docker build -q -t shopping:dev . || { echo "  FAIL: docker build"; exit 1; }
    if [ "$OLLAMA" = 1 ]; then docker build -q -t shopping-ollama:dev deploy/ollama || { echo "  FAIL: docker build of the Ollama image"; exit 1; }; fi
  fi
  log "Step 2b: kind cluster (deploy/kind/kind-config.yaml)"
  kind get clusters 2>/dev/null | grep -qx shopping || kind create cluster --config deploy/kind/kind-config.yaml || { echo "  FAIL: kind create cluster"; exit 1; }
  kubectl config use-context kind-shopping >/dev/null
  kind load docker-image shopping:dev --name shopping
  [ "$OLLAMA" = 1 ] && kind load docker-image shopping-ollama:dev --name shopping
  log "Step 2c: deploying $([ "$OLLAMA" = 1 ] && echo overlays/ollama || echo overlays/kind)"
  if [ "$OLLAMA" = 1 ]; then kubectl apply -k deploy/k8s/overlays/ollama; else kubectl apply -k deploy/k8s/overlays/kind; fi
  kubectl -n "$NS" rollout status statefulset/postgres --timeout=300s
  log "Step 2c-2: metrics-server for the autoscaler (deploy/k8s/overlays/kind/metrics-server, v0.7.2, kube-system)"
  kubectl apply -k deploy/k8s/overlays/kind/metrics-server
  for d in shopping-api shopping-worker shopping-controller prometheus grafana; do kubectl -n "$NS" rollout status "deploy/$d" --timeout=300s || { echo "  FAIL: $d is not Ready"; exit 1; }; done
  if kubectl -n kube-system rollout status deploy/metrics-server --timeout=180s; then METRICS_SERVER=1; else METRICS_SERVER=0; echo "  (metrics-server is not Ready: the autoscaler has no readings)"; fi
  [ "$OLLAMA" = 1 ] && { kubectl -n "$NS" rollout status deploy/ollama --timeout=600s || { echo "  FAIL: ollama is not Ready"; exit 1; }; }
  ok "all deployments are Ready"
  [ "${METRICS_SERVER:-0}" = 1 ] && wait_hpa_reading 150
  show_hpa "autoscaler after the deployment"
  log "Step 2d: port-forwards"
  forward shopping-api "$API_PORT" 80
  forward grafana "$GRAFANA_PORT" 3000
  forward prometheus "$PROM_PORT" 9090
fi
for _ in $(seq 1 60); do curl -s -o /dev/null "http://127.0.0.1:$API_PORT/health/live" && break; sleep 1; done
curl -s -o /dev/null "http://127.0.0.1:$API_PORT/health/live" || { echo "  FAIL: the API does not answer on port $API_PORT"; exit 1; }
ok "API:        http://localhost:$API_PORT   (shop; operator page: http://localhost:$API_PORT/ops.html, token: $OPS_TOKEN)"
[ "$LOCAL" = 1 ] || { ok "Grafana:    http://localhost:$GRAFANA_PORT"; ok "Prometheus: http://localhost:$PROM_PORT"; }

# ------------------------------------------------------------------ helpers
RESULTS=()
check() {   # check <PASS|FAIL|SKIP> <text>
  RESULTS+=("$1|$2"); printf '  [%s] %s\n' "$1" "$2"
}
step() { log "$*"; [ "$PAUSE" = 1 ] && { read -r -p "  (Enter to run) " _ </dev/tty; }; return 0; }
until_ok() {   # until_ok <seconds> <command...>
  local end=$((SECONDS + $1)); shift
  while [ $SECONDS -lt $end ]; do "$@" >/dev/null 2>&1 && return 0; sleep 2; done
  return 1
}
route_of()  { printf '%s' "$1" | sed -n 's/.*"route": *"\([A-Z]*\)".*/\1/p'; }
model_of()  { printf '%s' "$1" | sed -n 's/.*"model": *"\([^"]*\)".*/\1/p'; }
gco2e_of()  { printf '%s' "$1" | sed -n 's/.*"est_gco2e": *\([0-9.eE+-]*\).*/\1/p'; }
ask() {
  curl -s --max-time 180 -X POST "http://127.0.0.1:$API_PORT/assistant/ask" -H 'Content-Type: application/json' \
    -d "{\"productId\": \"lap-001\", \"question\": \"$1\", \"sessionId\": \"rec-$RANDOM$RANDOM\", \"lang\": \"en\"}"
}
LAST_ROUTE=""; QN=0
QUESTIONS=("Should I buy this laptop now?" "Is this a good price?" "Should I wait for a lower price?")   # different questions, so the answer cache does not hide the route
snapshot() {   # snapshot <label>
  echo "  --- snapshot: $1 at $(date '+%Y-%m-%d %H:%M:%S') ---"
  echo "  operating mode (GET /ops/mode):"; ops_get /ops/mode | head -c 400 | sed 's/^/    /'; echo
  if [ "$LOCAL" = 1 ]; then
    echo "  nodes and pods: SIMULATED cluster (local mode), from GET /ops/runtime:"; ops_get /ops/runtime | head -c 700 | sed 's/^/    /'; echo
  else
    echo "  nodes (kubectl get nodes -L energy-pool):"; kubectl get nodes -L energy-pool | sed 's/^/    /'
    echo "  taints:"; for n in $(kubectl get nodes -l energy-pool -o jsonpath='{.items[*].metadata.name}'); do printf '    %-22s pool=%-9s taints=%s\n' "$n" "$(pool_of "$n")" "$(taint_of "$n")"; done
    echo "  pods (kubectl get pods -o wide):"; kubectl -n "$NS" get pods -o wide | sed 's/^/    /'
  fi
  local ans; ans="$(ask "${QUESTIONS[$((QN % 3))]}")"; QN=$((QN + 1))
  LAST_ROUTE="$(route_of "$ans")"
  local mdl; mdl="$(model_of "$ans")"; [ "$mdl" = "local:stand-in" ] && mdl="local:stand-in [stand-in (template, not a language model)]"
  echo "  assistant: route=${LAST_ROUTE:-?} model=$mdl mode=$(mode) est_gco2e=$(gco2e_of "$ans") (ESTIMATE, model component only)"
  echo "  emission metrics (ESTIMATES, from /metrics):"
  ops_get /metrics | grep -E '^shopping_(job_estimated_emissions_gco2e_total|assistant_estimated_gco2e_per_answer_(sum|count)|operating_mode\{|placement_target\{)' | sed 's/^/    /'
}
prom_has() { curl -s --max-time 10 --get "http://127.0.0.1:$PROM_PORT/api/v1/query" --data-urlencode "query=$1" | grep -q '"result":\[{'; }

# ------------------------------------------------------------------ 3. scenario
ops_del /ops/simulation >/dev/null
step "Act 1: GREEN (simulated 120 gCO2e/kWh, 0.10 EUR/kWh): normal operation on the standard pool"
ops_put /ops/simulation '{"intensity": 120, "price": 0.10, "renewable": false}' >/dev/null
until_ok 120 is_mode GREEN && until_ok 90 is_target standard || echo "  (GREEN or target standard not reached in time)"
[ "$LOCAL" = 1 ] || until_ok 180 worker_on_pool standard
snapshot "GREEN (before)"; GREEN_ROUTE="$LAST_ROUTE"
[ "$LOCAL" = 1 ] || WORKER_BEFORE="$(worker_node)"

step "Act 2: RED (simulated 520 gCO2e/kWh, 0.35 EUR/kWh): the assistant stops calling a model, the worker moves to the eco pool"
ops_put /ops/simulation '{"intensity": 520, "price": 0.35, "renewable": false}' >/dev/null
until_ok 120 is_mode RED || echo "  (RED not reached in time)"
until_ok 90 is_target eco || echo "  (target eco not reached in time)"
MOVED=1; if [ "$LOCAL" = 0 ]; then until_ok 240 worker_on_pool eco && MOVED=0; fi
snapshot "RED (after the move)"; RED_ROUTE="$LAST_ROUTE"
[ "$LOCAL" = 0 ] && echo "  worker node: ${WORKER_BEFORE:-?} -> $(worker_node)"

LOAD_RC=-1; LOAD_P95=""
if [ "$LOAD" = 1 ]; then
  step "Load in RED: scripts/load.py, $LOAD_RPS requests/s for $LOAD_SECONDS s (the SLO of NFR-01: p95 <= 2 s)"
  [ "$LOCAL" = 1 ] && echo "  LOCAL run: one process on this computer; this is not the cluster."
  [ "$LOCAL" = 0 ] && echo "  note: kubectl port-forward sends all requests to ONE API pod, so the load is not spread over the replicas; the autoscaler averages over all of them."
  show_hpa "autoscaler BEFORE the load"
  python3 "$ROOT/scripts/load.py" --base "http://127.0.0.1:$API_PORT" --rps "$LOAD_RPS" --duration "$LOAD_SECONDS" --label RED --json /tmp/record-demo-load.json &
  LOAD_PID=$!
  if [ "$LOCAL" = 0 ]; then
    while kill -0 "$LOAD_PID" 2>/dev/null; do sleep 15; show_hpa "autoscaler DURING the load"; done
  fi
  wait "$LOAD_PID"; LOAD_RC=$?
  LOAD_P95="$(sed -n 's/.*"p95_s": *\([0-9.eE+-]*\).*/\1/p' /tmp/record-demo-load.json 2>/dev/null | head -1)"
  [ "$LOCAL" = 0 ] && { echo "  (waiting 45 s for the autoscaler to react)"; sleep 45; show_hpa "autoscaler AFTER the load"; }
  echo "  mode during the load: $(mode)"
fi

IC_STATE="not-run"; IC_PODS=0; IC_RC=-1; IC_MAX_REPLICAS=0; IC_LOG=""
if [ "$LOAD_IC" = 1 ] && [ "$LOCAL" = 0 ]; then
  step "Load in RED, INSIDE the cluster: Job shopping-load, $LOAD_IC_RPS requests/s for $LOAD_IC_SECONDS s (ramp $LOAD_IC_RAMP s) against the Service shopping-api"
  echo "  The Job sends the requests to the Service, which spreads them over all ready API replicas (a port-forward would pin them to one pod)."
  show_hpa "autoscaler BEFORE the in-cluster load"
  kubectl -n "$NS" delete job shopping-load --ignore-not-found >/dev/null 2>&1
  kubectl kustomize deploy/k8s/jobs \
    | sed -e '/name: LOAD_RPS$/{n;s/value:.*/value: "'"$LOAD_IC_RPS"'"/}' -e '/name: LOAD_SECONDS$/{n;s/value:.*/value: "'"$LOAD_IC_SECONDS"'"/}' -e '/name: LOAD_RAMP$/{n;s/value:.*/value: "'"$LOAD_IC_RAMP"'"/}' \
    | kubectl apply -f - || echo "  FAIL: could not create the Job"
  IC_END=$((SECONDS + LOAD_IC_SECONDS + 300)); IC_NEXT=0
  while [ $SECONDS -lt $IC_END ]; do
    ok_n="$(kubectl -n "$NS" get job shopping-load -o jsonpath='{.status.succeeded}' 2>/dev/null)"; bad_n="$(kubectl -n "$NS" get job shopping-load -o jsonpath='{.status.failed}' 2>/dev/null)"
    [ -n "$ok_n" ] && { IC_STATE="succeeded"; break; }; [ -n "$bad_n" ] && { IC_STATE="failed"; break; }
    if [ $SECONDS -ge $IC_NEXT ]; then
      show_hpa "autoscaler DURING the in-cluster load"
      rep="$(kubectl -n "$NS" get hpa shopping-api -o jsonpath='{.status.currentReplicas}' 2>/dev/null)"; [ "${rep:-0}" -gt "$IC_MAX_REPLICAS" ] 2>/dev/null && IC_MAX_REPLICAS="$rep"
      IC_NEXT=$((SECONDS + 15))
    fi
    sleep 3
  done
  [ "$IC_STATE" = "not-run" ] && IC_STATE="timeout"
  echo "  Job state: $IC_STATE   (highest replica count seen by the autoscaler during the load: $IC_MAX_REPLICAS)"
  IC_LOG="$(kubectl -n "$NS" logs job/shopping-load 2>&1)"
  echo "  --- log of the Job (scripts/load.py inside the cluster) ---"; printf '%s\n' "$IC_LOG" | sed 's/^/    /'
  IC_PODS="$(printf '%s' "$IC_LOG" | sed -n 's/.*\[\([0-9][0-9]*\) pod(s)\].*/\1/p' | tail -1)"; IC_PODS="${IC_PODS:-0}"
  [ "$IC_STATE" = "succeeded" ] && IC_RC=0 || IC_RC=1
  show_hpa "autoscaler AFTER the in-cluster load"
fi

step "Act 3: back to GREEN (simulated 120 gCO2e/kWh): the worker returns to the standard pool"
ops_put /ops/simulation '{"intensity": 120, "price": 0.10, "renewable": false}' >/dev/null
until_ok 120 is_mode GREEN || echo "  (GREEN not reached in time)"
until_ok 90 is_target standard || echo "  (target standard not reached in time)"
BACK=1; if [ "$LOCAL" = 0 ]; then until_ok 240 worker_on_pool standard && BACK=0; fi
snapshot "GREEN (again)"; GREEN2_ROUTE="$LAST_ROUTE"
[ "$LOCAL" = 0 ] && echo "  worker node: $(worker_node)"

# ------------------------------------------------------------------ 4. Prometheus and verdict
step "Evidence: Prometheus"
PROM_OK=1; SETTLE_S=-1; SETTLE_MODE=""
if [ "$LOCAL" = 0 ]; then
  echo "  (waiting up to 90 s for the scrape)"
  until_ok 90 prom_has 'shopping_operating_mode' && until_ok 90 prom_has 'shopping_assistant_estimated_gco2e_per_answer_count' && PROM_OK=0
  # The scrape interval is 5 s and the pods are scraped at different moments, so right after a switch one pod can still report the old mode.
  # Repeat the query over ALL pods (value 1 = active) until it returns a single mode (at most 90 s) and record how long that took.
  MODE_Q='max by (mode) (shopping_operating_mode == 1)'; SETTLE_S=-1; SETTLE_MODE=""; t0=$SECONDS
  while [ $((SECONDS - t0)) -le 90 ]; do
    res="$(curl -s --max-time 10 --get "http://127.0.0.1:$PROM_PORT/api/v1/query" --data-urlencode "query=$MODE_Q")"
    n="$(printf '%s' "$res" | grep -o '"mode":"[A-Z]*"' | wc -l)"
    if [ "$n" = 1 ]; then SETTLE_S=$((SECONDS - t0)); SETTLE_MODE="$(printf '%s' "$res" | sed -n 's/.*"mode":"\([A-Z]*\)".*/\1/p')"; break; fi
    sleep 2
  done
  echo "  mode query over all pods: $MODE_Q"
  echo "    returned a single mode ($SETTLE_MODE) after $SETTLE_S s of repeating it (-1 = not within 90 s); last answer: $(printf '%s' "$res" | head -c 300)"
  for q in 'max by (mode) (shopping_operating_mode{role="controller"} == 1)' 'max by (mode) (shopping_assistant_estimated_gco2e_per_answer_count)' 'max by (mode, component) (shopping_assistant_estimated_gco2e_by_component_total)' 'max(shopping_job_estimated_emissions_gco2e_total)'; do
    printf '  query %s\n    ' "$q"; curl -s --max-time 10 --get "http://127.0.0.1:$PROM_PORT/api/v1/query" --data-urlencode "query=$q" | head -c 600; echo
  done
fi

if [ "$OLLAMA" = 1 ]; then
  step "Real models: scripts/ollama-evidence.sh (its own port-forward on 18080)"
  API_PORT=18080 bash "$ROOT/scripts/ollama-evidence.sh" 5
  cp "$ROOT/ollama-evidence.txt" "$EVID/ollama-$DATE.txt" && ok "saved docs/evidence/ollama-$DATE.txt"
fi
ops_del /ops/simulation >/dev/null

log "RESULT ($(date '+%Y-%m-%d %H:%M:%S'))"
if [ "$LOCAL" = 1 ]; then
  check SKIP "worker moved to the eco pool (needs the kind cluster; run without --local)"
  check SKIP "worker returned to the standard pool (needs the kind cluster)"
  check SKIP "metrics are in Prometheus (needs the kind cluster)"
  check SKIP "Prometheus shows one current mode after the switch back to GREEN (needs the kind cluster)"
else
  if [ "$MOVED" = 0 ]; then check PASS "worker moved to the eco pool in RED"; else check FAIL "worker moved to the eco pool in RED"; fi
  if [ "$BACK" = 0 ]; then check PASS "worker returned to the standard pool in GREEN"; else check FAIL "worker returned to the standard pool in GREEN"; fi
  if [ "$PROM_OK" = 0 ]; then check PASS "metrics (mode, gCO2e per answer) are in Prometheus"; else check FAIL "metrics (mode, gCO2e per answer) are in Prometheus"; fi
  if [ "$SETTLE_S" -ge 0 ] && [ "$SETTLE_MODE" = GREEN ]; then check PASS "Prometheus shows ONE current mode (GREEN) after the switch back, settled after $SETTLE_S s"
  else check FAIL "Prometheus shows ONE current mode (GREEN) after the switch back (settled: $SETTLE_S s, mode: ${SETTLE_MODE:-none}; -1 = not within 90 s)"; fi
fi
if [ "$LOAD" = 1 ]; then
  if [ "$LOAD_RC" = 0 ]; then check PASS "SLO p95 holds in RED (p95 ${LOAD_P95:-?} s <= 2 s at $LOAD_RPS requests/s for $LOAD_SECONDS s$([ "$LOCAL" = 1 ] && echo ", LOCAL run, not the cluster"))"
  else check FAIL "SLO holds in RED (load.py exit code $LOAD_RC: p95 of the whole mix ${LOAD_P95:-?} s; the insights p95 or the error rate may be over the limit, see the load output above)"; fi
fi
if [ "$LOAD_IC" = 1 ]; then
  if [ "$LOCAL" = 1 ]; then
    check SKIP "HPA scaled up DURING the load and the new replica served requests (needs the kind cluster; --load-in-cluster is not run with --local)"
    check SKIP "SLO holds in RED, in cluster (needs the kind cluster)"
  else
    if [ "${IC_PODS:-0}" -ge 2 ] 2>/dev/null; then check PASS "HPA scaled up DURING the load and the new replica served requests ($IC_PODS different pods in X-Served-By, up to $IC_MAX_REPLICAS replicas)"
    else check FAIL "HPA scaled up DURING the load and the new replica served requests (only ${IC_PODS:-0} pod(s) in X-Served-By; Job state $IC_STATE; highest replica count $IC_MAX_REPLICAS)"; fi
    if [ "$IC_RC" = 0 ]; then check PASS "SLO holds in RED, in cluster (Job shopping-load: load.py verdict HOLDS, $LOAD_IC_RPS requests/s for $LOAD_IC_SECONDS s)"
    else check FAIL "SLO holds in RED, in cluster (Job state $IC_STATE: see the log of the Job above)"; fi
  fi
fi
if [ "$LOCAL" = 0 ]; then
  if [ "${METRICS_SERVER:-0}" = 1 ] && hpa_has_reading; then check PASS "autoscaler shopping-api reports a CPU reading (metrics-server works)"
  else check SKIP "autoscaler shopping-api has no CPU reading (metrics-server not ready; the API keeps its replicas)"; fi
fi
if [ -n "$GREEN_ROUTE" ] && [ -n "$RED_ROUTE" ] && [ "$GREEN_ROUTE" != "$RED_ROUTE" ] && [ "$GREEN2_ROUTE" != "TEMPLATE" ]; then
  check PASS "assistant route changed in RED and recovered: GREEN=$GREEN_ROUTE, RED=$RED_ROUTE, GREEN again=$GREEN2_ROUTE"
else
  check FAIL "assistant route changed in RED and recovered: GREEN=${GREEN_ROUTE:-?}, RED=${RED_ROUTE:-?}, GREEN again=${GREEN2_ROUTE:-?}"
fi
FAILS=0; for r in "${RESULTS[@]}"; do [ "${r%%|*}" = FAIL ] && FAILS=$((FAILS + 1)); done
echo "  signal: SIMULATED; emissions: ESTIMATES. Evidence saved unedited in ${OUTFILE#"$ROOT"/}"
if [ "$FAILS" -gt 0 ]; then echo "  OVERALL: FAIL ($FAILS check(s) failed)"; RC=1; else echo "  OVERALL: PASS (checks marked SKIP were not run)"; RC=0; fi

if [ "$KEEP" = 1 ] && [ "$LOCAL" = 0 ]; then
  echo "  --keep: port-forwards stay open. Press Ctrl+C to stop them."; trap - EXIT; wait
fi
exit "$RC"
