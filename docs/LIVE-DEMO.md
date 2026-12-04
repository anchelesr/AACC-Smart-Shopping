# Live demo, 5 December 2026 (about 8 minutes)

The signal is **simulated** and every energy, emission and cost figure is an **ESTIMATE**; say so once at the start. The in-cluster load, the autoscaler and the mode query were run on a real kind cluster on 4 Dec 2026 ([evidence](evidence/demo-2026-12-04-193149.txt)); the Grafana panels and the operator scenarios were not yet seen on the cluster: rehearse them. After rebuilding the image run `kubectl -n shopping rollout restart deploy/shopping-api deploy/shopping-controller deploy/shopping-worker` (the tag `shopping:dev` stays the same, so pods are not replaced otherwise).

## Pre-flight (start 15 minutes before)

1. `bash scripts/demo-up.sh` (or `bash scripts/record-demo.sh --keep` for a full rehearsal that also leaves the port-forwards open). Docker Desktop running, WSL 2 terminal in `~/AACC-Smart-Shopping`.
2. `kubectl -n shopping get pods -o wide` shows every pod `Running` (api, worker, controller, postgres, prometheus, grafana); `kubectl -n kube-system get deploy metrics-server` is `1/1`; `kubectl -n shopping get hpa` shows a CPU reading, not `<unknown>`.
3. Port-forwards: `kubectl -n shopping port-forward svc/shopping-api 8080:80`, `svc/grafana 3000:3000`, `svc/prometheus 9090:9090` (three terminals or `--keep`).
4. Browser tabs: shop `http://localhost:8080`; operator `http://localhost:8080/ops.html` (token `demo-ops-token`, signed in); Grafana `http://localhost:3000` (dashboard "Smart Shopping - energy-adaptive operation", anonymous read-only; admin login `admin` / `demo-grafana-password`); GitHub Actions with the green run.
5. Set the simulated signal to GREEN (operator page: *Clean and cheap*) and wait until the banner says GREEN.
6. Ollama only if the models were pulled before (`--with-ollama`); otherwise the assistant is the stand-in and the page says so.
7. Fallback open in another window: `docs/evidence/demo-2026-12-04.txt` and `docs/evidence/ui/`.

## Scenario (GREEN, RED, load, GREEN)

| Min | Do | Say |
| --- | --- | --- |
| 0:00 | Shop: catalogue, open a laptop, click *Explain the recommendation*. Point at route SMALL and the model `local:stand-in: stand-in (template, not a language model)`. | "Smart Shopping advises buy or wait. The assistant only phrases what the rules decided. Signal and prices are simulated." |
| 1:00 | Operator page, card *Try it*: press **Dirty and expensive** (RED: 520 g, 0.35 EUR/kWh). Terminal: `kubectl -n shopping get pods -o wide -w`. | "The Policy Engine takes the stricter of carbon and price: RED." |
| 2:00 | Wait until the worker pod terminates on the standard node and starts on the eco node (up to about 1 minute). Operator card *Where the background work runs*: target pool `eco`. Shop: ask a new question, route TEMPLATE. | "The Placement Controller taints the standard pool; Kubernetes moves the worker. In RED no model is called." |
| 3:30 | Terminal: `kubectl -n shopping delete job shopping-load --ignore-not-found; kubectl apply -k deploy/k8s/jobs` (40 requests/s for 180 s, through the Service; delete first, otherwise a Job left from a rehearsal makes `apply` a no-op). Then `watch -n 5 'kubectl -n shopping get hpa; kubectl -n shopping get pods -l app.kubernetes.io/name=shopping-api -o wide'`. | "The load runs inside the cluster against the Service, so a new replica can take part." |
| 5:00 | HPA should show `REPLICAS 2` (on 4 Dec it took about 2 min 45 s under load). The Job ends around 6:35; then `kubectl -n shopping logs job/shopping-load` (SLO verdict and *served by pod* with two pods). Grafana: **API latency p95** with the SLO line, **Operating mode**. | "p95 stays under 2 s (NFR-01); the second pod served requests." |
| 6:30 | Operator page: **Clean and cheap** (GREEN). Terminal: worker returns to the standard pool. Shop: assistant answers with SMALL again. Operator card *AI assistant and energy use*: columns model / API / SCI. | "Back to GREEN. A template answer is cheap, not free: the API overhead is counted." |
| 7:30 | Optional: operator *Play scenario* (Evening peak) while you take questions. | "A scenario steps through the situations by itself; the shopper sees the banner and the answer type change." |

