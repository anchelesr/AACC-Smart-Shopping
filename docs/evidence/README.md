# Evidence from real runs

Put here only output that was produced by a real run, unedited. Nothing in this folder may be written by hand.

| File | Produced by | Shows |
| --- | --- | --- |
| `baseline-2026-12-03.txt` | the baseline commands of the final work | tests, kubeconform, promtool, carbon diff, PlantUML at the start of the final work |
| `final-checks-<date>.txt` | `bash scripts/final-checks.sh` (the latest is `final-checks-2026-12-04.txt`: 287 / 403 tests, all overlays, rules, linters, PlantUML, carbon diff; a failing test run now makes the script report a failure) | the same checks at the end (tests on SQLite and PostgreSQL, all overlays, promtool rules and config, actionlint, yamllint, shellcheck, PlantUML, carbon diff) |
| `ui/` | `scripts/ui_screenshots.py`, `scripts/ops_screenshots.py` | screenshots of the shopper UI and the operator page; the cluster and the signal are simulated, node and pod names in the operator-page pictures are set by hand |
| `demo-<date>.txt` | `bash scripts/record-demo.sh` | **not yet produced**: mode, taints, pods before and after, route and model, emission metrics, PASS/FAIL (overwritten by a later run on the same day); with `--with-ollama`: `demo-ollama-<date>.txt` and `ollama-<date>.txt`; with `--local`: `demo-local-dryrun-<date>.txt` (no cluster, pods do not move) |

`scripts/demo-scenario.sh` and `scripts/ollama-evidence.sh` write `demo-evidence.txt` and `ollama-evidence.txt` to the repository root; copy them here if you want to keep them.

The energy signal in these runs is simulated (`/ops/simulation`); the models are real only in the Ollama runs.
