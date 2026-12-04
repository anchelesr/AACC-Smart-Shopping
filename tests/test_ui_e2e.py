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
    assert page.locator(".grid .card").count() == 18
    assert "GREEN" in page.inner_text("#energy")
    page.select_option("#f-brand", "Gamma"); expect(page.locator(".grid .card")).to_have_count(4)
    page.fill("#f-max", "600"); page.press("#f-max", "Tab"); expect(page.locator(".grid .card")).to_have_count(2)
    assert "Gamma Student 14" in page.inner_text(".grid") and "Gamma Lite 13" in page.inner_text(".grid")
    assert "3 shops" in page.inner_text(".grid .card") and "ago" in page.inner_text(".grid .card")
    page.select_option("#f-brand", ""); page.fill("#f-max", ""); page.press("#f-max", "Tab"); expect(page.locator(".grid .card")).to_have_count(18)

    # 1b. filters on specifications (ranges and minimums), combined with the others; reset restores the full list
    page.click("#adv-sum")
    page.select_option("#a-ram", "32"); expect(page.locator(".grid .card")).to_have_count(7)         # "at least": 32 and 64 GB
    page.select_option("#a-ssd", "2048"); expect(page.locator(".grid .card")).to_have_count(3)
    page.select_option("#a-ssd", ""); page.select_option("#a-ram", "")
    page.select_option("#a-usbMin", "5"); expect(page.locator(".grid .card")).to_have_count(3)
    assert "Beta Creator 15" in page.inner_text(".grid") and "5 USB" in page.inner_text(".grid") and "active" in page.inner_text("#adv-sum")
    page.select_option("#a-usbMin", ""); page.select_option("#a-gpu", "dedicated"); expect(page.locator(".grid .card")).to_have_count(6)
    page.fill("#a-wMax", "2"); page.press("#a-wMax", "Tab"); expect(page.locator(".grid .card")).to_have_count(1)         # dedicated graphics and up to 2 kg: Acme ProBook 16
    page.fill("#a-priceMin", "1700"); page.press("#a-priceMin", "Tab"); expect(page.locator(".grid .card")).to_have_count(0)
    page.click("#adv-reset"); expect(page.locator(".grid .card")).to_have_count(18)
    page.select_option("#f-sort", "ram"); expect(page.locator(".grid .card h2 >> nth=0")).to_contain_text("Beta Creator 15")
    page.select_option("#f-sort", "price"); expect(page.locator(".grid .card")).to_have_count(18)

    # 2. detail: offers, history chart with reference, forecast with model and age, recommendation
    page.goto(base + "/#/laptop/lap-001")
    page.wait_for_selector("svg.chart")
    assert page.locator("tbody tr").count() >= 3
    expect(page.locator("svg.chart")).to_have_count(2)   # history and forecast load separately
    assert page.locator("svg.chart .ref").count() == 1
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
    assert "local:stand-in: stand-in (template, not a language model)" in chips          # the stand-in is never presented as a language model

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

    # 3. comparison: up to six laptops, price/shop/rating/advice in the cards, specifications in a table with a filter
    page.goto(base + "/#/"); page.reload(); page.wait_for_selector(".grid .card")
    pick = lambda i: page.locator(f".grid input[data-id='lap-00{i}']").check()
    for i in (1, 2, 3):
        pick(i)
    page.click("a:has-text('Compare side by side')")
    page.wait_for_selector(".compare .col")
    assert page.locator(".compare .col").count() == 3
    cards_text = page.inner_text(".compare")
    assert "Rating" in cards_text and "Price per GB of RAM" in cards_text and "Best offer" in cards_text and "RAM" not in cards_text.replace("Price per GB of RAM", "")   # specifications are not in the cards
    assert page.locator(".compare dd.bestval").count() >= 2 and "best" in page.inner_text(".compare dd.bestval >> nth=0")     # best value is marked in words, not only by colour
    assert page.locator("#spec-table thead th").count() == 4 and page.locator("#spec-table tbody tr").count() == 15
    tbl = page.inner_text("#spec-table")
    assert "RAM" in tbl and "SSD storage" in tbl and "Battery" in tbl and "Weight" in tbl and "Rating" not in tbl and "reviews" not in tbl and "shop-" not in tbl
    assert page.locator("#spec-table td.bestval").count() >= 3
    page.uncheck("input[data-spec=ram]"); expect(page.locator("#spec-table tbody tr")).to_have_count(14)    # filter: choose which specifications are in the table
    page.click("#spec-none"); expect(page.locator("#spec-table")).to_have_count(0)
    page.click("#spec-all"); expect(page.locator("#spec-table tbody tr")).to_have_count(15)
    page.go_back(); page.wait_for_selector(".grid .card")
    for i in (4, 5, 6):
        pick(i)
    assert page.locator(".grid input[data-id='lap-007']").is_disabled()               # at most six
    page.click("a:has-text('Compare side by side')")
    page.wait_for_selector(".compare .col")
    assert page.locator(".compare .col").count() == 6 and page.locator("#spec-table thead th").count() == 7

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
    expect(page.locator("#target-pool")).to_have_attribute("data-pool", "standard", timeout=10000)
    expect(page.locator("main")).to_contain_text("ESTIMATE")
    # cost, SCI and idle power next to the emissions, each with the ESTIMATE label
    expect(page.locator("#est-cost")).to_be_visible(); expect(page.locator("#est-sci-job")).to_be_visible()
    assert page.locator("#est-cost").locator("xpath=..").inner_text().count("ESTIMATE") == 1 and page.locator(".idle-w").count() == 2
    expect(page.locator(".idle-w[data-pool=standard]")).not_to_have_text("–")
    # forcing a mode by hand takes effect at once (the page runs a control step), removing it hands the decision back
    page.select_option("#o-mode", "RED"); page.click("#o-apply")
    expect(page.locator("#mode-badge")).to_have_text("RED", timeout=10000); expect(page.locator("main")).to_contain_text("forced by hand")
    page.click("#o-clear"); expect(page.locator("#mode-badge")).to_have_text("GREEN", timeout=10000)
    page.click("#c-clear")
    expect(page.locator("#toast")).to_contain_text("Simulation cleared")
    # simulated market events: a description, the effect now and the expected change in a week, a month and half a year
    page.click("button[data-event=datacenter-buildout]")
    expect(page.locator("#ev-result")).to_contain_text("SIMULATED event", timeout=10000)
    assert "memory chips" in page.inner_text("#ev-result") and "In 6 months" in page.inner_text("#ev-result") and page.locator("#ev-result tbody tr").count() >= 5
    page.select_option("#ev-brand", "Delta"); page.click("button[data-event=brand-hype]")
    expect(page.locator("#ev-result")).to_contain_text("(Delta)", timeout=10000)
    assert "SIMULATED" in page.inner_text("#ev-list")
    # the same page in Slovak
    page.click("#lang button[data-lang=sk]")
    expect(page.locator("main")).to_contain_text("Čo sa deje teraz", timeout=10000)
    page.click("#lang button[data-lang=en]")
    expect(page.locator("main")).to_contain_text("What is happening now", timeout=10000)
    assert errors == []


