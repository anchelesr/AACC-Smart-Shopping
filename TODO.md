# TODO — Smart Shopping, final project

*Created 25 November 2026 from the state of the repository (revision 9). Deadline: **4 December 2026, 23:59** (Teams assignment "Final Project submission", one member submits). Status words: DONE (finished and checked), VERIFY (written, not yet checked in reality), IN PROGRESS, TODO, BLOCKED. Effort: S under 1 h, M 1–4 h, L over 4 h.*

## 1. Project Overview

Smart Shopping advises whether to buy or wait for a laptop (price history, present offers, seven-day forecast, rule-based advice, AI explanation) and adapts its own operation to simulated electricity signals (carbon intensity, price, renewable flag): it chooses an operating mode, defers work, changes the assistant's model and moves flexible workloads between a standard and an eco node pool. Expected final output: a running, deployable system on Kubernetes with CI/CD, monitoring, carbon metrics, demonstrated dynamic behaviour, a video of at most 5 minutes, and a file with the GitHub link; plus the course documents (specification, use cases, UML, ADRs, AI usage log).

## 2. Current Project Status

- **Code and tests are in good shape:** on 4 Dec 2026, 307 tests pass on SQLite (4 skipped) and 429 on PostgreSQL 16 (3 Kafka tests skipped). Same numbers as README and `docs/implementation.md`; start of the final work: 258 / 351 ([baseline](docs/evidence/baseline-2026-12-03.txt); checks of the end: [final-checks-2026-12-04.txt](docs/evidence/final-checks-2026-12-04.txt)).
- **Cluster, registry and GitHub have run (reported by the authors, 1 Dec 2026, screenshots held by the authors):** six green jobs of `ci-cd.yml` including the kind deployment and the smoke test; `demo-up.sh` on a local kind cluster; `demo-scenario.sh --auto` (worker moved to the eco pool and back); Prometheus 4/4 targets and 16 panels with data; Ollama image built and deployed. **Still open:** answers of a real model in the three modes (T010), panels 17–26, the SLO line on panel 13 and `/ops.html` on the cluster (the evidence file of `record-demo.sh --load` exists since 4 Dec 2026).
- **The video is not recorded** and nothing has been submitted. The code is on GitHub (T001); the branch `final-submission` of 3 Dec 2026 still has to be pushed by the authors.
- **Final work of 3 Dec 2026 (prompts 1–5, branch `final-submission`):** baseline evidence, rebuilt web UI with screenshots and a Playwright test, `/ops.html` operator page, SCI-like gCO2e metrics and Grafana panels, `scripts/record-demo.sh`, 4:45 video script and `docs/DEMO.md`, documentation reconciled with the code.
- **Work of 4 Dec 2026 (branch `slo-sci-cost-hpa`):** SLO under load (`scripts/load.py`, SLO line and 5xx panel, `record-demo.sh --load`, local evidence `docs/evidence/slo-local-2026-12-04.txt`), ESTIMATED SCI per GSF S08 and electricity cost (metrics, `/ops.html`, Grafana panels 21 to 26, `docs/carbon-adaptation.md`), HorizontalPodAutoscaler for the API with a vendored metrics-server ([ADR-005](docs/adr/ADR-005.md)). **Done by the authors on 4 Dec 2026:** `scripts/record-demo.sh --load` on kind, all checks PASS, the API went from 1 to 2 replicas ([evidence](docs/evidence/demo-2026-12-04.txt)).
- **Carbon claim (T012 DONE):** the default simulator window is now in the intensity trough (00:00–04:00 UTC): adaptive −9.5 % intensity at job start, −6.2 % per job; the old window is kept as counter-example scenario B (+0.7 % / +11.5 %). All values are simulated estimates.
- **Authors' own items are open:** reflections in the AI usage log, the three-version comparison table, the unnamed NASA standard, review of the tool's unconfirmed decisions.
- **Source conflicts:** resolved on 3 Dec 2026 by status notes in ADR-005, 009, 012, 013, 014, `docs/kubernetes-design.md` and the redrawn diagrams: CronJobs, Jobs, GitOps pull, Kafka in the cluster, OpenTelemetry and Kepler are not part of the final deployment. The official assignment (Teams screenshots) wins; the lecture PDFs in the project were not re-read for this plan.

