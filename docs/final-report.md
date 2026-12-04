---
title: "Smart Shopping: Final Report"
---

# Smart Shopping: Final Report

**Price Analysis, Discount Prediction and Energy-Aware Recommendations** (AI Architecture and Cloud Computing, project A)\
**Authors:** Linda Vincelová, Angelika Rischáneková\
**Date:** 4 December 2026\
**Repository:** https://github.com/anchelesr/AACC-Smart-Shopping

The grid signal, the prices and the laptop data in this project are **simulated**, and every energy, emission and cost figure is an **estimate** from configured factors; nothing about energy is measured. Statements about a Kubernetes cluster refer to the dated evidence files in the repository.

## 1. What the system does

A shopper looks for a laptop. Smart Shopping shows the price history (with a 30-day reference), today's offers from several shops and a stored seven-day forecast with its age, and a rule gives one answer: **Buy now**, **Wait** or **Insufficient evidence**. An AI assistant can explain the answer in plain words, but only from the numbers on the screen: a guardrail checks every number it writes. A device-scoped price watch raises in-app alerts.

The second half of the system is operational. A simulated electricity signal (carbon intensity, price, renewable flag) is sampled by a Carbon Monitor; a Policy Engine turns it into an operating mode (GREEN, AMBER, RED) with hysteresis; and the application changes its behaviour and its place in the cluster accordingly. The adaptation is therefore visible and testable, which is the point of the architecture.

## 2. Architecturally significant use cases, sequences, components

Four use cases (find and compare offers, assess a price and get advice, maintain price data, adapt to energy conditions) are shown below; three are architecturally significant because they decide the structure: advice with an AI explanation (quality, safety, cost of a model call), price import (idempotence, provenance) and energy adaptation (runtime reconfiguration and placement).

![Use case model](diagrams/use-case.png){ width=52% }

The sequence diagram of the energy adaptation (UC4) shows the loop: sense (Carbon Monitor), decide (Policy Engine), act (consumers read the mode; Placement Controller taints a node pool) and feedback (metrics, operator view). The assistant sequence (ASUC-02) runs through the LLM Gateway: input guardrail, router, cache or model or template, output guardrail, trace.

![Energy adaptation: sense, decide, act](diagrams/06-carbon.png){ width=75% }

The component model has provided and required interfaces only, with the technical components (data store, telemetry, event bus) separated from the application components. Every component maps to a module in `src/shopping`; the mapping and the tests of each are in `docs/implementation.md`.

![Component model](diagrams/09-component.png){ width=100% }

## 3. Key architecture decisions

**ADR-004, operating modes from the signal.** A sense, decide, act and feedback loop replaces "defer forecast jobs only". The Policy Engine classifies carbon intensity and price separately against a versioned policy (carbon 300 and 450 gCO2e/kWh, price 0.20 and 0.30 EUR/kWh as demonstration values), takes the more restrictive class, lets renewable energy force GREEN and applies hysteresis. A stale or missing signal gives GREEN (fail-open): a broken feed must not degrade the product for every shopper. All consumers read the mode through one interface, so they cannot disagree.

**ADR-013, two adaptation layers.** Behaviour (what the code does) and placement (where it runs). The Placement Controller taints the non-target node pool with `energy-role=blocked:NoExecute`; the forecast worker has no toleration, so Kubernetes evicts it and starts it on the other pool, while the request path tolerates the taint and stays up. In kind the "eco" pool is an ordinary second node: the placement is real, the greenness is simulated (45 W against 65 W is an assumption).

**ADR-005, Kubernetes for distinct workloads.** The API, the worker and the controller are separate Deployments of one image, PostgreSQL is a StatefulSet, and the API scales between one and three replicas with a HorizontalPodAutoscaler on CPU. CronJobs and Jobs for the application were not used: the loop is cheap, its state is in the database, and a one-replica controller is simpler. The only Job is an optional load test outside the base.

