"""Estimated SCI per functional unit, electricity cost, idle baseline and the new dashboard panels (all ESTIMATES)."""
import json
import re
from datetime import timedelta
from pathlib import Path

import pytest

from conftest import NOW
from shopping import sci
from shopping.metrics import BUCKETS
from shopping.seed import synthetic_csv
from test_api import Client, OPS

ROOT = Path(__file__).resolve().parent.parent


def test_config_formula_defaults_and_environment(monkeypatch):
    for k in ("SHOPPING_EMBODIED_KGCO2E", "SHOPPING_HARDWARE_LIFETIME_YEARS", "SHOPPING_RESOURCE_SHARE", "SHOPPING_JOB_ASSUMED_SECONDS"):
        monkeypatch.delenv(k, raising=False)
    cfg = sci.SciConfig.from_env()
    # M per second = TE x RS / TL = 4300 kg x 1000 x 0.05 / (4 years in seconds)
    assert cfg.embodied_g_per_second == pytest.approx(4300 * 1000 * 0.05 / (4 * 365.25 * 86400))
    assert cfg.embodied_g(10) == pytest.approx(10 * cfg.embodied_g_per_second) and cfg.embodied_g(None) == 0.0 and cfg.embodied_g(-5) == 0.0
    monkeypatch.setenv("SHOPPING_EMBODIED_KGCO2E", "1000"); monkeypatch.setenv("SHOPPING_HARDWARE_LIFETIME_YEARS", "5"); monkeypatch.setenv("SHOPPING_RESOURCE_SHARE", "2")
    cfg = sci.SciConfig.from_env()
    assert cfg.embodied_kgco2e == 1000 and cfg.lifetime_years == 5 and cfg.resource_share == 1.0       # a share above 1 is capped
    monkeypatch.setenv("SHOPPING_EMBODIED_KGCO2E", "abc"); monkeypatch.setenv("SHOPPING_HARDWARE_LIFETIME_YEARS", "-1")
    cfg = sci.SciConfig.from_env()
    assert cfg.embodied_kgco2e == sci.DEFAULT_EMBODIED_KGCO2E and cfg.lifetime_years == sci.DEFAULT_LIFETIME_YEARS
    assert "ESTIMATE" in cfg.describe()["label"]


def _insert_prices(app, rows):
    with app.db:
        for at, price in rows:
            app.db.execute("INSERT INTO energy_samples (observed_at, intensity, price, renewable, status, source) VALUES (?, 200, ?, 0, 'ok', 'test')", (at, price))


def test_job_units_use_the_price_in_force_and_add_embodied_carbon(make_app, monkeypatch):
    monkeypatch.delenv("SHOPPING_JOB_ASSUMED_SECONDS", raising=False)
    app, clock = make_app()
    t0 = NOW - timedelta(days=30)                          # earlier than every sample the application itself writes
    _insert_prices(app, [(t0.isoformat(timespec="seconds"), 0.10), ((t0 + timedelta(hours=1)).isoformat(timespec="seconds"), 0.30)])
    with app.db:
        for i, (offset, kwh) in enumerate(((30, 0.002), (90, 0.002))):
            app.db.execute("INSERT INTO job_log (job_id, laptop_id, decided_at, decision, reason, mode, intensity, kwh, gco2e, duration_s, outcome) "
                           "VALUES (?, 'lap-001', ?, 'run', 'test', 'GREEN', 200, ?, ?, 10, 'ok')", (i, (t0 + timedelta(minutes=offset)).isoformat(timespec="seconds"), kwh, kwh * 200))
        app.db.execute("INSERT INTO job_log (job_id, laptop_id, decided_at, decision, reason, mode, kwh, gco2e, duration_s) VALUES (9, 'lap-001', ?, 'defer', 'x', 'RED', NULL, NULL, NULL)", (t0.isoformat(timespec="seconds"),))
    cfg = sci.SciConfig.from_env()
    units = sci.job_units(app.db, cfg)
    assert len(units) == 2                                  # the deferred decision is not a unit
    assert units[0]["cost_eur"] == pytest.approx(0.002 * 0.10) and units[1]["cost_eur"] == pytest.approx(0.002 * 0.30)
    assert units[0]["embodied_gco2e"] == pytest.approx(cfg.embodied_g(10)) and units[0]["sci_gco2e"] == pytest.approx(0.4 + cfg.embodied_g(10))
    s = sci.summarize(units)
    assert s["n"] == 2 and s["total_cost_eur"] == pytest.approx(0.0008) and s["average_sci_gco2e"] == pytest.approx(0.4 + cfg.embodied_g(10))
    monkeypatch.setenv("SHOPPING_JOB_ASSUMED_SECONDS", "60")            # the scheduler's energy estimate uses the same time basis
    assert sci.job_units(app.db, sci.SciConfig.from_env())[0]["embodied_gco2e"] == pytest.approx(cfg.embodied_g(60))


