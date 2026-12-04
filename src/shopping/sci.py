"""Estimated SCI and electricity cost per functional unit (docs/carbon-adaptation.md, section "SCI").

Software Carbon Intensity (Green Software Foundation):  SCI = ((E x I) + M) per R

  E  energy of one unit in kWh        job: stored `job_log.kwh`;  answer: stored `traces.est_wh` / 1000
  I  carbon intensity in gCO2e/kWh    taken from the signal when the unit ran (already inside the stored gCO2e)
  M  embodied carbon of the hardware, shared by time:  M = TE x (TS / TL) x (RS / TR)
       TE total embodied gCO2e of one server, TL its lifetime, TS the time the unit runs, RS/TR the share of the server used
  R  one functional unit: one assistant answer, or one forecast job

The energy of ONE ASSISTANT ANSWER has two components, kept apart and then added:
  model  tokens x Wh per token (0 when no model was called: template, cache, refusal)       stored in `traces.est_wh` / `est_gco2e`
  api    overhead of the shopper API that handled the request:  E_api = P_api x answer duration x CPU share
         P_api  = scheduler.POWER_W["standard"] (assumed active power of a standard-pool server process), SHOPPING_API_POWER_W overrides it
         share  = SHOPPING_API_CPU_SHARE (default 0.25, an ASSUMPTION: the part of that power one busy request thread is charged with)
         duration = the stored latency of the answer; I = the intensity of the newest valid signal sample at that time
The API component is added to EVERY answer, also to those that called a model, so the modes are comparable. A template answer is
therefore small but not zero: the saving in RED is mainly that no model is called, not that nothing is consumed.

Everything here is an ESTIMATE: the power factors, the hardware figures and the signal are configured or simulated, nothing is
measured. The idle baseline of the nodes is NOT added to a unit; it is reported separately (`IdleBaseline`), see the documentation.

This module only reads stored rows and the environment; it changes no decision of the policy, scheduler, placement or forecast.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Optional

from .scheduler import POWER_W

SECONDS_PER_YEAR = 365.25 * 24 * 3600

# Typical embodied carbon of a server: Dell PowerEdge R740, full life cycle assessment, manufacturing stage 4,288 kgCO2e (EU),
# lifetime 4 years (https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/Full_LCA_Dell_R740.pdf).
# That configuration is storage heavy (8 x 3.84 TB SSD), so the default is on the high side. The share of the server used by one
# of our processes is an ASSUMPTION (no measurement).
DEFAULT_EMBODIED_KGCO2E = 4300.0
DEFAULT_LIFETIME_YEARS = 4.0
DEFAULT_RESOURCE_SHARE = 0.05
DEFAULT_API_POWER_W = POWER_W["standard"]             # P_api: derived from the assumed active power of a standard-pool worker (scheduler.POWER_W)
DEFAULT_API_CPU_SHARE = 0.25                          # ASSUMED share of that power charged to one request being answered
DEFAULT_IDLE_W = {"standard": 30.0, "eco": 20.0}      # ASSUMED idle power of one ready node per pool class (active power: scheduler.POWER_W)


def _env_float(name: str, default: float, minimum: float = 0.0) -> float:
    try:
        v = float(os.environ[name])
    except (KeyError, ValueError):
        return default
    return v if v > minimum else default


@dataclass(frozen=True)
class SciConfig:
    embodied_kgco2e: float = DEFAULT_EMBODIED_KGCO2E
    lifetime_years: float = DEFAULT_LIFETIME_YEARS
    resource_share: float = DEFAULT_RESOURCE_SHARE
    job_assumed_seconds: Optional[float] = None
    api_power_w: float = DEFAULT_API_POWER_W
    api_cpu_share: float = DEFAULT_API_CPU_SHARE

    @classmethod
    def from_env(cls) -> "SciConfig":
        assumed = os.environ.get("SHOPPING_JOB_ASSUMED_SECONDS")
        return cls(_env_float("SHOPPING_EMBODIED_KGCO2E", DEFAULT_EMBODIED_KGCO2E),
                   _env_float("SHOPPING_HARDWARE_LIFETIME_YEARS", DEFAULT_LIFETIME_YEARS),
                   min(1.0, _env_float("SHOPPING_RESOURCE_SHARE", DEFAULT_RESOURCE_SHARE)),
                   float(assumed) if assumed else None,
                   _env_float("SHOPPING_API_POWER_W", DEFAULT_API_POWER_W),
                   min(1.0, _env_float("SHOPPING_API_CPU_SHARE", DEFAULT_API_CPU_SHARE)))

    @property
    def embodied_g_per_second(self) -> float:
        """M per second of run time: TE x RS / TL (gCO2e per second)."""
        return self.embodied_kgco2e * 1000.0 * self.resource_share / (self.lifetime_years * SECONDS_PER_YEAR)

    def embodied_g(self, seconds: Optional[float]) -> float:
        return self.embodied_g_per_second * max(0.0, seconds or 0.0)

    def api_kwh(self, seconds: Optional[float]) -> float:
        """E_api = P_api x duration x CPU share, in kWh."""
        return self.api_power_w * max(0.0, seconds or 0.0) * self.api_cpu_share / 3_600_000

    def describe(self) -> dict:
        return {"embodied_kgco2e": self.embodied_kgco2e, "hardware_lifetime_years": self.lifetime_years, "resource_share": self.resource_share,
                "embodied_gco2e_per_second": self.embodied_g_per_second, "api_power_w": self.api_power_w, "api_cpu_share": self.api_cpu_share,
                "label": "ESTIMATE (assumed hardware figures)"}


def idle_power_w() -> dict:
    return {"standard": _env_float("SHOPPING_IDLE_POWER_W_STANDARD", DEFAULT_IDLE_W["standard"]),
            "eco": _env_float("SHOPPING_IDLE_POWER_W_ECO", DEFAULT_IDLE_W["eco"])}


# The price in force when a unit ran: the newest valid sample not later than the unit. Rows without a sample are left out.
_INTENSITY_AT = ("(SELECT e.intensity FROM energy_samples e WHERE e.status='ok' AND e.intensity IS NOT NULL AND e.observed_at <= {ts} "
                 "ORDER BY e.id DESC LIMIT 1)")
_PRICE_AT = ("(SELECT e.price FROM energy_samples e WHERE e.status='ok' AND e.price IS NOT NULL AND e.observed_at <= {ts} "
             "ORDER BY e.id DESC LIMIT 1)")


def job_units(db, cfg: SciConfig) -> list:
    """One dict per forecast job that ran: energy, emissions without M, SCI (with M), electricity cost; all ESTIMATES."""
    out = []
    q = ("SELECT j.kwh, j.gco2e, j.duration_s, " + _PRICE_AT.format(ts="j.decided_at") +
         " FROM job_log j WHERE j.decision='run' AND j.gco2e IS NOT NULL ORDER BY j.id")
    for kwh, gco2e, duration, price in db.execute(q):
        seconds = cfg.job_assumed_seconds or duration
        m = cfg.embodied_g(seconds)
        out.append({"kwh": float(kwh or 0.0), "gco2e": float(gco2e), "embodied_gco2e": m, "sci_gco2e": float(gco2e) + m,
                    "cost_eur": None if price is None else float(kwh or 0.0) * float(price)})
    return out


def answer_units(db, cfg: SciConfig) -> dict:
    """The same per assistant answer, grouped by operating mode, with the two components kept apart: `*_model` (tokens x Wh x I; 0 for a
    template, cache or refused answer) and `*_api` (API overhead, see the module text). `kwh`, `gco2e` and `cost_eur` are the sums, `sci_gco2e`
    adds M for the time the answer took. Answers whose model energy or the intensity is unknown (external model, no signal) are left out, not guessed."""
    out: dict = {}
    q = ("SELECT t.mode, t.route, t.est_wh, t.est_gco2e, t.latency_ms, " + _PRICE_AT.format(ts="t.created_at") + ", " +
         _INTENSITY_AT.format(ts="t.created_at") + " FROM traces t ORDER BY t.id")
    for mode, route, wh, gco2e, latency_ms, price, intensity in db.execute(q):
        if gco2e is None:
            if route not in ("TEMPLATE", "CACHE", "REFUSED"):
                continue
            gco2e, wh = 0.0, 0.0
        seconds = (latency_ms or 0.0) / 1000.0
        kwh_model = float(wh or 0.0) / 1000.0
        if intensity is None and kwh_model > 0:
            intensity = float(gco2e) / kwh_model                 # the intensity the model estimate was made with
        if intensity is None:
            continue
        kwh_api = cfg.api_kwh(seconds)
        g_model, g_api = float(gco2e), kwh_api * float(intensity)
        m = cfg.embodied_g(seconds)
        p = None if price is None else float(price)
        out.setdefault(mode or "none", []).append({
            "kwh_model": kwh_model, "kwh_api": kwh_api, "kwh": kwh_model + kwh_api,
            "gco2e_model": g_model, "gco2e_api": g_api, "gco2e": g_model + g_api, "embodied_gco2e": m, "sci_gco2e": g_model + g_api + m,
            "cost_model_eur": None if p is None else kwh_model * p, "cost_api_eur": None if p is None else kwh_api * p,
            "cost_eur": None if p is None else (kwh_model + kwh_api) * p})
    return out


class IdleBaseline:
    """Estimated idle energy of the ready nodes per pool: ready nodes x assumed idle power x time (integrated at every call, in process).

    It is kept apart from the units on purpose (SCI attributes only what the software causes; the idle baseline exists whether or not
    a unit runs, see docs/carbon-adaptation.md). Resets when the process restarts; use rate() or increase()."""

    def __init__(self) -> None:
        self.kwh: dict = {"standard": 0.0, "eco": 0.0}
        self.last = None

    def update(self, now, ready_by_pool: dict) -> dict:
        watts = idle_power_w()
        if self.last is not None:
            dt = max(0.0, (now - self.last).total_seconds())
            for pool in self.kwh:
                self.kwh[pool] += ready_by_pool.get(pool, 0) * watts[pool] * dt / 3_600_000
        self.last = now
        return {pool: ready_by_pool.get(pool, 0) * watts[pool] for pool in self.kwh}


def ready_nodes_by_pool(db) -> dict:
    out = {"standard": 0, "eco": 0}
    for pool, n in db.execute("SELECT pool, COUNT(*) FROM cluster_nodes WHERE ready=1 GROUP BY pool"):
        if pool in out:
            out[pool] = n
    return out


def summarize(units: list) -> dict:
    n = len(units)
    costs = [u["cost_eur"] for u in units if u["cost_eur"] is not None]
    total = lambda key: sum(u[key] for u in units)
    comp = lambda key: (sum(u[key] for u in units) / n) if n and all(key in u for u in units) else None       # only answers have the two components
    return {"n": n, "average_model_gco2e": comp("gco2e_model"), "average_api_gco2e": comp("gco2e_api"), "average_total_gco2e": (total("gco2e") / n) if n else None,
            "total_gco2e": total("gco2e"), "average_gco2e": (total("gco2e") / n) if n else None,
            "average_sci_gco2e": (total("sci_gco2e") / n) if n else None, "total_embodied_gco2e": total("embodied_gco2e"),
            "total_cost_eur": sum(costs), "average_cost_eur": (sum(costs) / len(costs)) if costs else None, "cost_samples": len(costs)}
