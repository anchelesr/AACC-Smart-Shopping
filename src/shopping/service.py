"""Shopping service: the read side of the shopper API (products, insights, compare, assistant payload) and the
application wiring (`Application`) with one `step()` that runs the control loop once."""
from __future__ import annotations

import os
import socket
import statistics
import threading
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from typing import Callable, Optional

from events.bus import EventBus, InMemoryBus
from events.consumer import Metrics, ProcessedStore, drain
from events.model import TOPIC_MODE, TOPIC_PRICE

from .advice import Constraints, advise
from .catalog import current_offers, find_alternatives, lowest_offer
from .core import ModeReader
from .db import open_database
from .sci import IdleBaseline
from .energy import CarbonMonitor, ControlledFeed, EnergyFeed, SimulatedFeed, age_minutes, iso
from .forecast import FORECAST_MAX_AGE, ForecastWorker, ModelEvaluator, ModelRegistry, daily_series, evidence_for, forecast_for
from .importer import ImportService
from .market import DEFAULT_FEEDS, NOTICE, MarketScanner, current_signals, load_topics
from .metrics import Histogram
from .llm.gateway import LlmGateway
from .llm.providers import LlmProvider, ModelByMode, OpenAICompatibleProvider, StandInLocalModel
from .placement import Cluster, FakeCluster, KubectlCluster, KubernetesApiCluster, Node, PlacementController
from .policy import Policy, PolicyEngine, PolicyStore
from .scheduler import Scheduler
from .specs import HORIZONS, PRESETS, affected, insert_event, load_events, load_specs, outlook_factors, peak_effect, shape
from .watch import WatchService


class NotFound(LookupError):
    pass


