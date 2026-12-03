"""End-to-end test of the web UI in a real browser (Playwright). Skipped when Playwright or its Chromium is not installed.

The application runs as a separate process with a SIMULATED, controllable energy signal; the test plays the main shopping
scenario and checks GREEN and RED mode. A second, browser-free test makes sure the page loads nothing from outside.
"""
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "src" / "shopping" / "web"
TOKEN = "demo-ops-token"


def test_pages_use_no_external_resources_and_no_framework():
    html, js, css = ((WEB / n).read_text(encoding="utf-8") for n in ("index.html", "app.js", "style.css"))
    for name, text in (("index.html", html), ("app.js", js), ("style.css", css)):
        urls = [u for u in re.findall(r"https?://[^\s\"'`)]+", text) if u != "http://www.w3.org/2000/svg"]
        assert urls == [], f"{name} refers to an external address: {urls}"
    assert "<script src=\"/app.js\">" in html and "<link rel=\"stylesheet\" href=\"/style.css\">" in html
    assert not re.search(r"@import|url\(", css)
    ops_html, ops_js = ((WEB / n).read_text(encoding="utf-8") for n in ("ops.html", "ops.js"))
    assert [u for u in re.findall(r"https?://[^\s\"'`)]+", ops_html + ops_js)] == [] and "<script>" not in ops_html and "style=\"" not in ops_html
    assert "style=\"" not in html            # the Content-Security-Policy forbids inline styles


@pytest.fixture(scope="module")
def server():
    sync_api = pytest.importorskip("playwright.sync_api")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), SHOPPING_FEED="controlled", SHOPPING_CLUSTER="fake",
               SHOPPING_INITIAL_POLICY='{"dwell_minutes": 0, "consecutive": 1}', SHOPPING_MODE_CACHE_SECONDS="1")
    proc = subprocess.Popen([sys.executable, "-m", "shopping", "--demo", "--port", str(port), "--interval", "3600"], env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"

    def call(method, path, body=None, ops=False):
        req = urllib.request.Request(base + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + TOKEN} if ops else {})})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read() or b"{}")

    for _ in range(60):
        try:
            call("GET", "/health/live"); break
        except Exception:
            time.sleep(0.5)
    else:
        proc.kill(); pytest.fail("the application did not start")

    def set_mode(mode):
        call("PUT", "/ops/simulation", {"GREEN": {"intensity": 180, "price": 0.10}, "RED": {"intensity": 520, "price": 0.35}}[mode], ops=True)
        for _ in range(20):
            call("POST", "/ops/step", None, ops=True)
            if call("GET", "/status")["mode"] == mode:
                return
            time.sleep(0.3)
        pytest.fail(f"mode {mode} was not reached")

    try:
        with sync_api.sync_playwright() as pw:
            try:
                browser = pw.chromium.launch()
            except Exception as exc:                       # the browser binary is not installed
                pytest.skip(f"Chromium is not available: {str(exc).splitlines()[0]}")
            yield base, browser, set_mode, call
            browser.close()
    finally:
        proc.terminate(); proc.wait(timeout=10)


