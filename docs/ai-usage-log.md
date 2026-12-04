# AI usage log

The course expects every exercise to be done with documented AI use: the prompt, the model, and a reflection on what AI did well and badly. The end-to-end responsibility for the result rests with the authors. This log records the use of AI for the revision of the architecture documents. **Entries marked "authors to complete" cannot be filled in by the tool and must be completed by the authors before submission.**

## Entry 1 - Revision 2 of the architecture documents (25 November 2026)

| Item | Record |
| --- | --- |
| Tool and model | Claude, configured as `claude-sonnet-5-5`. The serving model may differ from the configured one, so the exact model should be confirmed by the authors. |
| Task | Revise the specification, use cases, diagrams, ADRs and PDF according to the course feedback on revision 1. |
| Initial prompt (summary) | The reviewer comments were pasted verbatim, with the request to update the repository archive, the architecture and the PDF accordingly and to propose further solutions for approval. |
| Follow-up prompt | The authors approved the proposal ("implement everything") after a written plan that listed decisions on the assistant and router, the forecast model, CI/CD depth, carbon behaviours and the document language. |
| What AI produced | Drafts of the revised specification and requirements, the four use cases and five sequences, the component model and interface catalogue, the carbon operating modes, the AI architecture, the CI/CD design, ADR-004 and ADR-007 to ADR-010, the traceability matrices and the PDF layout. |
| Checks done on the output | All PlantUML files of revision 2 (twelve at that time) compile and were rendered and inspected; message numbers quoted in the text were compared with the rendered sequences; identifiers (FR, NFR, ASUC, ADR) were cross-checked between documents; the documentation workflow logic was run locally on good and broken diagrams. |
| Corrections made during the work | A component-diagram layout that was unreadable was redrawn with assembly connectors; a clipped message in a sequence was fixed; an inconsistency between the deployment view and the component model for the evaluation job was resolved; a claim about dependency direction was corrected. |
| Checks the authors still need to do | Whether the thresholds, windows and intervals are acceptable; which candidate forecast model to use; whether the in-scope features fit the available time; whether the wording matches the authors' own understanding; whether every statement can be defended in the oral presentation. |
| Reflection (what suited AI, what did not) | See [Author reflections](#author-reflections) at the end of this file. |

## Entry 1b - Revision 3: integration of the lecture notes (25 November 2026)

| Item | Record |
| --- | --- |
| Tool and model | Claude, configured as `claude-sonnet-5-5` (serving model to be confirmed by the authors). |
| Task | Take over the points of the lecture notes (67 pages) that matter for this project, plus the authors' own list: router decides whether to call a model, harness engineering, whether an agent is worth it, tracing to requirements, stakeholder importance, behaviour that follows electricity price and carbon. |
| Prompt (summary) | The authors listed the topics, attached the notes and asked to integrate what is important or mentioned about the project and makes sense. The request to take decisions together with the authors was explicitly postponed. |
| What AI produced | Three new documents (data engineering, observability, distribution and dependability), ADR-011 to ADR-015 with status "proposed", the Placement Controller, Event Bus and Local Model Runtime in the component model, ASUC-04c, two C4 views, new requirements FR-18 to FR-20 and NFR-17 to NFR-20, and changes in the existing documents. |
| Checks done on the output | Syntax check of all PlantUML files; identifiers and links compared across documents; message numbers in the text compared with the sequences; availability arithmetic recomputed (one claim in the notes was wrong and was corrected). |
| Open for the authors | Confirm or change ADR-011, ADR-013 and ADR-014; the price thresholds (0.20 and 0.30 EUR/kWh) are demonstration values; whether to keep the event bus and the eco-pool simulation within the available time; reflection on what worked. |
| Reflection (what suited AI, what did not) | See [Author reflections](#author-reflections) at the end of this file. |

## Entry 1c - Revision 4: router, harness, agent, stakeholders, traceability (25 November 2026)

| Item | Record |
| --- | --- |
| Tool and model | Claude, configured as `claude-sonnet-5-5` (serving model to be confirmed by the authors). |
| Task | Carry out a prompt that the authors prepared from their topic list: router decision, harness, agent yes or no, tracing to requirements, stakeholder importance, behaviour from energy price and carbon. |
| Prompt and decisions | The authors' prompt asked for an audit first, then a list of decisions. The tool listed seven decisions with options and a recommendation; the authors replied "do the recommended steps", which we read as approval of options A for decisions 1 to 6; decision 7 (thresholds, Kafka against NATS) stayed a proposal. |
| What AI produced | Router rules with value score and cost estimate, harness map, ADR-015 (rewritten) and ADR-016, stakeholder table with priorities and conflict rules, test identifiers, the evidence table and the signal-change table, new metrics. |
| Checks done on the output | Syntax of the PlantUML files, links, identifier coverage (every requirement has a test), and consistency between documents. |
| Open for the authors | Check that the stakeholder priorities and the router numbers (value points, V of at least 1, 2 and 3, half of the budget for the large model) match your judgement; they are demonstration values. Reflection on what worked. |
| Reflection (what suited AI, what did not) | See [Author reflections](#author-reflections) at the end of this file. |

## Entry 1d - Revision 5: a working event bus (25 November 2026)

| Item | Record |
| --- | --- |
| Tool and model | Claude, configured as `claude-sonnet-5-5` (serving model to be confirmed by the authors). |
| Task | Make the Kafka event bus of ADR-012 functional. |
| Prompt | "Include Kafka so that Kafka is functional" (translated from Slovak). We read it as: implement it, not only describe it; ADR-012 was therefore accepted. |
| What AI produced | The event code and tests in `src` and `tests`, the Kafka manifests, the docker-compose file, the workflow `events.yml` and the document `event-bus.md`. |
| Checks done on the output | 30 automated tests pass; the YAML files parse; a test compares the topics in the deployment files with those in the code. |
| What could not be checked | No container runtime and no access to the Kafka image in the environment, so nothing was run against a real broker. The environment variables of the broker follow the documented settings of the `apache/kafka` image and have to be confirmed by running it. |
| Open for the authors | Run the compose file, the demonstration and the integration tests; record the result in the verification plan (V-11). Decide whether a single broker is enough for the demonstration. Reflection. |
| Reflection (what suited AI, what did not) | See [Author reflections](#author-reflections) at the end of this file. |

## Entry 1e - Revision 6: synchronisation with supplied diagrams (25 November 2026)

| Item | Record |
| --- | --- |
| Tool and model | Claude, configured as `claude-sonnet-5-5` (serving model to be confirmed by the authors). |
| Task | A prepared prompt (audit, plan, implementation, validation) to synchronise the project with a supplied use-case diagram and six sequence diagrams. |
| What AI produced | The audit and decisions in `sync-report.md`, ADR-017, advice, catalog and watch code with tests, two supplementary sequences, changes to six diagrams and to the documents. |
| Checks done on the output | 68 automated tests pass, all diagrams compile and were rendered and inspected, links and identifiers were cross-checked, message numbers were recomputed. |
| Decisions the tool made and the authors must confirm | Server-side watch (ADR-017); keeping the project's behaviour for an unavailable carbon signal; brand list as the only "preference"; no claim about NASA standards because none was identified. |
| Reflection (what suited AI, what did not) | See [Author reflections](#author-reflections) at the end of this file. |

## Entry 1f - Revision 7: replacement of the diagrams (25 November 2026)

| Item | Record |
| --- | --- |
| Tool and model | Claude, configured as `claude-sonnet-5-5` (serving model to be confirmed by the authors). |
| Task | Draw the sequence diagrams in the style of the supplied zip with the project's components, add a communication diagram and a component diagram, redraw the supplied use-case figure so that it fits the project, replace the old diagrams in the repository, README and PDF, and move the comments below the images into the text. |
| What AI produced | The nine PlantUML diagrams `01` to `09`, the generator of the use-case figure, the edits of the documents and `sync-report.md` (section "Revision 7"). |
| Checks done on the output | Syntax check of all PlantUML files, rendering and visual inspection of the images, message numbers in the text recomputed from the sources, links checked. The use-case figure was inspected visually only. |
| Decisions the tool made and the authors must confirm | The three detailed carbon sequences are kept next to the new overview; the content of the new use-case figure (four use cases in four bands, two extensions of UC2); the new sequences are condensed and omit telemetry calls. |
| Reflection (what suited AI, what did not) | See [Author reflections](#author-reflections) at the end of this file. |

## Entry 2 - Comparison required by the course

For each exercise the course asks for three versions and a comparison: (1) done without AI, (2) done with AI and an initial prompt, (3) done with AI and an improved prompt. The tool cannot supply version 1 or the authors' judgement.

| Exercise | Version 1: without AI | Version 2: initial prompt | Version 3: improved prompt | Quality differences and reflection |
| --- | --- | --- | --- | --- |
| Use-case model | Authors to complete | Authors to complete | Authors to complete | Authors to complete |
| Sequence diagrams | Authors to complete | Authors to complete | Authors to complete | Authors to complete |
| Component model | Authors to complete | Authors to complete | Authors to complete | Authors to complete |
| ADRs | Authors to complete | Authors to complete | Authors to complete | Authors to complete |

## Entry 3 - Revision 1

Authors to complete: the tool, model and prompts used for the first revision, if any.

## Entry 4 - Revision 8: implementation of the shopper path and the control loop (25 November 2026)

| Item | Record |
| --- | --- |
| Tool and model | Claude, configured as `claude-sonnet-5-5` (the serving model may differ; the authors should confirm). |
| Task | Implement the REST API and frontend, Carbon Monitor and Policy Engine, Job Scheduler, Forecast Worker and Model Evaluator, Placement Controller, LLM Gateway with router, guardrails and a local model, price import and PostgreSQL, with tests, and update the documents. |
| Prompt (summary) | The authors confirmed the recommended proposals and listed the six areas above. |
| What the tool produced | The modules and tests listed in [implementation status](implementation.md), the PostgreSQL manifest, a workflow, and the documentation changes of revision 8. |
| What was checked by running | The test suite on SQLite and on a real PostgreSQL 16 server, the application over HTTP, and the frontend once in Chromium. Not run: Kafka integration tests, manifests, GitHub workflows, the `kubectl` and model HTTP adapters against real systems. |
| Decisions the tool took (candidate, concurrency, stand-in model, in-process cache, operator token confirmed by the authors on 25 November 2026; the rest not yet reviewed) | The forecast candidate (damped Holt, [ADR-008](adr/ADR-008.md) addendum); concurrency as jobs started per tick; a deterministic stand-in instead of a language model as the default local model; in-process cache and memory; one static operator token; the sixteen differences in [implementation status](implementation.md). |
| Errors found and fixed during the work | A deferral clock of the optional backfill was reset by the mandatory daily import (found by a test, fixed); test expectations that assumed parallel job execution were corrected after the behaviour was reviewed; a repeated identical deferral flooded the job log (deduplicated). |
| Reflection | See [Author reflections](#author-reflections) at the end of this file. |

## Entry 5 - Revision 9: final project, deployment and operation (25 November 2026)

| Item | Record |
| --- | --- |
| Tool and model | Claude, configured as `claude-sonnet-5-5` (the serving model may differ; the authors should confirm). |
| Task | From the screenshots of the final-project assignment: make the system deployable and operable (container, Kubernetes, CI/CD, observability, carbon metrics, dynamic redeployment and model exchange) and prepare the video script. The authors first asked for a prompt for this work, then asked the tool to execute it phase by phase on the existing code. |
| Prompt (summary) | A phased prompt (environment check, running system, CI/CD, observability, carbon metrics, dynamic behaviour, video, close-out) written by the tool at the authors' request; the authors chose Kustomize, the Kubernetes REST API for the controller, Ollama with a small model and labelled estimates. |
| What the tool produced | The files listed in the [synchronisation report](sync-report.md) (revision 9). |
| What was checked by running | Tests on SQLite and PostgreSQL 16, three real processes, the container image on a local base, `kustomize`, `kubeconform`, `promtool`, `actionlint`, `yamllint`, `shellcheck`, the shell helpers against a live server, the carbon experiment twice. Not run: anything on a cluster, GitHub Actions, GHCR, Ollama. |
| Decisions the tool took without confirmation | Roles as separate Deployments instead of Jobs and CronJobs; the worker as the movable workload; metrics derived from the database at scrape time; a demonstration-only controllable signal; the model names `qwen2.5:1.5b` and `qwen2.5:0.5b`; moving `postgres.yaml`; reporting the experiment for two traces. The authors have not reviewed these. |
| Errors found and fixed during the work | See the sync report: a thread-bound event store (fixed), a shadowed function (fixed), an experiment that first compared different numbers of jobs and mixed the effect of timing with the assumed pool power (reported separately now), a start time of the experiment before the last seeded observation (fixed). |
| Finding that is unfavourable to the design | The former default simulator had its renewable window on the carbon peak, so the adaptive scheduler emitted about 11 % more per job than immediate execution (0.7 % higher carbon intensity at job start). It was reported, not hidden, and fixed in T012 by moving the default window into the trough (00:00 to 04:00); the old window stays in the experiment as scenario B, a counter-example. |
| Reflection | See [Author reflections](#author-reflections) at the end of this file. |


## Entry 6 - Final work before submission (1 to 4 December 2026)

| Item | Record |
| --- | --- |
| Tool and model | Claude Code (the Claude Agent SDK), configured as `claude-sonnet-5-5` (the serving model may differ; the authors should confirm). Commits of this work carry a `Co-Authored-By` trailer for the tool and a session link; none is made under an author's name. |
| Task | Six consecutive prompts by the authors: (1) baseline of the checks; (2) a rebuilt web UI with screenshots and a browser test; (3) an operator page `/ops.html`, SCI-like gCO2e metrics per answer and per forecast job, Grafana panels; (4) recording scripts, a 4:45 video script and a demo guide; (5) a documentation review so that no document claims more than the code does; also the earlier T010 and T012 work (carbon simulator fix, Ollama deployment and evidence script). |
| Prompt (summary) | Standing rules repeated in every prompt: do not change the logic of `policy.py`, `scheduler.py`, `placement.py`, `forecast.py`; after each task all tests pass, `kubeconform` has no errors and the carbon experiment diff is empty; never fabricate evidence; label simulated and estimated values; no commits under the authors' names; nothing destructive. |
| What the tool produced | The files listed in the commits of the branch `final-submission`: `src/shopping/web/*` (UI and `ops.html`), `/ops/runtime` and `/ops/carbon`, the heartbeat and node tables, histogram metrics, three Grafana panels, `scripts/ui_screenshots.py`, `ops_screenshots.py`, `record-demo.sh`, `record-demo.ps1`, the tests, `docs/DEMO.md`, `docs/video-script.md`, and the corrections of README, ADRs, `implementation.md`, `cicd.md`, `observability.md`, `verification-plan.md`, `TODO.md` and three diagrams. |
| What was checked by running | `python -m pytest -q` on SQLite (307 passed, 4 skipped) and on PostgreSQL 16 (429 passed, 3 skipped); `kustomize build` + `kubeconform -strict` of base, `overlays/kind`, `overlays/ollama` and monitoring; `promtool`; the carbon experiment (diff empty, run twice); PlantUML `-checkonly` of all 20 files; `actionlint`, `yamllint`, `shellcheck`; Playwright in headless Chromium (screenshots were looked at, not only saved); a dry run of `scripts/record-demo.sh --local`. Output: [baseline-2026-12-03.txt](evidence/baseline-2026-12-03.txt), [evidence/ui](evidence/ui/). |
| What was not checked | `scripts/record-demo.sh` and `record-demo.ps1` on a real kind cluster, Docker and Windows (no Docker or Windows in the tool's environment; the authors run them); the new Grafana panels and `/ops.html` on a cluster; answers of a real model through Ollama; the GitHub push (the tool had no access to the repository, so changes were delivered as archives that the authors applied). The screenshots of the operator page come from a simulated cluster. |
| Decisions the tool took | Worker location shown from database heartbeats instead of the Kubernetes API (no new RBAC for pods); the estimate of gCO2e per answer uses the router's pre-call token estimate, which is an upper bound; documents say "observed by the authors, screenshot held by the authors" for evidence that the tool did not see itself; ADR statuses were set from the implementation and still need the authors' confirmation; no new PDF was generated. |
| Errors found and fixed during the work | Several defects of the new UI found by looking at screenshots (unrendered list items, overlapping chart labels, a stale alert counter, wrong time zone of database times); a dry-run check of the recording script that failed because a repeated question was answered from the cache (different questions are used now); documents that said "never run" while the authors had observed the runs. |
| Reflection | See [Author reflections](#author-reflections) at the end of this file. |

## Entry 7 - SLO under load, estimated SCI, electricity cost and autoscaling (4 December 2026)

| Item | Record |
| --- | --- |
| Tool and model | Claude Code (the Claude Agent SDK), configured as `claude-sonnet-5-5` (the serving model may differ; the authors should confirm). Commits of this work carry a `Co-Authored-By` trailer for the tool and a session link; none is made under an author's name. |
| Task | One prompt by the authors with four changes on a fresh clone of `main` (local branch `slo-sci-cost-hpa`): (1) a load generator and an SLO view for NFR-01 (p95 <= 2 s at 20 requests/s) with an SLO line and an error-rate panel in Grafana and a `--load` option of `record-demo.sh`; (2) an ESTIMATED Software Carbon Intensity per GSF S08 for one answer and one forecast job, with the idle baseline reported separately; (3) an estimated electricity cost per job and per answer with the cost and carbon trade-off explained; (4) a HorizontalPodAutoscaler for the API with a vendored metrics-server for kind. |
| Prompt (summary) | The standing rules were repeated: do not change the logic of `policy.py`, `scheduler.py`, `placement.py`, `forecast.py`; all tests pass, `kubeconform` without errors and the carbon experiment diff empty after every task; no invented evidence, simulated and estimated values labelled; no commits under an author's name; nothing destructive; if a part takes longer than 30 minutes use the fallback and say so. |
| What the tool produced | `src/shopping/sci.py` and its use in `metrics.py`, `service.py`, `web/ops.js`; `scripts/load.py`, `scripts/slo-local.sh`, changes of `scripts/record-demo.sh`, `demo-up.sh`; `deploy/k8s/base/hpa.yaml`, `deploy/k8s/overlays/kind/metrics-server/`; Grafana dashboard panels 20 to 26 and the SLO line on panel 13; tests `test_sci_cost.py`, `test_load_script.py`, `test_autoscaling.py`; documentation (carbon-adaptation, observability, ADR-005, kubernetes-design, traceability, verification plan, README, DEMO, video script, evidence README); evidence files produced by the scripts themselves. |
| What was checked by running | The suite on SQLite and on PostgreSQL 16, `kustomize build` + `kubeconform -strict` of every overlay including the metrics-server directory, `promtool`, `actionlint`, `yamllint`, `shellcheck`, PlantUML, the carbon experiment (diff empty), `scripts/slo-local.sh` (GREEN and RED against one local process) and `record-demo.sh --local --load`; screenshots of the operator page in GREEN and RED. |
| What was not checked | The tool's environment has no Docker or kind, so it could not run the HorizontalPodAutoscaler, the metrics-server and the load on a cluster, and it did not see the new Grafana panels in a real Grafana or the real embodied-carbon figures of any hardware. The authors ran `scripts/record-demo.sh --load` on their kind cluster on 4 December 2026 (all checks PASS, 1 to 2 API replicas) and committed [demo-2026-12-04.txt](evidence/demo-2026-12-04.txt). |
| Decisions the tool took | The embodied carbon of a server (default 4,300 kgCO2e over 4 years, 5 % share of one server for the running process) is an assumption taken from a manufacturer's life-cycle assessment of one server model and is configurable by environment variables; the idle baseline (30 W standard, 20 W eco) is an assumption and is not added to any unit; the electricity price of a unit is looked up from the stored simulated samples by time (no scheduler change); the SLO verdict of `load.py` requires the p95 of the insights route (NFR-01) and of the whole mix to be within 2 s and at most 1 % errors; the HPA owns the replica count (the fixed `replicas` of the API was removed) and does not depend on the operating mode (reasons in ADR-005); metrics-server is vendored and pinned, applied from a separate directory because the kind overlay sets a namespace. |
| Errors found and fixed during the work | Found by the tool itself: a missing closing quote and helper functions defined after their first use in `record-demo.sh`; a documentation edit that removed the paragraph "Operator view" (restored from git); the kustomize namespace transformer of the kind overlay would have moved the metrics-server out of `kube-system` (it is a separate directory now); a table on the operator page that was wider than its card, seen on the screenshots (split into two tables). Found by an independent review of the documentation against the code: a wrong metric-family count, stale counts of tests, panels and resources, a load verdict that ignored errors and the insights route of NFR-01 (the verdict now requires both and at most 1 % errors), the claim that the mixed load is "stricter" than NFR-01 (false: removed), two overclaims about the cluster, a wrong `--help` range. The uploaded ZIP named in the prompt did not exist in the session, so the repository was compared with the tool's own copy (identical apart from stale diagram files on GitHub). |
| Reflection | See [Author reflections](#author-reflections) at the end of this file. |

## Entry 8 - Audit fixes, live-demo material and final report (4 December 2026)

| Item | Record |
| --- | --- |
| Tool and model | Claude Code (the Claude Agent SDK), configured as `claude-sonnet-5-5` (the serving model may differ; the authors should confirm). Commits carry a `Co-Authored-By` trailer for the tool and a session link; none is made under an author's name. |
| Task | One prompt by the authors, based on a critical audit: (A1) load from inside the cluster through the Service so that the autoscaler and new replicas serve requests (Job `deploy/k8s/jobs`, `X-Served-By`, per-pod counts, `record-demo.sh --load-in-cluster`); (A2) an estimated API overhead for every assistant answer in the SCI, kept apart from the model component; (A3) a visible "stand-in (template, not a language model)" label; (A4) one current operating mode in Prometheus and Grafana after a switch; (B) a shorter README with the details in `docs/status.md`, `docs/LIVE-DEMO.md`, a new video script, updated status text and this log; (C) a short final report with a PDF. The tool was told to work without questions. |
| Prompt (summary) | Standing rules: do not change `policy.py`, `scheduler.py`, `placement.py`, `forecast.py`; all tests pass, `kubeconform` clean and the carbon experiment diff empty after every task; no manufactured evidence; anything that ran only locally is not presented as a cluster run; simulated and estimated values are labelled; no commits under the authors' names; nothing is pushed; a part that takes more than 30 minutes is replaced by a simpler variant. |
| What the tool produced | `deploy/k8s/jobs/`, changes of `scripts/load.py`, `scripts/record-demo.sh`, `Dockerfile`, `.dockerignore`, `src/shopping/api.py` (header), `sci.py`, `metrics.py`, `service.py`, `web/app.js`, `web/ops.js`, the Prometheus configuration, rules and Grafana dashboard (panel 27); tests `test_load_job.py`, `test_docs_links.py` and additions to `test_load_script.py`, `test_sci_cost.py`, `test_k8s_manifests.py`, `test_ui_e2e.py`; the documents named above. |
| What was checked by running | The suite on SQLite and PostgreSQL 16, `kustomize build` + `kubeconform -strict` of every overlay and of the Job, `promtool`, `actionlint`, `shellcheck`, the carbon experiment (diff empty), the link check, the application started locally with `load.py` (header and per-pod counts), screenshots of the operator page and the shop. |
| What was not checked | The tool has no Docker or kind. The authors then ran `record-demo.sh --load-in-cluster` (4 Dec 2026, 19:31, after a rollout restart so that all pods used the new image): 9 of 9 checks PASS, evidence `demo-2026-12-04-193149.txt`. **Not yet run on the cluster:** the rendering of the new Grafana panel and of the operator scenarios in a browser. The API-overhead figures rest on two assumptions (65 W, share 0.25) that are not measured. |
| Decisions the tool took | The Job calls the Service on port 80 (the Service port), not 8080; the in-cluster load is 40 requests/s for 180 s with a 30 s ramp (twice the NFR-01 rate so that one pod exceeds its CPU request; long enough for a replica to start); the mode tile reads the controller pod only; the existing `*_per_answer` histogram keeps the model component and the SCI histogram carries the total; the README keeps the "Who did what" table. |
| Errors found and fixed during the work | Found by the tool: a metric helper that built a wrong field name for the cost component (caught by a test); a CI path for the new kustomization that pointed outside the manifests directory. |
| Reflection | See [Author reflections](#author-reflections) at the end of this file. |

## Author reflections

### Angelika Rischáneková

Working with AI on this project was a positive experience. The assistant always listened to what I needed, explained things patiently, and whenever I got stuck and did not know how to continue, it proposed a concrete next step, for example how to structure the architecture, how to test a change or how to prove the behaviour on the Kubernetes cluster. Thanks to this support I was able to finish a project of this scope; without it I would not have managed to build it on my own.

What I had to watch: the AI produced more documentation than a reader needs, so it had to be shortened, and in a few places the documents described a result before the evidence file existed in the repository. I therefore checked every claim against the code and the evidence files, ran the tests and the demo script myself, and only kept what I could explain and verify.
