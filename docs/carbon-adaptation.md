# Carbon- and price-adaptive operation

The first revision only read a carbon signal and deferred forecast jobs. The reviewers asked how the application becomes *aware* of carbon and how it changes its configuration and behaviour. The lectures added two points: electricity **price** matters as much as carbon (hyperscalers choose where to compute because it is cheaper, and clean energy is a side effect), and the strongest form of adaptation is that **the application moves itself** to where energy is cheaper or cleaner, in addition to switching its own behaviour. This document defines both layers. All signals are **simulated** (Electricity Maps is an optional live source); thresholds are configurable demonstration values, not industry standards.

## The loop: sense, decide, act, feedback

| Step | Component | What happens |
| --- | --- | --- |
| Sense | Carbon Monitor | Every 5 minutes it fetches carbon intensity (gCO2e/kWh), electricity price (EUR/kWh) and a renewable-available flag, validates each value (range, timestamp) and stores the sample; a failed fetch is stored as MISSING. |
| Decide | Policy Engine | Every 5 minutes it classifies intensity and price separately against the active policy with hysteresis, takes the more restrictive class, lets available renewable energy force GREEN, applies any operator override and persists the *operating mode* with its reason, parameters and placement target. A mode change is published as an event. |
| Act, layer 1: behaviour | Job Scheduler, Model Router, Price Importer, Model Evaluator, workers, caches | Each consumer reads `IOperatingMode.current()` (cached up to 60 s; the event only makes the change visible earlier) and changes how it works. Nobody except the Carbon Monitor talks to the signal provider. |
| Act, layer 2: placement | Placement Controller | Moves the *flexible* workloads between the standard and the eco node pool with taints. |
| Feedback | Telemetry, job execution log | Mode changes, deferrals, placements, kWh and gCO2e are recorded; the operator compares them with an immediate-run baseline and may change the policy. |

Overview sequence: [06-carbon](diagrams/06-carbon.png). Detailed sequences: [ASUC-04a](diagrams/detail/sequence-carbon-decide.png) (configure, sense, decide), [ASUC-04b](diagrams/detail/sequence-carbon-act.png) (act, feedback) and [ASUC-04c](diagrams/detail/sequence-carbon-place.png) (relocate flexible workloads). Decision logic: [activity diagram](diagrams/previews/carbon-policy-activity.png).

![Operating-mode decision](diagrams/previews/carbon-policy-activity.png)

## Signals and operating modes

| Mode | Carbon intensity (default) | Electricity price (default) | Meaning |
| --- | --- | --- | --- |
| GREEN | up to 300 gCO2e/kWh | up to 0.20 EUR/kWh | Normal operation. |
| AMBER | above 300 up to 450 | above 0.20 up to 0.30 | Reduce optional work. |
| RED | above 450 | above 0.30 | Minimum energy use that still keeps deadlines and the shopper path. |

The mode is the **more restrictive** of the two classes. If renewable energy is available the mode is GREEN (renewable energy is always preferred, and deferring work would waste it), and the placement target is the eco pool. Price and carbon often move together but not always: cheap energy can be dirty and clean energy can be expensive, which is why both are kept as separate inputs and the reason of every decision names the signal that caused it.

**Hysteresis.** A signal's class rises only after two consecutive samples above a threshold and falls only when the value is below the threshold by the margin (default 10 %: carbon AMBER to GREEN at 270 and RED to AMBER at 405; price at 0.18 and 0.27). This avoids flapping (NFR-16).

**Missing signal.** If there is no valid sample for longer than the stale limit (default 30 minutes), the Policy Engine behaves as GREEN with the reason `signal_stale` and raises a metric. If only one signal is missing, the other still decides. Service quality has priority over a guess about carbon.

**Operator override.** The operator can force a mode for at most 24 hours, for example for a demonstration or an incident. The override is audited and expires on its own.

