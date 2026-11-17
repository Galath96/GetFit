"""Flux real în Chromium, cu server și bază temporare, inclusiv procesul CPU."""

import os
import shutil
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
import pytest
from playwright.sync_api import sync_playwright

from scripts.init_db import initialize


def test_browser_consumer_flow(tmp_path, monkeypatch):
    executable = shutil.which("chromium") or shutil.which("google-chrome")
    if not executable:
        pytest.skip("Chromium nu este instalat; testele HTTP rămân independente de browser.")
    monkeypatch.delenv("GETFIT_DATABASE_URL", raising=False)
    url = f"sqlite:///{tmp_path / 'browser.db'}"
    initialize(url)
    with socket.socket() as connection:
        connection.bind(("127.0.0.1", 0))
        port = connection.getsockname()[1]
    environment = {**os.environ, "GETFIT_DATABASE_URL": url}
    with (tmp_path / "server.log").open("w") as log:
        server = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "getfit.main:app", "--host", "127.0.0.1", "--port", str(port)],
            env=environment,
            stdout=log,
            stderr=log,
        )
        try:
            base = f"http://127.0.0.1:{port}"
            for _ in range(100):
                try:
                    if httpx.get(base + "/health/ready", trust_env=False).status_code == 200:
                        break
                except httpx.ConnectError:
                    pass
                time.sleep(0.1)
            else:
                pytest.fail((tmp_path / "server.log").read_text())
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(
                    executable_path=executable, headless=True, args=["--no-sandbox"]
                )
                page = browser.new_page(viewport={"width": 1440, "height": 1000})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(base)
                page.get_by_role("link", name="Construiește-mi programul").click()
                page.get_by_label("E-mail", exact=True).fill("browser@example.com")
                page.get_by_label("Parolă", exact=True).fill("Browser-password-2026")
                page.get_by_label("Confirmă parola", exact=True).fill("Browser-password-2026")
                page.get_by_role("button", name="Creează cont").click()
                page.wait_for_url("**/profile")
                weekday = datetime.now(ZoneInfo("Europe/Chisinau")).weekday()
                chosen_days = {weekday, (weekday + 2) % 7, (weekday + 4) % 7}
                for day in range(7):
                    page.locator(f'input[name="days"][value="{day}"]').set_checked(day in chosen_days)
                page.get_by_role("button", name="Salvează și continuă").click()
                page.wait_for_url("**/generate")
                page.get_by_role("button", name="Generează cele 3 programe").click()
                page.wait_for_url("**/runs/*", timeout=90000)
                assert page.locator(".choice-card").count() == 3
                assert "Simulated Annealing" not in page.locator("body").inner_text()
                assert "DEMO" not in page.locator("body").inner_text()
                screenshots = Path("var/screenshots")
                screenshots.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(screenshots / "choices-desktop.png"), full_page=True)
                assert not page.evaluate("document.documentElement.scrollWidth > innerWidth")
                page.set_viewport_size({"width": 390, "height": 844})
                page.screenshot(path=str(screenshots / "choices-mobile.png"), full_page=True)
                assert not page.evaluate("document.documentElement.scrollWidth > innerWidth")
                page.set_viewport_size({"width": 1440, "height": 1000})
                page.get_by_role("button", name="Aleg acest program").first.click()
                page.wait_for_url("**/programs/*")
                program_url = page.url
                assert page.locator(".week-tabs a").count() == 8
                page.screenshot(path=str(screenshots / "program-desktop.png"), full_page=True)
                page.get_by_role("link", name="Înregistrează antrenamentul").first.click()
                page.get_by_label("Greutate corporală (kg, opțional)").fill("74.5")
                page.locator(".add-set").first.click()
                page.get_by_label("Am omis exercițiul").nth(1).check()
                page.screenshot(path=str(screenshots / "journal-desktop.png"), full_page=True)
                page.get_by_role("button", name="Salvează antrenamentul").click()
                page.wait_for_url("**/workouts/*")
                assert page.get_by_text("74.5 kg", exact=False).count() == 1
                assert page.get_by_text("OMIS", exact=True).count() == 1
                page.goto(program_url)
                page.get_by_label("Ce ai vrea să schimbăm?").fill("Vreau un ritm confortabil.")
                page.get_by_role("button", name="Salvează feedbackul").click()
                assert "Feedbackul săptămânal a fost salvat" in page.locator("body").inner_text()
                page.goto(base + "/dashboard")
                page.screenshot(path=str(screenshots / "dashboard-desktop.png"), full_page=True)
                page.set_viewport_size({"width": 390, "height": 844})
                page.screenshot(path=str(screenshots / "dashboard-mobile.png"), full_page=True)
                assert not page.evaluate("document.documentElement.scrollWidth > innerWidth")
                page.goto(program_url)
                page.screenshot(path=str(screenshots / "program-mobile.png"), full_page=True)
                assert not page.evaluate("document.documentElement.scrollWidth > innerWidth")
                assert not errors, errors
                browser.close()
        finally:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=5)


def test_cached_dark_styles_do_not_override_updated_light_interface(client):
    """Reproduce an old, fresh-in-cache /static/app.css on the same origin."""
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    executable = shutil.which("chromium") or shutil.which("google-chrome")
    if not executable:
        pytest.skip("Chromium nu este disponibil.")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path == "/old-installation":
                data = b'<html><head><link rel="stylesheet" href="/static/app.css"></head><body>Old app</body></html>'
                content_type = "text/html"
                cache = "no-store"
            elif self.path == "/static/app.css":
                data = b"body{background:#101422;color:white}"
                content_type = "text/css"
                cache = "public,max-age=31536000,immutable"
            else:
                response = client.get(self.path)
                data = response.content
                content_type = response.headers.get("content-type", "text/plain")
                cache = response.headers.get("cache-control", "no-cache")
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", cache)
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=executable, headless=True, args=["--no-sandbox"]
            )
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
            base = f"http://127.0.0.1:{server.server_address[1]}"
            page.goto(base + "/old-installation")
            assert (
                page.locator("body").evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(16, 20, 34)"
            )
            page.goto(base + "/")
            assert (
                page.locator("body").evaluate("e => getComputedStyle(e).backgroundColor")
                == "rgb(255, 255, 255)"
            )
            assert page.locator(".site-header").evaluate("e => getComputedStyle(e).display") == "flex"
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