def test_shop_operator_view_forces_and_clears_a_mode(server):
    from playwright.sync_api import expect
    base, browser, set_mode, call = server
    set_mode("GREEN")
    page = browser.new_context(viewport={"width": 1100, "height": 900}, locale="en-GB").new_page()
    page.goto(base + "/#/ops"); page.fill("#o-token", TOKEN); page.click("button:has-text('Sign in')")
    expect(page.locator("#op-mode")).to_have_text("GREEN")
    page.select_option("#ov-mode", "AMBER"); page.click("#ov-apply")
    expect(page.locator("#op-mode")).to_have_text("AMBER", timeout=10000); expect(page.locator("#op-forced")).to_contain_text("Forced by hand")
    expect(page.locator("#energy")).to_contain_text("AMBER", timeout=10000)
    page.click("#ov-clear"); expect(page.locator("#op-mode")).to_have_text("GREEN", timeout=10000)
    assert page.locator("#open-live").get_attribute("href") == "/ops.html"


def test_operator_link_is_separate_from_shopper_nav(server):
    from playwright.sync_api import expect
    base, browser, set_mode, call = server
    page = browser.new_context(viewport={"width": 1100, "height": 800}, locale="en-GB").new_page()
    page.goto(base + "/")
    expect(page.locator("#ops-link")).to_have_text("Operator")
    assert page.locator("#nav a[href='#/ops']").count() == 0, "the operator link must not sit among the shopper links"
    link = page.locator("#ops-link").bounding_box(); nav = page.locator("#nav").bounding_box()
    assert link["x"] > nav["x"] + nav["width"], "the operator link is placed beside the shopper navigation, not inside it"
    assert page.evaluate("getComputedStyle(document.getElementById('ops-link')).backgroundColor") != \
        page.evaluate("getComputedStyle(document.querySelector('#nav a')).backgroundColor")
    page.click("#ops-link"); expect(page.locator("#ops-link")).to_have_attribute("aria-current", "page")
    page.goto(base + "/"); page.click("#lang button[data-lang='sk']"); expect(page.locator("#ops-link")).to_have_text("Operátor")