def test_job_without_a_price_sample_has_no_cost_but_keeps_its_sci(make_app):
    app, _ = make_app()
    with app.db:
        app.db.execute("DELETE FROM energy_samples")
        app.db.execute("INSERT INTO job_log (job_id, laptop_id, decided_at, decision, reason, mode, intensity, kwh, gco2e, duration_s) VALUES (1,'lap-001','2020-01-01T00:00:00+00:00','run','t','GREEN',100,0.001,0.1,1)")
    u = sci.job_units(app.db, sci.SciConfig())[0]
    assert u["cost_eur"] is None and u["sci_gco2e"] > 0.1
    assert sci.summarize([u])["total_cost_eur"] == 0 and sci.summarize([u])["average_cost_eur"] is None


def test_answer_units_group_by_mode_and_skip_unknown_estimates(make_app):
    app, _ = make_app()
    t = (NOW - timedelta(days=30)).isoformat(timespec="seconds")
    _insert_prices(app, [(t, 0.20)])
    ins = ("INSERT INTO traces (trace_id, created_at, route, model, tokens_in, tokens_out, latency_ms, est_wh, est_gco2e, mode, flagged) "
           "VALUES (?, ?, ?, ?, 100, 100, ?, ?, ?, ?, 0)")
    with app.db:
        app.db.execute(ins, ("a", NOW.isoformat(timespec="seconds"), "SMALL", "local:x", 500.0, 80.0, 16.0, "GREEN"))        # 0.08 kWh
        app.db.execute(ins, ("b", NOW.isoformat(timespec="seconds"), "TEMPLATE", None, 2.0, None, None, "RED"))             # no model: E = 0
        app.db.execute(ins, ("c", NOW.isoformat(timespec="seconds"), "LARGE", "external", 800.0, None, None, "GREEN"))      # unknown: left out
    cfg = sci.SciConfig()
    u = sci.answer_units(app.db, cfg)
    assert sorted(u) == ["GREEN", "RED"] and len(u["GREEN"]) == 1 and len(u["RED"]) == 1
    g, r = u["GREEN"][0], u["RED"][0]
    assert g["kwh"] == pytest.approx(0.08) and g["cost_eur"] == pytest.approx(0.08 * 0.20) and g["sci_gco2e"] == pytest.approx(16.0 + cfg.embodied_g(0.5))
    assert r["kwh"] == 0 and r["cost_eur"] == 0 and r["sci_gco2e"] == pytest.approx(cfg.embodied_g(0.002))


def test_idle_baseline_is_integrated_per_pool_and_kept_apart(monkeypatch):
    monkeypatch.setenv("SHOPPING_IDLE_POWER_W_STANDARD", "40"); monkeypatch.setenv("SHOPPING_IDLE_POWER_W_ECO", "20")
    idle = sci.IdleBaseline()
    assert idle.update(NOW, {"standard": 2, "eco": 1}) == {"standard": 80.0, "eco": 20.0} and idle.kwh == {"standard": 0.0, "eco": 0.0}
    idle.update(NOW + timedelta(hours=1), {"standard": 2, "eco": 1})
    assert idle.kwh["standard"] == pytest.approx(0.08) and idle.kwh["eco"] == pytest.approx(0.02)
    idle.update(NOW + timedelta(hours=2), {"standard": 0, "eco": 1})      # only the nodes that are ready now count for the elapsed time
    assert idle.kwh["standard"] == pytest.approx(0.08) and idle.kwh["eco"] == pytest.approx(0.04)


@pytest.fixture
def api(make_app):
    app, clock = make_app()
    app.imports.run(synthetic_csv(clock()), "csv", "seed")
    for _ in range(2):
        app.step()
    return Client(app), app, clock


