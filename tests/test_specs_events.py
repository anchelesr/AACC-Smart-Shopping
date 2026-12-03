"""Synthetic specifications, the longer price history with simulated market events, and the operator's what-if event."""
from datetime import date, timedelta

import pytest

from conftest import NOW
from shopping.seed import demo_csv, synthetic_csv
from shopping.specs import EVENTS, SPECS, price_factor, seed_events, seed_specs
from test_api import OPS, Client


@pytest.fixture
def demo(make_app):
    app, clock = make_app()
    now = clock()
    assert app.imports.run(demo_csv(now), "csv", "demo")["status"] == "ok"
    seed_specs(app.db, now)
    seed_events(app.db, now)
    for _ in range(2):
        app.step()
    return Client(app), app, clock


def test_specifications_are_in_catalogue_detail_and_compare(demo):
    c, _, _ = demo
    items = {p["id"]: p for p in c.call("GET", "/products")[1]}
    assert items["lap-004"]["specs"]["ram_gb"] == 64 and items["lap-003"]["specs"]["ram_gb"] == 8
    sp = c.call("GET", "/products/lap-002/insights")[1]["specs"]
    assert {"ram_gb", "ssd_gb", "cpu", "gpu", "screen_in", "weight_kg", "battery_wh", "rating", "reviews", "launch_date"} <= set(sp) and sp["synthetic"] is True
    rows = c.call("GET", "/products/compare?ids=lap-001,lap-002,lap-003")[1]
    assert [r["specs"]["ram_gb"] for r in rows] == [16, 32, 8] and all(1.0 <= r["specs"]["rating"] <= 5.0 for r in rows)


def test_ports_display_and_software_specifications(demo):
    c, _, _ = demo
    specs = {p["id"]: p["specs"] for p in c.call("GET", "/products")[1]}
    assert specs["lap-004"]["usb_total"] == 5 and specs["lap-004"]["gpu_type"] == "dedicated" and specs["lap-001"]["gpu_type"] == "integrated"
    assert specs["lap-003"]["usb_a"] == 0 and specs["lap-003"]["touchscreen"] is True and specs["lap-005"]["os"] == "ChromeOS"
    assert all(s["refresh_hz"] >= 60 and "x" in s["resolution"] and isinstance(s["hdmi"], bool) and isinstance(s["sd_card"], bool) for s in specs.values())


def test_recommendation_cases_are_unchanged_by_the_longer_history(demo):
    c, _, _ = demo
    assert c.call("GET", "/products/lap-001/insights")[1]["recommendation"]["action"] == "BUY_NOW"
    assert c.call("GET", "/products/lap-002/insights")[1]["recommendation"]["action"] == "WAIT"


@pytest.mark.parametrize("rng,max_days", [("7d", 8), ("30d", 31), ("6m", 183), ("1y", 366)])
def test_history_ranges(demo, rng, max_days):
    c, _, clock = demo
    code, h, _ = c.call("GET", f"/products/lap-004/history?range={rng}")
    assert code == 200 and h["range"] == rng and 2 <= len(h["points"]) <= max_days and h["synthetic"] is True
    assert h["points"][0]["date"] >= (clock().date() - timedelta(days=max_days)).isoformat()
    assert h["stats"]["min"] <= h["stats"]["last"] <= h["stats"]["max"]


def test_history_since_launch_starts_at_the_launch_date_and_is_the_longest(demo):
    c, _, clock = demo
    h = c.call("GET", "/products/lap-004/history?range=all")[1]
    assert h["launch_date"] == (clock().date() - timedelta(days=SPECS["lap-004"][9])).isoformat()
    assert h["from"] == h["launch_date"] or h["from"] > h["launch_date"] and h["from"] <= (date.fromisoformat(h["launch_date"]) + timedelta(days=2)).isoformat()
    assert len(h["points"]) > len(c.call("GET", "/products/lap-004/history?range=6m")[1]["points"])


def test_history_errors(demo):
    c, _, _ = demo
    assert c.call("GET", "/products/lap-004/history?range=decade")[0] == 400
    assert c.call("GET", "/products/nope/history")[0] == 404