**ADR-007 and ADR-015, an LLM gateway that routes by value and cost.** All model calls go through guardrails, a router, cache, memory and a trace log. The router asks whether a call is worth making (value score 0 to 4 against estimated tokens, energy, carbon and price) and which route answers: cache, template, small local model or large external model; in RED only the template. No agent is used (ADR-016): the workflow is fixed and bounded. Without `--with-ollama` the "small model" is a stand-in (a template), not a language model, and the interface says so.

**ADR-002, PostgreSQL with provenance.** Raw import batches, observations with their source, jobs with persisted deadlines and leases, signals, policy versions, the mode and assistant traces live in the database, never in process memory, so processes can be restarted, evicted and replicated. SQLite is used for tests and the local demo behind the same interface.

**ADR-014, observability and estimates.** Prometheus, Grafana and about 60 metric families with `estimated` in the name wherever energy or emissions are involved. Kepler and OpenTelemetry are design only: on a virtualised cluster Kepler falls back to an estimate anyway, so labelled estimates are the honest option.

## 4. Deployment

![Kubernetes deployment (two node pools, taint and toleration)](diagrams/deployment-kubernetes.png){ width=95% }

`kustomize build deploy/k8s/overlays/kind` yields 25 resources: three application Deployments, PostgreSQL, Prometheus, Grafana and the RBAC that lets the controller patch node taints. The kind cluster has a standard and an eco node (`deploy/kind/kind-config.yaml`). The worker and the model runtime carry no toleration and move; the API, the controller and the monitoring tolerate the taint. A vendored, pinned metrics-server (v0.7.2) feeds the autoscaler (target: CPU 70 % of a 50 m request). An optional Kubernetes Job (`deploy/k8s/jobs`) runs the load generator inside the cluster against the Service, so that new replicas take part.

CI/CD (GitHub Actions) lints, tests on SQLite and PostgreSQL, validates every overlay with `kustomize` and `kubeconform -strict`, checks the Prometheus rules and configuration with `promtool`, reproduces the carbon experiment, builds the image tagged with the commit and deploys to kind with a smoke test that asserts that the worker leaves a tainted pool and returns. Delivery is push-based; GitOps is not part of the final deployment.

## 5. Carbon-aware behaviour

**Two layers.** In GREEN everything runs and a small model may answer. In AMBER fewer jobs run concurrently, heavy work waits until half of its window is left and the small model answers only valuable questions. In RED non-urgent jobs wait for their deadline (24 h, which always wins), the assistant calls no model and answers from a template or the cache, and the worker moves to the eco pool.

**Estimates.** For one answer or one forecast job the Software Carbon Intensity (GSF S08) is SCI = (E x I + M) per R. E is configured (tokens times Wh per token; power times duration), I is the simulated intensity at that moment and M is the embodied carbon of the server shared by the time the unit ran (defaults 4,300 kgCO2e, 4 years, 5 % share: assumptions). Every answer also carries an estimated overhead of the API itself (65 W x duration x 0.25, assumptions), kept apart from the model component. A template answer is therefore cheap but not free: **the saving in RED comes mainly from not calling a model, not from zero consumption.** The idle baseline of the nodes is reported separately because it exists whether or not a unit runs. The electricity cost of a unit is its estimated kWh times the simulated price.

**Trade-offs.** Energy, emissions, cost and latency do not move together. Cheap energy can be dirty and clean energy expensive, so both signals decide and the stricter wins. Shifting a fixed job changes emissions and cost but not energy; evictions and retries can cancel a benefit; the idle node remains. RED buys its saving with simpler answers and older forecasts, and the shopper path is never slowed. The reproducible experiment (14 simulated days, five seeds, assumed 600 s jobs) shows both sides: when the cleanest window precedes the demand the carbon intensity at job start falls by 9.5 % on average (estimated emissions per job by 6.2 %); on a counter-example signal it rises by 0.7 % and the estimated emissions per job by 11.5 %. The result depends on the signal, and the project does not claim a general saving.

