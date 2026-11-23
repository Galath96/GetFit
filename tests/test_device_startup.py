"""Pornire offline: durata, tema, deblocarea interfeței și recuperarea din erori."""

import mimetypes
import shutil
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

WEB = Path(__file__).resolve().parents[1] / "dist/device/web"
ORIGIN = "https://appassets.androidplatform.net"


@pytest.fixture
def app_browser():
    executable = shutil.which("chromium") or shutil.which("google-chrome")
    if not executable:
        pytest.skip("Chromium indisponibil")
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=executable, headless=True, args=["--no-sandbox"])
        yield browser
        browser.close()


def context_for(browser, theme="light", reduced=False):
    context = browser.new_context(
        viewport={"width": 390, "height": 844},
        reduced_motion="reduce" if reduced else "no-preference",
    )
    context.add_init_script(f'localStorage.setItem("getfit-theme", "{theme}");')

    def assets(route):
        assert route.request.url.startswith(ORIGIN + "/")
        name = route.request.url.removeprefix(ORIGIN + "/").split("?", 1)[0]
        path = WEB / name
        mime = "text/javascript" if path.suffix in [".js", ".mjs"] else mimetypes.guess_type(path.name)[0]
        route.fulfill(path=path, content_type=mime or "application/octet-stream")

    context.route("**/*", assets)
    context.set_offline(True)
    return context


@pytest.mark.parametrize("theme,ink", [("light", "rgb(16, 20, 34)"), ("dark", "rgb(255, 255, 255)")])
def test_intro_uses_saved_theme_and_releases_profiles_after_two_seconds(app_browser, theme, ink):
    context = context_for(app_browser, theme)
    page = context.new_page()
    page.goto(ORIGIN + "/index.html", wait_until="domcontentloaded")
    expect(page.locator("#startup-screen")).to_be_visible()
    expect(page.locator("html")).to_have_attribute("data-theme", theme)
    assert page.locator("#app-shell").evaluate("el=>el.inert")
    expect(page.get_by_role("button", name="Creează un profil")).to_have_count(0)
    expect(page.locator("#startup-screen .startup-wordmark")).to_have_css("color", ink)
    expect(page.locator("#startup-screen")).to_have_count(0, timeout=5000)
    elapsed = page.evaluate("GetFitBoot.finishedAt-GetFitBoot.startedAt")
    assert 1900 <= elapsed < 4000
    expect(page.get_by_role("button", name="Creează un profil")).to_be_visible()
    assert not page.locator("#app-shell").evaluate("el=>el.inert")
    expect(page.locator("#app-shell")).not_to_have_attribute("aria-hidden", "true")
    expect(page.locator("header .brand-wordmark")).to_have_css("color", ink)
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    context.close()


def test_intro_does_not_replay_when_navigating_or_switching_profiles(app_browser):
    context = context_for(app_browser)
    page = context.new_page()
    page.goto(ORIGIN + "/index.html")
    page.get_by_role("button", name="Creează un profil").click()
    finished = page.evaluate("GetFitBoot.finishedAt")
    page.locator("input[name=name]").fill("Profil de verificare")
    page.locator("input[name=pin]").fill("123456")
    page.locator("input[name=repeat]").fill("123456")
    page.locator("form[data-form=create-profile] button").click()
    page.locator("form[data-form=generate]").wait_for(timeout=120000)
    page.evaluate('location.hash="#exercises"')
    expect(page.get_by_role("heading", name="Mișcări pe înțelesul tău.")).to_be_visible()
    page.locator("#profile-button").click()
    expect(page.get_by_role("button", name="Profil de verificare")).to_be_visible()
    expect(page.locator("#startup-screen")).to_have_count(0)
    assert page.evaluate("GetFitBoot.finishedAt") == finished
    expect(page.locator("html")).not_to_have_class("booting")
    context.close()


def test_reduced_motion_shows_static_brand_without_decorative_delay(app_browser):
    context = context_for(app_browser, "dark", reduced=True)
    context.add_init_script("""document.addEventListener('DOMContentLoaded',()=>{
      const path=document.querySelector('.startup-symbol path');
      window.initialLogoMotion=path?getComputedStyle(path).animationName:'removed';
    });""")
    page = context.new_page()
    page.goto(ORIGIN + "/index.html")
    expect(page.get_by_role("button", name="Creează un profil")).to_be_visible()
    assert page.evaluate("GetFitBoot.finishedAt-GetFitBoot.startedAt") < 1500
    assert page.evaluate("window.initialLogoMotion") in ["none", "removed"]
    expect(page.locator("#startup-screen")).to_have_count(0)
    context.close()


def test_failed_application_module_does_not_leave_a_blocking_splash(app_browser):
    context = context_for(app_browser)
    context.add_init_script('localStorage.setItem("retained-data-marker", "kept");')
    context.route("**/app.mjs", lambda route: route.abort())
    page = context.new_page()
    page.goto(ORIGIN + "/index.html")
    expect(page.get_by_role("button", name="Reîncearcă")).to_be_visible(timeout=9000)
    expect(page.locator("#startup-screen")).to_have_count(0)
    assert not page.locator("#app-shell").evaluate("el=>el.inert")
    assert page.evaluate('localStorage.getItem("retained-data-marker")') == "kept"
    expect(page.get_by_role("heading", name="Nu am putut porni GetFit.")).to_be_visible()
    context.close()