**Signal sources.** The Energy Signal Provider has two implementations behind one interface (`IEnergyFeed`): a **simulator** that produces a cheap and an expensive phase with a slow wave and random jumps and toggles renewable availability on a configurable schedule, and an optional **Electricity Maps adapter** for real data. The simulator exposes the same values as Prometheus metrics, so dashboards show what the controller saw. Region and provider choice matter for real deployments (European region preferred).

## What changes in each mode (layer 1: behaviour)

| Behaviour | GREEN | AMBER | RED |
| --- | --- | --- | --- |
| Forecast jobs | Run all due jobs | Run a job only if at most half of its deadline window remains; defer the others | Defer until the deadline |
| Deadline reached | Run | Run | Run (the deadline wins in every mode) |
| Worker concurrency | 3 | 1 | 1 |
| Assistant route (router, value and cost, [AI architecture](ai-architecture.md)) | Template, cache, small local model for V of at least 1; the large external model only for V of at least 3 after a failed check | Template, cache, small model for V of at least 2; no large model | Template or cache only; answer labelled *simplified* |
| Cache lifetime (insights and assistant) | 5 min | 30 min | 60 min |
| Optional batches (model evaluation, import backfills) | Run | Defer | Defer |
| Mandatory daily import | Run | Run | Run |
| Shopper interface | No notice | No notice | Short notice that AI explanations are simplified to save energy |

Two protections prevent starvation and silent degradation. Optional batches have a maximum deferral of 7 days, after which they run in any mode. The mandatory daily import is never shifted, because users see current observations and the earlier review showed that reducing collection is not a substitute for lower emissions.

## Placement (layer 2: the application moves itself)

The cluster has two node pools: **standard** (fast, default) and **eco** (a simulated node group with lower carbon or price, and lower speed or power). In a local cluster they are two labelled nodes; in a real deployment they would be node groups in different zones or regions. The target pool comes from the mode:

| Condition | Placement target for flexible workloads |
| --- | --- |
| GREEN without renewable energy | standard |
| AMBER or RED | eco |
| Renewable energy available (mode GREEN) | eco |

**Mechanism.** The Placement Controller taints the non-target pool with `energy-role=blocked:NoExecute` and removes the taint from the target pool. Pods without a matching toleration (forecast and evaluation Jobs, the local model runtime) are evicted and Kubernetes reschedules them on the target pool; nobody chooses a node by hand. The request path (frontend, backend), the database, the event broker, monitoring and the controller itself carry a toleration and never move. This is the same pattern as the course demonstration (labelled nodes, taints, tolerations, a polling scheduler installed with Helm), adapted to our modes.

**Safety.** The controller changes taints only when the decision changes (otherwise every loop would evict pods), keeps a dwell time of 15 minutes between changes, requires a ready node in both pools, never leaves zero schedulable nodes and records every decision including skipped ones (NFR-20). An evicted Job is idempotent and leased, so it is retried before its deadline; the deadline still wins in every mode.

**Trade-off.** The eco pool may be slower, so a relocated job takes longer. This is a design question the experiment answers with numbers (a slower node used rarely versus a stronger node used when speed matters), not an assumption.

## What changes in the project when a signal changes

This table follows one change of a signal through the whole system, so that behaviour and configuration changes are traceable. All values are demonstration defaults and are configurable.