class ShoppingService:
    def __init__(self, db, clock: Callable[[], datetime]) -> None:
        self.db, self.clock = db, clock

    def _product(self, laptop_id: str) -> dict:
        row = self.db.execute("SELECT laptop_id, brand, model FROM products WHERE laptop_id=?", (laptop_id,)).fetchone()
        if row is None:
            raise NotFound("unknown laptop")
        return {"id": row[0], "brand": row[1], "model": row[2]}

    def list_products(self, q: str = "", sort: str = "price", min_price: Optional[float] = None, max_price: Optional[float] = None) -> list[dict]:
        out = []
        for lid, brand, model in self.db.execute("SELECT laptop_id, brand, model FROM products ORDER BY laptop_id"):
            if q and q.lower() not in f"{lid} {brand} {model}".lower():
                continue
            offers = current_offers(self.db, lid)
            best = offers[0] if offers else None
            if best is not None and ((min_price is not None and best["price"] < min_price) or (max_price is not None and best["price"] > max_price)):
                continue
            if best is None and (min_price is not None or max_price is not None):
                continue
            out.append({"id": lid, "brand": brand, "model": model, "best_offer": best, "retailers": len(offers), "specs": load_specs(self.db, lid)})
        keys = {"price": lambda p: (p["best_offer"] is None, p["best_offer"]["price"] if p["best_offer"] else 0, p["id"]),
                "price_desc": lambda p: (p["best_offer"] is None, -(p["best_offer"]["price"] if p["best_offer"] else 0), p["id"]),
                "name": lambda p: ((p["brand"] or ""), (p["model"] or ""), p["id"])}
        if sort not in keys:
            raise ValueError("sort must be price, price_desc or name")
        return sorted(out, key=keys[sort])

    def insights(self, laptop_id: str, budget: Optional[float] = None, brands: tuple = ()) -> dict:
        prod = self._product(laptop_id)
        now = self.clock()
        constraints = Constraints(budget, tuple(brands))
        offers = current_offers(self.db, laptop_id)
        best = offers[0] if offers else None
        if best:
            age = now - datetime.fromisoformat(best["observed_at"]).replace(tzinfo=datetime.fromisoformat(best["observed_at"]).tzinfo or timezone.utc)
            best = {**best, "currency": "EUR", "freshness": "FRESH" if age <= FORECAST_MAX_AGE else "STALE"}
        series = daily_series(self.db, laptop_id, now)
        ev = evidence_for(self.db, laptop_id, now)
        fc, fc_detail = forecast_for(self.db, laptop_id, now)
        adv = advise(ev, fc, constraints)
        ref = statistics.median(p for _, p in series) if len(series) >= 1 else None
        rec = {"action": adv.action, "reasons": list(adv.reasons), "caveats": list(adv.caveats)}
        if budget is not None or brands:
            rec["within_budget"] = adv.within_budget
            rec["alternatives"] = find_alternatives(self.db, constraints, laptop_id) if adv.needs_alternatives else []
        return {"product": prod, "specs": load_specs(self.db, laptop_id),
                "present": {"best_offer": best, "offers": offers},
                "past": {"reference_30d": ref, "reference_method": "median_of_daily_lowest_valid_offer", "observation_days": len(series),
                         "sufficient": ev.sufficient, "discount_delta_pct": None if ev.delta is None else round(ev.delta * 100, 2),
                         "history": [{"date": d.isoformat(), "price": p} for d, p in series]},
                "future": fc_detail, "recommendation": rec, "market": {"signals": current_signals(self.db, now), "notice": NOTICE}, "generated_at": iso(now)}

    def compare(self, ids: list[str]) -> list[dict]:
        if not 2 <= len(ids) <= 6:
            raise ValueError("compare needs two to six laptop ids")
        rows = []
        for lid in ids:
            ins = self.insights(lid)
            rows.append({"product": ins["product"], "specs": ins["specs"], "best_offer": ins["present"]["best_offer"], "retailers": len(ins["present"]["offers"]),
                         "reference_30d": ins["past"]["reference_30d"], "discount_delta_pct": ins["past"]["discount_delta_pct"],
                         "action": ins["recommendation"]["action"], "forecast_status": ins["future"]["status"]})
        return rows

    HISTORY_RANGES = {"7d": 7, "30d": 30, "6m": 182, "1y": 365, "all": None}

    def history(self, laptop_id: str, rng: str = "30d") -> dict:
        """Daily lowest offer over a range (7 days, 30 days, 6 months, 1 year, or since the model's launch) with the simulated events in it."""
        if rng not in self.HISTORY_RANGES:
            raise ValueError("range must be one of " + ", ".join(self.HISTORY_RANGES))
        self._product(laptop_id)
        now = self.clock()
        specs = load_specs(self.db, laptop_id)
        days = self.HISTORY_RANGES[rng]
        start = (now - timedelta(days=days)).date() if days else None
        if start is None and specs and specs["launch_date"]:
            start = datetime.fromisoformat(specs["launch_date"]).date()
        lower = start.isoformat() if start else ""
        last: dict = {}                                    # per day and shop the last observation of the day, then the lowest shop
        for observed_at, retailer, price in self.db.execute("SELECT observed_at, retailer, price FROM observations WHERE laptop_id=? AND observed_at >= ? "
                                                            "ORDER BY observed_at", (laptop_id, lower)):
            last[(observed_at[:10], retailer)] = float(price)
        daily: dict = {}
        for (day, _), price in last.items():
            daily[day] = min(price, daily.get(day, price))
        points = [{"date": d, "price": round(daily[d], 2)} for d in sorted(daily)]
        events = []
        if points:
            first, last = points[0]["date"], points[-1]["date"]
            for ev in load_events(self.db):
                end = (datetime.fromisoformat(ev["starts_on"]).date() + timedelta(days=ev["ramp_days"] + ev["hold_days"] + ev["decay_days"])).isoformat()
                if ev["starts_on"] <= last and end >= first and affected(ev, specs):
                    events.append(self._event_view(ev, specs))
        stats = None
        if points:
            prices = [p["price"] for p in points]
            stats = {"first": prices[0], "last": prices[-1], "min": min(prices), "max": max(prices),
                     "change_pct": round((prices[-1] / prices[0] - 1) * 100, 2) if prices[0] else None, "days": len(points)}
        return {"laptop_id": laptop_id, "range": rng, "from": points[0]["date"] if points else None, "to": points[-1]["date"] if points else None,
                "launch_date": specs["launch_date"] if specs else None, "points": points, "stats": stats, "events": events,
                "synthetic": True, "notice": "Prices and events in this demonstration are synthetic; the events are simulated scenarios."}

    @staticmethod
    def _event_view(ev: dict, specs: Optional[dict]) -> dict:
        return {"id": ev["id"], "code": ev["code"], "title_en": ev["title_en"], "title_sk": ev["title_sk"], "desc_en": ev["desc_en"], "desc_sk": ev["desc_sk"],
                "starts_on": ev["starts_on"], "ramp_days": ev["ramp_days"], "hold_days": ev["hold_days"], "decay_days": ev["decay_days"], "driver": ev["driver"],
                "brand": ev["brand"], "effect_pct": round(peak_effect(ev, specs) * 100, 2), "source": ev["source"], "simulated": True}

    def price_events(self) -> list[dict]:
        keys = ("id", "code", "title_en", "title_sk", "desc_en", "desc_sk", "starts_on", "ramp_days", "hold_days", "decay_days", "residual", "initial", "driver",
                "effect_pct", "effect_per_unit", "others_pct", "brand", "min_ram_gb", "source")
        return [{**{k: ev[k] for k in keys}, "simulated": True} for ev in load_events(self.db)]

    def outlook(self, laptop_id: str) -> dict:
        """SIMULATED outlook: how the events already in progress are expected to move this laptop's price in a week, a month and half a year.
        A scenario computed from the event timelines, not the forecast model."""
        self._product(laptop_id)
        now = self.clock()
        specs = load_specs(self.db, laptop_id)
        offers = current_offers(self.db, laptop_id)
        price = offers[0]["price"] if offers else None
        events = [e for e in load_events(self.db) if affected(e, specs)]
        factors = outlook_factors(events, specs, now.date())
        steps = [{"key": key, "days": days, "factor": round(factors[key], 4), "change_pct": round((factors[key] - 1) * 100, 2),
                  "price": None if price is None else round(price * factors[key], 2)} for days, key in HORIZONS]
        moving = []
        for e in events:
            f = outlook_factors([e], specs, now.date())
            if any(abs(v - 1) >= 0.001 for v in f.values()):
                moving.append({k: v for k, v in self._event_view(e, specs).items() if k in ("code", "title_en", "title_sk", "desc_en", "desc_sk", "starts_on", "effect_pct", "source")})
        return {"laptop_id": laptop_id, "price_now": price, "horizons": steps, "events": moving, "active": bool(moving), "simulated": True,
                "notice": "A simulated scenario based on the events listed, not a forecast of real prices."}

    @classmethod
    def event_presets(cls) -> list[dict]:
        keys = ("title_en", "title_sk", "desc_en", "desc_sk", "needs_brand")
        return [{"code": code, **{k: p.get(k, False) for k in keys}} for code, p in PRESETS.items()]

    def assistant_payload(self, laptop_id: str, budget: Optional[float] = None, brands: tuple = ()) -> dict:
        ins = self.insights(laptop_id, budget, brands)
        rec, fut = ins["recommendation"], ins["future"]
        best = ins["present"]["best_offer"]
        return {"laptop": ins["product"], "action": rec["action"], "reasons": rec["reasons"], "caveats": rec["caveats"],
                "best_offer": None if best is None else {"retailer": best["retailer"], "price": best["price"], "observed_at": best["observed_at"]},
                "reference_30d": ins["past"]["reference_30d"], "delta_pct": ins["past"]["discount_delta_pct"],
                "forecast": {"status": fut["status"], "change_pct": None if fut.get("change") is None else round(fut["change"] * 100, 2)},
                "budget": budget, "within_budget": rec.get("within_budget"),
                "alternatives": [{"id": a["laptop_id"], "model": a["model"], "price": a["price"]} for a in rec.get("alternatives", [])]}


