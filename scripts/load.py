#!/usr/bin/env python3
"""Load generator for the SLO check (standard library only).

Sends requests at a fixed rate for a fixed time (open loop: the next request is sent on schedule even if earlier ones are still
running, so a slow server shows up as latency and not as a lower rate; this holds while at most max(8, 4 x rate) requests are in
flight, beyond that the time spent waiting for a free thread is not counted) and prints the number of requests, the error rate and
p50 / p95 / p99 per route and overall.

SLO of the project: NFR-01 in docs/project-specification.md: p95 latency <= 2.0 s at 20 requests/s on seeded demo data, defined for
`GET /products/{id}/insights` (the assistant is excluded). The verdict is HOLDS only if ALL of these are true:
  - p95 of the insights route is within the limit (the NFR-01 figure);
  - p95 of the whole mix (catalogue, insights and the assistant) is within the limit;
  - the error rate (any answer that is not 2xx, and every timeout or connection error) is at most --max-error-rate (default 1 %).
The mix sends about half of the total rate to insights (weights 3:5:2), so insights receive about 10 requests/s when the total is 20;
use --weights products=0,insights=1,ask=0 to put the whole rate on insights.

  python scripts/load.py --base http://127.0.0.1:8080 --rps 20 --duration 60
  python scripts/load.py --rps 20 --duration 30 --json result.json     (exit code 0: SLO holds, 1: it does not, 2: usage or no requests)
  python scripts/load.py --base http://shopping-api --rps 40 --duration 180 --ramp 30     (what the in-cluster Job runs)

--ramp S raises the rate linearly from a quarter of --rps to --rps during the first S seconds, so a rising load is visible to the autoscaler.
Every answer of the application carries `X-Served-By: <pod name>`; the result lists how many requests each pod served (proof that new
replicas took part when the load goes through the Kubernetes Service and not through a port-forward to one pod).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

SLO_P95_S = 2.0
SLO_ROUTE = "GET /products/{id}/insights"        # the route NFR-01 is defined for
MAX_ERROR_RATE = 0.01
LAPTOPS = ("lap-001", "lap-002", "lap-004")
QUESTIONS = ("Should I buy now?", "Is this a good price?", "Should I wait for a lower price?")
# route name, weight, builder -> (method, path, body)
MIX = (
    ("GET /products", 3, lambda r: ("GET", "/products", None)),
    ("GET /products/{id}/insights", 5, lambda r: ("GET", f"/products/{r.choice(LAPTOPS)}/insights", None)),
    ("POST /assistant/ask", 2, lambda r: ("POST", "/assistant/ask", {"productId": r.choice(LAPTOPS), "question": r.choice(QUESTIONS), "sessionId": f"load-{r.randrange(50)}", "lang": "en"})),
)


def percentile(sorted_values: list, q: float) -> float:
    """Nearest-rank percentile of an ascending list (q in 0..100)."""
    if not sorted_values:
        return float("nan")
    k = max(0, min(len(sorted_values) - 1, int(-(-q / 100.0 * len(sorted_values) // 1)) - 1))
    return sorted_values[k]


def one_request(base: str, route: str, method: str, path: str, body, timeout: float) -> tuple:
    """Returns (route, seconds, status, pod): status is the HTTP code, or 0 for a connection error or timeout; pod is the X-Served-By value ("" if absent)."""
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(base + path, data=data, method=method, headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    pod = ""
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp.read()
            status = resp.status
            pod = resp.headers.get("X-Served-By", "")
    except urllib.error.HTTPError as exc:
        exc.read()
        status = exc.code
        pod = exc.headers.get("X-Served-By", "") if exc.headers else ""
    except Exception:
        status = 0
    return route, time.perf_counter() - t0, status, pod


def schedule(rps: float, duration: float, ramp: float = 0.0) -> list:
    """Send times in seconds from the start. Without a ramp: one request every 1/rps s. With a ramp the rate grows linearly from rps/4 to rps
    over the first `ramp` seconds and stays at rps afterwards."""
    times, t = [], 0.0
    while t < duration:
        times.append(t)
        rate = rps if ramp <= 0 or t >= ramp else rps * (0.25 + 0.75 * t / ramp)
        t += 1.0 / rate
    return times


def run(base: str, rps: float, duration: float, timeout: float, seed: int, weights: dict, ramp: float = 0.0) -> list:
    rnd = random.Random(seed)
    routes = [(n, w, b) for n, w, b in MIX if weights.get(n, w) > 0]
    population = [r for r in routes]
    ws = [weights.get(n, w) for n, w, _ in routes]
    results: list = []
    lock = threading.Lock()
    times = schedule(rps, duration, ramp) or [0.0]
    workers = max(8, int(rps * 4))                     # enough threads that a slow answer does not hold back the schedule

    def job(spec):
        res = one_request(base, spec[0], spec[1], spec[2], spec[3], timeout)
        with lock:
            results.append(res)

    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for at in times:
            delay = start + at - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            name, _, build = rnd.choices(population, weights=ws)[0]
            method, path, body = build(rnd)
            pool.submit(job, (name, method, path, body))
    results.append(("__elapsed__", time.perf_counter() - start, 0, ""))
    return results


def summarize(results: list, slo: float, max_error_rate: float = MAX_ERROR_RATE) -> dict:
    elapsed = next(x[1] for x in results if x[0] == "__elapsed__")
    rows = [(x[0], x[1], x[2]) for x in results if x[0] != "__elapsed__"]
    pods: dict = {}
    for x in results:
        if x[0] != "__elapsed__":
            name = (x[3] if len(x) > 3 else "") or "unknown"
            pods[name] = pods.get(name, 0) + 1
    def stats(items):
        lat = sorted(s for _, s, _ in items)
        n = len(items)
        err = sum(1 for _, _, c in items if not 200 <= c < 300)
        return {"requests": n, "errors": err, "error_rate": (err / n) if n else None, "status_5xx": sum(1 for _, _, c in items if 500 <= c < 600),
                "status_4xx": sum(1 for _, _, c in items if 400 <= c < 500), "connection_errors": sum(1 for _, _, c in items if c == 0),
                "p50_s": percentile(lat, 50), "p95_s": percentile(lat, 95), "p99_s": percentile(lat, 99), "max_s": lat[-1] if lat else float("nan")}
    out = {"elapsed_s": elapsed, "achieved_rps": (len(rows) / elapsed) if elapsed else None, "slo_p95_s": slo, "overall": stats(rows),
           "by_route": {name: stats([x for x in rows if x[0] == name]) for name in sorted({r for r, _, _ in rows})},
           "by_pod": dict(sorted(pods.items()))}
    route = out["by_route"].get(SLO_ROUTE)
    out["max_error_rate"] = max_error_rate
    out["latency_ok"] = bool(rows) and out["overall"]["p95_s"] <= slo
    out["insights_ok"] = route is None or route["p95_s"] <= slo       # a run without insights requests cannot judge that route
    out["errors_ok"] = bool(rows) and out["overall"]["error_rate"] <= max_error_rate
    out["slo_holds"] = out["latency_ok"] and out["insights_ok"] and out["errors_ok"]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--base", default="http://127.0.0.1:8080", help="base URL of the application (default %(default)s)")
    ap.add_argument("--rps", type=float, default=20.0, help="requests per second (default %(default)s, the rate of NFR-01)")
    ap.add_argument("--duration", type=float, default=30.0, help="seconds (default %(default)s)")
    ap.add_argument("--ramp", type=float, default=0.0, help="seconds over which the rate rises from a quarter of --rps to --rps (default 0: constant rate)")
    ap.add_argument("--timeout", type=float, default=10.0, help="timeout of one request in seconds; a timeout counts as an error (default %(default)s)")
    ap.add_argument("--slo-p95", type=float, default=SLO_P95_S, help="limit for p95 in seconds (default %(default)s, NFR-01)")
    ap.add_argument("--max-error-rate", type=float, default=MAX_ERROR_RATE, help="largest error share (0 to 1) that still counts as holding the SLO (default %(default)s)")
    ap.add_argument("--seed", type=int, default=1, help="seed of the route mix (default %(default)s)")
    ap.add_argument("--weights", default="", help="route weights, e.g. products=3,insights=5,ask=2 (defaults 3, 5, 2)")
    ap.add_argument("--label", default="", help="text printed in the header, e.g. GREEN or RED")
    ap.add_argument("--json", default="", help="also write the result to this file")
    a = ap.parse_args(argv)
    if a.rps <= 0 or a.duration <= 0 or a.ramp < 0:
        print("rps and duration must be positive and ramp must not be negative", file=sys.stderr)
        return 2
    short = {"products": "GET /products", "insights": "GET /products/{id}/insights", "ask": "POST /assistant/ask"}
    weights = {}
    for part in filter(None, a.weights.split(",")):
        k, _, v = part.partition("=")
        if k not in short or not v.replace(".", "", 1).isdigit():
            print(f"bad --weights entry: {part!r}", file=sys.stderr)
            return 2
        weights[short[k]] = float(v)
    print(f"LOAD {a.label or 'run'}: {a.rps:g} requests/s for {a.duration:g} s{f' (ramp {a.ramp:g} s)' if a.ramp > 0 else ''} against {a.base} (mix: " +
          ", ".join(f"{n} x{weights.get(n, w):g}" for n, w, _ in MIX) + f"; seed {a.seed})", flush=True)
    res = summarize(run(a.base.rstrip("/"), a.rps, a.duration, a.timeout, a.seed, weights, a.ramp), a.slo_p95, a.max_error_rate)
    o = res["overall"]
    if not o["requests"]:
        print("no requests were sent", file=sys.stderr)
        return 2
    print(f"requests: {o['requests']} in {res['elapsed_s']:.1f} s ({res['achieved_rps']:.1f}/s)   errors: {o['errors']} ({o['error_rate'] * 100:.2f} %; "
          f"5xx {o['status_5xx']}, 4xx {o['status_4xx']}, connection {o['connection_errors']})")
    print(f"latency: p50 {o['p50_s'] * 1000:.1f} ms   p95 {o['p95_s'] * 1000:.1f} ms   p99 {o['p99_s'] * 1000:.1f} ms   max {o['max_s'] * 1000:.1f} ms")
    for name, s in res["by_route"].items():
        print(f"  {name:<30} n={s['requests']:<5} errors={s['errors']:<4} p50 {s['p50_s'] * 1000:8.1f} ms  p95 {s['p95_s'] * 1000:8.1f} ms  p99 {s['p99_s'] * 1000:8.1f} ms")
    print("served by pod (X-Served-By): " + ", ".join(f"{k}={v}" for k, v in res["by_pod"].items()) + f"   [{len(res['by_pod'])} pod(s)]")
    ins = res["by_route"].get(SLO_ROUTE)
    ins_text = f"insights p95 = {ins['p95_s']:.3f} s" if ins else "no insights requests, route not judged"
    print(f"SLO p95 <= {a.slo_p95:g} s (NFR-01): {'HOLDS' if res['slo_holds'] else 'VIOLATED'} (whole mix p95 = {o['p95_s']:.3f} s {'ok' if res['latency_ok'] else 'OVER'}; "
          f"{ins_text} {'ok' if res['insights_ok'] else 'OVER'}; error rate {o['error_rate'] * 100:.2f} % of at most {a.max_error_rate * 100:g} % {'ok' if res['errors_ok'] else 'OVER'})")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1)
    return 0 if res["slo_holds"] else 1


if __name__ == "__main__":
    sys.exit(main())
