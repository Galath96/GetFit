"""Flux real în Chromium, cu server și bază temporare, inclusiv procesul CPU."""

import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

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
