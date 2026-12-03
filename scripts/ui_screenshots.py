"""Screenshots of every screen of the web UI in GREEN and RED mode (Playwright, headless Chromium).

Starts the application itself (`python -m shopping --demo` with a controllable SIMULATED energy signal and dwell 0), sets the
signal with PUT /ops/simulation (demo operator token), waits until /status shows the wanted mode and photographs the
screens. Nothing is drawn by hand: the pictures are what the browser renders.

    python scripts/ui_screenshots.py [output-directory]      (default docs/evidence/ui)
"""
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "evidence" / "ui"
PORT = int(os.environ.get("UI_PORT", "18901"))
BASE = f"http://127.0.0.1:{PORT}"
TOKEN = "demo-ops-token"
SIGNALS = {"GREEN": {"intensity": 180, "price": 0.10}, "RED": {"intensity": 520, "price": 0.35}}


def call(method, path, body=None, ops=False):
    req = urllib.request.Request(BASE + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + TOKEN} if ops else {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or b"{}")


def start_app():
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), SHOPPING_FEED="controlled", SHOPPING_CLUSTER="fake",
               SHOPPING_INITIAL_POLICY='{"dwell_minutes": 0, "consecutive": 1}', SHOPPING_MODE_CACHE_SECONDS="1")
    proc = subprocess.Popen([sys.executable, "-m", "shopping", "--demo", "--port", str(PORT), "--interval", "3600"], env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try:
            call("GET", "/health/live"); return proc
        except Exception:
            time.sleep(0.5)
    proc.kill(); raise SystemExit("the application did not start")


def set_mode(mode):
    call("PUT", "/ops/simulation", SIGNALS[mode], ops=True)
    for _ in range(20):
        call("POST", "/ops/step", None, ops=True)
        if call("GET", "/status")["mode"] == mode:
            return
        time.sleep(0.5)
    raise SystemExit(f"mode {mode} was not reached")


def shoot(page, name, full=True):
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(250)
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=full)
    print("saved", name)


def main():
    from playwright.sync_api import sync_playwright
    OUT.mkdir(parents=True, exist_ok=True)
    proc = start_app()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            for mode in ("GREEN", "RED"):
                set_mode(mode)
                m = mode.lower()
                ctx = browser.new_context(viewport={"width": 1100, "height": 800}, locale="en-GB", device_scale_factor=1)
                page = ctx.new_page(); page.goto(BASE + "/#/")
                page.wait_for_selector(".grid .card"); shoot(page, f"{m}-1-catalog")
                page.select_option("#f-brand", "Acme"); page.fill("#f-max", "1300"); page.select_option("#f-sort", "price_desc"); page.wait_for_timeout(500)
                shoot(page, f"{m}-1b-catalog-filtered")
                page.goto(BASE + "/#/laptop/lap-001"); page.wait_for_selector(".chart"); page.fill("#d-budget", "700"); page.press("#d-budget", "Tab"); page.wait_for_timeout(600)
                shoot(page, f"{m}-2-detail-budget")
                page.click("button:has-text('Explain the recommendation')"); page.wait_for_selector(".chat .a"); shoot(page, f"{m}-4-ai-explanation")
                page.goto(BASE + "/#/laptop/lap-001"); page.fill("#d-target", "2000"); page.click("text=Save watch"); page.wait_for_timeout(500)
                call("POST", "/ops/step", None, ops=True)
                page.goto(BASE + "/#/watches"); page.wait_for_selector("text=Alerts"); page.wait_for_timeout(500); shoot(page, f"{m}-5-watch-alert-new")
                if page.locator("text=Mark all as read").count():
                    page.click("text=Mark all as read"); page.wait_for_timeout(600)
                shoot(page, f"{m}-5b-watch-alert-read")
                page.goto(BASE + "/#/"); page.reload(); page.wait_for_selector(".grid .card")
                boxes = page.locator(".grid input[type=checkbox]")
                for i in range(3):
                    boxes.nth(i).check()
                page.click("text=Compare side by side"); page.wait_for_selector(".compare .col"); shoot(page, f"{m}-3-compare")
                ctx.close()
                if True:
                    mob = browser.new_context(viewport={"width": 375, "height": 740}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="sk-SK")
                    p = mob.new_page(); p.goto(BASE + "/#/"); p.wait_for_selector(".grid .card"); shoot(p, f"{m}-m375-catalog-sk")
                    p.goto(BASE + "/#/laptop/lap-001"); p.wait_for_selector(".chart"); shoot(p, f"{m}-m375-detail-sk")
                    p.click("button:has-text('Vysvetliť odporúčanie')"); p.wait_for_selector(".chat .a"); shoot(p, f"{m}-m375-ai-sk")
                    overflow = p.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                    print(f"{m} 375 px horizontal overflow: {overflow}px")
                    mob.close()
            browser.close()
    finally:
        proc.terminate()


if __name__ == "__main__":
    main()
