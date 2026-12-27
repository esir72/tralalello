"""Exercise the backlog on a disposable board in a seeded local workspace."""

import json
from pathlib import Path
from secrets import token_hex

from playwright.sync_api import expect, sync_playwright

local = Path(__file__).resolve().parents[1] / ".local"
demo = json.loads((local / "demo.json").read_text(encoding="utf-8"))
api = demo["api"]
headers = {"X-Kanban": "web"}
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.set_default_timeout(10000)
    request = page.request
    assert request.post(api + "/auth/login", headers=headers, data=demo["users"][0]).ok
    board = request.post(
        api + "/boards",
        headers=headers,
        data={"title": "Бэклог " + token_hex(5), "icon": "box", "color": "#0685de"},
    ).json()
    path = api + "/boards/" + board
    title = "Добавить быстрый ввод идей"
    try:
        page.goto(api.removesuffix("/api/v1") + "/boards/" + board)

        def view(name):
            page.locator(".toggle").get_by_text(name, exact=True).click()

        view("Бэклог")
        page.get_by_label("Новая идея или задача").fill(title)
        page.get_by_label("Новая идея или задача").press("Enter")
        row = page.locator(".listrow")
        expect(row).to_have_count(1)
        page.reload()
        expect(row).to_have_count(1)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.screenshot(path=local / "backlog.png")
        row.locator("select").select_option(label="В работе")
        expect(row).to_have_count(0)
        view("Доска")
        expect(page.locator(".lane")).to_have_count(4)
        expect(page.locator(".lane").nth(1)).to_contain_text(title)
        page.set_viewport_size({"width": 1440, "height": 900})
        view("Список")
        row.locator("select").select_option(label="Бэклог")
        expect(row).to_have_count(0)
        view("Бэклог")
        expect(row).to_have_count(1)
        assert len(request.get(path + "/tasks").json()) == 1
        print("Backlog OK")
    finally:
        for t in request.get(path + "/tasks").json():
            if t["title"] == title:
                assert request.delete(api + "/tasks/" + t["id"], headers=headers).ok
        assert request.delete(path, headers=headers).ok
        browser.close()
