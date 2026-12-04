# Video demonstration: script (target 4 min 45 s, limit 5 min)

The assignment asks for a video of at most five minutes that **proves** the claims about dynamic behaviour. Every claim is tied to something visible on the screen. The energy signal is **simulated** and all emission and energy values are **estimates**; say so once, in segment 9.

Preparation and recording steps: [DEMO.md](DEMO.md). The terminal run is produced by `bash scripts/record-demo.sh --no-build --keep --pause` (after a rehearsal that built the image); the evidence file `docs/evidence/demo-<date>.txt` is saved unedited (with `--with-ollama` the files are `demo-ollama-<date>.txt` and `ollama-<date>.txt`).

> **Status:** `scripts/record-demo.sh`, the operator page on a real cluster and Grafana panels 17 to 19 have not yet been run on a real kind cluster; the table says what the code does, not observed results. Check each segment in a rehearsal.

Requirements proved: **Running system**, **CI/CD**, **Observability**, **Carbon metrics**, **Dynamic redeployment**, **Model exchange**.

| # | Time | Show (window, command, URL) | Say (SK / EN) | Proves |
| --- | --- | --- | --- | --- |
| 1 | 0:00 to 0:25 | Browser, shop `http://localhost:8080`: catalogue (18 invented laptops; set a RAM or USB filter, tick two or three laptops for the comparison table), open a laptop (price history with the simulated market events and the simulated outlook), the green banner "Mode: GREEN". Ask the assistant "Should I buy now?" | **SK:** „Smart Shopping porovnáva ceny notebookov, radí kúpiť alebo počkať a vysvetľuje to AI asistentom. Systém beží na Kubernetes a prispôsobuje sa elektrickej sieti.“ **EN:** "Smart Shopping compares laptop prices, advises buy or wait, and explains it with an AI assistant. It runs on Kubernetes and adapts to the electricity grid." | Running system |
| 2 | 0:25 to 0:50 | Browser, GitHub Actions: a **green** run of "CI/CD" (the 1 Dec run reported by the authors, or the run after the final merge to `main`; pull-request runs publish no package, only pushes to `main` do) with all jobs (lint, tests, manifests, carbon experiment, image, deploy-kind); open the job list, then the package with the commit tag only if it exists | **SK:** „Každý commit prejde pipeline: testy na dvoch databázach, validácia manifestov, obraz označený hashom commitu a nasadenie do kind s dymovým testom.“ **EN:** "Every commit passes this pipeline: tests on two databases, manifest validation, an image tagged with the commit hash, and a deployment to kind with a smoke test." | CI/CD |
| 3 | 0:50 to 1:15 | Terminal (large font, clock visible): `kubectl get nodes -L energy-pool` and `kubectl -n shopping get pods -o wide` (the `record-demo.sh` GREEN snapshot). Browser: `http://localhost:8080/ops.html`, sign in with the token | **SK:** „Dva node pooly: standard a eco. Worker beží na standard uzle. Na operátorskej stránke je vidieť režim, cieľový pool a rozhodnutia riadiacej slučky.“ **EN:** "Two node pools: standard and eco. The worker runs on the standard node. The operator page shows the mode, the target pool and the control loop's decisions." | Running system, Dynamic redeployment |
| 4 | 1:15 to 1:40 | Browser, `/ops.html`: press **Dirty and expensive** (RED preset, 520 g; in Slovak „Špinavá a drahá“). Terminal next to it: `kubectl -n shopping get pods -o wide -w` | **SK:** „Simulujem špinavú a drahú sieť: 520 gCO2e/kWh a 0,35 EUR/kWh. Policy Engine prepne na RED.“ **EN:** "I simulate a dirty, expensive grid: 520 gCO2e per kWh and 0.35 EUR per kWh. The Policy Engine switches to RED." | Carbon metrics, Dynamic redeployment |
| 5 | 1:40 to 2:25 | Terminal: the worker pod terminating on `…-standard` and a new one starting on `…-eco` (cut the wait, say "cut" on screen, keep the clock). `/ops.html` card "Placement and worker pod": target pool `eco`, taint `blocked (NoExecute)` on the standard node | **SK:** „Placement Controller dá na standard uzol taint energy-role NoExecute cez Kubernetes API. Kubernetes worker vysťahuje a spustí na eco uzle. Aplikácia sa presunula sama.“ **EN:** "The Placement Controller puts the taint energy-role NoExecute on the standard node through the Kubernetes API. Kubernetes evicts the worker and starts it on the eco node. The application moved itself." | Dynamic redeployment |
| 6 | 2:25 to 2:50 | Browser, shop in RED: the banner shows RED; ask a new question, the answer is a template; banner "last answer: about 0 gCO2e (ESTIMATE)". Terminal: `route=TEMPLATE` line of `record-demo.sh` (with Ollama: the model name in GREEN, none in RED) | **SK:** „V RED asistent nevolá model, odpovedá zo šablóny, v odhade sa počíta ako 0 gCO2e. V GREEN odpovedá model.“ **EN:** "In RED the assistant calls no model and answers from a template, counted as 0 gCO2e in the estimate. In GREEN a model answers." | Model exchange, Carbon metrics |
| 7 | 2:50 to 3:40 | Browser, Grafana `http://localhost:3000`, dashboard "Smart Shopping - energy-adaptive operation": panels **Operating mode**, **Where the worker runs**, **Estimated emissions (jobs)**, **ESTIMATE: gCO2e per assistant answer (average by mode)**, **Assistant router decisions**, **Assistant answers by model and mode (model exchange)** (point at the change at the time of the switch) | **SK:** „Prometheus zbiera metriky z každého aplikačného podu (api, worker, controller). Vidno režim, uzol workera, odhadované emisie na odpoveď a rozhodnutia routera podľa režimu.“ **EN:** "Prometheus scrapes every application pod (api, worker, controller). You can see the mode, the node of the worker, estimated emissions per answer and the router decisions by mode." | Observability, Carbon metrics, Model exchange |
| 8 | 3:40 to 4:10 | Browser, `/ops.html`: press **Clean and cheap** (GREEN preset, 120 g; in Slovak „Čistá a lacná“). Terminal: worker returns to the standard node; shop banner GREEN, assistant answers with a model again | **SK:** „Signál sa vrátil: GREEN, eco pool sa zablokuje a worker sa vráti na standard.“ **EN:** "The signal is back: GREEN, the eco pool is blocked again and the worker returns to the standard node." | Dynamic redeployment, Model exchange |
| 9 | 4:10 to 4:45 | Terminal: the end of `record-demo.sh` with `[PASS]` lines (worker moved, worker returned, route changed, metrics in Prometheus). Then the README | **SK:** „Signál siete je simulovaný a emisie sú odhady z nastavených hodnôt, nie meranie. Kód, manifesty, pipeline a dôkazy sú v repozitári.“ **EN:** "The grid signal is simulated and the emissions are estimates from configured values, not measurements. Code, manifests, pipeline and evidence are in the repository." | Running system, all |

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

## What not to say

- Do not say emissions or energy are measured: they are estimates (tokens x Wh per token x intensity; configured power x duration x intensity).
- Do not say the grid signal is real: the script and the operator page set it (`SHOPPING_FEED=controlled`).
- Do not say a language model answered unless the cluster was started with `--with-ollama`; otherwise the stand-in model answered.
- The demonstration does not prove a general saving. The carbon experiment is one simulated trace ([carbon-experiment.md](carbon-experiment.md)).
- If something fails on camera, keep the take or say what failed; never present an earlier take as live.
