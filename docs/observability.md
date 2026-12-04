# Observability, monitoring and energy measurement

The course separates two ideas: **monitoring** asks *is something wrong?* with predefined metrics, thresholds and reactive alerts; **observability** asks *why is it wrong?* and needs instrumentation that lets us follow one request across components. "If you don't monitor, you don't know" is especially true here, because carbon savings are an outcome to measure, not a property of the design (NFR-10). This document defines what we instrument, how it is shown and how we measure energy. It is a design; nothing here has run yet.

## Tooling ([ADR-014](adr/ADR-014.md))

| Purpose | Tool | Note |
| --- | --- | --- |
| Metrics | Prometheus (pull from `/metrics` of annotated pods; Pushgateway for short-lived Jobs) | Short-lived jobs end between scrapes, so they push their metrics before exit. |
| Dashboards and alerts | Grafana with Prometheus as the data source | Dashboards are exported as JSON and kept in Git. |
| Traces | OpenTelemetry instrumentation with a trace backend (Jaeger or Grafana Tempo) | One trace id per request; also stored in the assistant trace and the job logs. |
| Logs | Structured JSON with the trace id | A log stack (Loki or ELK) is optional. |
| Energy | Kepler (pod-level energy metrics to Prometheus) and CodeCarbon (Python code, for worker jobs) | See the section on energy. |

## Metric catalogue

Types follow the Prometheus meaning: a **counter** only goes up, a **gauge** goes up and down, a **histogram** groups measurements into buckets (durations). Labels are bounded sets only (no laptop id, session id or free text), because every label value multiplies the number of time series.

