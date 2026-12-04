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
    # further demonstration models (brands Acme, Beta, Gamma plus the invented brands Delta and Epsilon)
    "lap-007": (32, 1024, "Ryzen 9 (synthetic)", "RTX 4070 (synthetic)", 16.0, 2.40, 90, 4.5, 410, 300),
    "lap-008": (16, 512, "Core Ultra 7 (synthetic)", "Integrated", 14.0, 1.40, 70, 4.3, 690, 280),
    "lap-009": (8, 512, "Core Ultra 3 (synthetic)", "Integrated", 15.6, 1.80, 48, 3.8, 1500, 410),
    "lap-010": (32, 2048, "Core Ultra 9 (synthetic)", "RTX 4080 (synthetic)", 17.3, 2.80, 99, 4.6, 260, 250),
    "lap-011": (8, 256, "Celeron N (synthetic)", "Integrated", 13.3, 1.20, 42, 3.6, 1800, 460),
    "lap-012": (32, 1024, "Ryzen 7 (synthetic)", "RTX 4060 (synthetic)", 16.0, 2.10, 80, 4.4, 380, 290),
    "lap-013": (16, 1024, "Delta D1 (synthetic)", "Integrated", 13.6, 1.24, 52, 4.8, 3200, 350),
    "lap-014": (32, 1024, "Delta D1 Pro (synthetic)", "Integrated", 14.2, 1.60, 70, 4.8, 2400, 320),
    "lap-015": (64, 2048, "Delta D1 Max (synthetic)", "Integrated", 16.2, 2.10, 100, 4.9, 1700, 300),
    "lap-016": (8, 256, "Ryzen 3 (synthetic)", "Integrated", 14.0, 1.50, 47, 3.7, 900, 390),
    "lap-017": (16, 512, "Core Ultra 5 (synthetic)", "Integrated", 14.0, 1.30, 65, 4.1, 560, 250),
    "lap-018": (16, 1024, "Ryzen 7 (synthetic)", "RTX 4050 (synthetic)", 15.6, 2.20, 75, 4.2, 480, 230),
}
# (laptop_id, brand, model, base price in EUR) of the further models; `seed.LAPTOPS` keeps the first six for the tests
EXTRA_LAPTOPS = [
    ("lap-007", "Acme", "GameBook 16", 1799.0), ("lap-008", "Acme", "Flex 14", 1099.0), ("lap-009", "Beta", "Office 15", 569.0),
    ("lap-010", "Beta", "Gamer 17", 1999.0), ("lap-011", "Gamma", "Lite 13", 429.0), ("lap-012", "Gamma", "Studio 16", 1399.0),
    ("lap-013", "Delta", "Air 13", 1299.0), ("lap-014", "Delta", "Pro 14", 1899.0), ("lap-015", "Delta", "Pro 16", 2499.0),
    ("lap-016", "Epsilon", "Go 14", 599.0), ("lap-017", "Epsilon", "Work 14", 949.0), ("lap-018", "Epsilon", "Raze 15", 1299.0),
]

# Ports, display and software (synthetic): usb_a, usb_c, hdmi, sd_card (0/1), refresh_hz, resolution, os, touchscreen (0/1)
EXTRA = {
    "lap-001": (1, 2, 1, 0, 60, "1920x1200", "Windows 11", 0),
    "lap-002": (2, 2, 1, 1, 120, "2560x1600", "Windows 11 Pro", 0),
    "lap-003": (0, 2, 0, 0, 60, "1920x1200", "Windows 11", 1),
    "lap-004": (2, 3, 1, 1, 120, "3840x2400", "Windows 11 Pro", 0),
    "lap-005": (2, 1, 1, 1, 60, "1920x1080", "ChromeOS", 1),
    "lap-006": (3, 1, 1, 1, 60, "1920x1080", "Windows 11 Pro", 0),
    "lap-007": (3, 2, 1, 1, 165, "2560x1600", "Windows 11", 0),
    "lap-008": (1, 2, 1, 0, 60, "2880x1800", "Windows 11", 1),
    "lap-009": (2, 1, 1, 1, 60, "1920x1080", "Windows 11", 0),
    "lap-010": (3, 3, 1, 1, 240, "2560x1440", "Windows 11", 0),
    "lap-011": (1, 1, 1, 1, 60, "1920x1080", "ChromeOS", 1),
    "lap-012": (2, 2, 1, 1, 120, "2560x1600", "Windows 11 Pro", 0),
    "lap-013": (0, 2, 0, 0, 60, "2560x1664", "DeltaOS", 0),
    "lap-014": (0, 3, 1, 1, 120, "3024x1964", "DeltaOS", 0),
    "lap-015": (0, 3, 1, 1, 120, "3456x2234", "DeltaOS", 0),
    "lap-016": (2, 1, 1, 1, 60, "1920x1080", "Windows 11", 1),
    "lap-017": (1, 2, 1, 0, 60, "1920x1200", "Windows 11 Pro", 0),
    "lap-018": (2, 2, 1, 1, 144, "1920x1080", "Windows 11", 0),
}

