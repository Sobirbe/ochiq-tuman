"""Smoke-test a staged or deployed Pages site with Playwright for Python.

Usage: python tests/browser/navigation.py http://localhost:8000/
Set CHROMIUM_EXECUTABLE when using a system browser.
"""
import os
import sys
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright


def check_navigation(page, base):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(base.rstrip("/") + "/?home=1&lang=en")
    page.locator("#search").fill("Denov")
    page.locator("#matches button").first.click()
    page.locator("#highlights tr").first.wait_for()
    code = "1722210"
    assert parse_qs(urlsplit(page.url).query)["soato"] == [code]
    assert page.locator("#cards .tile").count() == 4
    assert not page.locator(".bench").first.is_visible()
    page.locator("#show-bench").check()
    page.locator(".bench").first.wait_for()

    page.locator('#primary [data-i18n="Maps"]').click()
    page.locator("#ranking tr").first.wait_for()
    assert page.locator("#district").input_value() == code
    assert page.locator("#indicator").input_value() == "population"
    page.locator('button[data-sector="environment"]').click()
    page.go_back()
    assert page.locator("#indicator").input_value() == "population"

    page.locator('#primary [data-i18n="Comparison"]').click()
    page.locator("#body tr").first.wait_for()
    assert page.locator("#a").input_value() == code
    page.locator("#b").select_option("1735401")
    page.reload()
    page.locator("#body tr").first.wait_for()
    assert page.locator("#b").input_value() == "1735401"

    page.locator('#primary [data-i18n="Data hub"]').click()
    page.locator("#dctable tbody tr").first.wait_for()
    assert not page.locator("#cards").is_visible()
    page.locator('.dc-nav [href="#codebook"]').click()
    page.locator("#cbtable tbody tr").first.wait_for()
    assert not page.locator("#dctable").is_visible()
    page.set_viewport_size({"width": 360, "height": 800})
    page.locator("#nav-toggle").click()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_EXECUTABLE"))
        check_navigation(browser.new_page(), sys.argv[1])
        browser.close()
        print("District navigation passed")