| Metric | Type | Labels | Answers |
| --- | --- | --- | --- |
| `http_request_duration_seconds` | Histogram | route, status | NFR-01: p95 latency of the read path. |
| `forecast_age_seconds` | Gauge (oldest, p95) | - | NFR-02: how fresh are forecasts. |
| `forecast_jobs_total` | Counter | decision (run, defer, deadline), mode | NFR-03: deferrals and deadline overrides. |
| `forecast_job_duration_seconds` | Histogram | mode, pool | Speed on the standard and the eco pool. |
| `operating_mode` | Gauge | mode (1 for the active one) | Mode timeline. |
| `mode_changes_total` | Counter | from, to, reason | NFR-16: flapping. |
| `energy_intensity_gco2e_per_kwh`, `electricity_price_eur_per_kwh`, `renewable_available` | Gauge | source | The signals themselves. |
| `signal_status` | Gauge | signal, status (ok, missing, stale) | Sensor health. |
| `placement_decisions_total` | Counter | target pool, outcome | Placement changes and skipped ones. |
| `job_energy_kwh_total`, `job_estimated_gco2e_total` | Counter | mode, method (estimate, measured) | NFR-10: energy and emissions. |
| `assistant_calls_total` | Counter | route, model class, guardrail outcome | Route shares by mode. |
| `assistant_tokens_total` | Counter | direction, model class | Token budget (a separate budget item). |
| `assistant_estimated_energy_wh_total` | Counter | model class | Estimated assistant energy. |
| `router_decisions_total` | Counter | route, reason, mode | FR-21: why each route was chosen. |
| `router_value_score` | Histogram | intent | FR-21: distribution of the value score. |
| `assistant_token_budget_remaining` | Gauge | - | NFR-18: tokens left today. |
| `assistant_estimated_cost_eur_total` | Counter | model class | NFR-18: estimated fees and electricity cost. |
| `assistant_estimated_gco2e_total` | Counter | model class | NFR-10: estimated emissions of model calls. |
| `shopping_forecast_job_estimated_sci_gco2e`, `shopping_assistant_estimated_sci_gco2e_per_answer` | Histogram | mode (answers) | NFR-10: ESTIMATED SCI per forecast job and per answer, `(E x I + M) per R`, with the embodied share M ([carbon-adaptation.md](carbon-adaptation.md#sci-per-answer-and-per-forecast-job)). The exposed names carry the prefix `shopping_`. |
| `shopping_sci_estimated_embodied_gco2e_per_second` | Gauge | - | The embodied carbon charged per second of run time (assumed server figures). |
| `shopping_job_estimated_electricity_cost_eur_total`, `shopping_assistant_estimated_electricity_cost_eur_per_answer` | Counter, histogram | mode (answers) | ESTIMATED electricity cost: estimated kWh x the simulated price at the time of the unit. Not the fee of an external model. |
| `shopping_estimated_idle_power_watts`, `shopping_estimated_idle_energy_kwh_total` | Gauge, counter | pool | ESTIMATED idle baseline of the ready nodes, kept apart from the units (not added to any SCI). |
| `assistant_cache_total` | Counter | result (hit, miss), kind (exact, memory) | Cache and memory effect. |
| `review_queue_open` | Gauge | - | FR-17: flagged exchanges waiting for the operator. |
| `watch_checks_total` | Counter | outcome (checked, alerted, already_alerted, stale, not_reached, reset) | FR-06: what the scheduled price check did (the code counts `watch_checked` and the other outcomes). |
| `availability_probe_success` | Gauge | probe (ready, insights) | NFR-17: synthetic probe every minute. |
| `import_records_total` | Counter | result (accepted, rejected, unchanged) | NFR-05, data quality. |
| `forecast_abs_error` | Histogram | model | Live error once prices arrive. |
| `data_drift_score` | Gauge | shape (sudden, gradual, incremental, recurring) | Drift ([AI architecture](ai-architecture.md)). |
| `event_consumer_lag` | Gauge | topic, consumer | NFR-19: events not yet processed. |
| `events_published_total` | Counter | topic, result (ok, failed) | FR-19: failed publishes are repaired by the pull. |
| `events_consumed_total` | Counter | group, result (handled, duplicate, retried, dead) | NFR-19: duplicates and dead letters (the code counts `handled`, `duplicate`, `retried`, `dead` and `publish_failed`). |

Pods carry the standard annotations `prometheus.io/scrape`, `prometheus.io/path` and `prometheus.io/port`; `/metrics` is not exposed publicly (NFR-06).

## What the model pipeline must watch

The course names four artifacts worth monitoring for ML, because each is a handover between two transformations: **raw inputs** (price batches), **features** (the cleaned daily series), **predictions** (stored forecasts) and **accuracy** (realised versus forecast price). Our dashboards show all four, because a fault introduced in one step appears in the artifact after it.

## Dashboards per audience

| Audience | Dashboard | Content |
| --- | --- | --- |
| Operator | Operations | Mode timeline with signals, deferrals and deadline overrides, placement, import quality, review queue size, signal health. |
| Engineer | Service health | Latency histogram, error rate, readiness, resource use, event consumer lag. |
| Sustainability (and evaluator) | Energy | kWh and estimated gCO2e per mode, immediate versus adaptive run, pool comparison. |
| AI quality | Assistant and forecast | Route shares, guardrail failures, tokens, template fallback rate, live forecast error, drift score. |

Aggregates hide problems, so the panels can be sliced (by mode, route, pool, model class); a single average error would hide, for example, a broken promotion period.

## Alerts

Alerts have a policy, a channel and a description with a first action, and there are few of them, to avoid alert fatigue and dashboard rot:

| Alert | Condition | First action |
| --- | --- | --- |
| Forecasts too old | p95 forecast age above 24 h for 30 minutes | Check the job log and the scheduler; the deadline should have forced a run. |
| Signal stale | No valid sample for more than the stale limit | Check the provider and the Carbon Monitor; the system already runs as GREEN. |
| Mode flapping | More than four mode changes per hour | Review thresholds and hysteresis; use an override. |
| Guardrail failures high | Template fallback share above an agreed limit for an hour | Inspect the review queue and the prompt version. |
| Event lag | Consumer lag above a limit for 10 minutes | Check the consumer; the pull path keeps the system correct meanwhile. |
| Readiness failing | `/health/ready` fails | Check the database. |

## Tracing

One trace id is created at the Shopping API (or at the job start) and passed through the modules, the gateway and the event headers. The assistant trace record and the job execution log store the same id, so a slow or wrong answer can be followed from the shopper request to the route chosen, the model call and the guardrail result. Traces show the time budget of each step, which is how we locate the bottleneck of NFR-01.

## Measuring energy

We use two methods and report both, because one is an assumption and the other may be unavailable:

1. **Estimate:** `energy_kWh = average_power_W * duration_s / 3,600,000`, with a documented power per worker class, and a token-based factor per model class for the assistant. This works everywhere and is labelled *estimate*.
2. **Measurement:** Kepler exports pod-level energy to Prometheus (restart Prometheus after installing it so it scrapes the new endpoint); CodeCarbon measures Python code and pushes the result through the Pushgateway when a short-lived Job ends. Both can fall back to an estimation model in virtualised environments such as a local cluster, so the report must say which source produced each number. We have to verify this on our cluster before quoting any measured value.

The comparison of the standard and the eco pool uses the same job on both pools: execution time (from the histogram), energy and estimated gCO2e at the intensity and price of that moment, to show the trade-off between speed and energy use.

## Availability and the SLO

Availability is `MTTF / (MTTF + MTTR)`. The proposed service-level objective is an availability of 99.5 % per month for the shopper read path (NFR-17), which allows about 3.6 hours of downtime in a 30-day month; 99.9 % would allow about 43 minutes and 99.99 % about 4 minutes. A synthetic probe against `/health/ready` and one insights request every minute provides the measurement. A low MTTR is the practical lever: rolling updates, `kubectl rollout undo` and the GitOps revert make repair quick, while a rare failure with a long repair would still miss the objective.

### SLO under load (4 December 2026)

The latency SLO of the project is NFR-01 in the [specification](project-specification.md): **p95 of `GET /products/{id}/insights` at most 2.0 s at 20 requests/s** on seeded demo data. `scripts/load.py` (standard library only) sends a mix of `/products`, `/products/{id}/insights` and `/assistant/ask` (lap-001, lap-002, lap-004) at a fixed rate and prints requests, error rate, p50, p95 and p99 per route and overall, and whether the SLO holds: the p95 of the `insights` route (the NFR-01 figure) and the p95 of the whole mix must both be within 2.0 s and at most 1 % of the answers may be errors (`--max-error-rate`). The mix sends about half of the total rate to `insights` (weights 3:5:2, so about 10 requests/s of 20); `--weights products=0,insights=1,ask=0` puts the whole rate on it. The Grafana panel "API latency p95 (s)" shows the p95 of all routes and of the `insights` route and draws the limit as a dashed line (the HTTP histogram has a bucket at exactly 2.0 s), and "Error rate (5xx share)" shows the share of server errors.

- **Local run, not the cluster:** `scripts/slo-local.sh` runs the application on one computer, sets the simulated signal to GREEN and then RED and writes the unedited output: [docs/evidence/slo-local-2026-12-04.txt](evidence/slo-local-2026-12-04.txt) (20 requests/s for 30 s per mode; one process, SQLite in memory, client and server on the same CPU, so it shows the application's own cost, not the cluster's).
- **On the cluster:** `scripts/record-demo.sh --load` runs the load during the RED phase, prints the state of the autoscaler before, during and after it, and records the check `SLO p95 holds in RED` as PASS or FAIL. **Run on a local kind cluster on 4 December 2026** ([demo-2026-12-04.txt](evidence/demo-2026-12-04.txt)): 1,200 requests in 60 s, 0 errors, p95 7.9 ms (whole mix) and 6.6 ms (`insights`), check PASS; the HPA read 68 % of the 70 % CPU target during the load and had 2 replicas 45 s after it. Through `kubectl port-forward` all requests reach one API pod, so the second replica took no load.
- **On the cluster, through the Service (`--load-in-cluster`; run on kind on 4 Dec 2026, [evidence](evidence/demo-2026-12-04-193149.txt): 6,750 requests, 0 errors, p95 7.3 ms, 4 pods in `X-Served-By`, up to 3 replicas):** the Kubernetes Job in [`deploy/k8s/jobs`](../deploy/k8s/jobs) runs `scripts/load.py` inside the cluster against the Service `shopping-api` (40 requests/s for 180 s with a 30 s ramp; twice the rate of NFR-01, so the CPU of one API pod is exceeded and the autoscaler has time to add a replica while the load runs). Every answer carries `X-Served-By: <pod>`; the log of the Job lists the requests per pod, and `record-demo.sh --load-in-cluster` records `kubectl get hpa` and the API pods every 15 s and the check "HPA scaled up DURING the load and the new replica served requests" (at least two different pods). The sequence on the cluster is therefore: load starts, CPU rises, HPA adds a replica, the Service spreads the requests.

## What exists today (revision 9)

`/metrics` ([`metrics.py`](../src/shopping/metrics.py)) exposes more than 60 metric families (63 in a local `--demo` run on 4 December 2026) in the Prometheus text format with `HELP` and `TYPE`. State shared by all processes is read from the database at scrape time (mode, placement target, signals and their age, job states, overdue jobs, scheduler decisions, active model, assistant routes and models, review queue, import runs, database availability); per-process data are the request latency histogram and `shopping_process_info{role,node,pod}`. Energy and emissions carry the word `estimated` in their names. [`deploy/k8s/monitoring`](../deploy/k8s/monitoring) holds the Prometheus configuration (pod discovery, bearer token from the operator secret), ten alert rules and a Grafana dashboard with 27 panels (mode, placement target, where the worker runs, signals, jobs, estimated energy and emissions, model by mode, router decisions, API latency and errors; three panels show estimated gCO2e per answer and per job; since 4 December 2026 the latency panel carries the SLO line at 2 s and there are panels for the error rate (5xx share), the estimated SCI per answer and per job, the estimated electricity cost, the idle power and idle energy of the pools and the embodied carbon per second). They were validated with `promtool` and a parser and are tied to the code by a test; **the authors loaded them on a local kind cluster on 1 December 2026 (4 of 4 targets up, 10 rules loaded, 16 panels with data; screenshots held by the authors). The eleven newest panels (17 to 27) were checked statically only (every metric they use is exposed, tested by `test_alert_rules_and_dashboard_only_use_metrics_that_exist`)**. Kepler, OpenTelemetry traces and a synthetic availability probe are design only and **not part of the final deployment** ([ADR-014](adr/ADR-014.md)).

### Which mode does Prometheus show right after a switch? (4 December 2026)

On the first cluster run, six seconds after the return to GREEN, `max by (mode) (shopping_operating_mode)` returned GREEN = 1 **and** RED = 1 ([evidence](evidence/demo-2026-12-04.txt)). Cause, from the configuration: the mode is read from the database by every pod at scrape time, but the pods (API, worker, controller) were scraped at different moments with a 10 s interval, and `max` over pods keeps the oldest sample that still says RED until every pod has been scraped again. Changes: the scrape job `shopping` uses a **5 s** interval (`deploy/k8s/monitoring/prometheus.yml`); the tile "Operating mode", the panel "Operating mode over time" and the alert `EnergyModeRed` read the series of the **controller pod only** (`role="controller"`), the one that decides the mode, so there is one series per mode; `record-demo.sh` repeats the all-pods query `max by (mode) (shopping_operating_mode == 1)` until it returns one mode (at most 90 s) and records the number of seconds. On the run of 4 Dec 2026 (19:31) the all-pods query returned one mode (GREEN) after 14 s and the controller-only query returned GREEN ([evidence](evidence/demo-2026-12-04-193149.txt)). Whether the Grafana tile shows it the same way was not checked in a browser.
