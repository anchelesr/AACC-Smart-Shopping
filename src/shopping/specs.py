"""Synthetic laptop specifications and simulated market events (demonstration data, NOT real products or real market events).

The specifications (RAM, SSD, CPU, screen, battery, rating ...) are invented for the six demonstration laptops. The price events
are scenarios ("data-centre build-out raises memory prices", "spring sale", ...) that move the SYNTHETIC prices so that the effect of
a cause can be seen in the price history. Nothing here is observed from a shop, a review site or a news source.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Optional

# laptop_id: (ram_gb, ssd_gb, cpu, gpu, screen_in, weight_kg, battery_wh, rating, reviews, launched_days_ago)
SPECS = {
    "lap-001": (16, 512, "Core Ultra 5 (synthetic)", "Integrated", 14.0, 1.25, 62, 4.4, 1280, 420),
    "lap-002": (32, 1024, "Ryzen 7 (synthetic)", "RTX 4050 (synthetic)", 16.0, 1.90, 90, 4.6, 840, 400),
    "lap-003": (8, 256, "Core Ultra 3 (synthetic)", "Integrated", 13.3, 1.10, 50, 4.0, 520, 380),
    "lap-004": (64, 2048, "Core Ultra 9 (synthetic)", "RTX 4070 (synthetic)", 15.6, 2.10, 99, 4.7, 310, 330),
    "lap-005": (8, 256, "Ryzen 3 (synthetic)", "Integrated", 14.0, 1.45, 45, 3.9, 2100, 440),
    "lap-006": (16, 512, "Ryzen 5 (synthetic)", "Integrated", 15.6, 1.70, 56, 4.2, 960, 365),
}

# Ports, display and software (synthetic): usb_a, usb_c, hdmi, sd_card (0/1), refresh_hz, resolution, os, touchscreen (0/1)
EXTRA = {
    "lap-001": (1, 2, 1, 0, 60, "1920x1200", "Windows 11", 0),
    "lap-002": (2, 2, 1, 1, 120, "2560x1600", "Windows 11 Pro", 0),
    "lap-003": (0, 2, 0, 0, 60, "1920x1200", "Windows 11", 1),
    "lap-004": (2, 3, 1, 1, 120, "3840x2400", "Windows 11 Pro", 0),
    "lap-005": (2, 1, 1, 1, 60, "1920x1080", "ChromeOS", 1),
    "lap-006": (3, 1, 1, 1, 60, "1920x1080", "Windows 11 Pro", 0),
}

# Seeded scenarios. starts_days_ago is relative to the moment of seeding. effect = effect_pct + effect_per_unit * units, where units is
# the RAM in GB (driver "ram"), the SSD in units of 100 GB (driver "ssd") or 0 (driver "flat"). Values are fractions (0.003 = 0.3 %).
# The effect ramps up over ramp_days, holds for hold_days, decays over decay_days to `residual` (share of the effect that stays).
EVENTS = [
    dict(code="datacenter-buildout", title_en="Data-centre build-out raises memory prices", title_sk="Výstavba dátových centier zdvíha ceny pamätí",
         starts_days_ago=170, ramp_days=30, hold_days=70, decay_days=50, residual=0.5, driver="ram", effect_pct=0.0, effect_per_unit=0.003, min_ram_gb=0),
    dict(code="spring-sale", title_en="Spring sale", title_sk="Jarná výpredaj", starts_days_ago=235, ramp_days=2, hold_days=8, decay_days=3, residual=0.0,
         driver="flat", effect_pct=-0.08, effect_per_unit=0.0, min_ram_gb=0),
    dict(code="new-generation", title_en="New processor generation, older models get cheaper", title_sk="Nová generácia procesorov, staršie modely zlacnejú",
         starts_days_ago=95, ramp_days=10, hold_days=30, decay_days=0, residual=1.0, driver="flat", effect_pct=-0.06, effect_per_unit=0.0, min_ram_gb=0),
    dict(code="ssd-nand-surge", title_en="Flash memory (SSD) price surge", title_sk="Nárast cien flash pamätí (SSD)", starts_days_ago=60, ramp_days=14,
         hold_days=14, decay_days=30, residual=0.3, driver="ssd", effect_pct=0.0, effect_per_unit=0.004, min_ram_gb=0),
]
DRIVERS = ("flat", "ram", "ssd")


def units(driver: str, specs: Optional[dict]) -> float:
    if driver == "ram":
        return float((specs or {}).get("ram_gb") or 0)
    if driver == "ssd":
        return float((specs or {}).get("ssd_gb") or 0) / 100.0
    return 0.0


def affected(ev: dict, specs: Optional[dict]) -> bool:
    """Does the event apply to a laptop with these specifications?"""
    if ev["driver"] != "flat" and not specs:
        return False
    return (specs or {}).get("ram_gb", 0) >= ev["min_ram_gb"] if ev["min_ram_gb"] else True


def peak_effect(ev: dict, specs: Optional[dict]) -> float:
    """Full effect as a fraction of the price (0.048 = +4.8 %); 0 when the event does not apply to the laptop."""
    if not affected(ev, specs):
        return 0.0
    return ev["effect_pct"] + ev["effect_per_unit"] * units(ev["driver"], specs)


def shape(ev: dict, days_since_start: float) -> float:
    """Share (0..1) of the peak effect in force `days_since_start` days after the event began."""
    d = days_since_start
    if d < 0:
        return 0.0
    ramp, hold, decay, res = ev["ramp_days"], ev["hold_days"], ev["decay_days"], ev["residual"]
    if d < ramp:
        return d / ramp
    if d < ramp + hold:
        return 1.0
    if decay and d < ramp + hold + decay:
        return 1.0 - (1.0 - res) * (d - ramp - hold) / decay
    return res


def price_factor(events: list[dict], specs: Optional[dict], day: date) -> float:
    f = 1.0
    for ev in events:
        start = date.fromisoformat(ev["starts_on"])
        f *= 1.0 + peak_effect(ev, specs) * shape(ev, (day - start).days)
    return f


def seed_specs(db, now: datetime) -> int:
    """Insert the synthetic specifications for the demonstration laptops that exist in the catalogue (idempotent)."""
    n = 0
    with db:
        for lid, (ram, ssd, cpu, gpu, screen, weight, battery, rating, reviews, age) in SPECS.items():
            if db.execute("SELECT 1 FROM product_specs WHERE laptop_id=?", (lid,)).fetchone():
                continue
            db.execute("""INSERT INTO product_specs (laptop_id, ram_gb, ssd_gb, cpu, gpu, screen_in, weight_kg, battery_wh, rating, reviews, launch_date, synthetic,
                          usb_a, usb_c, hdmi, sd_card, refresh_hz, resolution, os, touchscreen) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?, ?, ?)""",
                       (lid, ram, ssd, cpu, gpu, screen, weight, battery, rating, reviews, (now.date() - timedelta(days=age)).isoformat(), *EXTRA[lid]))
            n += 1
    return n


def seed_events(db, now: datetime) -> int:
    n = 0
    with db:
        for ev in EVENTS:
            if db.execute("SELECT 1 FROM price_events WHERE code=? AND source='seed'", (ev["code"],)).fetchone():
                continue
            db.execute("""INSERT INTO price_events (code, title_en, title_sk, starts_on, ramp_days, hold_days, decay_days, residual, driver, effect_pct,
                          effect_per_unit, min_ram_gb, source, simulated, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'seed', 1, ?)""",
                       (ev["code"], ev["title_en"], ev["title_sk"], (now.date() - timedelta(days=ev["starts_days_ago"])).isoformat(), ev["ramp_days"],
                        ev["hold_days"], ev["decay_days"], ev["residual"], ev["driver"], ev["effect_pct"], ev["effect_per_unit"], ev["min_ram_gb"],
                        now.isoformat(timespec="seconds")))
            n += 1
    return n


EVENT_COLUMNS = ("id", "code", "title_en", "title_sk", "starts_on", "ramp_days", "hold_days", "decay_days", "residual", "driver", "effect_pct",
                 "effect_per_unit", "min_ram_gb", "source", "simulated", "created_at")
SPEC_COLUMNS = ("laptop_id", "ram_gb", "ssd_gb", "cpu", "gpu", "screen_in", "weight_kg", "battery_wh", "rating", "reviews", "launch_date", "synthetic",
                "usb_a", "usb_c", "hdmi", "sd_card", "refresh_hz", "resolution", "os", "touchscreen")


def load_events(db) -> list[dict]:
    return [dict(zip(EVENT_COLUMNS, r)) for r in db.execute(f"SELECT {', '.join(EVENT_COLUMNS)} FROM price_events ORDER BY starts_on, id")]


def load_specs(db, laptop_id: str) -> Optional[dict]:
    row = db.execute(f"SELECT {', '.join(SPEC_COLUMNS)} FROM product_specs WHERE laptop_id=?", (laptop_id,)).fetchone()
    if row is None:
        return None
    d = dict(zip(SPEC_COLUMNS, row))
    d["synthetic"] = bool(d["synthetic"])
    for k in ("hdmi", "sd_card", "touchscreen"):
        d[k] = bool(d[k])
    d["usb_total"] = (d["usb_a"] or 0) + (d["usb_c"] or 0)
    d["gpu_type"] = "integrated" if str(d["gpu"]).lower().startswith("integrated") else "dedicated"
    return d