def test_metrics_expose_estimated_sci_cost_and_idle(api):
    c, app, clock = api
    c.call("POST", "/assistant/ask", {"productId": "lap-001", "question": "Should I buy now?", "sessionId": "s1"})
    clock.advance(minutes=1)
    text = c.call("GET", "/metrics", headers=OPS)[1]
    for name, kind in (("shopping_forecast_job_estimated_sci_gco2e", "histogram"), ("shopping_assistant_estimated_sci_gco2e_per_answer", "histogram"),
                       ("shopping_assistant_estimated_electricity_cost_eur_per_answer", "histogram"), ("shopping_job_estimated_electricity_cost_eur_total", "counter"),
                       ("shopping_sci_estimated_embodied_gco2e_per_second", "gauge"), ("shopping_estimated_idle_power_watts", "gauge"),
                       ("shopping_estimated_idle_energy_kwh_total", "counter")):
        assert f"# TYPE {name} {kind}" in text, name
    helps = re.findall(r"# HELP (shopping_(?:\w*sci\w*|\w*cost_eur\w*|\w*idle\w*)) (.*)", text)
    assert helps and all("estimated" in n or "ESTIMATED" in h for n, h in helps), helps
    assert re.search(r'shopping_forecast_job_estimated_sci_gco2e_count (\d+)', text) and 'shopping_assistant_estimated_sci_gco2e_per_answer_count{mode=' in text
    assert 'shopping_estimated_idle_power_watts{pool="standard"}' in text and 'shopping_estimated_idle_energy_kwh_total{pool="eco"}' in text
    jobs = int(re.search(r'shopping_forecast_job_estimated_sci_gco2e_count (\d+)', text).group(1))
    assert jobs == app.db.execute("SELECT COUNT(*) FROM job_log WHERE decision='run' AND gco2e IS NOT NULL").fetchone()[0] and jobs >= 1


def test_http_histogram_has_a_bucket_at_the_slo_limit():
    assert 2.0 in BUCKETS and list(BUCKETS) == sorted(BUCKETS)


def test_ops_carbon_reports_sci_cost_and_idle_with_estimate_labels(api):
    c, app, clock = api
    c.call("POST", "/assistant/ask", {"productId": "lap-001", "question": "Should I buy now?", "sessionId": "s2"})
    body = c.call("GET", "/ops/carbon", headers=OPS)[1]
    assert body["label"] == "ESTIMATE" and "simulated electricity price" in body["notice"]
    assert body["sci"]["label"].startswith("ESTIMATE") and body["sci"]["embodied_gco2e_per_second"] > 0 and "R = one" in body["sci"]["formula"]
    j = body["jobs"]
    assert j["n"] >= 1 and j["average_sci_gco2e"] >= j["average_gco2e"] and j["total_cost_eur"] >= 0 and j["cost_samples"] >= 0
    answered = body["answers_by_mode"]
    assert answered and all("average_sci_gco2e" in v and "total_cost_eur" in v for v in answered.values())
    assert body["idle"]["label"] == "ESTIMATE" and set(body["idle"]["power_w_by_pool"]) == {"standard", "eco"}
    assert c.call("GET", "/ops/carbon")[0] in (401, 403)           # still an operator endpoint


def test_dashboard_has_slo_line_error_rate_and_estimate_panels():
    dash = json.loads((ROOT / "deploy/k8s/monitoring/dashboards/shopping.json").read_text())
    titles = {p["title"]: p for p in dash["panels"]}
    latency = titles["API latency p95 (s)"]
    assert any("2" in t["expr"] and "vector" in t["expr"] for t in latency["targets"]) and any("SLO" in t.get("legendFormat", "") for t in latency["targets"])
    err = titles["Error rate (5xx share)"]
    assert 'status="5xx"' in err["targets"][0]["expr"] and err["fieldConfig"]["defaults"]["unit"] == "percentunit"
    for t in ("ESTIMATE: SCI per answer (gCO2e, average by mode)", "ESTIMATE: SCI per forecast job (gCO2e)", "ESTIMATE: electricity cost (EUR)", "ESTIMATE: idle power by pool (W)"):
        assert t in titles, t
    ids = [p["id"] for p in dash["panels"]]
    assert len(ids) == len(set(ids))
    boxes = {(p["gridPos"]["x"], p["gridPos"]["y"], p["gridPos"]["w"], p["gridPos"]["h"]) for p in dash["panels"]}
    assert len(boxes) == len(dash["panels"])
