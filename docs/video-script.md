# Video demonstration: script (target 4 min 45 s, limit 5 min)

The assignment asks for a video of at most five minutes that **proves** the claims about dynamic behaviour. Every claim is tied to something visible on the screen. The energy signal is **simulated** and all emission and energy values are **estimates**; say so once, in segment 9.

Preparation and recording steps: [DEMO.md](DEMO.md). The terminal run is produced by `bash scripts/record-demo.sh --no-build --keep --pause` (after a rehearsal that built the image); the evidence file `docs/evidence/demo-<date>.txt` is saved unedited (with `--with-ollama` the files are `demo-ollama-<date>.txt` and `ollama-<date>.txt`).

> **Status:** `scripts/record-demo.sh --load` ran on a real kind cluster on 4 December 2026 and all checks passed ([demo-2026-12-04.txt](evidence/demo-2026-12-04.txt)); the operator page and Grafana panels 17 to 26 (SLO line, error rate, SCI, cost, idle baseline) have not yet been checked on the cluster. Check each segment in a rehearsal.

Requirements proved: **Running system**, **CI/CD**, **Observability**, **Carbon metrics**, **Dynamic redeployment**, **Model exchange**.

| # | Time | Show (window, command, URL) | Say | Proves |
| --- | --- | --- | --- | --- |
| 1 | 0:00 to 0:25 | Browser, shop `http://localhost:8080`: catalogue (18 invented laptops; set a RAM or USB filter, tick two or three laptops for the comparison table), open a laptop (price history with the simulated market events and the simulated outlook), the green banner "Mode: GREEN". Ask the assistant "Should I buy now?" | "Smart Shopping compares laptop prices, advises buy or wait, and explains it with an AI assistant. It runs on Kubernetes and adapts to the electricity grid." | Running system |
| 2 | 0:25 to 0:50 | Browser, GitHub Actions: a **green** run of "CI/CD" (the 1 Dec run reported by the authors, or the run after the final merge to `main`; pull-request runs publish no package, only pushes to `main` do) with all jobs (lint, tests, manifests, carbon experiment, image, deploy-kind); open the job list, then the package with the commit tag only if it exists | "Every commit passes this pipeline: tests on two databases, manifest validation, an image tagged with the commit hash, and a deployment to kind with a smoke test." | CI/CD |
| 3 | 0:50 to 1:15 | Terminal (large font, clock visible): `kubectl get nodes -L energy-pool` and `kubectl -n shopping get pods -o wide` (the `record-demo.sh` GREEN snapshot). Browser: `http://localhost:8080/ops.html`, sign in with the token | "Two node pools: standard and eco. The worker runs on the standard node. The operator page shows the mode, the target pool and the control loop's decisions." | Running system, Dynamic redeployment |
| 4 | 1:15 to 1:40 | Browser, `/ops.html`: press **Dirty and expensive** (RED preset, 520 g). Terminal next to it: `kubectl -n shopping get pods -o wide -w` | "I simulate a dirty, expensive grid: 520 gCO2e per kWh and 0.35 EUR per kWh. The Policy Engine switches to RED." | Carbon metrics, Dynamic redeployment |
| 5 | 1:40 to 2:25 | Terminal: the worker pod terminating on `…-standard` and a new one starting on `…-eco` (cut the wait, say "cut" on screen, keep the clock). `/ops.html` card "Placement and worker pod": target pool `eco`, taint `blocked (NoExecute)` on the standard node | "The Placement Controller puts the taint energy-role NoExecute on the standard node through the Kubernetes API. Kubernetes evicts the worker and starts it on the eco node. The application moved itself." | Dynamic redeployment |
| 6 | 2:25 to 2:50 | Browser, shop in RED: the banner shows RED; ask a new question, the answer is a template; banner "last answer: about 0 gCO2e (ESTIMATE)". Terminal: `route=TEMPLATE` line of `record-demo.sh` (with Ollama: the model name in GREEN, none in RED) | "In RED the assistant calls no model and answers from a template, counted as 0 gCO2e in the estimate. In GREEN a model answers." | Model exchange, Carbon metrics |
| 7 | 2:50 to 3:50 | Browser, Grafana `http://localhost:3000`, dashboard "Smart Shopping - energy-adaptive operation": panels **Operating mode**, **Where the worker runs**, **Estimated emissions (jobs)**, **ESTIMATE: gCO2e per assistant answer (average by mode)**, **Assistant router decisions**, **Assistant answers by model and mode (model exchange)** (point at the change at the time of the switch); then, in about 15 s, the new panels: **API latency p95** with the red SLO line at 2 s and **Error rate (5xx share)**, **ESTIMATE: SCI per answer / per forecast job** and **ESTIMATE: electricity cost (EUR)** | "Prometheus scrapes every application pod (api, worker, controller). You can see the mode, the node of the worker, estimated emissions per answer and the router decisions by mode. (Only if the dashboard shows it:) the p95 latency is below the 2-second SLO line and the 5xx error rate is zero. SCI and electricity cost are estimates from configured values, not measurements." | Observability, Carbon metrics, Model exchange |
| 8 | 3:50 to 4:15 | Browser, `/ops.html`: press **Clean and cheap** (GREEN preset, 120 g). Terminal: worker returns to the standard node; shop banner GREEN, assistant answers with a model again | "The signal is back: GREEN, the eco pool is blocked again and the worker returns to the standard node." | Dynamic redeployment, Model exchange |
| 9 | 4:15 to 4:45 | Terminal: the end of `record-demo.sh` with `[PASS]` lines (worker moved, worker returned, route changed, metrics in Prometheus; when the run used `--load`: `[PASS] SLO p95 holds in RED` and the `kubectl get hpa` lines before and after). Then the README | "The grid signal is simulated and the emissions are estimates from configured values, not measurements. Code, manifests, pipeline and evidence are in the repository." | Running system, all |

