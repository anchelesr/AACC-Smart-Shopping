# Smart Shopping

**Price Analysis, Discount Prediction & Energy-Aware Recommendations**  
*AI Architecture and Cloud Computing (AACC)*

**Authors:** Linda Vincelová · Angelika Rischáneková  
**Repository:** https://github.com/anchelesr/AACC-Smart-Shopping  
## What the project does

Smart Shopping helps a shopper decide whether to buy a laptop now or wait. It collects prices of the same laptop from several shops, shows the price history of the last 30 days and the offers available today, and stores a seven-day price forecast. From these three views a simple rule gives one answer: **Buy now**, **Wait** or **Insufficient evidence**, and an AI assistant can explain that answer in plain words using only the numbers on the screen. The system also watches a simulated electricity signal (carbon intensity, price, renewable share): when the grid is dirty or expensive it switches to a cheaper mode, uses a smaller or no language model, delays flexible jobs and moves its worker to an "eco" node pool of the Kubernetes cluster. All grid signals and prices in the demonstration are simulated, and all energy and emission values are estimates.

## Status on 4 December 2026

| Area | State | Evidence |
| --- | --- | --- |
| Automated tests (this run, 4 Dec 2026) | SQLite: **307 passed, 4 skipped** (3 Kafka tests need a broker, 1 needs PostgreSQL). PostgreSQL 16: **429 passed, 3 skipped** (Kafka). Browser tests need Playwright and are skipped without it | [final-checks-2026-12-04.txt](docs/evidence/final-checks-2026-12-04.txt) (start of the final work: 258 / 351, [baseline](docs/evidence/baseline-2026-12-03.txt)), `python -m pytest -q` |
| Kubernetes manifests | `kustomize build` + `kubeconform -strict` (Kubernetes 1.31): base 12, `overlays/kind` 25, `overlays/ollama` 27, monitoring 10, vendored metrics-server (`overlays/kind/metrics-server`) 9 resources, all valid | [final-checks-2026-12-04.txt](docs/evidence/final-checks-2026-12-04.txt) |
| CI/CD on GitHub | Six jobs of `ci-cd.yml` green on 1 Dec 2026, including the deployment to kind with the smoke test (reported by the authors, screenshot held by the authors). Link to the exact run: **to be added** (all runs: https://github.com/anchelesr/AACC-Smart-Shopping/actions) | [cicd.md](docs/cicd.md) |
| Cluster, monitoring | Observed by the authors on a local kind cluster on 1 Dec 2026: Prometheus 4 of 4 targets up, 10 rules loaded, 16 panels with data (screenshots held by the authors). Panels 17 to 26 (gCO2e, error rate, SCI, cost, idle baseline) and the SLO line and insights query on panel 13 were added afterwards and were checked statically only | [observability.md](docs/observability.md) |
| Dynamic redeployment | The smoke test in CI asserts that the worker leaves a tainted pool and returns, and `demo-scenario.sh --auto` on a local kind cluster showed the worker moving to the eco pool and back (both 1 Dec, reported by the authors). The recording script `scripts/record-demo.sh` ran on the kind cluster on 4 Dec 2026 (GREEN, RED, GREEN): worker moved from `shopping-worker` to `shopping-worker2` (eco) and back, taints set and removed, assistant route SMALL, then TEMPLATE, then SMALL; all checks PASS, the signal is simulated | [demo-2026-12-04.txt](docs/evidence/demo-2026-12-04.txt), [DEMO.md](docs/DEMO.md) |
| Model exchange | Router and `ModelByMode` tested with an injected transport; the Ollama image was built and deployed on kind (reported by the authors, 1 Dec, no evidence file in the repository); answers of a real model in the three modes: **to be added** (`scripts/ollama-evidence.sh`) | [implementation.md](docs/implementation.md) |
| Carbon metrics | Estimated gCO2e per answer and per forecast job, documented in [carbon-adaptation.md](docs/carbon-adaptation.md); simulated experiment: [carbon-experiment.md](docs/carbon-experiment.md) | `scripts/carbon_experiment.py` (diff is empty) |
| SCI (estimated) | Software Carbon Intensity per GSF S08, ((E x I) + M) per R, for one assistant answer and one forecast job; M from configurable hardware figures (default 4,300 kgCO2e, 4 years, 5 % share: **assumptions**); the idle baseline of the nodes is reported separately per pool. Everything is an ESTIMATE: nothing is measured | [carbon-adaptation.md](docs/carbon-adaptation.md) (section SCI), `src/shopping/sci.py`, `tests/test_sci_cost.py`, Grafana panels 21 to 26, operator page |
| Electricity cost (estimated) | Estimated kWh x the simulated price in force, per forecast job and per answer (average by mode); ESTIMATE on `/ops.html` and in Grafana; the trade-off between cost and carbon is explained | [carbon-adaptation.md](docs/carbon-adaptation.md), `tests/test_sci_cost.py` |
| SLO under load | NFR-01 (p95 <= 2 s at 20 requests/s): `scripts/load.py`, the SLO line and the 5xx panel in Grafana. **Local run** (one process, GREEN and RED, simulated cluster and signal): p95 within the limit. **On the kind cluster (4 Dec 2026, RED mode, 20 requests/s for 60 s, 1,200 requests):** 0 errors, p95 of the whole mix 7.9 ms and of `insights` 6.6 ms, PASS (the load goes through `kubectl port-forward` to one API pod) | [demo-2026-12-04.txt](docs/evidence/demo-2026-12-04.txt), [slo-local-2026-12-04.txt](docs/evidence/slo-local-2026-12-04.txt), [observability.md](docs/observability.md) |
| Autoscaling | HorizontalPodAutoscaler `shopping-api` (1 to 3 replicas, CPU 70 %) and a vendored, pinned metrics-server for kind; manifests validated; **observed on kind on 4 Dec 2026:** metrics-server reported CPU (2 % idle, 68 % of the 70 % target during the load) and the API went from 1 to 2 replicas after the load (`kubectl get hpa` in the evidence file; the reading that triggered the scale-up is between two snapshots) | [demo-2026-12-04.txt](docs/evidence/demo-2026-12-04.txt), [ADR-005](docs/adr/ADR-005.md), `deploy/k8s/base/hpa.yaml`, `tests/test_autoscaling.py` |
| Web UI and operator page | Shopper UI (SK/EN) with a separate, colour-coded Operator link at the right edge of the header (away from the shopper links); `/ops.html` with presets and two playable simulated scenarios (evening peak, mixed signals) that show the shopper-visible effect; browser test and screenshots (the operator-page screenshots come from a simulated cluster: node and pod names are set by hand) | [docs/evidence/ui/](docs/evidence/ui/) |
| Video (at most 5 min) and submission in Teams | **to be added** | [video-script.md](docs/video-script.md) |
| Not part of the final deployment | GitOps (Argo CD), Kafka in the cluster, CronJobs and Jobs, OpenTelemetry traces, Kepler; reasons in the ADRs | [adr/](docs/adr/) |

The submission PDF `Smart_Shopping_Assignment_1.pdf` is the state of **Revision 9** (25 November 2026). It was not regenerated; the current documentation is in this repository.

## Who did what

Each author fills in her own rows; the table is intentionally empty. Commits should be made under each author's own name.

| Area | Linda Vincelová | Angelika Rischáneková |
| --- | --- | --- |
|  |  |  |
|  |  |  |
|  |  |  |
|  |  |  |
|  |  |  |

## Revision history

**Revision 9** (final project, 25 November 2026): the system is deployable and operable (container image, Kubernetes manifests for a two-pool cluster, Prometheus and Grafana, a CI/CD pipeline, estimated carbon metrics with a reproducible experiment, dynamic redeployment and model exchange; see [docs/implementation.md](docs/implementation.md) and [deploy/README.md](deploy/README.md)). **Revision 8** (25 November 2026): revision 2 answered the course feedback, revision 3 integrated the lecture material, revision 4 refined the router, harness, agent decision, stakeholders and traceability, revision 5 added a working Kafka event bus, revision 6 synchronises the project with the supplied diagrams (price watch, budget constraints, supplementary sequences), revision 7 replaces the sequence, component and use-case diagrams with the new set (nine diagrams, a communication diagram added, comments moved from the images to the text). What changed and why: [feedback-response.md](docs/feedback-response.md), revision 8 implements the shopper path and the energy-adaptive control loop as running code (REST API, frontend, Carbon Monitor, Policy Engine, scheduler, forecast worker and evaluator, placement controller, LLM Gateway, price import, PostgreSQL; see [docs/implementation.md](docs/implementation.md)).

## What we are building

Buying a laptop involves more than finding the lowest advertised price. The same model appears in several shops, prices change from week to week, and a large percentage discount does not necessarily mean that an offer is unusually good. Smart Shopping shows three views of a laptop's price:

- **Past:** a dated price history and a clearly defined 30-day reference price;
- **Present:** comparable offers from different retailers, with source and observation time;
- **Future:** a stored seven-day forecast with its age and limitations.

It then gives a short **Buy Now**, **Wait** or **Insufficient Evidence** recommendation based on rules, and an AI assistant can explain that recommendation in natural language using only the evidence on the screen.

Two aspects make it an architecture project. The **AI components** (forecast model and assistant) are surrounded by a harness (routing, guardrails, caching, tracing, human review) and are evaluated before they are trusted. The **application adapts to simulated electricity signals** (carbon intensity, price, renewable share): it decides an operating mode, changes its behaviour and configuration at runtime and moves flexible workloads to an eco node pool, while a persisted deadline protects forecast freshness.

**What runs:** the shopper path and the energy-adaptive control loop run as code: REST API and browser frontend, price import, Carbon Monitor, Policy Engine, Job Scheduler with leases and deadlines, Forecast Worker and Model Evaluator, Placement Controller, LLM Gateway (guardrails, router, cache, memory, trace, review queue; a stand-in local model by default, a real Ollama model optionally), on SQLite and on PostgreSQL. The current test numbers, the cluster and CI evidence and what is still open are in the status table above. All data and signals are simulated and every threshold is a demonstration value. **Not verified:** the Kafka integration tests, the Electricity Maps adapter, any load test on the cluster (a local run exists) or energy measurement (all energy values are labelled estimates). [docs/implementation.md](docs/implementation.md) lists what exists, how it was checked and every place where the code differs from the design.

## Scope of the first version

Laptops only, a fixed catalog (the demonstration data contain six comparable models; a target of ten was not reached), three sample retailers and about 35 days of price observations (clearly labelled demonstration data). Out of scope: accounts, payments, email or push alerts, retailer trust scores, unauthorized scraping, and training or fine-tuning of our own models. The carbon estimate covers the application's computation, not laptop manufacturing or shipping.

## Use cases

Four use cases: find and compare offers, assess a price and get advice (with an AI explanation and a price watch with in-app alerts as extensions), maintain price data, and adapt operation to carbon and energy-price conditions. Three of them are architecturally significant and have sequence diagrams.

![Use case model](docs/diagrams/use-case.png)

UC2 accepts an optional budget and brand preferences and then offers alternatives. Its two extensions are "explain in natural language" (the AI assistant, sequence ASUC-02) and "watch a price" (a device-scoped target price, a scheduled check and in-app alerts without email or push, sequence SQ-02). UC4 senses carbon intensity, electricity price and renewable availability, decides an operating mode and lets forecasts, AI routing, optional batches and workload placement adapt; the operator tunes the policy at runtime. The figure shows the four use cases with their included steps; [use-case.puml](docs/diagrams/use-case.puml) is the UML model of the same four use cases and two extensions, and the editable figure is [use-case.svg](docs/diagrams/use-case.svg).

[Use-case PlantUML](docs/diagrams/use-case.puml) · [Use-case SVG](docs/diagrams/use-case.svg) · [Significant use cases](docs/significant-use-cases.md)

## Sequence diagrams

Roles instead of technologies, numbered messages and visible self-calls.

| Use case | Diagram |
| --- | --- |
| ASUC-03 Maintain price data | [01-import](docs/diagrams/01-import.puml) · [SVG](docs/diagrams/01-import.svg) · [PNG](docs/diagrams/01-import.png) |
| SQ-01 Find and compare offers (supplementary) | [02-compare](docs/diagrams/02-compare.puml) · [SVG](docs/diagrams/02-compare.svg) · [PNG](docs/diagrams/02-compare.png) |
| ASUC-01 Assess a price: evidence | [03-analysis](docs/diagrams/03-analysis.puml) · [SVG](docs/diagrams/03-analysis.svg) · [PNG](docs/diagrams/03-analysis.png) |
| ASUC-01 Get advice with budget and alternatives | [04-recommendation](docs/diagrams/04-recommendation.puml) · [SVG](docs/diagrams/04-recommendation.svg) · [PNG](docs/diagrams/04-recommendation.png) |
| SQ-02 Watch a price and receive in-app alerts (supplementary) | [05-monitoring](docs/diagrams/05-monitoring.puml) · [SVG](docs/diagrams/05-monitoring.svg) · [PNG](docs/diagrams/05-monitoring.png) |
| ASUC-04 Adapt to energy conditions (overview of 04a to 04c) | [06-carbon](docs/diagrams/06-carbon.puml) · [SVG](docs/diagrams/06-carbon.svg) · [PNG](docs/diagrams/06-carbon.png) |
| ASUC-02 Explain the advice with the AI assistant | [07-ai-explanation](docs/diagrams/07-ai-explanation.puml) · [SVG](docs/diagrams/07-ai-explanation.svg) · [PNG](docs/diagrams/07-ai-explanation.png) |
| ASUC-04a to 04c in detail (kept) | [configure, sense, decide](docs/diagrams/detail/sequence-carbon-decide.puml) · [act and feedback](docs/diagrams/detail/sequence-carbon-act.puml) · [place workloads](docs/diagrams/detail/sequence-carbon-place.puml) |

Diagram 08 is a [communication diagram](docs/diagrams/08-communication.puml) of ASUC-01 ([SVG](docs/diagrams/08-communication.svg) · [PNG](docs/diagrams/08-communication.png)). The notes belonging to each diagram are in [significant-use-cases.md](docs/significant-use-cases.md) and [architecture.md](docs/architecture.md), below the images.

## Component model

A static UML 2 model with provided and required interfaces. Components are connected only through interfaces; the interface catalogue and the allowed-to-use specification are in [architecture.md](docs/architecture.md).

![Component model](docs/diagrams/09-component.png)

Each connector joins a provided interface (ball) to a required interface (socket); there are no plain arrows. Blue-grey = technical component (type T), pink = application component (type A), white = external system. Cross-cutting interfaces are listed in the interface table (docs/architecture.md) and not drawn: IDataAccess (Data Store) is required by Catalog Query, Price Evidence, Forecast Service, Watch Monitor, Forecast Worker, Model Evaluator, Price Importer, Carbon Monitor, Policy Engine, Job Scheduler, Placement Controller and LLM Gateway; ITelemetry (Telemetry) is required by Shopping API, Watch Monitor, Job Scheduler, Price Importer, Model Evaluator, Carbon Monitor, Policy Engine, Placement Controller and LLM Gateway; IOpsView (Telemetry) by Operator Console. IEventBus carries price.changed (Price Importer publishes, Job Scheduler consumes), mode.changed (Policy Engine publishes; Job Scheduler, LLM Gateway and Placement Controller consume) and events.dead (failed events). The database stays the source of truth (pull). Watch Monitor is called by the Shopping API (IWatchlist) and started by the Time Trigger (IWatchCheck).

[Component PlantUML](docs/diagrams/09-component.puml) · [SVG](docs/diagrams/09-component.svg) · [LLM Gateway structure](docs/diagrams/component-llm-gateway.puml) · [C4 context](docs/diagrams/c4-context.puml) · [C4 container](docs/diagrams/c4-container.puml)

## Carbon- and price-adaptive operation

The Carbon Monitor samples the simulated signals (carbon intensity, electricity price, renewable flag), the Policy Engine decides GREEN, AMBER or RED with hysteresis from the more restrictive signal, and every consumer reads the mode: forecast jobs, worker concurrency, assistant routing, cache lifetime and optional batches. A second layer, the Placement Controller, moves flexible workloads between a standard and an eco node pool. The operator edits the policy at runtime. The 24-hour job deadline wins in every mode, and the mandatory daily import is never shifted. Thresholds are configurable demonstration values; savings are to be measured against an immediate-run baseline. See [carbon-adaptation.md](docs/carbon-adaptation.md).

## AI architecture

The forecast model is inference only (a baseline plus one ready-made candidate behind an evaluation gate). The assistant sits behind an LLM gateway with an input guardrail, a router that scores the value of a call against its estimated cost (tokens, energy, carbon, electricity price) under the current mode and decides whether a call is made and which model (a local small one or an external large one) answers, with no agent (a fixed, bounded workflow), memory and cache, an output guardrail that checks every number against the evidence, a trace log and a human review queue. See [ai-architecture.md](docs/ai-architecture.md).

## Kubernetes and CI/CD

What is deployed (`kustomize build deploy/k8s/overlays/kind`): three Deployments of one image (`shopping-api`, `shopping-worker`, `shopping-controller`; the API is scaled from 1 to 3 replicas by a HorizontalPodAutoscaler on CPU, which needs the vendored metrics-server applied by `demo-up.sh` and `record-demo.sh`), a PostgreSQL StatefulSet, Prometheus and Grafana, and the RBAC that lets the controller patch node taints. The Placement Controller taints the non-target node pool through the Kubernetes API; the worker (and the optional Ollama runtime) have no toleration and are evicted and rescheduled onto the other pool. In kind the "eco" pool is an ordinary second node with the label `energy-pool=eco`; it is **simulated**, and the power difference between the pools (45 W against 65 W) is an assumption. Delivery uses GitHub Actions, which pushes the image to GHCR on every push to `main` and deploys it to a throw-away kind cluster ([ci-cd.yml](.github/workflows/ci-cd.yml) is the main of four workflows). **Not part of the final deployment:** GitOps with Argo CD, CronJobs and Jobs for the scheduler and the workers, Kafka in the cluster and OpenTelemetry (the design documents still describe them as the target). See [kubernetes-design.md](docs/kubernetes-design.md), [cicd.md](docs/cicd.md) and [deploy/README.md](deploy/README.md).

![Kubernetes deployment](docs/diagrams/previews/deployment-kubernetes.png)

## Run the application

```
pip install -r requirements.txt -r requirements-dev.txt
PYTHONPATH=src python -m shopping --demo --port 8080     # http://127.0.0.1:8080, operator token: demo-ops-token
python -m pytest -q                                       # add SHOPPING_TEST_POSTGRES=<url of a throw-away database> to test PostgreSQL too

scripts/demo-up.sh [--with-ollama]    # local kind cluster with a standard and an eco node (needs Docker, kind, kubectl)
scripts/smoke.sh                      # health, metrics, then a signal change that must taint a pool and move the worker pod
scripts/demo-scenario.sh              # interactive scenario with an AMBER step (writes demo-evidence.txt in the repository root); the video uses record-demo.sh
scripts/record-demo.sh [--pause]      # build, kind, deploy, GREEN-RED-GREEN with proof and PASS/FAIL (see docs/DEMO.md); --load adds load.py in RED (SLO check) and kubectl get hpa
python scripts/load.py --rps 20 --duration 30      # load generator: p95 and error rate against the SLO (NFR-01); scripts/slo-local.sh runs it locally in GREEN and RED
PYTHONPATH=src python scripts/carbon_experiment.py   # adaptive against immediate scheduling, writes docs/carbon-experiment.md
```

`--demo` loads 18 synthetic laptop models of five brands with about a year of synthetic prices and synthetic specifications (RAM, SSD, CPU, rating, ...), shaped by simulated market events such as a data-centre build-out that raises prices in proportion to RAM; the detail page shows the history for a week, month, half a year, year or since launch, and the operator page (`/ops.html`, Slovak or English, in plain language) can trigger further simulated events (data-centre build-out, a popular brand, SSD shortage, sale, supply recovery) whose expected effect over a week, a month and half a year is shown as a simulated outlook on each laptop. `--demo` also uses the controllable energy signal and applies a mode change at the next control step. It uses the simulated energy feed, so the operating mode follows the time of day. Configuration (database, Kafka, local and large model, operator token) is described in [docs/implementation.md](docs/implementation.md).

## Usage

Open the page of the running application (`http://127.0.0.1:8080`). The shopper needs no knowledge of the API; the language can be switched between Slovak and English (SK/EN) at any time, and the energy banner under the title shows the current operating mode on every page. The screenshots below are produced by `python scripts/ui_screenshots.py` (Playwright, headless Chromium) from the running application; the energy signal in them is **simulated** (set with `PUT /ops/simulation`), the prices are synthetic and the energy and emission figures are estimates.

1. **Catalogue.** Search by brand or model, filter by brand and a price range, and by specifications (RAM, SSD, screen size, weight, battery, rating, number of USB and USB-C ports, graphics type, refresh rate, operating system, touchscreen, SD reader, HDMI); sort by price, name, rating or RAM. Each card shows the best offer, the number of shops and the age of the price. Tick up to six laptops to compare them.

   ![Catalogue in GREEN mode](docs/evidence/ui/green-1-catalog.png)

2. **Laptop detail.** Offers from the shops, the 30-day price history with the reference price, the 7-day forecast with its model and age, and the recommendation (BUY NOW, WAIT or INSUFFICIENT EVIDENCE) with reasons. Enter a budget to see alternatives that fit it.

   ![Detail with a budget in GREEN mode](docs/evidence/ui/green-2-detail-budget.png)

3. **Comparison.** Up to six laptops side by side: price, shop, rating, reference, difference to the reference, forecast and recommendation in cards, and a table of specifications (RAM, SSD, processor, graphics, screen, weight, battery, launch date) in which the shopper chooses the rows; the best value of a row is marked.

   ![Comparison](docs/evidence/ui/green-3-compare.png)

4. **AI explanation.** The button "Explain the recommendation" (or your own question) shows the answer together with the route (TEMPLATE, SMALL, LARGE, CACHE or REFUSED), the model that answered and the energy mode. In GREEN mode a model answers (here the local stand-in model, which is not a language model); in RED mode a fixed template answers without any model.

   ![AI explanation in GREEN mode](docs/evidence/ui/green-4-ai-explanation.png)
   ![AI explanation in RED mode](docs/evidence/ui/red-4-ai-explanation.png)

5. **Price watch.** Set a target price on the detail page. When the best offer reaches it, an alert appears under "Price watch" (the number of unread alerts is shown in the navigation) and can be marked as read.

   ![Price watch with a new alert](docs/evidence/ui/green-5-watch-alert-new.png)

6. **Mobile (375 px, Slovak).** The layout has no horizontal scrolling.

   ![Detail on a phone](docs/evidence/ui/green-m375-detail-sk.png)

The complete set (GREEN and RED, every screen, desktop and phone) is in [docs/evidence/ui/](docs/evidence/ui/). The browser test `tests/test_ui_e2e.py` plays the whole scenario and is skipped when Playwright is not installed (`pip install playwright && playwright install chromium`).

## Architecture decisions

| ADR | Decision |
| --- | --- |
| [001](docs/adr/ADR-001.md) | Keep the API separate from batch work |
| [002](docs/adr/ADR-002.md) | Use PostgreSQL and retain where prices came from |
| [003](docs/adr/ADR-003.md) | Forecast model behind a replaceable adapter |
| [004](docs/adr/ADR-004.md) | Operating modes from a simulated carbon signal |
| [005](docs/adr/ADR-005.md) | Use Kubernetes for distinct web and scheduled workloads (partly implemented: Deployments instead of CronJobs and Jobs) |
| [006](docs/adr/ADR-006.md) | Show forecast age instead of silently serving stale advice |
| [007](docs/adr/ADR-007.md) | LLM gateway with router, guardrails, memory, cache and trace |
| [008](docs/adr/ADR-008.md) | Baseline and one ready-made candidate behind an evaluation gate |
| [009](docs/adr/ADR-009.md) | Deliver through GitHub Actions and GitOps (partly implemented: push-based to kind, no GitOps) |
| [010](docs/adr/ADR-010.md) | Components defined by interfaces and an allowed-to-use specification |
| [011](docs/adr/ADR-011.md) | Batch prediction for forecasts, model-as-a-service for the assistant (accepted; authors' confirmation pending) |
| [012](docs/adr/ADR-012.md) | Publish-subscribe event bus (Kafka) on top of database state (accepted; Kafka itself is not part of the final deployment) |
| [013](docs/adr/ADR-013.md) | Two adaptation layers: behaviour and placement (accepted; eco pool simulated; authors' confirmation pending) |
| [014](docs/adr/ADR-014.md) | Observability and energy estimates (partly implemented; no OpenTelemetry, no Kepler; authors' confirmation pending) |
| [015](docs/adr/ADR-015.md) | Route each assistant request by value and cost; small local model, large external model (accepted) |
| [016](docs/adr/ADR-016.md) | No autonomous agent: a fixed, bounded workflow (accepted) |
| [017](docs/adr/ADR-017.md) | Server-side price watch under a pseudonymous device identifier (accepted, implemented as an isolated module; authors' confirmation pending) |
| [018](docs/adr/ADR-018.md) | Synthetic specifications and simulated market events instead of a live product or price feed (accepted, implemented) |

## Documents

[Project specification](docs/project-specification.md) · [Significant use cases](docs/significant-use-cases.md) · [Architecture](docs/architecture.md) · [Energy adaptation](docs/carbon-adaptation.md) · [AI architecture](docs/ai-architecture.md) · [Data engineering](docs/data-engineering.md) · [Observability](docs/observability.md) · [Event bus](docs/event-bus.md) · [Implementation status](docs/implementation.md) · [Deployment](deploy/README.md) · [Carbon experiment](docs/carbon-experiment.md) · [Video script](docs/video-script.md) · [Synchronisation report](docs/sync-report.md) · [Distribution and dependability](docs/distribution-and-dependability.md) · [Data model and API](docs/data-model-api.md) · [Kubernetes design](docs/kubernetes-design.md) · [CI/CD](docs/cicd.md) · [Verification plan](docs/verification-plan.md) · [Traceability (stakeholder to test and metric)](docs/traceability.md) · [Feedback response](docs/feedback-response.md) · [AI usage log](docs/ai-usage-log.md) · [Review integration](docs/review-integration.md) · [Sources](docs/references.md)

Stakeholders have an influence, interest and priority, and conflicts between them are resolved by stated rules ([specification](docs/project-specification.md)).

The submission PDF [Smart_Shopping_Assignment_1.pdf](Smart_Shopping_Assignment_1.pdf) is the state of Revision 9; the current documentation is in this repository.

## Running the event bus

```
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q tests/test_events.py              # event bus tests without a broker
PYTHONPATH=src python -m events.demo                  # in-memory demonstration
docker compose -f deploy/docker-compose.yml up -d     # a local Kafka broker with the topics
KAFKA_BOOTSTRAP=localhost:9092 python -m pytest -q -m integration
KAFKA_BOOTSTRAP=localhost:9092 PYTHONPATH=src python -m events.demo
```

Code is in `src/` (`events`: event bus; `shopping`: API and frontend, importer, Carbon Monitor, Policy Engine, scheduler, forecast worker and evaluator, placement controller, LLM Gateway, advice, catalog, watch, database layer), tests in `tests/`, deployment files in `deploy/`. The audit of the supplied diagrams against the project is in [sync-report.md](docs/sync-report.md).

## Rendering the diagrams

The diagrams are PlantUML sources in `docs/diagrams`. The nine diagrams `01` to `09` have their `.svg` and `.png` next to the source; the other diagrams have their images in `docs/diagrams/previews` and the detailed carbon sequences are in `docs/diagrams/detail`. Render with `java -DPLANTUML_LIMIT_SIZE=8192 -jar plantuml.jar -tsvg docs/diagrams/*.puml` and `-tpng`. The use-case figure `use-case.svg` is generated by `docs/diagrams/tools/use_case_svg.py` and converted to PNG by `docs/diagrams/tools/svg_to_png.py`; `use-case.puml` is the UML model of the same use cases. A GitHub workflow checks that all sources still compile.

## Scope and limitations

The performance target (p95 ≤ 2 seconds at a defined 20 RPS), the freshness target, the energy thresholds, the availability target and the quality gates are **test criteria**, not results. A forecast, model or signal failure must not prevent display of stored prices while the database is available; a complete database outage would need an additional availability mechanism, which is not claimed here. The energy signals are simulated, the price thresholds are demonstration values, energy values are estimates with a documented method, and lower emissions are an outcome to measure.
