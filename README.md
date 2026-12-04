# Smart Shopping

**Price Analysis, Discount Prediction & Energy-Aware Recommendations** · *AI Architecture and Cloud Computing (AACC)*
**Authors:** Linda Vincelová · Angelika Rischáneková · **Repository:** https://github.com/anchelesr/AACC-Smart-Shopping

Smart Shopping helps a shopper decide whether to buy a laptop now or wait. It collects prices from several shops, shows the price history, today's offers and a stored seven-day forecast, and a simple rule answers **Buy now**, **Wait** or **Insufficient evidence**. An AI assistant phrases that answer using only the numbers on the screen. The system watches a **simulated** electricity signal (carbon intensity, price, renewable share) and chooses GREEN, AMBER or RED: in RED it calls no language model, delays flexible jobs and moves its worker to an eco node pool of a Kubernetes cluster. All data and signals are simulated; every energy, emission and cost figure is an **estimate**.

```
pip install -r requirements.txt -r requirements-dev.txt
PYTHONPATH=src python -m shopping --demo --port 8080    # shop: http://127.0.0.1:8080, operator: /ops.html, token demo-ops-token
bash scripts/record-demo.sh [--load-in-cluster]         # kind cluster, GREEN-RED-GREEN, PASS/FAIL (needs Docker, kind, kubectl)
```

## Status (4 December 2026)

| Area | State | Evidence |
| --- | --- | --- |
| Tests | SQLite 326 passed, 4 skipped; PostgreSQL 16 450 passed, 3 skipped (Kafka needs a broker); browser tests need Playwright | [final-checks](docs/evidence/final-checks-2026-12-04.txt) |
| Manifests | `kustomize build` + `kubeconform -strict` (Kubernetes 1.31) valid for base, kind, ollama, monitoring, metrics-server and the load Job | [final-checks](docs/evidence/final-checks-2026-12-04.txt) |
| CI/CD | GitHub Actions: 8 of 8 checks green on 4 Dec 2026 (unit and API tests on SQLite and PostgreSQL, browser test, Kubernetes and monitoring files, deployment to kind with verification, carbon experiment, lint, PlantUML): [run 47405152519](https://github.com/anchelesr/AACC-Smart-Shopping/actions/runs/47405152519) | [cicd.md](docs/cicd.md) |
| Cluster run (kind) | `record-demo.sh --load`, 4 Dec: all 6 checks PASS; worker moved to the eco pool and back; route SMALL, TEMPLATE, SMALL; load 20 requests/s for 60 s: 0 errors, p95 7.9 ms; HPA 1 to 2 replicas after the load (load went to one pod through a port-forward) | [demo-2026-12-04.txt](docs/evidence/demo-2026-12-04.txt) |
| Run on the cluster (4 Dec 2026, 19:31) | in-cluster load Job through the Service: 6,750 requests in 180 s, 0 errors, p95 7.3 ms, requests served by 4 different API pods, HPA up to 3 replicas; API-overhead metrics and stand-in label present; mode query settled to one mode after 14 s; 9 of 9 checks PASS ([evidence](docs/evidence/demo-2026-12-04-193149.txt)) | [observability.md](docs/observability.md) |
| **Not yet run on the cluster** | rendering of Grafana panels 17 to 27 and of the operator scenarios in a browser against the cluster | [LIVE-DEMO.md](docs/LIVE-DEMO.md) |
| Carbon, SCI, cost | Estimated gCO2e, SCI (GSF S08) and electricity cost per answer (model + API overhead) and per job; idle baseline separate; carbon experiment reproducible (diff empty). Nothing is measured | [carbon-adaptation.md](docs/carbon-adaptation.md), [carbon-experiment.md](docs/carbon-experiment.md) |
| Model exchange | Router and `ModelByMode` tested; without `--with-ollama` the "model" is a stand-in (a template), not a language model; real model answers: **to be added** | [ai-architecture.md](docs/ai-architecture.md) |
| Not in the deployment | GitOps, Kafka in the cluster, CronJobs, OpenTelemetry, Kepler (reasons in the ADRs) | [adr/](docs/adr/) |
| Video and Teams submission | No video is submitted: the behaviour (GREEN, RED, GREEN; worker move; autoscaling under load) is shown in a live demo at the presentation on 5 Dec 2026. The unedited output of the cluster runs is in the evidence files. Submitted in Teams on 4 Dec 2026 | [demo-2026-12-04-193149.txt](docs/evidence/demo-2026-12-04-193149.txt), [demo-2026-12-04.txt](docs/evidence/demo-2026-12-04.txt), [LIVE-DEMO.md](docs/LIVE-DEMO.md) |

## Documents

[Final report (PDF)](docs/Smart_Shopping_Final_Report.pdf) · [Live demo](docs/LIVE-DEMO.md) · [Status and details](docs/status.md) (use cases, diagrams, components, screenshots, ADR list) · [Architecture](docs/architecture.md) · [Energy adaptation](docs/carbon-adaptation.md) · [AI architecture](docs/ai-architecture.md) · [Observability](docs/observability.md) · [Deployment](deploy/README.md) · [Demo and video](docs/DEMO.md) · [Implementation](docs/implementation.md) · [Specification](docs/project-specification.md) · [AI usage log](docs/ai-usage-log.md) · [ADRs](docs/adr/) · [Historical submission PDF (Revision 9)](Smart_Shopping_Assignment_1.pdf)

## Who did what

Each author fills in her own rows; the table is intentionally empty. Commits should be made under each author's own name.

| Area | Linda Vincelová | Angelika Rischáneková |
| --- | --- | --- |
|  |  |  |
|  |  |  |
|  |  |  |
|  |  |  |
|  |  |  |
