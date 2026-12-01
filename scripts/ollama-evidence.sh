#!/usr/bin/env bash
# Evidence for requirement R6b (dynamic model exchange) with a REAL local model runtime (Ollama).
# Needs the cluster from `scripts/demo-up.sh --with-ollama`. Sets the SIMULATED energy signal to GREEN, AMBER and RED,
# asks the assistant several different questions in each mode, and prints for every answer: route, model, guardrail
# result and whether the answer was flagged. Then it prints the failure counts. Nothing is hidden or filtered.
# Usage: scripts/ollama-evidence.sh [questions-per-mode]      (default 5; output also in ollama-evidence.txt)
set -uo pipefail
cd "$(dirname "$0")" || exit 1
# shellcheck source=scripts/demo-lib.sh
. ./demo-lib.sh
need kubectl; need curl
N="${1:-5}"
exec > >(tee "$(pwd)/../ollama-evidence.txt") 2>&1

QUESTIONS=("Should I buy this laptop now?" "Is this a good price?" "Should I wait for a lower price?" "What does the forecast say about this laptop?"
           "Is the price likely to drop soon?" "Why do you recommend this?" "Is it cheaper than last month?" "Can you explain the recommendation in simple words?")

kubectl -n "$NS" get deploy ollama >/dev/null 2>&1 || fail "no deployment 'ollama': start the cluster with scripts/demo-up.sh --with-ollama"
forward shopping-api "$API_PORT" 80
ops_del /ops/simulation >/dev/null

pod_node() { kubectl -n "$NS" get pod -l "$1" --field-selector=status.phase=Running -o jsonpath='{.items[0].spec.nodeName}' 2>/dev/null; }
ollama_on_pool() { local n; n="$(pod_node app.kubernetes.io/name=ollama)"; [ -n "$n" ] && [ "$(pool_of "$n")" = "$1" ]; }
ask() { curl -s --max-time 180 -X POST "http://127.0.0.1:$API_PORT/assistant/ask" -H 'Content-Type: application/json' \
          -d "{\"productId\": \"lap-001\", \"question\": \"$1\", \"sessionId\": \"ev-$RANDOM$RANDOM\"}"; }
trace_line() { ops_get /ops/traces | sed 's/}, {/}\n{/g' | grep "\"trace_id\": \"$1\"" | head -1; }
field() { printf '%s' "$2" | sed -n "s/.*\"$1\": *\"\{0,1\}\([^\",}]*\)\"\{0,1\}.*/\1/p"; }

TOTAL_ASKED=0; TOTAL_FLAGGED=0
run_mode() {   # run_mode <MODE> <count>
  local m="$1" n="$2" asked=0 flagged=0 models="" i q ans tid line route model guard fl lat
  echo "  answers in $m:"
  for ((i = 0; i < n; i++)); do
    q="${QUESTIONS[$((i % ${#QUESTIONS[@]}))]}"
    ans="$(ask "$q")"; tid="$(printf '%s' "$ans" | sed -n 's/.*"trace_id": *"\([^"]*\)".*/\1/p')"
    if [ -z "$tid" ]; then echo "    (no answer or timeout) question: $q"; asked=$((asked + 1)); continue; fi
    line="$(trace_line "$tid")"
    route="$(field route "$line")"; model="$(field model "$line")"; guard="$(field guardrail "$line")"; fl="$(field flagged "$line")"; lat="$(field latency_ms "$line")"
    [ "$model" = "null" ] || [ -z "$model" ] && model="none"
    printf '    mode=%-5s route=%-8s model=%-22s guardrail=%-28s flagged=%s latency_ms=%s\n' "$(field mode "$line")" "$route" "$model" "$guard" "$fl" "$lat"
    printf '      answer: %.200s\n' "$(printf '%s' "$ans" | sed -n 's/.*"answer": *"\(.*\)", *"label".*/\1/p')"
    asked=$((asked + 1)); [ "$fl" = "1" ] || [ "$fl" = "true" ] && flagged=$((flagged + 1))
    case " $models " in *" $model "*) ;; *) models="$models $model" ;; esac
  done
  echo "  SUMMARY $m: asked=$asked flagged_or_failed=$flagged models_seen:$models"
  TOTAL_ASKED=$((TOTAL_ASKED + asked)); TOTAL_FLAGGED=$((TOTAL_FLAGGED + flagged))
}
show_pods() { echo "  pods (pool of each node):"; kubectl -n "$NS" get pods -o wide --no-headers 2>/dev/null | awk '{printf "    %-44s %-10s %s\n", $1, $3, $7}'
              kubectl get nodes -l energy-pool -o jsonpath='{range .items[*]}{.metadata.name}{" pool="}{.metadata.labels.energy-pool}{" taints="}{range .spec.taints[*]}{.key}={.value}:{.effect}{" "}{end}{"\n"}{end}' | sed 's/^/    /'; }

log "ollama evidence $(date -u +%Y-%m-%dT%H:%M:%SZ): the energy signal is SIMULATED (set through /ops/simulation); the models are real"
echo "  configured models: $(kubectl -n "$NS" get configmap shopping-config -o jsonpath='GREEN={.data.SHOPPING_LOCAL_MODEL} AMBER={.data.SHOPPING_LOCAL_MODEL_AMBER}')"

log "GREEN: 200 gCO2e/kWh, 0.10 EUR/kWh"
ops_put /ops/simulation '{"intensity": 200, "price": 0.10}' >/dev/null
wait_for "mode GREEN and target standard" 90 is_target standard
wait_for "ollama on the standard pool" 180 ollama_on_pool standard
kubectl -n "$NS" rollout status deploy/ollama --timeout=300s
show_pods; run_mode GREEN "$N"

log "AMBER: 350 gCO2e/kWh: smaller model, flexible pods move to the eco pool"
ops_put /ops/simulation '{"intensity": 350, "price": 0.12}' >/dev/null
wait_for "mode AMBER" 60 is_mode AMBER
wait_for "ollama on the eco pool" 240 ollama_on_pool eco
kubectl -n "$NS" rollout status deploy/ollama --timeout=300s
show_pods; run_mode AMBER "$N"

log "RED: 520 gCO2e/kWh, 0.35 EUR/kWh: no model is called, the template answers"
ops_put /ops/simulation '{"intensity": 520, "price": 0.35}' >/dev/null
wait_for "mode RED" 60 is_mode RED
show_pods; run_mode RED 2

ops_del /ops/simulation >/dev/null
log "TOTAL: asked=$TOTAL_ASKED flagged_or_failed=$TOTAL_FLAGGED (a flagged answer means the output guardrail rejected the model twice and the template was used)"
echo "  Acceptance: GREEN -> local:<GREEN model>, AMBER -> local:<AMBER model>, RED -> model=none route=TEMPLATE; ollama pod on the eco pool in AMBER."
