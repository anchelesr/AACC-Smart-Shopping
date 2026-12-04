"""Prometheus exposition (text format 0.0.4) for the whole system.

State that every process must agree on (operating mode, signals, jobs, placement, model, assistant, estimated
energy and emissions) is read from the database at scrape time, so any replica answers with the same values and no
counter is lost when a pod is evicted and restarted. Only what is really per process is kept in memory: the HTTP
latency histogram and `shopping_process_info` (role and node of the pod that answers).

All energy and emission values are ESTIMATES from configured power factors and the carbon intensity of the
simulated or configured feed (docs/carbon-experiment.md); the metric names say so (`_estimated_`).
"""
from __future__ import annotations

import os
import threading
from datetime import datetime
from typing import Iterable, Optional

from . import sci

BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 2.5, 5.0)      # 2.0 s is the p95 limit of the SLO (NFR-01)
MODES = ("GREEN", "AMBER", "RED")
POOLS = ("standard", "eco")
JOB_STATES = ("queued", "running", "done", "failed")


def _esc(v) -> str:
    return str(v).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def _fmt(v: float) -> str:
    return repr(float(v)) if v == v else "NaN"


class Histogram:
    """Request latency by route template and status class (in process, thread safe)."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.data: dict[tuple[str, str], list] = {}

    def observe(self, route: str, status: int, seconds: float) -> None:
        key = (route, f"{status // 100}xx")
        with self.lock:
            counts, total, n = self.data.setdefault(key, [[0] * len(BUCKETS), 0.0, 0])
            for i, b in enumerate(BUCKETS):
                if seconds <= b:
                    counts[i] += 1
            self.data[key][1] += seconds
            self.data[key][2] += 1

    def lines(self, name: str) -> list[str]:
        out = [f"# HELP {name} HTTP request latency in seconds.", f"# TYPE {name} histogram"]
        with self.lock:
            for (route, cls), (counts, total, n) in sorted(self.data.items()):
                lab = f'route="{_esc(route)}",status="{cls}"'
                out += [f'{name}_bucket{{{lab},le="{b}"}} {c}' for b, c in zip(BUCKETS, counts)]
                out += [f'{name}_bucket{{{lab},le="+Inf"}} {n}', f"{name}_sum{{{lab}}} {_fmt(total)}", f"{name}_count{{{lab}}} {n}"]
        return out


class Exposition:
    def __init__(self) -> None:
        self.lines: list[str] = []
        self._declared: set[str] = set()

    def add(self, name: str, kind: str, help_: str, samples: Iterable[tuple[dict, float]]) -> None:
        samples = list(samples)
        if name not in self._declared:
            self.lines += [f"# HELP {name} {help_}", f"# TYPE {name} {kind}"]
            self._declared.add(name)
        for labels, value in samples:
            lab = ",".join(f'{k}="{_esc(v)}"' for k, v in labels.items())
            self.lines.append(f"{name}{{{lab}}} {_fmt(value)}" if lab else f"{name} {_fmt(value)}")

    def histogram(self, name: str, help_: str, buckets: tuple, groups: dict) -> None:
        """A histogram computed from stored rows. groups: {labels as a tuple of (key, value) pairs: [observations]}. Rows are only ever added, so
        the buckets, sum and count grow monotonically and every pod computes the same values (query with max, not sum)."""
        if name not in self._declared:
            self.lines += [f"# HELP {name} {help_}", f"# TYPE {name} histogram"]
            self._declared.add(name)
        for labels, vals in groups.items():
            base = [(k, v) for k, v in labels]
            def line(suffix, extra, value):
                lab = ",".join(f'{k}="{_esc(v)}"' for k, v in base + extra)
                self.lines.append(f"{name}{suffix}{{{lab}}} {_fmt(value)}" if lab else f"{name}{suffix} {_fmt(value)}")
            for b in buckets:
                line("_bucket", [("le", _fmt(b))], sum(1 for v in vals if v <= b))
            line("_bucket", [("le", "+Inf")], len(vals)); line("_sum", [], sum(vals)); line("_count", [], len(vals))

    def text(self) -> str:
        return "\n".join(self.lines) + "\n"


ANSWER_GCO2E_BUCKETS = (0.001, 0.005, 0.01, 0.02, 0.05, 0.1, 0.25, 0.5, 1.0)
JOB_SCI_BUCKETS = (0.0001, 0.001, 0.01, 0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 50.0)
ANSWER_SCI_BUCKETS = (0.0001, 0.001, 0.005, 0.01, 0.02, 0.05, 0.1, 0.25, 0.5, 1.0)
ANSWER_COST_BUCKETS = (1e-7, 1e-6, 5e-6, 1e-5, 2e-5, 5e-5, 1e-4, 5e-4, 1e-3)      # EUR of electricity per answer
JOB_GCO2E_BUCKETS = (0.5, 1.0, 2.0, 3.0, 5.0, 10.0, 20.0, 50.0)


def answer_gco2e_values(db) -> dict:
    """ESTIMATED gCO2e of each assistant answer by mode (functional unit: one answer). Answers that ran a model use the stored estimate
    (tokens x Wh per token x carbon intensity of the signal at that time); a template, cached or refused answer calls no model and counts as 0.
    Answers whose intensity or energy is unknown (external model, no signal) are left out rather than guessed."""
    out: dict = {}
    for mode, route, est in db.execute("SELECT mode, route, est_gco2e FROM traces ORDER BY id"):
        value = est if est is not None else (0.0 if route in ("TEMPLATE", "CACHE", "REFUSED") else None)
        if value is not None:
            out.setdefault(mode or "none", []).append(float(value))
    return out


def job_gco2e_values(db) -> list:
    """ESTIMATED gCO2e of each forecast job that ran (functional unit: one job): configured power x duration x carbon intensity."""
    return [float(r[0]) for r in db.execute("SELECT gco2e FROM job_log WHERE decision='run' AND gco2e IS NOT NULL ORDER BY id")]


def _age(ts: Optional[str], now: datetime) -> Optional[float]:
    if not ts:
        return None
    dt = datetime.fromisoformat(ts)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=now.tzinfo)
    return max(0.0, (now - dt).total_seconds())


def render(app, http: Optional[Histogram] = None) -> str:
    x, now = Exposition(), app.clock()
    one = lambda q, *a: app.db.execute(q, a).fetchone()
    rows = lambda q, *a: app.db.execute(q, a).fetchall()
    with app.lock:
        try:
            one("SELECT 1")
            up = 1
        except Exception:
            up = 0
        x.add("shopping_database_up", "gauge", "1 if the database answers.", [({}, up)])
        if not up:
            return x.text()
        role = os.environ.get("SHOPPING_ROLE", "all")
        x.add("shopping_process_info", "gauge", "Role and node of the process that answered this scrape.",
              [({"role": role, "node": os.environ.get("NODE_NAME", "unknown"), "pod": os.environ.get("POD_NAME", "unknown")}, 1)])

        # ---- operating mode and placement
        mode, reason, since, target, pv = one("SELECT mode, reason, since, placement_target, policy_version FROM operating_mode_state WHERE id=1")
        x.add("shopping_operating_mode", "gauge", "Current operating mode (1 = active).", [({"mode": m}, 1 if m == mode else 0) for m in MODES])
        x.add("shopping_operating_mode_age_seconds", "gauge", "Seconds since the last mode change.", [({}, _age(since, now) or 0.0)])
        x.add("shopping_placement_target", "gauge", "Node pool that flexible workloads should run on (1 = target).", [({"pool": p}, 1 if p == target else 0) for p in POOLS])
        x.add("shopping_policy_version", "gauge", "Version of the active energy policy.", [({}, pv)])
        o = one("SELECT mode FROM mode_override WHERE id=1 AND expires_at > ?", now.isoformat(timespec="seconds"))
        x.add("shopping_mode_override_active", "gauge", "1 while an operator override is in force.", [({}, 1 if o else 0)])
        x.add("shopping_placement_decisions_total", "counter", "Placement decisions by outcome (stored changes only; repeats are collapsed).",
              [({"outcome": r[0]}, r[1]) for r in rows("SELECT outcome, COUNT(*) FROM placement_decisions GROUP BY outcome")])

        # ---- signals
        sig = app.monitor.latest()
        if sig["intensity"] is not None:
            x.add("shopping_carbon_intensity_gco2e_per_kwh", "gauge", "Latest valid carbon intensity of the electricity (simulated unless a real feed is configured).", [({}, sig["intensity"])])
            x.add("shopping_signal_age_seconds", "gauge", "Age of the latest valid sample of each signal.",
                  [({"signal": s}, _age(sig.get(f"{s}_at"), now)) for s in ("intensity", "price") if sig.get(f"{s}_at")])
        if sig["price"] is not None:
            x.add("shopping_electricity_price_eur_per_kwh", "gauge", "Latest valid electricity price.", [({}, sig["price"])])
        x.add("shopping_renewable_available", "gauge", "1 if the renewable window is open.", [({}, 1 if sig["renewable"] else 0)])
        x.add("shopping_signal_samples_total", "counter", "Collected samples by status.",
              [({"status": r[0]}, r[1]) for r in rows("SELECT status, COUNT(*) FROM energy_samples GROUP BY status")])
        sim = one("SELECT 1 FROM simulation_signal WHERE id=1")
        x.add("shopping_signal_simulation_override", "gauge", "1 while the signal is set by the operator (demonstration).", [({}, 1 if sim else 0)])

        # ---- forecast jobs
        counts = dict(rows("SELECT status, COUNT(*) FROM forecast_jobs GROUP BY status"))
        x.add("shopping_forecast_jobs", "gauge", "Forecast jobs by state.", [({"state": s}, counts.get(s, 0)) for s in JOB_STATES])
        x.add("shopping_forecast_jobs_overdue", "gauge", "Open jobs past their deadline (must be 0 in normal operation).",
              [({}, one("SELECT COUNT(*) FROM forecast_jobs WHERE status IN ('queued','running') AND deadline < ?", now.isoformat(timespec="seconds"))[0])])
        oldest = one("SELECT MIN(created_at) FROM forecast_jobs WHERE status='queued'")[0]
        x.add("shopping_forecast_oldest_queued_age_seconds", "gauge", "Age of the oldest waiting job.", [({}, _age(oldest, now) or 0.0)])
        last = one("SELECT MAX(generated_at) FROM forecasts WHERE shadow=0")[0]
        if last:
            x.add("shopping_forecast_age_seconds", "gauge", "Age of the newest stored forecast.", [({}, _age(last, now))])
        x.add("shopping_job_decisions_total", "counter", "Scheduler decisions by kind and mode.",
              [({"decision": r[0], "mode": r[1] or "none"}, r[2]) for r in rows("SELECT decision, mode, COUNT(*) FROM job_log GROUP BY decision, mode")])
        e = one("SELECT COALESCE(SUM(kwh),0), COALESCE(SUM(gco2e),0), COUNT(*) FROM job_log WHERE decision='run'")
        x.add("shopping_job_estimated_energy_kwh_total", "counter", "ESTIMATED energy of forecast jobs (configured power x duration).", [({}, e[0])])
        x.add("shopping_job_estimated_emissions_gco2e_total", "counter", "ESTIMATED emissions of forecast jobs (energy x intensity at start).", [({}, e[1])])
        x.add("shopping_job_estimated_energy_by_mode_kwh_total", "counter", "ESTIMATED job energy by operating mode.",
              [({"mode": r[0] or "none"}, r[1]) for r in rows("SELECT mode, COALESCE(SUM(kwh),0) FROM job_log WHERE decision='run' GROUP BY mode")])
        x.add("shopping_model_active", "gauge", "Active forecast model (1) and the other registered ones (0).",
              [({"model": r[0]}, r[1]) for r in rows("SELECT model_id, active FROM model_registry")])
        x.add("shopping_model_mae", "gauge", "Backtest MAE (EUR) by model.", [({"model": r[0]}, r[1]) for r in rows("SELECT model_id, mae FROM model_registry WHERE mae IS NOT NULL")])
        x.add("shopping_model_worse_streak", "gauge", "Consecutive live checks in which the active model was worse than the baseline.",
              [({"model": r[0]}, r[1]) for r in rows("SELECT model_id, worse_streak FROM model_registry")])

        # ---- market signals (news scan; empty when the scan is off)
        x.add("shopping_market_scan_runs_total", "counter", "News scan runs by outcome.", [({"outcome": r[0]}, r[1]) for r in rows("SELECT outcome, COUNT(*) FROM market_scan_runs GROUP BY outcome")])
        m = one("SELECT COALESCE(SUM(failed),0) FROM market_scan_runs")
        x.add("shopping_market_source_errors_total", "counter", "Feed fetch or parse errors in news scans.", [({}, m[0])])
        lastrun = one("SELECT headlines, signals FROM market_scan_runs WHERE outcome IN ('ok','partial') ORDER BY id DESC LIMIT 1")
        x.add("shopping_market_headlines_scanned", "gauge", "Distinct headlines in the newest successful scan.", [({}, lastrun[0] if lastrun else 0)])
        x.add("shopping_market_active_signals", "gauge", "Topics that met the signal threshold in the newest successful scan.", [({}, lastrun[1] if lastrun else 0)])
        okat = one("SELECT MAX(run_at) FROM market_scan_runs WHERE outcome IN ('ok','partial')")[0]
        if okat:
            x.add("shopping_market_last_success_age_seconds", "gauge", "Age of the newest successful news scan.", [({}, _age(okat, now))])
        x.add("shopping_market_estimated_energy_kwh_total", "counter", "ESTIMATED energy of news scans (configured power x measured duration).",
              [({}, one("SELECT COALESCE(SUM(kwh),0) FROM job_log WHERE decision='run_market'")[0])])

        x.histogram("shopping_forecast_job_estimated_gco2e", "ESTIMATED gCO2e per forecast job (functional unit: one job; configured power x duration x carbon intensity).",
                    JOB_GCO2E_BUCKETS, {(): job_gco2e_values(app.db)})

        # ---- ESTIMATED SCI per functional unit, electricity cost and idle baseline (sci.py; docs/carbon-adaptation.md, section SCI)
        cfg = sci.SciConfig.from_env()
        jobs_u, answers_u = sci.job_units(app.db, cfg), sci.answer_units(app.db, cfg)
        x.add("shopping_sci_estimated_embodied_gco2e_per_second", "gauge",
              "ESTIMATED embodied carbon charged per second of run time (assumed server figures: SHOPPING_EMBODIED_KGCO2E, SHOPPING_HARDWARE_LIFETIME_YEARS, SHOPPING_RESOURCE_SHARE).",
              [({}, cfg.embodied_g_per_second)])
        x.histogram("shopping_forecast_job_estimated_sci_gco2e", "ESTIMATED SCI per forecast job in gCO2e (R = one job): (E x I + M) per job, M shared by run time.",
                    JOB_SCI_BUCKETS, {(): [u["sci_gco2e"] for u in jobs_u]})
        x.histogram("shopping_assistant_estimated_sci_gco2e_per_answer", "ESTIMATED SCI per assistant answer in gCO2e (R = one answer): (E x I + M) per answer with E = model + API overhead, M shared by run time.",
                    ANSWER_SCI_BUCKETS, {(("mode", m),): [u["sci_gco2e"] for u in v] for m, v in sorted(answers_u.items())})
        x.add("shopping_job_estimated_electricity_cost_eur_total", "counter", "ESTIMATED electricity cost of forecast jobs in EUR (estimated kWh x simulated price at the start of each job).",
              [({}, sum(u["cost_eur"] for u in jobs_u if u["cost_eur"] is not None))])
        x.histogram("shopping_assistant_estimated_electricity_cost_eur_per_answer", "ESTIMATED electricity cost per assistant answer in EUR (estimated kWh x simulated price); not the fee of an external model.",
                    ANSWER_COST_BUCKETS, {(("mode", m),): [u["cost_eur"] for u in v if u["cost_eur"] is not None] for m, v in sorted(answers_u.items())})
        comp = lambda field: [({"mode": m, "component": c}, sum(u[field.format(c=c)] for u in v if u[field.format(c=c)] is not None)) for m, v in sorted(answers_u.items()) for c in ("model", "api")]
        x.add("shopping_assistant_estimated_energy_kwh_by_component_total", "counter",
              "ESTIMATED energy of assistant answers by component: model (tokens x Wh per token, 0 without a model) and api (API overhead: P_api x duration x CPU share).", comp("kwh_{c}"))
        x.add("shopping_assistant_estimated_gco2e_by_component_total", "counter",
              "ESTIMATED gCO2e of assistant answers by component: model and api (the API overhead is added to every answer, also those without a model).", comp("gco2e_{c}"))
        x.add("shopping_assistant_estimated_cost_eur_by_component_total", "counter",
              "ESTIMATED electricity cost of assistant answers in EUR by component: model and api.", comp("cost_{c}_eur"))
        idle = getattr(app, "idle", None)
        if idle is not None:
            watts = idle.update(now, sci.ready_nodes_by_pool(app.db))
            x.add("shopping_estimated_idle_power_watts", "gauge", "ESTIMATED idle power of the ready nodes by pool (nodes x assumed idle watts). Not added to any functional unit.",
                  [({"pool": p}, w) for p, w in sorted(watts.items())])
            x.add("shopping_estimated_idle_energy_kwh_total", "counter", "ESTIMATED idle energy of the ready nodes by pool since this process started (kept separate from the units; use increase()).",
                  [({"pool": p}, v) for p, v in sorted(idle.kwh.items())])

        # ---- assistant (LLM gateway)
        x.add("shopping_router_decisions_total", "counter", "Assistant router decisions by route and mode.",
              [({"route": r[0] or "none", "mode": r[1] or "none"}, r[2]) for r in rows("SELECT route, mode, COUNT(*) FROM traces GROUP BY route, mode")])
        t = one("SELECT COALESCE(SUM(tokens_in+tokens_out),0), COALESCE(SUM(est_wh),0), COALESCE(SUM(est_gco2e),0), COALESCE(SUM(est_cost_eur),0), COALESCE(SUM(flagged),0) FROM traces")
        x.add("shopping_assistant_tokens_total", "counter", "Tokens used by the assistant.", [({}, t[0])])
        x.add("shopping_assistant_estimated_energy_wh_total", "counter", "ESTIMATED energy of assistant answers.", [({}, t[1])])
        x.add("shopping_assistant_estimated_emissions_gco2e_total", "counter", "ESTIMATED emissions of assistant answers.", [({}, t[2])])
        x.add("shopping_assistant_estimated_cost_eur_total", "counter", "ESTIMATED cost of assistant answers.", [({}, t[3])])
        x.histogram("shopping_assistant_estimated_gco2e_per_answer", "ESTIMATED gCO2e per assistant answer, MODEL component only (functional unit: one answer; tokens x Wh x intensity; 0 without a model). The API overhead is in shopping_assistant_estimated_gco2e_by_component_total and in the SCI histogram.",
                    ANSWER_GCO2E_BUCKETS, {(("mode", m),): v for m, v in sorted(answer_gco2e_values(app.db).items())})
        x.add("shopping_assistant_flagged_total", "counter", "Answers sent to the review queue.", [({}, t[4])])
        x.add("shopping_review_queue_pending", "gauge", "Review items without a decision.", [({}, one("SELECT COUNT(*) FROM review_queue WHERE decision IS NULL")[0])])
        x.add("shopping_assistant_by_model_total", "counter", "Assistant answers by model (shows the model exchange). model=\"local:stand-in\" is a stand-in (template, not a language model); real language models appear only with --with-ollama or an external model.",
              [({"model": r[0] or "none", "mode": r[1] or "none"}, r[2]) for r in rows("SELECT model, mode, COUNT(*) FROM traces GROUP BY model, mode")])
        b = one("SELECT tokens_used, large_used FROM token_budget WHERE day=?", now.date().isoformat())
        x.add("shopping_token_budget_used_today", "gauge", "Tokens used today (total, large model).", [({"kind": "total"}, b[0] if b else 0), ({"kind": "large"}, b[1] if b else 0)])

        # ---- data
        x.add("shopping_import_runs_total", "counter", "Price import runs by status.",
              [({"status": r[0]}, r[1]) for r in rows("SELECT status, COUNT(*) FROM import_runs GROUP BY status")])
        x.add("shopping_observations", "gauge", "Stored price observations.", [({}, one("SELECT COUNT(*) FROM observations")[0])])

        # ---- in-process counters of the components (reset on restart; use rate())
        proc = {}
        for k, v in app.metrics.items():
            name, _, labels = k.partition("{")
            proc.setdefault(name, []).append((dict(p.split("=", 1) for p in labels.rstrip("}").split(",")) if labels else {}, v))
        for name, samples in sorted(proc.items()):
            x.add(f"shopping_process_{name}", "counter", "In-process counter of this replica (resets on restart).", samples)
    if http is not None:
        x.lines += http.lines("shopping_http_request_duration_seconds")
    return x.text()