## If the cluster fails

Say what failed. Show `docs/evidence/demo-2026-12-04.txt` (all six checks of that run PASS, 4 Dec 2026, simulated signal; `record-demo.sh` does not overwrite it, a same-day re-run gets a time suffix), the screenshots in `docs/evidence/ui/` and `bash scripts/record-demo.sh --local --load` (no cluster; pods do not move, those checks print SKIP).

## Likely questions (answers from the code)

1. **Why is the eco node the same hardware?** In kind it is an ordinary second node with a label; nothing is measured on it. The eco pool stands for greener capacity; the saving shown is a placement decision with assumed power factors (`scheduler.POWER_W`: 65 W standard, 45 W eco), not a hardware difference.
2. **Why is an answer in RED not 0 g?** Template, cache and refusal call no model, but the API still uses CPU. `sci.py` adds `E_api = P_api x duration x CPU share` (65 W, 0.25: assumptions) to every answer. The saving is mainly that no model is called.
3. **Why an HPA, and why does the load use the Service instead of a port-forward?** `kubectl port-forward` pins every request to one pod, so a new replica never serves anything. The Job in `deploy/k8s/jobs` goes through the Service, which spreads the requests; the HPA (1 to 3, CPU 70 %) needs metrics-server, vendored for kind.
4. **Why not Kepler or CodeCarbon?** On a virtualised or local cluster Kepler falls back to an estimation model, so it would not give a measurement either, and CodeCarbon measures only the Python process it runs in, not the cluster ([observability.md](observability.md), "Measuring energy"). Both stay design only ([ADR-014](adr/ADR-014.md)); our figures are configured-factor estimates and are labelled as such.
5. **Why no Kafka, CronJobs or GitOps in the deployment?** The pull path on the database is enough for one cluster: the event bus is implemented and tested in memory ([ADR-012](adr/ADR-012.md)); forecast jobs run as Deployments with leases and deadlines instead of CronJobs; delivery is push-based from GitHub Actions to kind ([ADR-005](adr/ADR-005.md), [ADR-009](adr/ADR-009.md)).
6. **What is simulated and what is an estimate?** Simulated: the grid signal (`PUT /ops/simulation`), prices, laptop specifications, market events, the eco pool. Estimated: all gCO2e, kWh, SCI and cost figures (configured power and token factors times the simulated intensity and price). Measured: latency, request counts, replica counts and where pods run.

## Two execution flows, step by step

**1. Signal change to a new node.** `PUT /ops/simulation` (`api.py`) sets the simulated sample of `ControlledFeed` (`energy.py`). The controller pod runs `Application.step_control` (`service.py`) every few seconds (5 s in the kind overlay, 30 s by default): `CarbonMonitor.collect` reads and stores the sample -> `PolicyEngine.evaluate` (`policy.py`: thresholds, hysteresis, the stricter of carbon and price wins, an operator override first) writes the new row of `operating_mode_state` -> `PlacementController.reconcile` (`placement.py`) reads the target pool that `PolicyEngine.evaluate` stored with the mode -> `KubernetesApiCluster.set_blocked` (`placement.py`) puts the taint `energy-role=blocked:NoExecute` on the other pool through the Kubernetes API -> Kubernetes evicts the worker pod (it has no toleration) and the scheduler starts it on the node that is not tainted -> the worker loop (`step_work`, `service.py`) records the new pod and node in its heartbeat, shown on `/ops/runtime` and the operator page.

**2. "Explain the recommendation".** The browser calls `POST /assistant/ask` (`api.py`) -> `LlmGateway.ask` (`llm/gateway.py`): input guardrail, then `Router.decide` (value of a call against the cost in tokens, energy, carbon and price under the current mode; `ModelByMode` in `llm/providers.py` names the model for the mode) -> the route SMALL or LARGE calls a provider (`llm/providers.py`: `OpenAICompatibleProvider` for Ollama or an external model, or `StandInLocalModel`), CACHE reuses an earlier answer, TEMPLATE and REFUSED call no model -> the output guardrail (inside `LlmGateway._call`, one retry) checks every number against the evidence and falls back to the template -> a row in `traces` (route, model, estimated Wh and gCO2e, mode) -> the answer with route, model and mode is shown in the shop.