| Change in the signal | Decision (Policy Engine) | What changes automatically | What stays | Visible in |
| --- | --- | --- | --- | --- |
| Carbon intensity rises above 300 (two samples) | GREEN to AMBER | Jobs wait until half of the deadline window is left; concurrency 3 to 1; router raises the required value (SMALL needs V of at least 2, no LARGE); cache lifetime 5 to 30 min; optional batches deferred; placement target eco | Deadlines, mandatory import, stored prices, forecast display | `operating_mode`, `mode_changes_total`, `placement_decisions_total` |
| Carbon intensity rises above 450 | AMBER to RED | Jobs wait until the deadline; router answers only from templates or cache with a *simplified* label and a shopper notice; cache lifetime 60 min | Deadlines, mandatory import, shopper path | `router_decisions_total` (reason, mode), assistant route shares |
| Electricity price rises above 0.20 or 0.30 EUR/kWh | GREEN to AMBER or RED, even if carbon is low (the more restrictive signal decides) | The same as for carbon at that level; the cost estimate of each call uses the new price | As above | `electricity_price_eur_per_kwh`, `assistant_estimated_cost_eur_total` |
| Renewable energy becomes available | Mode GREEN, placement target eco | Deferred jobs are released; flexible workloads move to the eco pool; router allows SMALL and, with enough value, LARGE | Safety rules of placement (dwell time, ready nodes) | `renewable_available`, `placement_decisions_total` |
| A signal falls below its threshold minus 10 % | Class falls (hysteresis) | The previous changes are reversed in the same way | Nothing is reversed on a single noisy sample | `mode_changes_total` |
| A signal is missing for more than 30 minutes | GREEN with reason `signal_stale`, or the other signal decides | Normal operation; the router logs unknown cost | The shopper path | `signal_status` |
| The operator edits the policy or overrides the mode | New policy version or forced mode with expiry | Takes effect without redeployment within the pull interval (NFR-13) | History and audit entries | policy version, audit log |

## Runtime reconfiguration

Policy defaults live in Git (ConfigMap) and seed the first policy version. At runtime the operator edits the policy through the Operator Console; the Policy Engine validates it (ascending thresholds for both signals, margin 0-30 %, deadline 1-72 h, override at most 24 h, placement dwell time), stores a new immutable version with the author and the change, and uses it at the next evaluation. The current mode, its reason, its parameters, its placement target and the policy version are stored in the database, so every workload sees the same state and a change needs no redeployment (NFR-13). The effective delay is at most one evaluation interval plus the 60 s cache; the `mode.changed` event usually makes it shorter.

## Energy and carbon estimate

`energy_kWh = average_power_W * duration_s / 3,600,000`  
`estimated_gCO2e = energy_kWh * grid_intensity_gCO2e_per_kWh`  
`estimated_cost_EUR = energy_kWh * price_EUR_per_kWh`

For jobs we need a documented power estimate (a configured average power per worker and pool class) or a measurement if available (Kepler for pods, CodeCarbon for Python jobs; see [Observability](observability.md)). For assistant calls the energy is an **estimated value** derived from tokens and a configured factor per model class; the factor is an assumption to be calibrated and is reported as such. The estimate covers server-side compute, not laptop manufacturing or shipping. Energy savings and lower grid intensity are separate effects: shifting a fixed job can reduce emissions or cost even if energy stays the same, while retries, evictions and extra runtime can cancel the benefit.

### SCI per answer and per forecast job

The project reports an **estimated Software Carbon Intensity** in the sense of the Green Software Foundation (SCI specification; the course session S08 gives the order *boundary, then R, then E, then I, then M*). It follows the specification's formula but it is **not a certified SCI score**: every input is configured, assumed or simulated. Code: `src/shopping/sci.py`; metrics: `src/shopping/metrics.py`.

```latex
\mathrm{SCI} = \frac{(E \cdot I) + M}{R}
\qquad
M = TE \cdot \frac{TS}{TL} \cdot \frac{RS}{TR}
```

with `E` the energy of one functional unit in kWh, `I` the carbon intensity in gCO2e/kWh, `M` the embodied carbon of the hardware charged to the unit in gCO2e, `R` the functional unit, `TE` the total embodied carbon of one server, `TL` its lifetime, `TS` the time the unit ran, and `RS / TR` the share of the server that the process uses. Because `R` is one answer or one job, the SCI is simply `E x I + M` per unit.

**Boundary and functional unit (S08: boundary first, then R)**

