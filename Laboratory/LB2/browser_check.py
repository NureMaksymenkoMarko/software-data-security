"""Optional browser integration test: python -m pip install playwright."""
import argparse
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright
from server import make_server

parser = argparse.ArgumentParser()
parser.add_argument("--chromium", help="Path to installed Chromium (otherwise Playwright Chromium)")
parser.add_argument("--screenshot")
args = parser.parse_args()
server = make_server(0)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium, headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 1000})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(f"http://127.0.0.1:{server.server_port}")
        page.locator("#generate").click()
        page.wait_for_function("document.querySelector('#clientInfo').textContent.includes('2048')", timeout=120000)
        page.locator("#load").click()
        page.wait_for_function("document.querySelector('#serverInfo').textContent.includes('2048')")
        page.locator("#encrypt").click()
        assert len(page.locator("#sent").input_value()) == 512
        with page.expect_request(lambda req: req.url.endswith("/api/exchange")) as req_info:
            page.locator("#send").click()
        body = req_info.value.post_data_json
        assert set(body) == {"clientPublicKey", "ciphertext"}
        assert set(body["clientPublicKey"]) == {"n", "e"}
        assert "Привіт" not in req_info.value.post_data
        page.locator("#decrypt").click()
        assert page.locator("#result").input_value() == "Привіт! Це тест RSA."
        assert "RESULT: PASS" in page.locator("#status").inner_text()
        assert not errors, errors
        if args.screenshot:
            page.screenshot(path=args.screenshot, full_page=True)
        # Verify multi-block UTF-8 and reset logic in a real browser too.
        text = "Україна 🔐 " * 60
        page.locator("#message").fill(text)
        assert page.locator("#send").is_disabled()
        page.locator("#encrypt").click()
        assert len(page.locator("#sent").input_value().splitlines()) > 1
        page.locator("#send").click()
        page.locator("#decrypt").click()
        assert page.locator("#result").input_value() == text
        assert "RESULT: PASS" in page.locator("#status").inner_text()
        assert not errors, errors
        browser.close()
        print("Browser: PASS (key generation, encrypted POST, no private key/plaintext in payload, encrypted response, multi-block UTF-8)")
finally:
    server.shutdown()
    server.server_close()
    thread.join()
