"""Deterministic synthetic price history for demonstrations and tests. NOT real market data: prices are generated
from a seeded random walk per laptop and retailer, with one planned dip and one planned rise."""
from __future__ import annotations

import csv
import io
import math
import random
from datetime import datetime, timedelta, timezone

LAPTOPS = [
    ("lap-001", "Acme", "AirBook 14", 899.0), ("lap-002", "Acme", "ProBook 16", 1349.0),
    ("lap-003", "Beta", "Slim 13", 749.0), ("lap-004", "Beta", "Creator 15", 1599.0),
    ("lap-005", "Gamma", "Student 14", 499.0), ("lap-006", "Gamma", "Work 15", 649.0),
]
RETAILERS = ["shop-a", "shop-b", "shop-c"]


def synthetic_csv(now: datetime, days: int = 35, seed: int = 11, laptops=None, planned: bool = True) -> str:
    rng = random.Random(seed)
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["laptop_id", "brand", "model", "retailer", "observed_at", "price", "currency"])
    for n, (lid, brand, model, base) in enumerate(laptops or LAPTOPS):
        for ri, retailer in enumerate(RETAILERS):
            price = base * (1 + 0.02 * ri)
            for d in range(days, -1, -1):
                price *= 1 + rng.uniform(-0.012, 0.012)
                if planned and n == 0 and d == 1:
                    price *= 0.93                       # planned dip on the first laptop: a BUY_NOW case
                if planned and n == 1 and d == 1:
                    price *= 1.10                       # planned rise on the second laptop: a WAIT case
                ts = (now - timedelta(days=d)).replace(hour=8 + ri, minute=0, second=0, microsecond=0)
                w.writerow([lid, brand, model, retailer, ts.astimezone(timezone.utc).isoformat(timespec="seconds"), f"{price:.2f}", "EUR"])
    return out.getvalue()


def demo_csv(now: datetime, seed: int = 11) -> str:
    """Demonstration data set: the 35-day `synthetic_csv` window plus a longer SYNTHETIC history back to each model's launch, shaped by the
    simulated events of `specs.EVENTS` (data-centre build-out, sales, ...). The older part is rescaled to join the recent window smoothly,
    so the recommendation cases of `synthetic_csv` (BUY_NOW, WAIT) are unchanged. Used only for `--demo`; tests keep `synthetic_csv`."""
    from .specs import EVENTS, EXTRA_LAPTOPS, SPECS, price_factor
    events = [{**e, "starts_on": (now.date() - timedelta(days=e["starts_days_ago"])).isoformat()} for e in EVENTS]
    extra_recent = synthetic_csv(now, 35, seed + 7, EXTRA_LAPTOPS, planned=False)         # the further models: no planned BUY_NOW/WAIT case
    recent = list(csv.DictReader(io.StringIO(synthetic_csv(now, 35, seed)))) + list(csv.DictReader(io.StringIO(extra_recent)))
    first = {}
    for r in recent:
        first.setdefault((r["laptop_id"], r["retailer"]), (r["observed_at"], float(r["price"])))
    rng = random.Random(seed + 1000)
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["laptop_id", "brand", "model", "retailer", "observed_at", "price", "currency"])
    for lid, brand, model, base in LAPTOPS + EXTRA_LAPTOPS:
        ram, ssd, cpu, gpu, screen, weight, battery, rating, reviews, age = SPECS[lid]
        specs = {"ram_gb": ram, "ssd_gb": ssd, "brand": brand}
        for ri, retailer in enumerate(RETAILERS):
            x, rows = 0.0, []
            for d in range(age, 35, -1):
                day = now.date() - timedelta(days=d)
                x = 0.97 * x + rng.gauss(0, 0.006)                              # mean-reverting noise around the model's price level
                launch = 1.0 + 0.15 * math.exp(-(age - d) / 90.0)                # launch premium that fades
                price = base * (1 + 0.02 * ri) * launch * math.exp(x) * price_factor(events, specs, day)
                ts = datetime(day.year, day.month, day.day, 8 + ri, tzinfo=timezone.utc)
                rows.append([lid, brand, model, retailer, ts.isoformat(timespec="seconds"), price])
            scale = first[(lid, retailer)][1] / rows[-1][5]                    # join the recent window without a jump
            for row in rows:
                w.writerow(row[:5] + [f"{row[5] * scale:.2f}", "EUR"])
    body = "".join(synthetic_csv(now, 35, seed).splitlines(keepends=True)[1:]) + "".join(extra_recent.splitlines(keepends=True)[1:])
    return out.getvalue() + body
