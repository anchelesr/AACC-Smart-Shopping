# Evidence from real runs

Put here only output that was produced by a real run, unedited. Nothing in this folder may be written by hand.

| File | Produced by | Shows |
| --- | --- | --- |
| `baseline-2026-12-03.txt` | the baseline commands of the final work | tests, kubeconform, promtool, carbon diff, PlantUML at the start of the final work |
| `final-checks-<date>.txt` | `bash scripts/final-checks.sh` (the latest is `final-checks-2026-12-04.txt`: 307 / 429 tests, all overlays, rules, linters, PlantUML, carbon diff; a failing test run now makes the script report a failure) | the same checks at the end (tests on SQLite and PostgreSQL, all overlays, promtool rules and config, actionlint, yamllint, shellcheck, PlantUML, carbon diff) |
| `slo-local-<date>.txt` | `bash scripts/slo-local.sh` (the latest is `slo-local-2026-12-04.txt`) | `scripts/load.py` at 20 requests/s for 30 s in GREEN and in RED against ONE local process (simulated cluster and signal, client and server share the CPU): p50/p95/p99 per route, error rate, SLO verdict. It is not a cluster measurement |
| `demo-local-dryrun-<date>.txt` | `bash scripts/record-demo.sh --local --load` | a dry run without a cluster: GREEN, RED with load, GREEN; the cluster checks show SKIP, the SLO check and the route change show PASS |
| `ui/` | `scripts/ui_screenshots.py`, `scripts/ops_screenshots.py` | screenshots of the shopper UI and the operator page; the cluster and the signal are simulated, node and pod names in the operator-page pictures are set by hand |
| `demo-<date>.txt` | `bash scripts/record-demo.sh` | produced on 4 Dec 2026 (`record-demo.sh --load` on kind, all PASS): mode, taints, pods before and after, route and model, emission metrics, PASS/FAIL (overwritten by a later run on the same day); with `--with-ollama`: `demo-ollama-<date>.txt` and `ollama-<date>.txt`; with `--local`: `demo-local-dryrun-<date>.txt` (no cluster, pods do not move) |

`scripts/demo-scenario.sh` and `scripts/ollama-evidence.sh` write `demo-evidence.txt` and `ollama-evidence.txt` to the repository root; copy them here if you want to keep them.

The files of 4 December 2026 for the SLO, SCI, cost and autoscaling work were produced on the working tree after commit 61fe8ad (on top of 5766646) and before the follow-up commit with the review fixes, so the commit hash printed in `slo-local-2026-12-04.txt` and `final-checks-2026-12-04.txt` is 61fe8ad, not the commit that contains the files (`demo-local-dryrun-2026-12-04.txt` prints none).

The energy signal in these runs is simulated (`/ops/simulation`); the models are real only in the Ollama runs.