def test_seeded_events_are_listed_and_marked_simulated_with_a_ram_dependent_effect(demo):
    c, _, _ = demo
    assert {e["code"] for e in c.call("GET", "/price-events")[1]} >= {"datacenter-buildout", "spring-sale", "new-generation", "ssd-nand-surge"}
    assert all(e["simulated"] for e in c.call("GET", "/price-events")[1])
    big = {e["code"]: e for e in c.call("GET", "/products/lap-004/history?range=1y")[1]["events"]}["datacenter-buildout"]
    small = {e["code"]: e for e in c.call("GET", "/products/lap-003/history?range=1y")[1]["events"]}["datacenter-buildout"]
    assert big["effect_pct"] == pytest.approx(19.2) and small["effect_pct"] == pytest.approx(2.4) and big["simulated"] is True


def test_event_model_raises_prices_in_proportion_to_ram():
    ev = [{**e, "starts_on": "2026-01-01"} for e in EVENTS if e["code"] == "datacenter-buildout"]
    day = date(2026, 1, 1) + timedelta(days=60)                        # inside the hold period
    f = {lid: price_factor(ev, {"ram_gb": sp[0], "ssd_gb": sp[1]}, day) for lid, sp in SPECS.items()}
    assert f["lap-004"] > f["lap-002"] > f["lap-001"] > f["lap-003"] > 1.0 and f["lap-003"] == f["lap-005"]
    assert price_factor(ev, {"ram_gb": 64, "ssd_gb": 2048}, date(2025, 12, 1)) == 1.0       # before the event nothing changes


def test_operator_event_requires_the_token_and_validates_input(demo):
    c, _, _ = demo
    assert c.call("POST", "/ops/price-events", {"code": "sale"})[0] in (401, 403)
    assert c.call("POST", "/ops/price-events", {"code": "nope"}, OPS)[0] == 400
    assert c.call("POST", "/ops/price-events", {"code": "sale", "strength": 9}, OPS)[0] == 400
    assert c.call("POST", "/ops/price-events", {"code": "datacenter-buildout", "strength": 0}, OPS)[0] == 400


def test_operator_event_moves_prices_in_proportion_to_ram_and_shows_in_the_history(demo):
    c, app, clock = demo
    before = {p["id"]: p["best_offer"]["price"] for p in c.call("GET", "/products")[1]}
    clock.advance(minutes=10)
    code, res, _ = c.call("POST", "/ops/price-events", {"code": "datacenter-buildout"}, OPS)
    assert code == 200 and res["simulated"] is True and res["imported"]["status"] == "ok" and res["imported"]["inserted"] == 18
    after = {p["id"]: p["best_offer"]["price"] for p in c.call("GET", "/products")[1]}
    rise = {k: after[k] / before[k] - 1 for k in before}
    assert rise["lap-004"] == pytest.approx(0.192, abs=0.002) and rise["lap-003"] == pytest.approx(0.024, abs=0.002) and rise["lap-002"] == pytest.approx(0.096, abs=0.002)
    h = c.call("GET", "/products/lap-004/history?range=7d")[1]
    assert h["points"][-1]["price"] == pytest.approx(after["lap-004"]) and h["stats"]["change_pct"] > 15
    assert any(e["source"] == "operator" for e in h["events"]) and any(e["source"] == "operator" for e in c.call("GET", "/price-events")[1])
    assert any(a["action"] == "price-event" for a in c.call("GET", "/ops/audit", None, OPS)[1])


def test_operator_sale_lowers_every_price(demo):
    c, _, clock = demo
    before = {p["id"]: p["best_offer"]["price"] for p in c.call("GET", "/products")[1]}
    clock.advance(minutes=10)
    assert c.call("POST", "/ops/price-events", {"code": "sale"}, OPS)[0] == 200
    after = {p["id"]: p["best_offer"]["price"] for p in c.call("GET", "/products")[1]}
    assert all(after[k] == pytest.approx(before[k] * 0.92, abs=0.02) for k in before)


def test_without_specifications_the_event_that_depends_on_ram_affects_nothing(make_app):
    app, clock = make_app()
    app.imports.run(synthetic_csv(clock()), "csv", "seed")
    with pytest.raises(ValueError):
        app.simulate_price_event({"code": "datacenter-buildout"})
