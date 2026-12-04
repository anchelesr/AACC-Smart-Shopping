"""scripts/load.py: percentiles, verdict and exit codes, against a real in-process server (standard library only)."""
import importlib.util
import json
import threading
from pathlib import Path
from wsgiref.simple_server import make_server

import pytest

from shopping.__main__ import _Quiet, _Threading
from shopping.api import make_wsgi
from shopping.seed import synthetic_csv

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "load.py"
spec = importlib.util.spec_from_file_location("load_script", SCRIPT)
load = importlib.util.module_from_spec(spec)
spec.loader.exec_module(load)


def test_percentile_is_nearest_rank():
    v = [float(i) for i in range(1, 101)]
    assert load.percentile(v, 50) == 50 and load.percentile(v, 95) == 95 and load.percentile(v, 99) == 99 and load.percentile(v, 100) == 100
    assert load.percentile([3.0], 95) == 3.0 and load.percentile([], 95) != load.percentile([], 95)       # NaN for no data


def test_summarize_counts_errors_and_judges_the_limit():
    rows = [("a", 0.1, 200)] * 18 + [("b", 3.0, 500), ("b", 0.2, 0), ("__elapsed__", 2.0, 0)]
    s = load.summarize(rows, 2.0)
    o = s["overall"]
    assert o["requests"] == 20 and o["errors"] == 2 and o["status_5xx"] == 1 and o["connection_errors"] == 1 and o["error_rate"] == pytest.approx(0.1)
    assert s["achieved_rps"] == pytest.approx(10.0) and s["by_route"]["b"]["errors"] == 2 and s["by_route"]["a"]["errors"] == 0
    assert s["latency_ok"] is True and s["errors_ok"] is False           # p95 is the 19th of 20 values: 0.2 s, but 10 % of the answers are errors
    assert s["slo_holds"] is False
    assert load.summarize(rows, 2.0, max_error_rate=0.2)["slo_holds"] is True
    slow = rows[:-2] + [("b", 3.0, 200)] * 4 + [rows[-1]]
    assert load.summarize(slow, 2.0, max_error_rate=1.0)["slo_holds"] is False


def test_the_insights_route_of_nfr_01_is_judged_separately_from_the_whole_mix():
    insights = "GET /products/{id}/insights"
    rows = [("other", 0.01, 200)] * 50 + [(insights, 0.01, 200)] * 46 + [(insights, 3.0, 200)] * 4 + [("__elapsed__", 5.0, 0)]    # 8 % of the insights requests are slow
    s = load.summarize(rows, 2.0)
    assert s["overall"]["p95_s"] < 2.0 and s["by_route"][insights]["p95_s"] == 3.0       # the whole mix hides the slow route
    assert s["latency_ok"] is True and s["insights_ok"] is False and s["slo_holds"] is False
    assert load.summarize([("other", 0.01, 200)] * 10 + [("__elapsed__", 1.0, 0)], 2.0)["slo_holds"] is True    # no insights requests: not judged


def test_the_mix_has_the_routes_and_laptops_of_the_task():
    import random
    r = random.Random(1)
    seen = {name: build(r) for name, _, build in load.MIX}
    assert set(seen) == {"GET /products", "GET /products/{id}/insights", "POST /assistant/ask"}
    assert seen["POST /assistant/ask"][2]["productId"] in ("lap-001", "lap-002", "lap-004") and seen["POST /assistant/ask"][0] == "POST"
    assert {p for _, _, b in load.MIX for p in [b(r)[1]]} and set(load.LAPTOPS) == {"lap-001", "lap-002", "lap-004"}


@pytest.fixture
def server(seeded):
    app, clock = seeded
    for _ in range(2):
        app.step()
    srv = make_server("127.0.0.1", 0, make_wsgi(app), server_class=_Threading, handler_class=_Quiet)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown(); srv.server_close()


def test_run_against_a_real_server_and_exit_codes(server, tmp_path, capsys):
    out = tmp_path / "r.json"
    code = load.main(["--base", server, "--rps", "20", "--duration", "1.5", "--label", "test", "--json", str(out)])
    text = capsys.readouterr().out
    assert code == 0 and "SLO p95 <= 2 s (NFR-01): HOLDS" in text and "p50" in text and "p99" in text and "errors: 0" in text
    res = json.loads(out.read_text())
    assert res["overall"]["requests"] == 30 and res["overall"]["errors"] == 0 and res["slo_holds"] is True
    assert set(res["by_route"]) == {"GET /products", "GET /products/{id}/insights", "POST /assistant/ask"}
    assert load.main(["--base", server, "--rps", "10", "--duration", "0.5", "--slo-p95", "0.0000001"]) == 1       # limit that cannot be met
    assert "VIOLATED" in capsys.readouterr().out


def test_unreachable_server_counts_every_request_as_an_error_and_bad_arguments_are_refused(capsys):
    assert load.main(["--base", "http://127.0.0.1:9", "--rps", "10", "--duration", "0.5", "--timeout", "1"]) == 1      # errors alone violate the SLO
    out = capsys.readouterr().out
    assert "connection 5" in out and "VIOLATED" in out
    assert load.main(["--rps", "0"]) == 2 and load.main(["--weights", "nonsense=1"]) == 2


def test_schedule_is_constant_without_a_ramp_and_rises_with_one():
    flat = load.schedule(10, 2)
    assert len(flat) == 20 and flat[1] - flat[0] == pytest.approx(0.1)
    ramp = load.schedule(40, 30, ramp=10)
    gaps = [b - a for a, b in zip(ramp, ramp[1:])]
    assert gaps[0] == pytest.approx(1 / 10) and gaps[-1] == pytest.approx(1 / 40)          # starts at a quarter of the rate, ends at the full rate
    assert all(g1 >= g2 - 1e-9 for g1, g2 in zip(gaps, gaps[1:])) and ramp[-1] < 30
    assert len(ramp) < 40 * 30                                                               # fewer requests than a constant 40/s


def test_requests_per_pod_are_counted_from_x_served_by():
    rows = [("a", 0.1, 200, "api-1")] * 3 + [("a", 0.1, 200, "api-2")] * 2 + [("a", 0.1, 200)] + [("__elapsed__", 1.0, 0, "")]
    s = load.summarize(rows, 2.0)
    assert s["by_pod"] == {"api-1": 3, "api-2": 2, "unknown": 1} and s["overall"]["requests"] == 6


def test_the_api_names_the_pod_that_answered_and_load_py_reports_it(server, monkeypatch, tmp_path, capsys):
    import urllib.request
    monkeypatch.setenv("POD_NAME", "shopping-api-test-1")
    with urllib.request.urlopen(server + "/health/live") as r:
        assert r.headers["X-Served-By"] == "shopping-api-test-1"
    out = tmp_path / "r.json"
    assert load.main(["--base", server, "--rps", "10", "--duration", "1", "--ramp", "0.5", "--json", str(out)]) == 0
    text = capsys.readouterr().out
    assert "served by pod (X-Served-By): shopping-api-test-1=" in text and "[1 pod(s)]" in text and "ramp 0.5 s" in text
    assert list(json.loads(out.read_text())["by_pod"]) == ["shopping-api-test-1"]
    monkeypatch.delenv("POD_NAME")
    with urllib.request.urlopen(server + "/health/live") as r:
        assert r.headers["X-Served-By"]                                                      # falls back to the host name
