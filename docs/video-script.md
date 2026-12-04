# Video: screen recording of one script run (at most 5 minutes, no editing)

The video is **one unedited screen recording** of `record-demo.sh` running on the kind cluster, with **captions** instead of a voice-over (the captions below are added as on-screen text while recording, for example with OBS text sources, not by cutting the video). Nothing is cut: if the run is slower than planned, shorten the load (see below) rather than the video.

## Preparation (before pressing Record)

1. A rehearsal has built the image and left the cluster in place (`bash scripts/record-demo.sh --keep`, then `bash scripts/demo-down.sh` only if you want a clean start). Screen: terminal left or full screen with a large font and a visible clock; browser with the shop and `/ops.html` signed in on the right.
2. Command (Ubuntu/WSL terminal in the repository):

```
LOAD_IC_SECONDS=120 LOAD_IC_RAMP=20 bash scripts/record-demo.sh --no-build --pause --load-in-cluster
```

`--pause` waits for Enter before every act, so each caption can be shown for as long as needed. In the 4 December run (60 s load through a port-forward, cluster already built) the part from Act 1 to the verdict took 2 min 5 s; with a 120 s load the run is estimated at 3.5 to 4 minutes **(estimate: confirm in the rehearsal and lower `LOAD_IC_SECONDS` if the total exceeds 4:45)**. `--load-in-cluster` has not yet been run on the cluster.
3. The evidence file `docs/evidence/demo-<date>.txt` is written unedited by the script; commit it.

## Captions (in the order the script prints them)

| Time (estimate) | Screen | Caption |
| --- | --- | --- |
| 0:00 | Step 1 and 2 output, tools found, all deployments Ready, `kubectl get hpa` | "Smart Shopping on a local kind cluster (two node pools). Grid signal: SIMULATED. All gCO2e, kWh and cost values: ESTIMATES." |
| 0:20 | Act 1 snapshot: mode GREEN, worker on the standard node, assistant route SMALL, model `local:stand-in [stand-in (template, not a language model)]` | "GREEN: normal operation. The assistant model is a stand-in (a template), not a language model." |
| 0:40 | Act 2: mode RED, taint on the standard node, worker on the eco node, route TEMPLATE | "RED (520 gCO2e/kWh, 0.35 EUR/kWh, simulated): the Placement Controller taints the standard pool, Kubernetes moves the worker, the assistant calls no model." |
| 1:10 | Load in RED, inside the cluster: `kubectl get hpa` and the API pods every 15 s | "40 requests/s (here 120 s) from a Job inside the cluster, through the Service. CPU rises, the autoscaler adds a replica." |
| 3:00 | Log of the Job: SLO verdict and `served by pod` with at least two pods | "p95 within 2 s (NFR-01) and the new replica served requests: see the X-Served-By counts." |
| 3:20 | Act 3: back to GREEN, worker returns to the standard node | "GREEN again: the worker returns to the standard pool." |
| 3:40 | Prometheus evidence: one mode after N seconds; `RESULT` with `[PASS]` lines | "Prometheus shows one current mode; every check is PASS or SKIP, none FAIL. Evidence saved unedited in docs/evidence." |
| 4:00 | Browser (still, no cut): Grafana panels Operating mode, API latency p95 with the SLO line, gCO2e per answer split model / API; then `/ops.html` card *AI assistant and energy use* | "Observability: mode, latency against the SLO, estimated emissions split into model and API overhead." |
| 4:30 | GitHub Actions: green run | "Every commit passes CI/CD: tests, manifests, image, deployment to kind with a smoke test." |

Total about 4:30 to 4:45 (estimate).

## Claim and proof

| Claim | Proof on screen | Source |
| --- | --- | --- |
| Two node pools; a signal change moves the workload | worker node before and after, taint `energy-role=blocked:NoExecute` | `placement.py`, `record-demo.sh` |
| The model is exchanged by mode | route and model of the answer in GREEN and RED | `llm/gateway.py`, `llm/providers.py` |
| The autoscaler works under load that really reaches new replicas | `kubectl get hpa`, requests per pod in the Job log (run on the cluster on 4 Dec 2026, see the evidence file) | `deploy/k8s/jobs`, `scripts/load.py` |
| The latency SLO holds | Job log verdict, Grafana p95 with the SLO line | `scripts/load.py`, [observability.md](observability.md) |
| CI/CD and monitoring exist | green Actions run, Grafana dashboard with data | `.github/workflows/ci-cd.yml`, `deploy/k8s/monitoring` |

## What not to say

- Emissions and energy are estimates, not measurements (including SCI and cost); the grid signal is simulated.
- The answers come from a stand-in (a template), not a language model, unless the cluster was started with `--with-ollama`.
- A template answer is cheap, not free: the API overhead is counted.
- Do not claim the autoscaler or the in-cluster load was proven until the evidence file of a `--load-in-cluster` run exists.
- If something fails on camera, keep the take and say what failed; never present an earlier take as live.
