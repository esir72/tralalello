"""Exercise a seeded local stack in two independent Chromium sessions."""

import json
import os
from pathlib import Path
from secrets import token_hex
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

local = Path(__file__).resolve().parents[1] / ".local"
filename = "demo-production.json" if os.getenv("CHECK_PRODUCTION") == "1" else "demo.json"
demo = json.loads((local / filename).read_text(encoding="utf-8"))
base = demo["api"].removesuffix("/api/v1")
expect.set_options(timeout=15000)

dist = local.parent / "frontend" / "dist-vercel"


def static(route):
    path = urlsplit(route.request.url).path
    if path.startswith("/api/"):
        route.continue_()
        return
    asset = (dist / path.lstrip("/")).resolve()
    if asset.is_relative_to(dist) and asset.is_file():
        route.fulfill(path=asset)
    else:
        route.fulfill(path=dist / "index.html")


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    pages = []
    for i, user in enumerate(demo["users"]):
        page = browser.new_page(
            viewport={
                "width": 1440 if i == 0 else 390,
                "height": 900 if i == 0 else 844,
            },
            reduced_motion="reduce",
        )
        page.set_default_timeout(20000)
        if os.getenv("CHECK_VERCEL") == "1":
            page.route(base + "/**", static)
        page.goto(base + "/boards")
        page.locator("input[type=email]").fill(user["email"])
        page.locator("input[type=password]").fill(user["password"])
        page.get_by_text("Войти", exact=True).click()
        page.get_by_role("button", name="Завершить обучение").click()
        page.locator(".tile").filter(has_text="Продуктовый спринт").click()
        page.locator(".card").first.wait_for()
        page.wait_for_timeout(500)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.screenshot(path=local / f"screen-{i}.png")
        pages.append(page)
    a, b = pages
    title = "Проверка " + token_hex(4)
    b.locator(".newtask").first.click()
    b.get_by_placeholder("Что нужно сделать?").fill(title)
    b.get_by_placeholder("Что нужно сделать?").press("Enter")
    expect(a.locator(".card").filter(has_text=title)).to_have_count(1)
    for page in [a, b]:
        page.locator(".card").filter(has_text=title).click()
        page.locator(".sheet").wait_for()
        page.get_by_label("Комментарий", exact=True).wait_for()
        assert page.locator(".sheet").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
    b.get_by_label("Комментарий", exact=True).fill(title + "!")
    b.get_by_label("Комментарий", exact=True).press("Enter")
    expect(a.get_by_role("log").get_by_text(title + "!", exact=True)).to_have_count(1)
    b.locator(".sheet select").filter(
        has=page.locator("option", has_text="В работе")
    ).first.select_option(label="В работе")
    expect(a.locator(".lane").nth(1)).to_contain_text(title)
    b.locator(".sheet input[name=title]").fill(title + " ok")
    b.locator(".sheet").get_by_text("Сохранить", exact=True).click()
    expect(a.locator(".lane").nth(1)).to_contain_text(title + " ok")
    a.keyboard.press("Escape")
    a.locator(".toolbar").get_by_text("Список", exact=True).click()
    a.get_by_label("Поиск на доске").fill(title)
    expect(a.get_by_label("Поиск на доске")).to_have_value(title)
    expect(a.locator(".listrow")).to_have_count(1)
    a.keyboard.press("Control+k")
    expect(a.get_by_role("dialog")).to_have_count(1)
    a.get_by_role("dialog").get_by_label("Поиск", exact=True).fill(title)
    expect(a.get_by_role("dialog")).to_contain_text(title)
    a.keyboard.press("Escape")
    b.locator(".card").filter(has_text=title).click()
    b.once("dialog", lambda d: d.accept())
    b.get_by_text("Удалить со всех досок", exact=True).click()
    expect(a.locator(".listrow")).to_have_count(0)
    browser.close()
    print("Two-browser flow OK")