## 3. Requirements Coverage

Source of requirements R1–R7: the Teams assignment "Final Project submission". C1–C6: the earlier course deliverables as recorded in `docs/submission-note.md`.

| ID | Requirement | Status | Evidence | Related Task |
|---|---|---|---|---|
| R1 | File with GitHub repository link | IN PROGRESS | Code pushed (GitHub run seen 2026-12-01); `SUBMISSION.txt` has the URL; not submitted | T006 |
| R2 | Running system (deployable and operable) | VERIFY | Image built and started on a local base; manifests build and validate; tests on two databases; deployed to a kind cluster in CI and smoke-tested (green 2026-12-01, screenshot; CI of Revision 2.1.4 green on 4 Dec 2026); `record-demo.sh --load` run by hand on kind on 4 Dec 2026, all PASS ([evidence](docs/evidence/demo-2026-12-04.txt)) | T003, T004, T017 |
| R3 | CI/CD pipeline | VERIFY | `.github/workflows/ci-cd.yml`; `actionlint` clean; ran on GitHub: six jobs green on 2026-12-01 (screenshot); package and smoke artifact to confirm | T002 |
| R4 | Observability and monitoring | DONE | `/metrics` (64 families), `deploy/k8s/monitoring` (10 rules, 26-panel dashboard; panels 17 to 26 checked statically only); `promtool` and parser OK; scraped live on kind: 4/4 targets UP, 10 rules OK, 16 panels with data (2026-12-01, screenshots) | — |
| R5 | Carbon metrics | VERIFY | Estimated energy/emissions in metrics; ESTIMATED SCI per answer and per job (GSF S08) and electricity cost (4 Dec 2026, `src/shopping/sci.py`); `docs/carbon-experiment.md` (reproducible); no measurement; default window in trough, counter-example kept (T012 done) | T018 |
| R6a | Dynamic redeployment on Kubernetes | VERIFY | `KubernetesApiCluster` tested against a fake API; manifests: only worker and Ollama evictable; eviction and return of the worker asserted by the smoke test that passed in CI (2026-12-01, screenshot); logs and demo evidence not yet seen | T003, T004 |
| R6b | Dynamic model exchange | VERIFY | `ModelByMode` and router tested with injected transport; no live Ollama | T010 |
| R7 | Video ≤ 5 min proving the claims | TODO | `docs/video-script.md` written; no recording | T005 |
| C1 | Project specification | DONE | `docs/project-specification.md` | — |
| C2 | Significant use cases | DONE | `docs/significant-use-cases.md` | — |
| C3 | UML use-case, sequence, component models (PlantUML) | DONE (see T024) | 9 diagrams `docs/diagrams`; compile check of rev 7 | T024, T028 |
| C4 | Architecture decisions | DONE | ADR-001 to ADR-018 (all set to Accepted from the implementation; the authors' confirmation of 015–018 is pending) | T013 |
| C5 | Documented AI use with prompt, model, reflection | IN PROGRESS | `docs/ai-usage-log.md`; reflections "Authors to complete" | T014 |
| C6 | Three-version comparison (no AI / AI / improved prompt) | TODO | Table empty | T015 |

## 4. Completed Tasks

- [x] **D01** Shopper path: REST API, frontend, advice rules, compare, watch and alerts (`tests/test_api.py`, `test_advice.py`, `test_watch_catalog.py`; frontend driven once in Chromium, revision 8).
- [x] **D02** Price import with validation and idempotence (`tests/test_importer.py`).
- [x] **D03** Carbon Monitor, Policy Engine with hysteresis, override, policy versions (`tests/test_policy_energy.py`).
- [x] **D04** Job Scheduler with leases, deadline that always wins, estimated kWh/gCO2e (`tests/test_forecast_scheduler.py`).
- [x] **D05** Forecast worker, evaluator, model registry with fallback and pin (same file).
- [x] **D06** LLM Gateway: guardrails, router, cache, memory, trace, review queue (`tests/test_llm_gateway.py`).
- [x] **D07** PostgreSQL and SQLite back ends; whole suite on both (429 passed on PostgreSQL 16, 4 Dec 2026).
- [x] **D08** Process roles `api|worker|controller|all`, three real processes on one PostgreSQL (`tests/test_roles_simulation.py`).
- [x] **D09** `KubernetesApiCluster` over real HTTP against `tests/fake_k8s.py` (test double, not Kubernetes).
- [x] **D10** Prometheus exposition parses with the official parser; rules and dashboard use only existing metrics (`tests/test_api.py`, `tests/test_k8s_manifests.py`).
- [x] **D11** Static validation: `kustomize` 5.4.3 + `kubeconform` 0.6.7 (K8s 1.31) on three overlays; `promtool`; `actionlint`; `yamllint`; `shellcheck`.
- [x] **D12** Carbon experiment is reproducible (run twice, diff empty; `tests/test_carbon_experiment.py`).
- [x] **D13** Container image builds and starts, non-root, SIGTERM exit 0 — **on a locally assembled Python 3.13 base only** (re-check on the real base in T026).

## 5. Critical Tasks — P0

### T001 — Push revision 9 to the GitHub repository
- [x] **T001 completed**
- **Priority:** P0 · **Status:** DONE (2026-12-01: workflow run on GitHub, screenshot of six green checks) · **Effort:** S
- **Reason:** nothing downstream (CI, GHCR, submission link) works until the code is on GitHub.
- **Requirement:** R1, R3 · **Files:** whole repository, `SUBMISSION.txt`
- **Depends on:** none
- **Steps:** unzip `AACC_Smart_Shopping.zip` over the clone; `git status` and read the diff; commit (message prepared in the conversation); push to `main`.
- **Acceptance:** [ ] commit visible on https://github.com/anchelesr/AACC-Smart-Shopping; [ ] `Dockerfile`, `.github/workflows/ci-cd.yml`, `deploy/k8s`, `scripts/` present on `main`.
- **Verification:** open the repository in a browser; run `git log -1`.

### T002 — First green run of `ci-cd.yml`
- [ ] **T002 completed**
- **Priority:** P0 · **Status:** IN PROGRESS — all six jobs green on 2026-12-01 (screenshot) after two fixes (smoke.sh called via bash, optional prometheus_client in a test; smoke test start signal set explicitly); package and `smoke-output` artifact not yet confirmed · **Effort:** M (L if fixes are needed)
- **Reason:** CI/CD is a required deliverable and the workflow has never run.
- **Requirement:** R3 · **Files:** `.github/workflows/ci-cd.yml`, `app.yml`, `scripts/smoke.sh`
- **Depends on:** T001
- **Steps:** [ ] open Actions, watch jobs `lint`, `test`, `manifests`, `carbon-experiment`, `image`, `deploy-kind`; [ ] for each failure copy the log and fix (likely: GHCR permission on first push, action versions, runner timing, kind pulls); [ ] re-run until green.
- **Acceptance:** [ ] all six jobs green on `main`; [ ] image `ghcr.io/anchelesr/aacc-smart-shopping:<sha>` exists in Packages; [ ] artifact `smoke-output` shows `SMOKE TEST PASSED`.
- **Verification:** screenshot of the green run and the package page (also used in the video).

### T003 — Deploy to a real kind cluster and pass `scripts/smoke.sh`
- [ ] **T003 completed**
- **Priority:** P0 · **Status:** IN PROGRESS — CI job `Deploy to kind and verify the adaptation` passed (2026-12-01, screenshot) and `demo-up.sh` deployed the whole system on a local kind cluster (all deployments ready); `bash scripts/smoke.sh` not yet run by hand · **Effort:** L
- **Reason:** "running system" and "dynamic redeployment" have no proof until a cluster runs them.
- **Requirement:** R2, R6a · **Files:** `scripts/demo-up.sh`, `smoke.sh`, `deploy/k8s/**`, `deploy/kind/kind-config.yaml`
- **Depends on:** a machine with Docker, kind, kubectl
- **Steps:** [ ] `scripts/demo-up.sh`; [ ] `scripts/smoke.sh`; [ ] on failure send the output (pods, events, logs) and fix; [ ] repeat from a deleted cluster once to prove it is reproducible.
- **Acceptance:** [ ] all deployments ready; [ ] smoke test ends with `SMOKE TEST PASSED`; [ ] the same on a second run from scratch.
- **Verification:** saved terminal output.

### T004 — Observe and record the eviction (taint → worker moves)
- [x] **T004 completed**
- **Priority:** P0 · **Status:** DONE (2026-12-01: `demo-scenario.sh --auto` on a local kind cluster: worker moved to the eco pool in AMBER and back to standard, real taints, `shopping_forecast_jobs_overdue` 0, no `error`/`forbidden` in the controller log; `demo-evidence.txt` saved by the authors; the list of placement decisions was seen only in part) · **Effort:** M
- **Reason:** the central dynamic-behaviour claim.
- **Requirement:** R6a · **Files:** `src/shopping/placement.py`, `deploy/k8s/base/worker.yaml`, `rbac.yaml`
- **Depends on:** T003
- **Steps:** [ ] run `scripts/demo-scenario.sh --auto`; [ ] check `kubectl get nodes` taints, worker pod node before/after, controller logs, `GET /ops/placement`; [ ] check that system pods (CoreDNS, local-path provisioner) evicted by the taint do not break the demo; [ ] check RBAC (no `forbidden` in controller logs).
- **Acceptance:** [ ] worker pod changes pool on every pool change in the scenario; [ ] no `failed` placement decision; [ ] `shopping_forecast_jobs_overdue` stays 0; [ ] `demo-evidence.txt` saved.
- **Verification:** `demo-evidence.txt`, `kubectl get pods -o wide` captures.

### T005 — Record the video (≤ 5 min)
- [ ] **T005 completed**
- **Priority:** P0 · **Status:** TODO · **Effort:** M
- **Requirement:** R7 · **Files:** `docs/video-script.md`
- **Depends on:** T003, T004, T011 (dashboard), ideally T010
- **Steps:** rehearse once; record following the script; cut waiting but keep the clock visible; check length.
- **Acceptance:** [ ] length ≤ 5:00; [ ] every row of the "Claim and proof" table appears on screen; [ ] no claim of measured energy, real signals or a general saving; [ ] if the stand-in model answered it is not called a language model.
- **Verification:** both authors watch it against the "What not to say" list.

### T006 — Submit in Teams before 4 Dec 23:59
- [ ] **T006 completed**
- **Priority:** P0 · **Status:** TODO · **Effort:** S
- **Requirement:** R1, R7 · **Depends on:** T001, T005
- **Steps:** one member uploads the video and the file with the link (`SUBMISSION.txt` or the repository URL); submit early, multiple submissions are allowed.
- **Acceptance:** [ ] submission confirmation in Teams; [ ] link opens without login from another account.
- **Verification:** screenshot of the confirmation.

## 6. Mandatory Tasks — P1

### T010 — Build the Ollama image and verify real model exchange
- [ ] **T010 completed**
- **Status:** IN PROGRESS (static checks and evidence script done in the sandbox; the real run needs the authors' Docker/kind) · **Effort:** M · **Requirement:** R6b · **Files:** `deploy/ollama/Dockerfile`, `deploy/k8s/overlays/ollama`, `src/shopping/llm/providers.py`
- **Depends on:** T003
- **Steps:** [ ] `scripts/demo-up.sh --with-ollama` (needs internet and ~1.5 GB); [ ] confirm the base tag `ollama/ollama:0.9.6` exists, else change `OLLAMA_IMAGE`; [ ] ask the assistant in GREEN, AMBER, RED; [ ] read `/ops/traces`.
- **Acceptance:** [ ] trace shows `local:qwen2.5:1.5b` in GREEN and `local:qwen2.5:0.5b` in AMBER, `TEMPLATE` with no model in RED; [ ] answers pass the output guardrail or are flagged honestly; [ ] Ollama pod moves with the worker.
- **Verification:** trace output; if small models fail the guardrail often, record the rate (do not hide it).
- **Sandbox evidence:** `kustomize build` + `kubeconform` of `overlays/ollama` (26 resources at that time; 27 on 4 Dec 2026) and `overlays/kind` (24 at that time; 25 on 4 Dec 2026) valid; models `qwen2.5:1.5b` (986 MB) and `qwen2.5:0.5b` (398 MB) exist in the Ollama library; mode→model mapping covered by `tests/test_llm_gateway.py`; new `scripts/ollama-evidence.sh` collects route/model/guardrail per answer and the failure count. **Not verified:** the Docker Hub tag `ollama/ollama:0.9.6` (not reachable from the sandbox), the build, the real answers, pod movement.

### T011 — Verify Prometheus and Grafana on the live cluster
- [x] **T011 completed**
- **Status:** DONE (2026-12-01, screenshots from the local kind cluster: Prometheus Targets 4/4 UP with role, node and pod labels (api ×2, worker, controller); Rules page loads both groups, 10 rules, all OK; all 16 dashboard panels show data; after the scenario the worker table shows node `shopping-worker2` and the worker pod; defects found on the way (AMBER shown green, raw table header, mode tile summed over pods) were fixed in `dashboards/shopping.json` and checked again) · **Effort:** M · **Requirement:** R4 · **Files:** `deploy/k8s/monitoring/**`
- **Depends on:** T003
- **Steps:** [ ] port-forward Prometheus: targets page shows api, worker, controller `UP`; [ ] rules page loads 10 rules; [ ] Grafana opens the dashboard without login; [ ] run the scenario and check every panel changes (mode, placement, worker node table, estimates).
- **Acceptance:** [ ] no panel is "No data" during the scenario (or the panel is fixed/removed); [ ] worker node table updates after eviction.
- **Verification:** screenshots; fix queries in `dashboards/shopping.json` and keep `tests/test_k8s_manifests.py` green.

### T012 — Decide and apply the simulator fix for the renewable window
- [x] **T012 completed** — DONE (option a chosen by the authors)
- **Status:** DONE · **Effort:** S · **Requirement:** R5 · **Files:** `src/shopping/energy.py` (`SimulatedFeed`), `scripts/carbon_experiment.py`, `tests/test_policy_energy.py`
- **Depends on:** authors' decision between (a) moving the default window to the intensity trough, (b) coupling intensity to the renewable flag, (c) leaving it and keeping both scenarios.
- **Steps:** apply the decision minimally; re-run `scripts/carbon_experiment.py`; update `docs/carbon-experiment.md`, `implementation.md` row 18 and the video script's numbers.
- **Acceptance:** [x] full suite green (255 passed SQLite, 348 passed PostgreSQL 16); [ ] CI step `carbon-experiment` green (diff against committed file; two local runs gave an empty diff, CI pending push); [x] docs and video quote the same numbers.
- **Evidence:** `SimulatedFeed.DEFAULT_RENEWABLE_HOURS = (0, 4)`; scenario A = default, B = former window; test checks the window is in the trough.
- **Verification:** `pytest`, experiment re-run.

### T013 — Review the tool's unconfirmed decisions
- [ ] **T013 completed**
- **Status:** TODO · **Effort:** S · **Requirement:** C4/C5 · **Files:** `docs/implementation.md` rows 17–22, `docs/ai-usage-log.md` Entry 5
- **Steps:** [ ] read rows 4–5, 9–11, 14–22; [ ] confirm or reject: Deployments instead of Jobs/CronJobs, Qwen model names, metrics derived from the database, controllable simulation, moved `postgres.yaml`, two-trace experiment; [ ] set ADR-011/013/014/017 to accepted or leave proposed.
- **Acceptance:** [ ] every row marked confirmed or changed; [ ] ADR statuses consistent with README table.
- **Verification:** diff of docs.

### T014 — Complete the AI usage log reflections
- [ ] **T014 completed**
- **Status:** TODO · **Effort:** M · **Requirement:** C5 · **Files:** `docs/ai-usage-log.md` (Entries 1–6)
- **Steps:** per entry write what AI did well and badly, what was corrected, what was done by hand; fill the tool/model of revision 1 if used; confirm the serving model name.
- **Acceptance:** [ ] no "Authors to complete" left; [ ] statements match what the authors actually did.
- **Verification:** `grep -n "Authors to complete" docs/ai-usage-log.md` returns nothing.

### T015 — Three-version comparison table
- [ ] **T015 completed**
- **Status:** TODO · **Effort:** M · **Requirement:** C6 · **Files:** `docs/ai-usage-log.md` Entry 2
- **Steps:** the authors fill versions 1–3 (without AI, with AI initial prompt, with improved prompt) for use-case model, sequence diagrams, component model, ADRs and write the comparison. The tool cannot supply version 1.
- **Acceptance:** [ ] all cells filled; [ ] comparison states differences in quality and effort.
- **Verification:** teacher's expectation re-read in the original assignment text.

### T016 — Name the NASA standard (or drop the question)
- [ ] **T016 completed**
- **Status:** BLOCKED (missing information) · **Effort:** S · **Files:** `docs/sync-report.md` (line "NASA standards"), `docs/references.md`
- **Steps:** ask which NASA recommendation the assignment means; add it or record that none applies.
- **Acceptance:** [ ] open question removed from the sync report or answered with a source.

### T017 — Fix what T002–T004 and T010–T011 reveal
- [ ] **T017 completed**
- **Status:** TODO (reserved buffer) · **Effort:** L
- **Steps:** each failure gets its own commit and, where behaviour changes, a regression test; keep tests green on SQLite and PostgreSQL.
- **Acceptance:** [ ] all tasks above reach their acceptance criteria; [ ] no new unverified claims in the docs.

### T018 — Replace "not verified" with evidence in the documents
- [x] **T018 completed**
- **Status:** DONE (3 Dec 2026: README, `docs/implementation.md`, `cicd.md`, `observability.md`, `verification-plan.md`, `sync-report.md`, `event-bus.md`, ADRs; remaining gaps listed there; the link to the green run and the real-model evidence are marked "to be added") · **Effort:** M · **Files:** `docs/implementation.md` ("Not verified", status table), `README.md` status paragraph, `docs/cicd.md`, `docs/observability.md`, `docs/sync-report.md`, `docs/verification-plan.md` (V-10, V-09)
- **Depends on:** T002–T004, T010–T011
- **Steps:** state only what was observed, with date and how; leave remaining gaps listed.
- **Acceptance:** [ ] every "never run" sentence is either true or replaced by evidence; [ ] counts of tests match the last run.

### T019 — Final rebuild of PDF and zip
- [ ] **T019 completed**
- **Status:** TODO · **Effort:** S · **Depends on:** T012, T018
- **Steps:** rebuild `Smart_Shopping_Assignment_1.pdf`; zip without `.git`, caches; check page count and tables.
- **Acceptance:** [ ] PDF matches the repository docs; [ ] repository `main` contains the same PDF.

## 7. Improvements — P2

- [ ] **T020 Drift detection shapes (FR-20, V-12)** — TODO · L. `forecast.py`, `drift_checks`; implement sudden/gradual/incremental/recurring detection or reword FR-20 as not implemented. Acceptance: synthetic series of each shape detected by tests.
- [ ] **T021 Golden set ≥ 30 cases (NFR-11, V-16) and router comparison (V-18)** — TODO · L. `tests/`, `llm/gateway.py`. Acceptance: groundedness rate reported; always-small vs always-large vs router compared on tokens, Wh, gCO2e, cost.
- [ ] **T022 Load test (NFR-01, V-05)** — DONE for the demonstration (optional: heavier run). `scripts/load.py` and a local run in GREEN and RED exist ([slo-local-2026-12-04.txt](docs/evidence/slo-local-2026-12-04.txt), one process, simulated cluster); the cluster run was made on 4 Dec 2026 (`scripts/record-demo.sh --load`, kind, port-forward to one pod: 0 errors, p95 7.9 ms); a heavier run is optional; note the single DB connection lock as a likely bottleneck.
- [ ] **T023 Availability probe (NFR-17, V-14)** — TODO · M. Probe `/health/ready` and one insights call per minute; report measured availability and repair time after killing a pod.
- [x] **T024 Redraw `deployment-kubernetes` and `cicd-pipeline` diagrams** — DONE (3 Dec 2026; `c4-container` redrawn too; all 20 PlantUML files compile) · M. Was: They show CronJobs/Jobs/Kafka and GitOps pull; the manifests have three Deployments, no Kafka, push-based CI deploy. Acceptance: diagrams compile and agree with `deploy/k8s` and `ci-cd.yml`.
- [x] **T025 Automated browser test of the frontend** — DONE (`tests/test_ui_e2e.py`, CI job `ui`) · M. Playwright, from the revision-8 manual run.
- [ ] **T026 Build the image on the real base and harden** — TODO · S. Confirm `python:3.12-slim` build in CI (done by T002); pin versions; add image scan if time.
- [ ] **T027 Run the Kafka integration tests (`events.yml`)** — TODO · S. Never run; either fix or mark the workflow optional.
- [x] **T028 Re-run PlantUML syntax check (`docs-validate.yml`)** — DONE (3 Dec 2026, 20 of 20 files) · S.

## 8. Optional Tasks — P3

- [x] **T030** Buttons for `/ops/simulation`: DONE on `/ops.html` (presets GREEN 120, AMBER 350, RED 520 g, custom values, clear).
- [ ] **T031** Measured energy with Kepler/CodeCarbon instead of estimates (L; excluded by the authors' decision, only if time and a supporting environment exist).
- [ ] **T032** TLS, rate limiting, user management for operator endpoints (L).
- [ ] **T033** Persistent Prometheus storage, PostgreSQL backup, Grafana login (M).
- [ ] **T034** Test Electricity Maps adapter with a real token (S).
- [ ] **T035** Argo CD / GitOps pull as described in ADR-009, CronJobs for scheduler (L).
- [ ] **T036** Market signals from public news (optional extension, `docs/market-signals.md`). Status VERIFY: implemented and unit-tested without network (51 market tests; the whole suite: 307 passed on SQLite, 428 on PostgreSQL, 4 Dec 2026); six topics, titles plus feed tags, description and hashtags; never run against the real feeds. Remaining: run once with `SHOPPING_MARKET_SCAN=on` on a machine with internet and check `/ops/market`; check feed licences and the BBC and NPR 1019 URLs; authors review the six-topic dictionary and the rule that tags/description only confirm; add `SHOPPING_MARKET_SCAN` to the deployment only after the cluster has internet access (S).

## 9. Testing and Validation

| Check | Command or evidence | Status |
|---|---|---|
| Unit and API tests, SQLite | `python -m pytest -q` (307 passed, 4 skipped on 4 Dec 2026; with `kustomize` on PATH) | DONE |
| Tests on PostgreSQL | `SHOPPING_TEST_POSTGRES=<throw-away db> python -m pytest -q` (429 passed, 3 skipped on 4 Dec 2026) | DONE |
| Manifests | `kustomize build deploy/k8s/overlays/ollama \| kubeconform -strict -kubernetes-version 1.31.0` | DONE |
| Prometheus files | `promtool check rules deploy/k8s/monitoring/rules.yml` | DONE |
| Workflow syntax | `actionlint .github/workflows/*.yml` | DONE |
| Real CI run | Actions tab; six green checks on 2026-12-01 (screenshot) | IN PROGRESS (T002: confirm package and artifact) |
| Cluster smoke test | `scripts/smoke.sh` in CI on kind, job green 2026-12-01 | IN PROGRESS (T003: also by hand) |
| Eviction and RBAC | smoke step 4 passed in CI; `demo-scenario.sh --auto` on kind (1 Dec); `scripts/record-demo.sh` adds a dated evidence file | DONE (T004); new evidence file to be recorded |
| Model exchange | `/ops/traces` in GREEN, AMBER, RED | TODO (T010) |
| Live monitoring | Prometheus targets and rules, Grafana panels; screenshots 2026-12-01 | DONE (T011) |
| Carbon experiment | `python scripts/carbon_experiment.py` + diff | DONE; T012 decided (window 00:00–04:00) |
| Load, availability, drift, golden set | V-05, V-14, V-12, V-16/V-18 | V-05: local run done, cluster run open; the others TODO (P2) |

## 10. Documentation and Presentation

- [ ] Video script followed and video recorded (T005).
- [x] README and `implementation.md` status updated with real evidence (T018).
- [ ] AI usage log reflections and three-version table (T014, T015).
- [x] Deployment and CI diagrams redrawn (T024).
- [ ] PDF rebuilt (T019).
- [ ] Prepare to answer: why Deployments instead of CronJobs; why the adaptive scheduler is worse on the default simulator; what is estimated and what is measured; what happens if the Kubernetes API or the energy feed is down; why the deadline wins over the mode.
- [ ] Have ready screenshots of the green pipeline, the dashboard and the taint/eviction output.

## 11. Risks and Blockers

| Risk or blocker | Impact | Mitigation |
|---|---|---|
| Workflow or cluster fails in ways not visible in the sandbox (first real run) | Missed deadline | Start T001–T003 immediately; buffer T017 |
| Eviction does not behave as designed (system pods, PVC, timing) | Core claim unproven | T004 early; if needed adjust tolerations/probes |
| GHCR push or package visibility | `image` job fails | Job saves the image as artifact, so `deploy-kind` can still run; fix permissions |
| Ollama build needs internet and ~1.5 GB; base tag unchecked | Model exchange unproven | Fall back to stand-in model, say so in the video |
| Small models violate the output guardrail | Many flagged or templated answers | Report the rate; the router/guardrail design handles it |
| Default simulator makes the carbon result unfavourable | Weak R5 | Done in T012: default window in the trough, old window reported as counter-example |
| Video over 5 minutes because evictions are slow | Penalty | Cut waits, keep the clock visible; rehearse |
| Authors' items cannot be done by the tool (reflections, version 1 of the comparison, NASA standard) | Incomplete course documentation | Do T014–T016 in parallel with technical work |
| **Source conflicts (resolved 3 Dec 2026 by status notes and redrawn diagrams):** `docs/kubernetes-design.md`, `cicd.md`, the deployment and CI diagrams, ADR-005/009 describe CronJobs, Jobs, Kafka in the cluster and GitOps pull; `docs/submission-note.md` lists ADR statuses | Documents contradict the implementation | Differences are recorded in `implementation.md` rows 2, 12, 17, 22; resolve in T013, T024 |
| Unclear: exact grading criteria and whether the lecture material in the project is binding | Possible missed requirement | Re-read the original assignment text before T006 |

## 12. Recommended Execution Order

1. **T001** push → **T002** CI run (start fixing immediately).
2. In parallel: **T003** cluster smoke test → **T004** eviction evidence.
3. **T011** monitoring check and **T010** Ollama (after T003).
4. **T012** decision and fix (small, can be done any time before T019); authors start **T013–T016**.
5. **T017** fixes for everything found.
6. **T018** documents with real evidence → **T019** PDF and zip.
7. **T005** record the video (after T004, T011 and T012 done; ideally T010).
8. **T006** submit, at least a day before the deadline.
9. P2 tasks only if everything above is done: T024, T022/T023, T020/T021, T025–T028.

Suggested calendar: 26–27 Nov T001–T004; 28 Nov–1 Dec T010–T017; 2 Dec T018–T019 and recording; 3 Dec submit; 4 Dec spare.

## 13. Definition of Done

- [ ] Latest revision pushed to `main`; `ci-cd.yml` green on that commit (T001, T002).
- [ ] `scripts/smoke.sh` passed on a real kind cluster, twice (T003).
- [ ] Eviction of the worker pod after a pool change observed and recorded (T004).
- [x] Prometheus targets up and Grafana dashboard shows live data (T011).
- [ ] Model exchange observed with a real local model, or the limitation stated plainly (T010).
- [x] Carbon numbers in documents and video match `docs/carbon-experiment.md` and say "estimate" and "simulated" (T012).
- [ ] No document claims anything as verified that was not run (T018).
- [ ] AI usage log complete with reflections and the three-version comparison (T014, T015).
- [ ] Video ≤ 5:00 recorded, every claim shown, nothing misrepresented (T005).
- [ ] PDF and zip rebuilt from the final repository (T019).
- [ ] File with the GitHub link and the video submitted in Teams before 4 Dec 2026 23:59, confirmation saved (T006).