# Scenarios (SIMULATED). The effect of an event on one laptop is a fraction of its price (0.048 = +4.8 %):
#   driver "flat"  : effect_pct
#   driver "ram"   : effect_pct + effect_per_unit * RAM in GB
#   driver "ssd"   : effect_pct + effect_per_unit * SSD in units of 100 GB
#   driver "brand" : effect_pct for the laptops of `brand`, others_pct for all other brands
# Over time the share of the effect in force follows: `initial` right at the start, then a rise to 100 % over ramp_days, 100 % for
# hold_days, then a fall to `residual` over decay_days (shape() below). Seeded events start in the past (starts_days_ago).
EVENT_FIELDS = ("ramp_days", "hold_days", "decay_days", "residual", "initial", "driver", "effect_pct", "effect_per_unit", "others_pct", "brand", "min_ram_gb")
EVENTS = [
    dict(code="datacenter-buildout", title_en="Data-centre build-out raises memory prices", title_sk="Výstavba dátových centier zdvíha ceny pamätí",
         desc_en="New data centres bought up memory chips, so laptops with more RAM got dearer.", desc_sk="Nové dátové centrá skupovali pamäťové čipy, preto notebooky s viac RAM zdraželi.",
         starts_days_ago=170, ramp_days=30, hold_days=70, decay_days=50, residual=0.5, initial=0.0, driver="ram", effect_pct=0.0, effect_per_unit=0.003, others_pct=0.0, brand=None, min_ram_gb=0),
    dict(code="spring-sale", title_en="Spring sale", title_sk="Jarný výpredaj", desc_en="Shops cut prices for about two weeks.", desc_sk="Obchody na dva týždne znížili ceny.",
         starts_days_ago=235, ramp_days=2, hold_days=8, decay_days=3, residual=0.0, initial=0.0, driver="flat", effect_pct=-0.08, effect_per_unit=0.0, others_pct=0.0, brand=None, min_ram_gb=0),
    dict(code="new-generation", title_en="New processor generation, older models get cheaper", title_sk="Nová generácia procesorov, staršie modely zlacnejú",
         desc_en="A new chip generation arrived, so shops marked down the previous models.", desc_sk="Prišla nová generácia čipov, obchody preto zlacnili staršie modely.",
         starts_days_ago=95, ramp_days=10, hold_days=30, decay_days=0, residual=1.0, initial=0.0, driver="flat", effect_pct=-0.06, effect_per_unit=0.0, others_pct=0.0, brand=None, min_ram_gb=0),
    dict(code="ssd-nand-surge", title_en="Flash memory (SSD) price surge", title_sk="Nárast cien flash pamätí (SSD)",
         desc_en="Flash memory got scarcer, so laptops with large SSDs got dearer for a while.", desc_sk="Flash pamäte sa stali vzácnejšie, notebooky s veľkým SSD na čas zdraželi.",
         starts_days_ago=60, ramp_days=14, hold_days=14, decay_days=30, residual=0.3, initial=0.0, driver="ssd", effect_pct=0.0, effect_per_unit=0.004, others_pct=0.0, brand=None, min_ram_gb=0),
    dict(code="delta-brand-hype", title_en="Brand Delta became very popular", title_sk="Značka Delta sa stala veľmi obľúbenou",
         desc_en="Delta laptops became fashionable and Delta raised prices; other brands cut prices a little to stay attractive.",
         desc_sk="Notebooky Delta sa stali módnymi a Delta zvýšila ceny; ostatné značky ich mierne znížili, aby ostali lákavé.",
         starts_days_ago=140, ramp_days=60, hold_days=80, decay_days=0, residual=1.0, initial=0.0, driver="brand", effect_pct=0.10, effect_per_unit=0.0, others_pct=-0.03, brand="Delta", min_ram_gb=0),
]
# Operator what-if presets (start today). `initial` is the share applied at once; the rest comes over the following weeks and months.
PRESETS = {
    "datacenter-buildout": dict(title_en="Data-centre build-out", title_sk="Výstavba dátových centier",
        desc_en="New data centres buy up memory chips. Laptops with more RAM get dearer, a little now and more over the next 6 months.",
        desc_sk="Nové dátové centrá skupujú pamäťové čipy. Notebooky s viac RAM zdražejú, trochu hneď a viac počas ďalších 6 mesiacov.",
        ramp_days=180, hold_days=120, decay_days=0, residual=1.0, initial=0.25, driver="ram", effect_pct=0.0, effect_per_unit=0.003, others_pct=0.0, brand=None, min_ram_gb=0),
    "brand-hype": dict(title_en="A brand becomes popular", title_sk="Značka sa stala populárnou", needs_brand=True,
        desc_en="Demand for one brand jumps and it raises prices (+10 %). Other brands cut prices a little (-3 %) to stay attractive. It builds up over about 3 months.",
        desc_sk="Dopyt po jednej značke vyskočí a značka zvýši ceny (+10 %). Ostatné značky ich mierne znížia (-3 %), aby ostali lákavé. Zmena sa zbieha počas asi 3 mesiacov.",
        ramp_days=90, hold_days=90, decay_days=0, residual=1.0, initial=0.4, driver="brand", effect_pct=0.10, effect_per_unit=0.0, others_pct=-0.03, brand=None, min_ram_gb=0),
    "ssd-surge": dict(title_en="Flash memory (SSD) shortage", title_sk="Nedostatok flash pamätí (SSD)",
        desc_en="SSD chips get scarcer. Laptops with large SSDs get dearer over the next month, then prices ease.",
        desc_sk="SSD čipov je menej. Notebooky s veľkým SSD zdražejú počas nasledujúceho mesiaca, potom ceny čiastočne klesnú.",
        ramp_days=30, hold_days=30, decay_days=90, residual=0.2, initial=0.5, driver="ssd", effect_pct=0.0, effect_per_unit=0.004, others_pct=0.0, brand=None, min_ram_gb=0),
    "sale": dict(title_en="Retailer sale", title_sk="Výpredaj u predajcov",
        desc_en="Shops cut prices by 8 % for about two weeks, then prices return to normal.", desc_sk="Obchody znížia ceny o 8 % na asi dva týždne, potom sa ceny vrátia späť.",
        ramp_days=0, hold_days=14, decay_days=7, residual=0.0, initial=1.0, driver="flat", effect_pct=-0.08, effect_per_unit=0.0, others_pct=0.0, brand=None, min_ram_gb=0),
    "supply-recovery": dict(title_en="Memory supply recovers", title_sk="Dodávky pamätí sa obnovujú",
        desc_en="Memory chips are easier to get again. Laptops with more RAM get cheaper over the next 4 months.", desc_sk="Pamäťové čipy sú opäť dostupnejšie. Notebooky s viac RAM zlacnejú počas ďalších 4 mesiacov.",
        ramp_days=120, hold_days=60, decay_days=0, residual=1.0, initial=0.3, driver="ram", effect_pct=0.0, effect_per_unit=-0.002, others_pct=0.0, brand=None, min_ram_gb=0),
}
DRIVERS = ("flat", "ram", "ssd", "brand")
HORIZONS = ((7, "week"), (30, "month"), (182, "half_year"))


