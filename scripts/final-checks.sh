#!/usr/bin/env bash
# Runs every static and automated check of the project and writes the real output to docs/evidence/final-checks-<date>.txt.
# Needs on the PATH: python3 + requirements, kustomize, kubeconform, promtool, actionlint, yamllint, shellcheck, java + PLANTUML_JAR.
# Optional: SHOPPING_TEST_POSTGRES=<url of a throw-away database> to run the tests on PostgreSQL too.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
OUT="docs/evidence/final-checks-$(date +%F).txt"
FAILS=0
exec > >(tee "$OUT") 2>&1
run() {   # run <description> <command...>: prints the command, its real output and its exit code
  echo; echo "### \$ $*"; "$@"; local rc=$?; echo "[exit code: $rc]"; [ $rc -eq 0 ] || FAILS=$((FAILS + 1)); return 0
}
sh_run() { echo; echo "### \$ $1"; bash -c "$1"; local rc=$?; echo "[exit code: $rc]"; [ $rc -eq 0 ] || FAILS=$((FAILS + 1)); return 0; }

echo "Final checks of branch $(git rev-parse --abbrev-ref HEAD), commit $(git rev-parse --short HEAD)"
echo "date (UTC): $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "Note: the energy signal, prices and emissions are simulated and estimated, not measured."
run python3 --version
sh_run "set -o pipefail; env -u SHOPPING_TEST_POSTGRES python3 -m pytest -q 2>&1 | tail -4   # SQLite"
if [ -n "${SHOPPING_TEST_POSTGRES:-}" ]; then sh_run "set -o pipefail; python3 -m pytest -q 2>&1 | tail -4   # with SHOPPING_TEST_POSTGRES set (PostgreSQL 16)"; else echo; echo "(PostgreSQL run skipped: SHOPPING_TEST_POSTGRES is not set)"; fi
for d in deploy/k8s/base deploy/k8s/overlays/kind deploy/k8s/overlays/ollama deploy/k8s/monitoring deploy/k8s/overlays/kind/metrics-server deploy/k8s/jobs; do
  sh_run "kustomize build $d | kubeconform -strict -summary -kubernetes-version 1.31.0"
done
run promtool check rules deploy/k8s/monitoring/rules.yml
sh_run "t=\$(mktemp -d) && cp deploy/k8s/monitoring/rules.yml \$t/rules.yml && echo dummy > \$t/token && sed -e \"s#/etc/prometheus/rules.yml#\$t/rules.yml#\" -e \"s#/etc/prometheus-secret/token#\$t/token#\" deploy/k8s/monitoring/prometheus.yml > \$t/prometheus.yml && promtool check config \$t/prometheus.yml   # the token file is a dummy: only the syntax is checked"
sh_run "actionlint .github/workflows/*.yml"
sh_run "yamllint -d relaxed .github deploy | grep -c error | sed 's/^/yamllint errors: /'; yamllint -d relaxed .github deploy | grep -B1 error; test \$(yamllint -d relaxed .github deploy | grep -c error) -eq 0"
sh_run "shellcheck -x -S warning scripts/*.sh"
sh_run "cd docs/diagrams && java -DPLANTUML_LIMIT_SIZE=8192 -jar \"\$PLANTUML_JAR\" -checkonly *.puml detail/*.puml 2>&1 | grep -v -e JAVA_TOOL -e _JAVA_OPTIONS; echo files checked: \$(ls *.puml detail/*.puml | wc -l)"
sh_run "PYTHONPATH=src python3 scripts/carbon_experiment.py --out /tmp/carbon-final.md >/dev/null && diff docs/carbon-experiment.md /tmp/carbon-final.md && echo 'carbon experiment: diff is empty'"
echo; if [ "$FAILS" -eq 0 ]; then echo "OVERALL: all checks passed"; else echo "OVERALL: $FAILS check(s) FAILED"; fi
exit "$FAILS"
