# From zero to a recorded video

> **Status:** the script `scripts/record-demo.sh`, `scripts/record-demo.sh --load` ran on a real kind cluster on 4 December 2026 and all checks passed ([demo-2026-12-04.txt](evidence/demo-2026-12-04.txt)); the operator page and Grafana panels 17 to 26 have **not yet been checked on the cluster**. Durations below are estimates, not measurements; replace them with the values from your first run.

Target: a video of at most 5 minutes (script: [video-script.md](video-script.md)). The energy signal is simulated and the emissions are estimates; the script says so on screen.

## 1. Prepare (once; estimate: about 15 minutes)

1. **Windows:** install Docker Desktop (WSL 2 backend) and WSL 2 with Ubuntu (`wsl --install` in an Administrator PowerShell, then restart). In Docker Desktop: Settings, Resources, WSL integration, enable Ubuntu. **macOS:** install Docker Desktop.
2. Install `kind` and `kubectl` if they are missing. macOS: `brew install kind kubectl`. Windows, in the Ubuntu (WSL) terminal:
   ```
   curl -Lo kind https://kind.sigs.k8s.io/dl/v0.23.0/kind-linux-amd64 && chmod +x kind && sudo mv kind /usr/local/bin/
   curl -LO https://dl.k8s.io/release/v1.30.0/bin/linux/amd64/kubectl && chmod +x kubectl && sudo mv kubectl /usr/local/bin/
   ```
3. Get the repository on the branch you submit (`git checkout final-submission`). On Windows keep it in the WSL file system (for example `~/AACC-Smart-Shopping`), not under `C:\`, otherwise builds are slow.
4. Give Docker Desktop enough memory for a three-node kind cluster, PostgreSQL, Prometheus and Grafana (an estimate: 6 GB or more, more with `--with-ollama`; not measured).

## 2. Rehearse (once)

1. Run `bash scripts/record-demo.sh` (Windows PowerShell: `.\scripts\record-demo.ps1`). It checks the tools and names exactly what is missing, builds the image, creates the kind cluster, deploys, waits for Ready, opens the port-forwards and runs GREEN, RED, GREEN. The first run takes several minutes (estimate).
2. At the end it prints `[PASS]` or `[FAIL]` for: worker moved to the eco pool, worker returned, assistant route changed, metrics in Prometheus. All four must be PASS. With `--load` it also prints `SLO p95 holds in RED`, and on a cluster the check `autoscaler shopping-api reports a CPU reading`, which is SKIP (not FAIL) when metrics-server has not produced a reading yet. The unedited output is in `docs/evidence/demo-<date>.txt` (a later run on the same day overwrites it); commit it.
3. Optional, real models: `bash scripts/record-demo.sh --with-ollama` (downloads the models once; it writes `docs/evidence/demo-ollama-<date>.txt` and `docs/evidence/ollama-<date>.txt`, not `demo-<date>.txt`). Without it the assistant answers with the stand-in model: do not call that a language model.
4. Quick check without a cluster: `bash scripts/record-demo.sh --local` (pods do not move; those checks show SKIP).
5. Optional, SLO and autoscaling: `bash scripts/record-demo.sh --load` also runs `scripts/load.py` during the RED phase (default 20 requests/s for 60 s; `LOAD_RPS` and `LOAD_SECONDS` change it) and checks `[PASS] SLO p95 holds in RED` (p95 <= 2 s, NFR-01: the p95 of the `insights` route and of the whole mix must be within the limit and at most 1 % of the answers may be errors; the mix includes the catalogue and the assistant, which NFR-01 excludes, and sends about half of the 20 requests/s to `insights`). On a cluster it prints `kubectl get hpa` before, during and after the load, so that the replica count of `shopping-api` (1 to 3, CPU 70 %) can be read. The script applies the vendored metrics-server (`deploy/k8s/overlays/kind/metrics-server`, kube-system) and waits for it. Whether the autoscaler adds a replica depends on the CPU of your machine: if the CPU stays below 70 % the count stays at 1, and that is a valid result. `kubectl port-forward` sends all requests to one API pod, so extra replicas do not take load in this setup (see [ADR-005](adr/ADR-005.md)). Without a cluster, `scripts/slo-local.sh` writes `docs/evidence/slo-local-<date>.txt` (one local process, GREEN and RED).

## 3. Arrange the screen

Use one screen at 1920x1080. Close notifications and other windows.

| Position | Window | Content |
| --- | --- | --- |
| Left half | Browser, tabs: shop `http://localhost:8080`, operator `http://localhost:8080/ops.html` (token `demo-ops-token`), Grafana `http://localhost:3000` (dashboard "Smart Shopping - energy-adaptive operation", refresh 10 s; the default range is the last 30 minutes, set it to 15 minutes by hand if you like), GitHub Actions page with the green run | zoom 110 % |
| Right half | Terminal, font size 16 or larger, clock visible | `record-demo.sh`, and a second pane for `kubectl -n shopping get pods -o wide -w` |

Open the GitHub Actions tab before recording. Grafana opens the dashboard without a login (anonymous read-only); if you need the admin login on the demo cluster, it is `admin` / `demo-grafana-password` (`deploy/k8s/overlays/kind`).

## 4. Record

1. Tool: **OBS Studio** (free, Windows and macOS): Sources, Display Capture (the whole screen) and Audio Input Capture (microphone); 1920x1080, 30 fps, MP4 (Settings, Output, Recording Format). Alternatives: Windows Game Bar (`Win+G`, or `Win+Alt+R`), macOS Shift+Command+5.
2. Start the cluster first (the rehearsal in step 2 builds the image and leaves the cluster in place), so the recording does not contain the build.
3. Start the recording and follow [video-script.md](video-script.md), segment by segment. In the terminal run `bash scripts/record-demo.sh --no-build --keep --pause`: it waits for Enter before each act, so you can talk. In segment 4 press the **RED** preset on the operator page and then Enter in the terminal: the script sets the same simulated values (520 gCO2e/kWh, 0.35 EUR/kWh; GREEN is 120 and 0.10), so doing both is harmless, and the page is the clearer picture.
4. The pod move takes some tens of seconds (estimate; the script waits up to 240 s). Either wait, or cut it in editing and say "cut" on screen; never edit the terminal output.
5. If a take fails, record again from the start of the scenario; the script clears the simulated signal when it starts.

## 5. Finish

1. Check the length (at most 5:00), that the sound is audible and that the PASS lines are readable.
2. Save the video as `smart-shopping-demo.mp4`. Upload or attach it as the assignment asks (Teams, deadline 4 December 2026, 23:59).
3. Stop the cluster when you are done: `bash scripts/demo-down.sh`.
4. Commit `docs/evidence/demo-<date>.txt` (and `demo-ollama-<date>.txt`, `ollama-<date>.txt` if you ran it).
