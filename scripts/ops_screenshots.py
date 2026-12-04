"""Screenshots of the operator page /ops.html in GREEN, AMBER and RED (Playwright, headless Chromium).

The application runs here with the FAKE (simulated) cluster and a SIMULATED energy signal set through the operator page itself
(preset buttons); node and pod names are set through NODE_NAME / POD_NAME for the picture and are therefore simulated.
Nothing is drawn by hand.

    python scripts/ops_screenshots.py [output-directory]      (default docs/evidence/ui)
"""
import os
import sys
import time

os.environ.setdefault("NODE_NAME", "standard-1")
os.environ.setdefault("POD_NAME", "shopping-worker-simulated")
os.environ.setdefault("SHOPPING_ROLE", "all")
sys.path.insert(0, os.path.dirname(__file__))
import ui_screenshots as u  # noqa: E402


def main():
    from playwright.sync_api import sync_playwright, expect
    u.OUT.mkdir(parents=True, exist_ok=True)
    proc = u.start_app()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_context(viewport={"width": 1500, "height": 1000}, locale="en-GB").new_page()
            page.goto(u.BASE + "/ops.html")
            page.fill("#token", u.TOKEN); page.click("button:has-text('Sign in')")
            expect(page.locator("#mode-badge")).to_be_visible()
            for mode in ("GREEN", "AMBER", "RED"):
                u.call("PUT", "/ops/simulation", {"intensity": {"GREEN": 120, "AMBER": 350, "RED": 520}[mode], "price": 0.1, "renewable": False}, ops=True)
                page.click(f"button.preset.{mode}")
                for _ in range(20):
                    u.call("POST", "/ops/step", None, ops=True)
                    if u.call("GET", "/status")["mode"] == mode: break
                    time.sleep(0.4)
                u.call("POST", "/assistant/ask", {"productId": "lap-001", "question": "Should I buy now?", "sessionId": "ops-" + mode, "lang": "en"})
                u.call("POST", "/ops/step", None, ops=True)
                expect(page.locator("#mode-badge")).to_have_text(mode, timeout=10000)
                page.wait_for_timeout(3200)
                page.wait_for_selector("#toast", state="hidden", timeout=10000)      # the notification would cover a table in the picture
                page.screenshot(path=str(u.OUT / f"ops-{mode.lower()}.png"), full_page=True); print("saved ops", mode)
            browser.close()
    finally:
        proc.terminate()


if __name__ == "__main__":
    main()
