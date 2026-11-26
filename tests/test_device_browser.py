"""Parcurs offline într-o origine securizată, cu aceleași active ca pachetele native."""

import json
import mimetypes
import shutil
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "dist/device/web"
ORIGIN = "https://appassets.androidplatform.net"


def test_device_offline_full_flow_encryption_pin_and_backup(tmp_path):
    executable = shutil.which("chromium") or shutil.which("google-chrome")
    if not executable:
        pytest.skip("Chromium indisponibil")
    assert (WEB / "runtime/pyodide.mjs").exists(), "Rulează python device/tools/prepare.py"
    errors, external = [], []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=executable, headless=True, args=["--no-sandbox"])
        context = browser.new_context(viewport={"width": 1440, "height": 1000}, accept_downloads=True)

        def assets(route):
            request = route.request
            if not request.url.startswith(ORIGIN + "/"):
                external.append(request.url)
                route.abort()
                return
            name = request.url.removeprefix(ORIGIN + "/").split("?", 1)[0] or "index.html"
            path = (WEB / name).resolve()
            if not path.is_relative_to(WEB.resolve()) or not path.is_file():
                route.fulfill(status=404)
                return
            mime = (
                "application/wasm"
                if path.suffix == ".wasm"
                else "text/javascript"
                if path.suffix in [".js", ".mjs"]
                else mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            )
            route.fulfill(path=path, content_type=mime)

        context.route("**/*", assets)
        context.set_offline(True)
        page = context.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(ORIGIN + "/index.html")
        page.get_by_role("button", name="Creează un profil").click()
        page.locator("input[name=name]").fill("Ana Offline")
        page.locator("input[name=pin]").fill("123456")
        page.locator("input[name=repeat]").fill("123456")
        page.locator("form[data-form=create-profile] button").click()
        page.wait_for_selector("form[data-form=generate]", timeout=120000)
        # Fiecare dată de rulare are un antrenament disponibil astăzi.
        import datetime

        weekday = datetime.date.today().weekday()
        chosen = {weekday, (weekday + 2) % 7, (weekday + 4) % 7}
        for day in range(7):
            page.locator(f'input[name=days][value="{day}"]').set_checked(day in chosen)
        page.locator("form[data-form=generate] button[type=submit]").click()
        page.wait_for_selector("[data-action=choose]", timeout=120000)
        expect(page.locator("[data-action=choose]")).to_have_count(3)
        page.locator("[data-action=choose]").first.click()
        page.wait_for_selector(".week-tabs")
        # Every new prescribed movement has a playable local animation.
        animation = page.locator("video[data-exercise-src]").first
        expect(animation).to_have_attribute("loop", "")
        expect(animation).to_have_attribute("playsinline", "")
        page.locator("details").filter(has=animation).first.locator("summary").click()
        page.wait_for_function(
            "() => document.querySelector('video[data-exercise-src]').currentTime > 0", timeout=15000
        )
        assert animation.evaluate("v => v.muted && !v.paused && v.videoWidth > 0")
        page.locator("details").filter(has=animation).first.locator("summary").click()
        expect(animation).to_have_js_property("paused", True)
        page.get_by_role("tab", name="Săpt. 2", exact=True).click()
        expect(page.get_by_role("tab", name="Săpt. 2", exact=True)).to_have_attribute("aria-selected", "true")
        page.get_by_role("tab", name="Săpt. 1", exact=True).click()
        page.get_by_role("link", name="Înregistrează antrenamentul").first.click()
        page.locator("form[data-form=log]").wait_for()
        page.locator("input[name=weight_kg]").fill("75.5")
        page.get_by_role("button", name="Salvează antrenamentul").click()
        page.wait_for_selector(".week-tabs")
        page.get_by_role("link", name="Progres", exact=True).click()
        expect(page.locator(".timeline .card")).to_have_count(1)
        expect(page.locator("svg.chart circle")).to_have_count(1)
        page.get_by_role("link", name="Alimentație", exact=True).click()
        page.locator("form[data-form=nutrition] select[name=diet]").select_option("vegan")
        page.locator("form[data-form=nutrition] button").click()
        expect(page.locator("[data-action=choose-menu]")).to_have_count(3)
        page.locator("[data-action=choose-menu]").first.click()
        expect(page.locator(".meal")).to_have_count(21)
        first_before = page.locator(".meal strong").first.inner_text()
        page.locator("[data-action=swap]").first.click()
        page.locator("form[data-form=swap] button").click()
        expect(page.locator(".meal strong").first).not_to_have_text(first_before)
        page.locator("[data-action=recipe]").last.click()
        expect(page.get_by_role("heading", name="Preparare", exact=True)).to_be_visible()
        expect(page.locator(".recipe-detail img")).to_be_visible()
        page.get_by_role("button", name="Închide", exact=True).click()
        page.get_by_role("link", name="Acasă", exact=True).click()
        expect(page.locator("aside")).to_have_count(0)
        expect(page.locator(".hero")).to_have_css("background-color", "rgb(168, 220, 231)")
        expect(page.locator("html")).to_have_css("background-color", "rgb(255, 255, 255)")
        expect(page.locator(".calendar-art")).to_be_visible()
        expect(page.locator(".dark-card")).to_have_css("background-color", "rgb(39, 43, 59)")
        page.get_by_role("link", name="Exerciții", exact=True).click()
        expect(page.locator("#exercise-results video")).to_have_count(47)
        expect(page.locator("#exercise-results")).not_to_contain_text("Presiune izometrică palmă în palmă")
        awaitable = page.locator("#exercise-results details").first
        awaitable.locator("summary").click()
        clip = awaitable.locator("video")
        page.wait_for_function(
            "() => document.querySelector('#exercise-results video').currentTime > 0", timeout=15000
        )
        page.emulate_media(reduced_motion="reduce")
        expect(clip).to_have_js_property("paused", True)
        clip.evaluate("v => v.play()")
        expect(clip).to_have_js_property("paused", False)
        page.emulate_media(reduced_motion="no-preference")
        page.get_by_role("link", name="Acasă", exact=True).click()
        assert page.locator("header nav").bounding_box()["y"] < page.locator("main").bounding_box()["y"]
        page.set_viewport_size({"width": 390, "height": 844})
        expect(page.locator("#navigation")).to_be_hidden()
        page.locator("#menu-toggle").click()
        expect(page.locator("#mobile-menu")).to_be_visible()
        page.locator("#mobile-navigation").get_by_role("link", name="Acasă", exact=True).click()
        expect(page.locator("#mobile-menu")).not_to_be_visible()
        expect(page.locator("#menu-toggle")).to_have_attribute("aria-expanded", "false")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.set_viewport_size({"width": 1440, "height": 1000})
        page.get_by_role("link", name="Preferințe", exact=True).click()
        with page.expect_download() as download:
            page.get_by_role("button", name="Exportă profilul", exact=True).click()
        backup = download.value
        saved = tmp_path / "profile.getfit"
        backup.save_as(saved)
        value = json.loads(saved.read_text())
        assert value["format"] == "getfit-encrypted-profile"
        assert "123456" not in saved.read_text()
        assert "performed_on" not in saved.read_text()
        page.locator("form[data-form=pin] input[name=old]").fill("123456")
        page.locator("form[data-form=pin] input[name=pin]").fill("654321")
        page.locator("form[data-form=pin] input[name=repeat]").fill("654321")
        page.locator("form[data-form=pin] button").click()
        expect(page.locator("#toast")).to_contain_text("PIN schimbat")
        page.locator("#profile-button").click()
        page.get_by_role("button", name="Ana Offline").click()
        page.locator("form[data-form=unlock] input").fill("123456")
        page.locator("form[data-form=unlock] button").click()
        expect(page.locator("form[data-form=unlock] .error")).to_contain_text("PIN incorect")
        page.locator("form[data-form=unlock] input").fill("654321")
        page.locator("form[data-form=unlock] button").click()
        page.wait_for_selector(".hero")
        page.locator("#theme").click()
        expect(page.locator("html")).to_have_attribute("data-theme", "dark")
        page.reload()
        page.get_by_role("button", name="Ana Offline").click()
        page.locator("form[data-form=unlock] input").fill("654321")
        page.locator("form[data-form=unlock] button").click()
        page.wait_for_selector(".hero")
        expect(page.locator("html")).to_have_attribute("data-theme", "dark")
        page.get_by_role("link", name="Progres", exact=True).click()
        expect(page.locator(".timeline .card")).to_have_count(1)
        # Importul creează o copie separată; PIN-ul vechii copii rămâne cel vechi.
        page.locator("#profile-button").click()
        page.get_by_role("button", name="Importă o copie de siguranță").click()
        page.locator("input[type=file]").set_input_files(saved)
        page.locator("form[data-form=import] input[name=pin]").fill("123456")
        page.locator("form[data-form=import] button").click()
        page.wait_for_selector(".hero")
        result = page.evaluate(
            """async()=>{const s=await import('./storage.mjs');const d=structuredClone(s.current().data);const before=await s.profiles();await s.createProfile('Profil 3','222222',d);await s.createProfile('Profil 4','333333',d);let denied=false;try{await s.createProfile('Profil 5','444444',d)}catch{denied=true}return {count:(await s.profiles()).length,denied,logs:s.current().data.programs[0].logs.length,before:before.length};}"""
        )
        assert result == {"count": 4, "denied": True, "logs": 1, "before": 2}
        assert not errors
        assert not external
        browser.close()