def test_shopper_scenario_in_green_and_red(server):
    from playwright.sync_api import expect
    base, browser, set_mode, call = server
    set_mode("GREEN")
    ctx = browser.new_context(viewport={"width": 1100, "height": 800}, locale="en-GB")
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: errors.append("external request " + r.url) if not r.url.startswith(base) and not r.url.startswith("data:") else None)

    # 1. catalogue: search, brand, budget, sort; the energy banner is on the page
    page.goto(base + "/#/")
    page.wait_for_selector(".grid .card")
    assert page.locator(".grid .card").count() == 6
    assert "GREEN" in page.inner_text("#energy")
    page.select_option("#f-brand", "Gamma"); expect(page.locator(".grid .card")).to_have_count(2)
    page.fill("#f-max", "600"); page.press("#f-max", "Tab"); expect(page.locator(".grid .card")).to_have_count(1)
    assert "Gamma Student 14" in page.inner_text(".grid .card")
    assert "3 shops" in page.inner_text(".grid .card") and "ago" in page.inner_text(".grid .card")
    page.select_option("#f-brand", ""); page.fill("#f-max", ""); page.press("#f-max", "Tab"); expect(page.locator(".grid .card")).to_have_count(6)

    # 2. detail: offers, history chart with reference, forecast with model and age, recommendation
    page.goto(base + "/#/laptop/lap-001")
    page.wait_for_selector("svg.chart")
    assert page.locator("tbody tr").count() >= 3
    assert page.locator("svg.chart").count() == 2 and page.locator("svg.chart .ref").count() == 1
    text = page.inner_text("main")
    assert "BUY NOW" in text and "baseline" in text and "30-day reference" in text
    assert "Specifications" in text and "16 GB" in page.inner_text("#specs") and "512 GB" in page.inner_text("#specs") and "Wh" in page.inner_text("#specs")
    # price history ranges: week, month, half a year, year, since launch; simulated events are marked on the chart and listed
    expect(page.locator("button[data-range='30d']")).to_have_attribute("aria-pressed", "true")
    page.click("button[data-range='7d']"); expect(page.locator("button[data-range='7d']")).to_have_attribute("aria-pressed", "true")
    page.click("button[data-range='all']"); expect(page.locator("button[data-range='all']")).to_have_attribute("aria-pressed", "true")
    assert page.locator("svg.chart .evt").count() >= 1 and "SIMULATED" in page.inner_text("#hist-events") and "Data-centre build-out" in page.inner_text("#hist-events")
    assert page.locator("svg.chart .ref").count() == 0                          # the 30-day reference line belongs to the week and month views only
    page.click("button[data-range='6m']"); expect(page.locator("#hist-stats")).to_be_visible()
    page.click("button[data-range='30d']"); expect(page.locator("button[data-range='30d']")).to_have_attribute("aria-pressed", "true")
    assert page.locator("svg.chart .ref").count() == 1
    page.fill("#d-budget", "700"); page.press("#d-budget", "Tab")
    page.wait_for_selector("text=Alternatives within your budget")
    assert page.locator("text=Gamma Student 14").count() >= 1

    # 4. AI explanation: route, model and energy mode are shown
    page.click("button:has-text('Explain the recommendation')")
    page.wait_for_selector(".chat .a")
    chips = page.inner_text(".chat")
    assert "SMALL" in chips and "local:" in chips and "GREEN" in chips

    # 5. price watch: target price, in-app alert, mark as read
    page.fill("#d-target", "2000"); page.click("button:has-text('Save watch')")
    page.wait_for_selector("text=Watching: alert at")
    call("POST", "/ops/step", None, ops=True)
    page.goto(base + "/#/watches")
    page.wait_for_selector("text=reached")
    expect(page.locator("nav .count")).to_have_count(1)          # unread alerts are counted in the navigation
    page.click("button:has-text('Mark all as read')")
    page.wait_for_selector("td >> text=read")
    expect(page.locator("nav .count")).to_have_count(0)

    # 3. comparison of three laptops side by side
    page.goto(base + "/#/"); page.reload(); page.wait_for_selector(".grid .card")
    boxes = page.locator(".grid input[type=checkbox]")
    for i in range(3):
        boxes.nth(i).check()
    assert boxes.nth(3).is_disabled()                        # at most three
    page.click("a:has-text('Compare side by side')")
    page.wait_for_selector(".compare .col")
    assert page.locator(".compare .col").count() == 3
    cmp_text = page.inner_text(".compare")
    assert "RAM" in cmp_text and "SSD storage" in cmp_text and "Rating" in cmp_text and "Battery" in cmp_text and "Price per GB of RAM" in cmp_text
    assert page.locator(".compare dd.bestval").count() >= 3 and "best" in page.inner_text(".compare dd.bestval >> nth=0")     # best value per row is marked in words, not only by colour

    # 7. language switch and keyboard access
    page.click("#lang button[data-lang=sk]")
    assert page.get_attribute("html", "lang") == "sk" and "Porovnanie notebookov" in page.inner_text("main")
    page.click("#lang button[data-lang=en]")
    page.reload(); page.wait_for_selector(".compare .col, .grid .card, main h2")
    page.keyboard.press("Tab")                                 # the first stop of a keyboard user is the skip link
    assert page.evaluate("document.activeElement.id") == "skip"

    # RED: banner and template answer without a model
    set_mode("RED")
    page.goto(base + "/#/laptop/lap-003"); page.reload(); page.wait_for_selector("svg.chart")
    expect(page.locator("#energy")).to_contain_text("RED")
    assert "simplified to save energy" in page.inner_text("#energy")
    page.click("button:has-text('Explain the recommendation')")
    page.wait_for_selector(".chat .a")
    chat = page.inner_text(".chat")
    assert "TEMPLATE" in chat and "none (fixed template)" in chat and "RED" in chat

    # 7. responsive layout: no horizontal scrolling at 375 px
    mob = browser.new_context(viewport={"width": 375, "height": 740}, is_mobile=True)
    m = mob.new_page(); m.goto(base + "/#/laptop/lap-001"); m.wait_for_selector("svg.chart")
    assert m.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
    m.goto(base + "/#/"); m.wait_for_selector(".grid .card")
    assert m.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
    mob.close(); ctx.close()
    assert errors == []


def test_ops_page_token_form_presets_and_estimates(server):
    from playwright.sync_api import expect
    base, browser, set_mode, call = server
    page = browser.new_context(viewport={"width": 1400, "height": 900}, locale="en-GB").new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: errors.append("token in url " + r.url) if "token" in r.url.lower() or TOKEN in r.url else None)
    page.goto(base + "/ops.html")
    page.fill("#token", "wrong"); page.click("button:has-text('Sign in')")
    expect(page.locator("[role=alert]")).to_contain_text("Wrong operator token")
    page.fill("#token", TOKEN); page.click("button:has-text('Sign in')")
    expect(page.locator("#mode-badge")).to_be_visible()
    for mode, grams in (("RED", "520"), ("AMBER", "350"), ("GREEN", "120")):
        page.click(f"button.preset.{mode}")
        expect(page.locator("#c-int")).to_have_value(grams)
        for _ in range(20):
            call("POST", "/ops/step", None, ops=True)
            if call("GET", "/status")["mode"] == mode:
                break
            time.sleep(0.3)
        expect(page.locator("#mode-badge")).to_have_text(mode, timeout=10000)
    expect(page.locator("#target-pool")).to_have_text("standard", timeout=10000)
    expect(page.locator("main")).to_contain_text("ESTIMATE")
    page.click("#c-clear")
    expect(page.locator("#toast")).to_contain_text("Simulation cleared")
    page.click("button[data-event=datacenter-buildout]")                       # simulated market event: RAM-driven price rise
    expect(page.locator("#ev-result")).to_contain_text("SIMULATED event", timeout=10000)
    assert "SIMULATED" in page.inner_text("#ev-list")
    assert errors == []