def units(driver: str, specs: Optional[dict]) -> float:
    if driver == "ram":
        return float((specs or {}).get("ram_gb") or 0)
    if driver == "ssd":
        return float((specs or {}).get("ssd_gb") or 0) / 100.0
    return 0.0


def affected(ev: dict, specs: Optional[dict]) -> bool:
    """Does the event apply to a laptop with these specifications (a laptop without specifications only to flat events)?"""
    if ev["driver"] != "flat" and not specs:
        return False
    return (specs or {}).get("ram_gb", 0) >= ev["min_ram_gb"] if ev["min_ram_gb"] else True


def peak_effect(ev: dict, specs: Optional[dict]) -> float:
    """Full effect as a fraction of the price (0.048 = +4.8 %); 0 when the event does not apply to the laptop."""
    if not affected(ev, specs):
        return 0.0
    if ev["driver"] == "brand":
        return ev["effect_pct"] if (specs or {}).get("brand") == ev.get("brand") else ev.get("others_pct", 0.0)
    return ev["effect_pct"] + ev["effect_per_unit"] * units(ev["driver"], specs)


def shape(ev: dict, days_since_start: float) -> float:
    """Share (0..1) of the peak effect in force `days_since_start` days after the event began."""
    d = days_since_start
    if d < 0:
        return 0.0
    ramp, hold, decay, res, ini = ev["ramp_days"], ev["hold_days"], ev["decay_days"], ev["residual"], ev.get("initial", 0.0)
    if d < ramp:
        return ini + (1.0 - ini) * d / ramp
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