def test_ops_scenarios_can_be_played_and_stopped(server):
    from playwright.sync_api import expect
    base, browser, set_mode, call = server
    page = browser.new_context(viewport={"width": 1300, "height": 900}, locale="en-GB").new_page()
    page.goto(base + "/ops.html"); page.fill("#token", TOKEN); page.click("button:has-text('Sign in')")
    expect(page.locator("#sc-select option")).to_have_count(2)
    first = page.locator("#sc-info").inner_text()
    page.select_option("#sc-select", "mixed"); assert page.locator("#sc-info").inner_text() != first
    page.click("#sc-run")
    expect(page.locator("#sc-status")).to_contain_text("Step 1 of 4"); expect(page.locator("#sc-stop")).to_be_enabled()
    expect(page.locator("#sim-state")).to_contain_text("520", timeout=10000)
    page.click("#sc-stop"); expect(page.locator("#sc-status")).to_contain_text("Scenario stopped"); expect(page.locator("#sc-run")).to_be_enabled()
    page.click("#c-clear")


def test_stand_in_is_labelled_on_the_ops_page_in_both_languages_and_in_the_metrics(server):
    from playwright.sync_api import expect
    base, browser, set_mode, call = server
    set_mode("GREEN")
    call("POST", "/assistant/ask", {"productId": "lap-001", "question": "Is this a good price?", "sessionId": "standin-1"})
    page = browser.new_context(viewport={"width": 1300, "height": 900}, locale="en-GB").new_page()
    page.goto(base + "/ops.html"); page.fill("#token", TOKEN); page.click("button:has-text('Sign in')")
    expect(page.locator("#models-used")).to_contain_text("local:stand-in", timeout=10000)
    expect(page.locator("#models-used")).to_contain_text("stand-in (template, not a language model)")
    page.click("#lang button[data-lang='sk']") if page.locator("#lang button[data-lang='sk']").count() else None
    expect(page.locator("#models-used")).to_contain_text("náhradný model (šablóna, nie jazykový model)", timeout=10000)
    req = urllib.request.Request(base + "/metrics", headers={"Authorization": "Bearer " + TOKEN})
    text = urllib.request.urlopen(req, timeout=30).read().decode()
    assert "stand-in (template, not a language model)" in text and 'model="local:stand-in"' in text


def test_leaving_the_catalogue_while_it_filters_shows_no_error_toast(server):
    """Seen in the screenshots of 4 Dec 2026: changing a filter and opening a laptop at once left 'Cannot set properties of null' in a toast."""
    base, browser, set_mode, call = server
    page = browser.new_context(viewport={"width": 1100, "height": 800}, locale="en-GB").new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(base + "/#/"); page.wait_for_selector(".grid .card")
    page.select_option("#f-brand", "Acme"); page.fill("#f-max", "1300"); page.select_option("#f-sort", "price_desc")
    page.goto(base + "/#/laptop/lap-001"); page.wait_for_selector(".chart"); page.fill("#d-budget", "700"); page.press("#d-budget", "Tab"); page.wait_for_timeout(800)
    assert page.locator("#toast:visible").count() == 0, page.inner_text("#toast")
    page.click("button:has-text('Explain the recommendation')"); page.wait_for_selector(".chat .a"); page.wait_for_timeout(500)
    assert page.locator("#toast:visible").count() == 0 and errors == []