class Application:
    """Composition root: every component of docs/architecture.md that is implemented, wired together."""

    def __init__(self, db_url: str = "sqlite://:memory:", bus: Optional[EventBus] = None, clock: Optional[Callable[[], datetime]] = None,
                 feed: Optional[EnergyFeed] = None, cluster: Optional[Cluster] = None, small: Optional[LlmProvider] = None,
                 large: Optional[LlmProvider] = None, ops_token: Optional[str] = None, feed_kind: str = "simulated",
                 initial_policy: Optional[Policy] = None, mode_cache_seconds: float = 60.0, market: Optional[MarketScanner] = None) -> None:
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.lock = threading.RLock()
        self.db = open_database(db_url)
        self.bus = bus or InMemoryBus()
        self.metrics, self.store = Metrics(), ProcessedStore()
        self.ops_token = ops_token
        self.http = Histogram()
        self.mode_reader = ModeReader(self.db, pull_seconds=mode_cache_seconds)
        if feed is None:
            feed = ControlledFeed(self.db) if feed_kind == "controlled" else SimulatedFeed()
        self.idle = IdleBaseline()                       # estimated idle energy per pool, integrated at every scrape (sci.py)
        self.simulation = feed if isinstance(feed, ControlledFeed) else None     # operator-controlled signal (demonstration)
        self.monitor = CarbonMonitor(self.db, feed, self.metrics, self.clock)
        self.policy_store = PolicyStore(self.db, self.clock, initial_policy)
        self.policy_store.current()                                        # seeds version 1
        self.policy = PolicyEngine(self.db, self.bus, self.metrics, self.monitor, self.policy_store, self.clock)
        self.registry = ModelRegistry(self.db)
        self.worker = ForecastWorker(self.db, self.registry)
        self.evaluator = ModelEvaluator(self.db, self.registry)
        self.market = market or self._default_market()
        self.scheduler = Scheduler(self.db, self.worker, self.evaluator, lambda: self.policy_store.current()[1], self.mode_reader,
                                   self.monitor.latest, self.metrics, self.clock,
                                   assumed_duration_s=float(os.environ["SHOPPING_JOB_ASSUMED_SECONDS"]) if os.environ.get("SHOPPING_JOB_ASSUMED_SECONDS") else None,
                                   market=self.market, **({"market_interval": timedelta(hours=float(os.environ["SHOPPING_MARKET_INTERVAL_HOURS"]))}
                                                          if os.environ.get("SHOPPING_MARKET_INTERVAL_HOURS") else {}))
        self.cluster = cluster or self._default_cluster()
        self.placement = PlacementController(self.db, self.cluster, lambda: self.policy_store.current()[1], self.metrics, self.clock)
        self.imports = ImportService(self.db, self.bus, self.metrics, self.mode_reader, self.clock)
        self.watch = WatchService(self.db, self.metrics)
        self.service = ShoppingService(self.db, self.clock)
        self.gateway = LlmGateway(self.db, small or self._default_small(self.mode_reader), large or self._default_large(), self.mode_reader, self.monitor.latest, self.metrics, clock=self.clock)
        self._price_c = self.bus.subscribe(TOPIC_PRICE, "job-scheduler")
        self._mode_c = self.bus.subscribe(TOPIC_MODE, "app-mode-cache")

    def _default_market(self) -> Optional[MarketScanner]:
        """Off unless SHOPPING_MARKET_SCAN=on (the scan needs outbound https). Feeds: SHOPPING_NEWS_FEEDS (comma separated) or the defaults."""
        if os.environ.get("SHOPPING_MARKET_SCAN", "off").lower() != "on":
            return None
        feeds = [f.strip() for f in os.environ.get("SHOPPING_NEWS_FEEDS", "").split(",") if f.strip()] or list(DEFAULT_FEEDS)
        return MarketScanner(self.db, feeds, load_topics(os.environ.get("SHOPPING_MARKET_TOPICS_FILE")))

    @staticmethod
    def _default_cluster() -> Cluster:
        kind = os.environ.get("SHOPPING_CLUSTER", "fake")                  # fake | incluster | kubectl
        if kind == "incluster":
            return KubernetesApiCluster(base_url=os.environ.get("SHOPPING_K8S_API_URL"))
        if kind == "kubectl":
            return KubectlCluster()
        return FakeCluster([Node("standard-1", "standard"), Node("eco-1", "eco")])

    @staticmethod
    def _default_small(mode_reader=None) -> LlmProvider:
        url = os.environ.get("SHOPPING_LOCAL_MODEL_URL")                   # e.g. http://ollama:11434/v1 (Ollama) or a llama.cpp server
        if not url:
            return StandInLocalModel()
        green = OpenAICompatibleProvider(url, os.environ.get("SHOPPING_LOCAL_MODEL", "local"), "local", json_mode=True,
                                         timeout=float(os.environ.get("SHOPPING_LOCAL_MODEL_TIMEOUT", "60")))
        amber_name = os.environ.get("SHOPPING_LOCAL_MODEL_AMBER")           # dynamic model exchange: a smaller model in AMBER
        if amber_name and mode_reader is not None:
            amber = OpenAICompatibleProvider(url, amber_name, "local", json_mode=True, timeout=green.timeout)
            return ModelByMode({"GREEN": green, "AMBER": amber}, mode_reader)
        return green

    @staticmethod
    def _default_large() -> Optional[LlmProvider]:
        url, key = os.environ.get("SHOPPING_LARGE_MODEL_URL"), os.environ.get("SHOPPING_LARGE_MODEL_KEY")
        return OpenAICompatibleProvider(url, os.environ.get("SHOPPING_LARGE_MODEL", "large"), "external", key) if url else None

    def simulate_price_event(self, body: dict, actor: str = "operator") -> dict:
        """What-if: an operator-triggered SIMULATED market event that starts today. Part of its effect (`initial`) is imported at once as one new
        synthetic price per laptop and shop, through the normal importer, so history, recommendation, forecast jobs and price watches react.
        The rest of the effect comes over the following weeks and months and is shown by `outlook`."""
        code = str(body.get("code", "")).strip()
        preset = PRESETS.get(code)
        if preset is None:
            raise ValueError("code must be one of " + ", ".join(PRESETS))
        strength = float(body.get("strength", 1.0)) if body.get("strength") is not None else 1.0
        if not 0 < strength <= 5:
            raise ValueError("strength must be above 0 and at most 5")
        brands = [r[0] for r in self.db.execute("SELECT DISTINCT brand FROM products WHERE brand IS NOT NULL ORDER BY brand")]
        brand = str(body.get("brand") or "").strip() or None
        if preset.get("needs_brand") and brand not in brands:
            raise ValueError("brand must be one of " + ", ".join(brands))
        now = self.clock()
        ev = {**preset, "code": code, "brand": brand if preset.get("needs_brand") else None, "starts_on": now.date().isoformat(),
              "effect_pct": preset["effect_pct"] * strength, "effect_per_unit": preset["effect_per_unit"] * strength, "others_pct": preset["others_pct"] * strength}
        lines, touched, projection = ["laptop_id,brand,model,retailer,observed_at,price,currency"], [], []
        with self.lock:
            for lid, lbrand, model in self.db.execute("SELECT laptop_id, brand, model FROM products ORDER BY laptop_id").fetchall():
                specs = load_specs(self.db, lid)
                peak = peak_effect(ev, specs)
                if not peak:
                    continue
                if not -0.5 <= peak <= 1.0:
                    raise ValueError("the effect on one laptop would be outside -50 % .. +100 %")
                eff = peak * shape(ev, 0)
                projection.append({"laptop_id": lid, "name": f"{lbrand} {model}", "peak_pct": round(peak * 100, 2), "now_pct": round(eff * 100, 2) or 0.0,
                                   **{key + "_pct": round(peak * shape(ev, days) * 100, 2) or 0.0 for days, key in HORIZONS}})
                for o in current_offers(self.db, lid):
                    lines.append(f"{lid},{lbrand or ''},{model or ''},{o['retailer']},{iso(now)},{o['price'] * (1 + eff):.2f},EUR")
                    touched.append({"laptop_id": lid, "retailer": o["retailer"], "old": o["price"], "new": round(o["price"] * (1 + eff), 2), "effect_pct": round(eff * 100, 2)})
            if not touched:
                raise ValueError("the event affects no laptop (no specifications or no offers)")
            report = self.imports.run("\n".join(lines) + "\n", "csv", f"what-if:{code}:{iso(now)}")
            with self.db:
                insert_event(self.db, ev, ev["starts_on"], "operator", now)
                self.db.execute("INSERT INTO ops_audit (at, actor, action, detail) VALUES (?, ?, ?, ?)", (iso(now), actor, "price-event", f"{code} strength={strength} brand={ev['brand']}"))
        return {"event": code, "title_en": preset["title_en"], "title_sk": preset["title_sk"], "desc_en": preset["desc_en"], "desc_sk": preset["desc_sk"], "brand": ev["brand"],
                "simulated": True, "imported": {k: report.get(k) for k in ("status", "inserted", "rejected")}, "changes": touched, "projection": projection}

    def step_control(self) -> dict:
        """Sense -> decide -> place. Run by the controller role (one replica)."""
        with self.lock:
            sample = self.monitor.collect()
            decision = self.policy.evaluate()
            if decision["changed"]:
                self.mode_reader.on_mode_changed(None)
            drain(self._mode_c, "app-mode-cache", self.mode_reader.on_mode_changed, self.store, self.bus, self.metrics)
            placement = self.placement.reconcile()
            self._report_nodes()
            self._heartbeat()
            return {"sample": sample, "decision": decision, "placement": placement}

    def step_work(self) -> dict:
        """Price events -> jobs -> run due jobs -> watches. Run by the worker role (replicas may differ in node pool)."""
        with self.lock:
            drain(self._price_c, "job-scheduler", self.scheduler.on_price_changed, self.store, self.bus, self.metrics)
            reconciled = self.scheduler.reconcile()
            jobs = self.scheduler.tick()
            watches = self.watch.run_check(self.clock())
            self._heartbeat()
            return {"reconciled": reconciled, "jobs": jobs, "watches": watches}

    # ---- where the processes run (shown on the operator page; never influences a decision)
    def _heartbeat(self) -> None:
        """Remember which pod runs this role on which node. The pod reports its own NODE_NAME and POD_NAME (downward API), so no
        permission to read pods is needed; the operator page reads the rows from the database."""
        try:
            pod = os.environ.get("POD_NAME") or socket.gethostname()
            now = iso(self.clock())
            with self.db:
                self.db.execute("DELETE FROM process_heartbeats WHERE pod=? OR seen_at < ?", (pod, iso(self.clock() - timedelta(days=1))))
                self.db.execute("INSERT INTO process_heartbeats (pod, role, node, seen_at) VALUES (?, ?, ?, ?)",
                                (pod, os.environ.get("SHOPPING_ROLE", "all"), os.environ.get("NODE_NAME", "unknown"), now))
        except Exception:                                                 # reporting must never break a control step
            pass

    def _report_nodes(self) -> None:
        """The controller already lists the nodes to set the taint; remember node, pool and taint state for the operator page."""
        try:
            nodes = self.placement.cluster.nodes()
            now = iso(self.clock())
            with self.db:
                self.db.execute("DELETE FROM cluster_nodes")
                for n in nodes:
                    self.db.execute("INSERT INTO cluster_nodes (node, pool, ready, blocked, seen_at) VALUES (?, ?, ?, ?, ?)",
                                    (n.name, n.pool, 1 if n.ready else 0, 1 if n.blocked else 0, now))
        except Exception:
            pass

    def runtime(self) -> dict:
        """Which pod runs the worker and the controller, on which node and pool (from the heartbeats), and the node pools."""
        now = self.clock()
        fresh_s = max(15.0, 3 * float(os.environ.get("SHOPPING_INTERVAL", "30")))
        with self.lock:
            pools = {r[0]: r[1] for r in self.db.execute("SELECT node, pool FROM cluster_nodes")}
            nodes = [{"node": r[0], "pool": r[1], "ready": bool(r[2]), "blocked": bool(r[3]), "seen_at": r[4]}
                     for r in self.db.execute("SELECT node, pool, ready, blocked, seen_at FROM cluster_nodes ORDER BY node")]
            beats = self.db.execute("SELECT pod, role, node, seen_at FROM process_heartbeats ORDER BY seen_at DESC").fetchall()
            target = self.db.execute("SELECT placement_target FROM operating_mode_state WHERE id=1").fetchone()[0]
        out = {"worker": [], "controller": []}
        for pod, role, node, seen in beats:
            age = max(0.0, (now - datetime.fromisoformat(seen)).total_seconds())
            row = {"pod": pod, "role": role, "node": node, "pool": pools.get(node), "seen_at": seen, "age_s": round(age, 1), "running": age <= fresh_s}
            for kind, roles in (("worker", ("worker", "all")), ("controller", ("controller", "all"))):
                if role in roles:
                    out[kind].append(row)
        return {**out, "nodes": nodes, "target_pool": target, "fresh_within_s": fresh_s, "generated_at": iso(now)}

    def carbon(self) -> dict:
        """Router decisions by mode and the ESTIMATED emissions, SCI and electricity cost per assistant answer and per forecast job
        (see docs/carbon-adaptation.md, sections SCI and trade-offs)."""
        from . import sci
        from .metrics import answer_gco2e_values, job_gco2e_values
        with self.lock:
            router = [{"mode": r[0] or "none", "route": r[1] or "none", "count": r[2]} for r in
                      self.db.execute("SELECT mode, route, COUNT(*) FROM traces GROUP BY mode, route ORDER BY mode, route")]
            models = [{"model": r[0] or "none", "count": r[1]} for r in self.db.execute("SELECT model, COUNT(*) FROM traces GROUP BY model ORDER BY model")]
            answers, jobs = answer_gco2e_values(self.db), job_gco2e_values(self.db)
            kwh = self.db.execute("SELECT COALESCE(SUM(kwh),0) FROM job_log WHERE decision='run'").fetchone()[0]
            cfg = sci.SciConfig.from_env()
            job_units, answer_units = sci.job_units(self.db, cfg), sci.answer_units(self.db, cfg)
            idle_w = self.idle.update(self.clock(), sci.ready_nodes_by_pool(self.db))
            idle_kwh = dict(self.idle.kwh)
        def summary(vals):
            return {"n": len(vals), "total_gco2e": sum(vals), "average_gco2e": (sum(vals) / len(vals)) if vals else None}
        answers_by_mode = {m: summary(v) for m, v in sorted(answers.items())}
        for m, units in answer_units.items():
            answers_by_mode.setdefault(m, summary([]))
            answers_by_mode[m].update({k: v for k, v in sci.summarize(units).items() if k not in ("n", "total_gco2e", "average_gco2e")})
        jobs_summary = {**summary(jobs), "total_kwh": kwh, **{k: v for k, v in sci.summarize(job_units).items() if k not in ("n", "total_gco2e", "average_gco2e")}}
        return {"label": "ESTIMATE", "router": router, "models": models, "answers_by_mode": answers_by_mode, "jobs": jobs_summary,
                "sci": {"formula": "SCI = (E x I + M) per R; R = one answer or one forecast job", **cfg.describe()},
                "idle": {"label": "ESTIMATE", "power_w_by_pool": idle_w, "energy_kwh_since_start_by_pool": idle_kwh,
                         "note": "Idle baseline of the ready nodes; reported separately and not added to the units."},
                "notice": "ESTIMATE: configured energy factors times the simulated or measured carbon intensity, and the simulated electricity price; not a measurement."}

    def step(self) -> dict:
        """One pass of the whole control loop (single-process mode and `POST /ops/step`)."""
        return {**self.step_control(), **self.step_work()}

    def health(self) -> dict:
        try:
            with self.lock:
                self.db.execute("SELECT 1").fetchone()
            return {"status": "ready"}
        except Exception as exc:
            return {"status": "not ready", "error": type(exc).__name__}

    def prometheus(self) -> str:
        from .metrics import render
        return render(self, self.http)
