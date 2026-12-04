# Running and recording the demo

> **Status (4 December 2026):** `scripts/record-demo.sh` and `--load` ran on a real kind cluster, all checks passed ([demo-2026-12-04.txt](evidence/demo-2026-12-04.txt)). A later run with `--load-in-cluster` (19:31) passed 9 of 9 checks ([demo-2026-12-04-193149.txt](evidence/demo-2026-12-04-193149.txt)). **Not yet run on the cluster:** the operator scenarios and the rendering of Grafana panels 17 to 27 in a browser. The signal is simulated and every emission figure is an estimate. Without `--with-ollama` the model exchange is not an exchange of language models: the answers come from a stand-in (a template).

Live demo: [LIVE-DEMO.md](LIVE-DEMO.md). Video: [video-script.md](video-script.md).

## Prepare (once)

1. Windows: Docker Desktop (WSL 2 backend) and WSL 2 with Ubuntu; enable Ubuntu in Docker Desktop, Settings, Resources, WSL integration. macOS: Docker Desktop. Keep the repository in the WSL file system (`~/AACC-Smart-Shopping`), not under `C:\`.
2. Install `kind` and `kubectl` if missing (macOS: `brew install kind kubectl`; Ubuntu: see https://kind.sigs.k8s.io/docs/user/quick-start/ and https://kubernetes.io/docs/tasks/tools/). Give Docker 6 GB of memory or more (an estimate, not measured).

## Run

| Command | What it does |
| --- | --- |
| `bash scripts/record-demo.sh` | builds the image, creates the kind cluster, deploys with metrics-server, runs GREEN, RED, GREEN, prints `[PASS]`, `[FAIL]` or `[SKIP]` and saves the output unedited to `docs/evidence/demo-<date>.txt` (commit it) |
| `--no-build --keep --pause` | reuse image and cluster, keep the port-forwards (Grafana 3000, Prometheus 9090, API 8080), wait for Enter before each act |
| `--load` | during RED run `scripts/load.py` through a port-forward to one pod (`LOAD_RPS`, `LOAD_SECONDS`); SLO check (p95 of insights and of the whole mix at most 2 s, at most 1 % errors) and `kubectl get hpa` before, during and after |
| `--load-in-cluster` | during RED run the Job `deploy/k8s/jobs` (default 40 requests/s for 180 s, 30 s ramp; `LOAD_IC_RPS`, `LOAD_IC_SECONDS`, `LOAD_IC_RAMP`) against the Service; every 15 s `kubectl get hpa` and the API pods; check "HPA scaled up DURING the load and the new replica served requests" needs at least two pods in the `X-Served-By` counts |
| `--with-ollama` | real local models (downloads them once; writes `demo-ollama-<date>.txt` and `ollama-<date>.txt`) |
| `--local` | no cluster, one local process: pod moves and cluster checks print SKIP, never PASS |
| `bash scripts/demo-down.sh` | removes the cluster |

Windows PowerShell: `.\scripts\record-demo.ps1`. Whether the autoscaler adds a replica depends on the CPU of the machine; a count that stays at 1 is a valid result, and the check then reports FAIL honestly. Without a cluster, `scripts/slo-local.sh` writes `docs/evidence/slo-local-<date>.txt`.

## Record

OBS Studio (Display Capture, 1920x1080, 30 fps, MP4). Start the cluster first so that the video does not contain the build, then follow [video-script.md](video-script.md): one unedited take of `record-demo.sh --pause --load-in-cluster`, with captions. Browser tabs: shop `http://localhost:8080`, operator `http://localhost:8080/ops.html` (token `demo-ops-token`), Grafana `http://localhost:3000` (anonymous read-only; admin login `admin` / `demo-grafana-password`), the green GitHub Actions run. If a take fails, record again; the script clears the simulated signal when it starts. Upload as the assignment asks (Teams, 4 December 2026, 23:59).