| Item | Assistant answer | Forecast job |
|---|---|---|
| Functional unit R | one answer of the assistant | one forecast job run by the scheduler |
| Boundary in space | server-side compute of the answer: the model call (the small local model; the large external model has no estimate and is left out) **and the overhead of the shopper API that serves the request** | server-side compute of the worker pod for the job |
| Boundary in time | from the call of the router to the end of the answer (`latency_ms`) | from the start of the job to its end (`duration_s`, or `SHOPPING_JOB_ASSUMED_SECONDS` if set, the same time basis the scheduler uses for its energy) |
| Excluded | the shopper's device, network transfer, the web tier, the database, monitoring, **the idle baseline of the nodes** (reported separately, see below), training of the models | the same |
| E (energy) | `(tokens_in + tokens_out) x wh_per_token / 1000` kWh, `wh_per_token = 0.0004` Wh (configured assumption); the router assumes `tokens_out = 220`, so the value is an upper bound; template, cache and refused answers call no model: E_model = 0. **Plus the API overhead of every answer:** `E_api = P_api x answer duration x CPU share` (`P_api` = `POWER_W[standard]` = 65 W, `CPU share` = 0.25, both configurable assumptions, see below). `E = E_model + E_api` | `POWER_W[pool] x duration_s / 3,600,000` kWh, `POWER_W` = 65 W (standard) or 45 W (eco), assumed average power of a worker |
| I (intensity) | location-based intensity of the signal when the answer was made (simulated unless a real feed is configured) | the same, at the time of the run |
| M (embodied) | `TE x (TS / TL) x (RS / TR)` with TS = the latency of the answer | the same with TS = the run time of the job |
| Stored result | `est_gco2e` (the model component of `E x I`) with the router decision; the metrics add the API component and M, both computed from the stored latency and the signal in force | `job_log.gco2e` (`E x I`); the metric adds M |

**API overhead (A2).** Before this change a template, cache or refused answer had E = 0 although the API process used CPU to build and send it. Now every answer carries an estimated overhead of the API, added to answers with a model as well so that the modes are comparable, and the two components are kept apart:

| Variable | Default | Meaning |
|---|---|---|
| `SHOPPING_API_POWER_W` | 65 | `P_api`: derived from the existing assumed active power of a standard-pool worker (`scheduler.POWER_W["standard"]`). An assumption. |
| `SHOPPING_API_CPU_SHARE` | 0.25 | Part of that power charged to one request being answered. **An assumption, not measured**; capped at 1. |

`E_api = P_api x answer duration x CPU share`, `gCO2e_api = E_api x I` with `I` of the newest valid signal sample at the time of the answer. Example: a 5 ms template answer at 520 gCO2e/kWh: 65 W x 0.005 s x 0.25 = 0.081 J = 2.3e-8 kWh = about 1.2e-5 gCO2e. **The saving in RED is therefore mainly that no model is called (a model answer costs orders of magnitude more), not that the answer consumes nothing.** The measurement boundary of the SCI explicitly contains the API overhead; it does not contain the web tier outside the API process, the database or the network. The carbon experiment (`docs/carbon-experiment.md`) is unchanged: it compares forecast jobs and does not use the answer overhead (its diff is empty).

**Embodied carbon M (configuration).** `TE`, `TL` and `RS / TR` are environment variables with defaults that are documented here:

| Variable | Default | Meaning and source |
|---|---|---|
| `SHOPPING_EMBODIED_KGCO2E` | 4300 | Embodied carbon of one server (`TE`). Source: Dell PowerEdge R740 full life cycle assessment, manufacturing stage 4,288 kgCO2e (EU), [Full_LCA_Dell_R740.pdf](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/Full_LCA_Dell_R740.pdf) (opened 4 December 2026; the total over the life is 8,617 kgCO2e). That configuration is storage heavy (8 x 3.84 TB SSD), so the default is on the high side for a small server. |
| `SHOPPING_HARDWARE_LIFETIME_YEARS` | 4 | Lifetime `TL`; the same Dell assessment uses four years. |
| `SHOPPING_RESOURCE_SHARE` | 0.05 | Share `RS / TR` of one server used by one of our processes. **An assumption, not measured**; capped at 1. |

With these defaults `M` is 4.3e6 g x 0.05 / (4 x 365.25 x 86,400 s) = about 0.0017 gCO2e per second of run time. Invalid or non-positive values fall back to the defaults. The gauge `shopping_sci_estimated_embodied_gco2e_per_second` shows the value in use.