## 6. Observability and the SLO

The Grafana dashboard (27 panels) shows the operating mode, the placement target, where the worker runs, the signals, job states, estimated energy, emissions, SCI, cost and idle power, router decisions, the model by mode, API latency with the SLO line, the error rate and the split of the estimated gCO2e per answer into model and API components. Ten alert rules cover mode RED, overdue forecast jobs, a stale signal, failing placement, a model worse than the baseline, a growing review queue, database and target down, the API error rate and a slow API.

The SLO is NFR-01: the 95th percentile of `GET /products/{id}/insights` is at most 2 s at 20 requests/s (the assistant is excluded by the definition). `scripts/load.py` judges the insights route, the whole request mix and the error rate (at most 1 %), and prints how many requests each pod served (`X-Served-By`). The mode that Prometheus shows after a switch is read from the controller pod only, with a 5 s scrape interval, after the first cluster run showed the old and the new mode together for a few seconds.

## 7. Verification (numbers from the evidence files)

| What | Result | Evidence |
| --- | --- | --- |
| Automated tests, 4 Dec 2026 | SQLite 326 passed, 4 skipped; PostgreSQL 16 450 passed, 3 skipped (Kafka needs a broker); browser tests with Playwright | `docs/evidence/final-checks-2026-12-04.txt` |
| Manifests | `kubeconform -strict`, Kubernetes 1.31: base 12, kind 25, ollama 27, monitoring 10, metrics-server 9, load Job 1 resources, all valid | same file |
| Carbon experiment | the regenerated file is identical to `docs/carbon-experiment.md` | same file |
| Cluster run on kind, 4 Dec 2026 (`record-demo.sh --load`) | all 6 checks PASS: worker moved to the eco pool and back, assistant route SMALL, TEMPLATE, SMALL, metrics in Prometheus, autoscaler reports CPU, SLO holds in RED; 1,200 requests in 60 s, 0 errors, p95 7.9 ms (whole mix) and 6.6 ms (insights); HPA 1 to 2 replicas after the load | `docs/evidence/demo-2026-12-04.txt` |
| Local SLO run (one process, GREEN and RED) | p95 within the limit | `docs/evidence/slo-local-2026-12-04.txt` |

On 4 December (19:31) the cluster run with `--load-in-cluster` passed 9 of 9 checks: the Job sent 6,750 requests in 180 s with 0 errors and p95 7.3 ms, the requests were served by four different API pods while the autoscaler reached three replicas, the mode query settled to one mode after 14 s, and the API-overhead metrics and the stand-in label appeared in the run (evidence file `demo-2026-12-04-193149.txt`). **Not yet run on the cluster:** the rendering of the Grafana panels added after 1 December (validated statically) and of the operator scenarios in a browser against the cluster. On 1 December the authors observed, on a local kind cluster, four of four Prometheus targets up, ten rules loaded and sixteen panels with data (reported by the authors; screenshots held by them).

## 8. Limitations

- All signals, prices and laptop data are simulated and every threshold is a demonstration value; the eco pool is an ordinary node.
- Energy, emissions, SCI and cost are estimates from assumed factors (power per pool, Wh per token, embodied carbon, API share); they compare modes and show the direction of the adaptation, not absolute emissions.
- The first cluster load (16:50) went through a port-forward to one pod. The in-cluster Job run (19:31, `docs/evidence/demo-2026-12-04-193149.txt`) went through the Service and was served by four API pods; the autoscaler went from two to three replicas during that load (three replicas were left over from the previous run, so it did not start from one).
- Without Ollama no language model answers; Kafka, GitOps, CronJobs, OpenTelemetry and Kepler are not part of the deployment; the Electricity Maps adapter exists but was never run with a real token.
- A complete database outage is not covered; the performance, freshness and availability targets are test criteria, not results beyond the runs listed above.