def outlook_factors(events: list[dict], specs: Optional[dict], today: date) -> dict:
    """Expected price change factor from today to +1 week, +1 month, +6 months caused by the events already in progress (a scenario, not a model)."""
    out = {}
    for days, key in HORIZONS:
        out[key] = price_factor(events, specs, today + timedelta(days=days)) / price_factor(events, specs, today)
    return out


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
            insert_event(db, ev, (now.date() - timedelta(days=ev["starts_days_ago"])).isoformat(), "seed", now)
            n += 1
    return n


def insert_event(db, ev: dict, starts_on: str, source: str, now: datetime) -> None:
    db.execute("""INSERT INTO price_events (code, title_en, title_sk, desc_en, desc_sk, starts_on, ramp_days, hold_days, decay_days, residual, initial, driver, effect_pct,
                  effect_per_unit, others_pct, brand, min_ram_gb, source, simulated, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)""",
               (ev["code"], ev["title_en"], ev["title_sk"], ev.get("desc_en", ""), ev.get("desc_sk", ""), starts_on, ev["ramp_days"], ev["hold_days"], ev["decay_days"],
                ev["residual"], ev.get("initial", 0.0), ev["driver"], ev["effect_pct"], ev["effect_per_unit"], ev.get("others_pct", 0.0), ev.get("brand"), ev["min_ram_gb"],
                source, now.isoformat(timespec="seconds")))


EVENT_COLUMNS = ("id", "code", "title_en", "title_sk", "desc_en", "desc_sk", "starts_on", "ramp_days", "hold_days", "decay_days", "residual", "initial", "driver",
                 "effect_pct", "effect_per_unit", "others_pct", "brand", "min_ram_gb", "source", "simulated", "created_at")
SPEC_COLUMNS = ("laptop_id", "ram_gb", "ssd_gb", "cpu", "gpu", "screen_in", "weight_kg", "battery_wh", "rating", "reviews", "launch_date", "synthetic",
                "usb_a", "usb_c", "hdmi", "sd_card", "refresh_hz", "resolution", "os", "touchscreen")


def load_events(db) -> list[dict]:
    return [dict(zip(EVENT_COLUMNS, r)) for r in db.execute(f"SELECT {', '.join(EVENT_COLUMNS)} FROM price_events ORDER BY starts_on, id")]


def load_specs(db, laptop_id: str) -> Optional[dict]:
    row = db.execute(f"SELECT {', '.join('s.' + c for c in SPEC_COLUMNS)}, p.brand FROM product_specs s LEFT JOIN products p ON p.laptop_id = s.laptop_id WHERE s.laptop_id=?", (laptop_id,)).fetchone()
    if row is None:
        return None
    d = dict(zip(SPEC_COLUMNS + ("brand",), row))
    d["synthetic"] = bool(d["synthetic"])
    for k in ("hdmi", "sd_card", "touchscreen"):
        d[k] = bool(d[k])
    d["usb_total"] = (d["usb_a"] or 0) + (d["usb_c"] or 0)
    d["gpu_type"] = "integrated" if str(d["gpu"]).lower().startswith("integrated") else "dedicated"
    return d