Total 4:45. If you run long, shorten segment 3 and the waiting in segment 5 (cut it, but say "cut").

## Claim and proof

| Claim | Proof on screen | Source |
| --- | --- | --- |
| Runs on Kubernetes with two node pools | `kubectl get nodes -L energy-pool`, `get pods -o wide` | `deploy/kind/kind-config.yaml`, `deploy/k8s` |
| A signal change moves the workload | worker pod on the standard node, then on the eco node; taint `energy-role=blocked:NoExecute` | `placement.py`, `record-demo.sh` |
| The model is exchanged by mode | route and model of the answer in GREEN and RED; Grafana router panel | `llm/gateway.py`, `llm/providers.py` |
| CI/CD exists and works | green GitHub Actions run, image tagged with the commit | `.github/workflows/ci-cd.yml` |
| Monitoring exists | Grafana dashboard with live data | `deploy/k8s/monitoring` |
| Emissions per answer and per job | banner, `/ops.html`, Grafana panels (ESTIMATE) | [carbon-adaptation.md](carbon-adaptation.md) |
| SCI per answer and per job, electricity cost, idle baseline (all ESTIMATES) | Grafana panels 21 to 26, cards on `/ops.html` | `src/shopping/sci.py`, [carbon-adaptation.md](carbon-adaptation.md) |
| The latency SLO holds under load | p95 panel with the SLO line; `[PASS] SLO p95 holds in RED` of `record-demo.sh --load` (run on 4 Dec 2026, see the evidence file) | `scripts/load.py`, [observability.md](observability.md) |
| The state of the autoscaler is visible | `kubectl get hpa` before and after `--load` (run on 4 Dec 2026: 1 replica before, 2 after) | `deploy/k8s/base/hpa.yaml`, [ADR-005](adr/ADR-005.md) |

## What not to say

- Do not say emissions or energy are measured: they are estimates (tokens x Wh per token x intensity; configured power x duration x intensity). The same holds for the SCI (the embodied part uses assumed hardware figures) and for the electricity cost (estimated kWh x a simulated price).
- Do not say the autoscaler or the SLO was proven on the cluster unless the evidence file of `record-demo.sh --load` exists; the local run only shows the application, not the cluster.
- Do not say the grid signal is real: the script and the operator page set it (`SHOPPING_FEED=controlled`).
- Do not say a language model answered unless the cluster was started with `--with-ollama`; otherwise the stand-in model answered.
- The demonstration does not prove a general saving. The carbon experiment is one simulated trace ([carbon-experiment.md](carbon-experiment.md)).
- If something fails on camera, keep the take or say what failed; never present an earlier take as live.