**Idle baseline (separate, subtracted from the units).** A ready node draws power whether or not a unit runs on it. The SCI of a unit should contain only what the software causes, which is why S08 says to *subtract the idle baseline*: adding it to every answer or job would make the figure depend on how many units share the node, and would reward idleness elsewhere. The idle baseline is therefore **not** added to E. It is reported on its own, per pool: `shopping_estimated_idle_power_watts{pool}` (ready nodes x assumed idle power: `SHOPPING_IDLE_POWER_W_STANDARD`, default 30 W, and `SHOPPING_IDLE_POWER_W_ECO`, default 20 W, both assumptions) and `shopping_estimated_idle_energy_kwh_total{pool}` (integrated over time inside each process at every scrape or call of `/ops/carbon`; it resets when the process restarts, so use `increase()`; every pod integrates its own, so the values of pods differ and the panel `max by (pool)` shows the pod that has run longest). The ready nodes are those that the Placement Controller reports from the (real or simulated) cluster. The idle energy is useful to see what moving work to the eco pool does *not* save: the node that is left behind still idles.

**What is an estimate and what is a measurement.** Nothing in the SCI is measured. E is a configured power or token factor times a duration, I is a simulated or configured signal, `TE`, `TL` and the resource share are assumptions with the source named above, and the idle power is assumed. All values are labelled ESTIMATE: the metric names contain `estimated`, the panels start with "ESTIMATE:", and `/ops.html` and `/ops/carbon` show an ESTIMATE label. They are suitable for comparing modes and for showing the direction of the adaptation, not for reporting absolute emissions. A calibration with Kepler or CodeCarbon (see [Observability](observability.md)) would replace the assumed power factors; CodeCarbon does not measure outside the process it runs in, so it cannot replace them for the cluster.

**Metrics.** `shopping_assistant_estimated_gco2e_per_answer{mode}` (the MODEL component only, kept as before) and `shopping_forecast_job_estimated_gco2e` (energy x intensity, without M); `shopping_assistant_estimated_{energy_kwh,gco2e,cost_eur}_by_component_total{mode,component}` with `component` = `model` or `api` (counters from the database; the average per answer is the counter divided by `shopping_assistant_estimated_sci_gco2e_per_answer_count`); `shopping_assistant_estimated_sci_gco2e_per_answer{mode}` (SCI of an answer: model + API + M) and `shopping_forecast_job_estimated_sci_gco2e` (SCI of a job, with M); `shopping_assistant_estimated_electricity_cost_eur_per_answer{mode}` and `shopping_job_estimated_electricity_cost_eur_total` (cost, next section). The histograms have `_bucket`, `_sum` and `_count` and are derived from the database, so every pod exposes the same values; dashboards combine pods with `max`, not `sum`. Panels: "ESTIMATE: SCI per answer (gCO2e, average by mode)", "ESTIMATE: SCI per forecast job (gCO2e)", "ESTIMATE: electricity cost (EUR)", "ESTIMATE: idle power by pool (W)", "ESTIMATE: gCO2e per answer by mode, split model / API overhead". The first estimate (`E x I`) keeps its panels.

### Cost and the trade-off between energy, emissions, cost and latency

