"""Navigare modală mobilă și reprezentarea temei active, cu rețeaua oprită."""

import mimetypes
import re
import shutil
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

WEB = Path(__file__).resolve().parents[1] / "dist/device/web"
ORIGIN = "https://appassets.androidplatform.net"


@pytest.fixture
def mobile():
    executable = shutil.which("chromium") or shutil.which("google-chrome")
    if not executable:
        pytest.skip("Chromium indisponibil")
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=executable, headless=True, args=["--no-sandbox"])
        context = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)

        def assets(route):
            assert route.request.url.startswith(ORIGIN + "/")
            path = WEB / route.request.url.removeprefix(ORIGIN + "/").split("?", 1)[0]
            mime = (
                "text/javascript"
                if path.suffix in [".js", ".mjs"]
                else mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            )
            route.fulfill(path=path, content_type=mime)

        context.route("**/*", assets)
        context.set_offline(True)
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(ORIGIN + "/index.html")
        page.get_by_role("button", name="Creează un profil").wait_for()
        yield page
        assert not errors
        browser.close()


def settle_menu(page):
    page.evaluate(
        """async()=>{await Promise.all(document.querySelector('#mobile-menu').getAnimations().map(a=>a.finished.catch(()=>{})));}"""
    )


def test_mobile_drawer_is_on_right_blurs_background_and_animates_exit(mobile):
    page = mobile
    expect(page.locator("#menu-toggle")).to_have_text("Meniu")
    before = page.locator("main").bounding_box()
    page.locator("#menu-toggle").click()
    drawer = page.get_by_role("dialog", name="Meniu", exact=True)
    expect(drawer).to_be_visible()
    settle_menu(page)
    box = drawer.bounding_box()
    assert box["x"] > 0 and abs(box["x"] + box["width"] - 390) < 1
    assert box["y"] == 0 and box["height"] >= 840
    assert page.locator("main").bounding_box() == before
    shade = drawer.evaluate(
        "el=>({blur:getComputedStyle(el,'::backdrop').backdropFilter,color:getComputedStyle(el,'::backdrop').backgroundColor})"
    )
    assert shade["blur"] != "none" and shade["color"] != "rgba(0, 0, 0, 0)"
    expect(page.locator("#mobile-navigation a")).to_have_count(6)
    assert drawer.evaluate("el=>el.contains(document.activeElement)")
    page.get_by_role("button", name="Închide meniul", exact=True).click()
    expect(drawer).to_have_class(re.compile("closing"))
    expect(drawer).to_have_css("animation-name", "menu-slide-out")
    expect(drawer).not_to_be_visible()
    expect(page.locator("#menu-toggle")).to_have_attribute("aria-expanded", "false")
    assert not page.locator("html").evaluate("el=>el.classList.contains('menu-is-open')")
    assert page.evaluate("document.activeElement.id") == "menu-toggle"
    # Click pe fundal, Escape și butonul Back nativ folosesc aceeași închidere.
    page.locator("#menu-toggle").click()
    settle_menu(page)
    page.mouse.click(8, 300)
    expect(page.locator("#mobile-menu")).not_to_be_visible()
    page.locator("#menu-toggle").click()
    settle_menu(page)
    page.keyboard.press("Escape")
    expect(page.locator("#mobile-menu")).not_to_be_visible()
    page.locator("#menu-toggle").click()
    settle_menu(page)
    assert page.evaluate("window.GetFitNavigation.closeIfOpen()") is True
    expect(page.locator("#mobile-menu")).not_to_be_visible()
    assert page.evaluate("window.GetFitNavigation.closeIfOpen()") is False
    # Schimbarea paginii și alegerea paginii deja active nu lasă meniul deschis.
    for destination in ("Generează", "Generează"):
        page.locator("#menu-toggle").click()
        settle_menu(page)
        page.locator("#mobile-navigation").get_by_role("link", name=destination, exact=True).click()
        expect(page.locator("#mobile-menu")).not_to_be_visible()
    # Pe desktop, linkurile rămân în antet; panoul mobil se închide la redimensionare.
    page.locator("#menu-toggle").click()
    settle_menu(page)
    page.set_viewport_size({"width": 1440, "height": 1000})
    expect(page.locator("#mobile-menu")).not_to_be_visible()
    expect(page.locator("header nav")).to_be_visible()


def test_theme_icon_shows_active_theme_and_reduced_motion_closes_immediately(mobile):
    page = mobile
    theme = page.locator("#theme")
    expect(theme).to_have_attribute("data-theme-icon", "light")
    expect(theme.locator("svg circle")).to_have_count(1)
    expect(theme).to_have_attribute("aria-label", re.compile("^Tema luminoasă"))
    theme.click()
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    expect(theme).to_have_attribute("data-theme-icon", "dark")
    expect(theme.locator("svg circle")).to_have_count(0)
    expect(theme.locator("svg path")).to_have_count(2)
    expect(theme).to_have_attribute("aria-label", re.compile("^Tema întunecată"))
    assert "☀" not in theme.inner_text() and "☾" not in theme.inner_text()
    assert page.locator("meta[name=theme-color]").get_attribute("content") == "#101422"
    page.reload()
    expect(theme).to_have_attribute("data-theme-icon", "dark")
    theme.click()
    expect(theme).to_have_attribute("data-theme-icon", "light")
    assert page.locator("meta[name=theme-color]").get_attribute("content") == "#101422"
    page.emulate_media(reduced_motion="reduce")
    page.locator("#menu-toggle").click()
    expect(page.locator("#mobile-menu")).to_have_css("animation-name", "none")
    assert page.evaluate("window.GetFitNavigation.closeIfOpen()") is True
    assert page.evaluate('document.querySelector("#mobile-menu").open') is False