**Cost estimate.** `cost_EUR = estimated kWh x simulated electricity price in force when the unit ran` (the newest valid signal sample not later than the unit). Jobs: `shopping_job_estimated_electricity_cost_eur_total` (counter). Answers: `shopping_assistant_estimated_electricity_cost_eur_per_answer{mode}` (histogram, so the average by mode is `_sum / _count`). It is the electricity only; the fee of an external model (`est_cost_eur`, used by the router's cost cap) is a different figure and is not mixed in. A unit without a price sample has no cost and is left out, not counted as 0. `/ops.html` shows the cost of the jobs and the average cost and SCI per answer beside the emissions, each with the ESTIMATE label.

**Trade-off (criterion "sustainability trade-offs").** The four quantities do not move together, and the modes choose between them on purpose:

| | GREEN | AMBER | RED |
| --- | --- | --- | --- |
| Energy | the most: all due jobs run, a small model answers | less: fewer concurrent jobs, small model only for valuable questions | the least extra: jobs wait for their deadline, answers come from templates or the cache (no model, so no model energy; the small API overhead remains) |
| Emissions | low per kWh, so more work is acceptable | work moves towards cleaner moments | the dirtiest energy is avoided, but only for work that can wait; the embodied part M does not disappear (the server exists anyway) |
| Cost | low price: the same work costs least | medium | the price is high, so skipped work saves the most money |
| Latency and quality | the best: full answers, forecasts fresh | forecasts may be up to half a deadline window old | the price of saving: simplified answers and forecasts as old as the deadline allows; the shopper path itself is never slowed |

Cheap energy can be dirty and clean energy can be expensive, which is why both signals decide and the more restrictive one wins. Shifting a fixed job changes emissions and cost but not energy; retries and evictions can cancel the benefit; the idle baseline of the node stays. The API latency (SLO p95 at most 2 s) must hold in every mode: it was checked under load in GREEN and RED ([slo-local evidence](evidence/slo-local-2026-12-04.txt), a local run, not the cluster; the cluster run is `scripts/record-demo.sh --load`).

**Operator view.** `/ops.html` (besides the presets it can play two simulated scenarios, "Evening peak" and "Mixed signals", one step every 20 s through the same operator endpoints; the page says what the shopper will see; the signal stays simulated) (operator token entered in a form, never in the URL) shows the simulated signal, mode, reason, policy version, override, target pool, the latest Placement Controller decisions, the node and pool of the worker pod (from heartbeats written by the worker and controller into the database, so no RBAC for pods is needed), scheduler decisions, router decisions by mode, the active forecast model and the estimates above (energy, emissions, SCI, electricity cost and the idle power of the pools, each with an ESTIMATE label); it refreshes every 2.5 s. Endpoints: `GET /ops/runtime`, `GET /ops/carbon`.

## Evaluation plan (NFR-10)

1. Replay the same simulated 7-day trace of intensity, price and renewable flag three times with the same forecast jobs and assistant questions.
2. Run A: *immediate* (policy fixed to GREEN, no placement). Run B: *adaptive behaviour* (default policy, no placement). Run C: *adaptive behaviour and placement*.
3. Record per run: total kWh (and the method: estimated or measured), estimated gCO2e and cost, deferrals, deadline overrides, deadline misses, maximum and 95th-percentile forecast age, failures, retries and evictions, assistant route shares, tokens, API p95 latency.
4. Run D (routing): replay the same assistant questions through *always SMALL*, *always LARGE* and *the router*, and record tokens, estimated Wh, gCO2e, cost and the share of grounded answers, so the effect of the value and cost gate is shown with numbers.
5. Run the same forecast job on both pools and report execution time, energy and estimated gCO2e, so the speed versus energy trade-off is shown with numbers.
6. Report differences with their limits (simulated signals, synthetic data, estimation method, a small cluster). Do not claim savings that were not measured.

## Risks

| Risk | Mitigation |
| --- | --- |
| Forecasts become older during long RED periods | Persisted deadline, forced execution, NFR-02 monitoring. |
| Mode flapping | Hysteresis, two-sample rule, NFR-16 test with a noisy trace. |
| Wrong or missing signal | Validation, MISSING samples, stale-signal fail-safe, one signal can carry on without the other. |
| Operator error | Validated policy, audit trail, expiring override, version history. |
| Evictions waste work or starve the cluster | Dwell time, safety checks, idempotent leased jobs, tolerations for the request path, NFR-20. |
| Adaptation costs more than it saves | Compare with the immediate-run baseline; keep overhead (evictions, retries) visible. |
| The controller has cluster permissions | Dedicated service account with only the permissions to read nodes and patch taints; audit of decisions. |
