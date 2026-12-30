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

        page.locator(".newtask").first.click()
        expect(page.locator(".sheet [name=due]")).to_be_visible()
        expect(page.locator(".sheet input[type=date]")).to_have_count(1)
        page.get_by_text("Отмена", exact=True).click()
        assert request.get(path + "/tasks").json() == []
        view("Бэклог")
        page.get_by_label("Новая идея или задача").fill(title)
        page.get_by_label("Новая идея или задача").press("Enter")
        expect(page.locator(".sheet [name=title]")).to_have_value(title)
        page.keyboard.press("Escape")
        expect(page.locator(".sheet")).to_have_count(0)
        row = page.locator(".listrow")
        expect(row).to_have_count(1)
        page.reload()
        expect(page.locator(".toggle")).to_be_visible()
        expect(page.locator(".sheet")).to_have_count(0)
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
        [original] = request.get(path + "/tasks").json()
        row.locator("a").click()
        page.get_by_text("Вытащить из бэклога").click()
        page.locator("[name=destination]").select_option(label="В работе")
        page.locator("[name=due]").fill("2027-01-15")
        page.locator("[name=priority]").select_option("high")
        page.get_by_text("Сохранить и вернуть на доску").click()
        expect(row).to_have_count(0)
        [planned] = request.get(path + "/tasks").json()
        assert planned["due"] == "2027-01-15" and planned["priority"] == "high"
        view("Доска")
        card = page.locator(".lane").nth(1).locator(".card")
        expect(card).to_contain_text(title)
        target = page.locator(".backlog-target")
        start = card.bounding_box()
        end = target.bounding_box()
        page.mouse.move(start["x"] + 50, start["y"] + 25)
        page.mouse.down()
        page.mouse.move(start["x"] + 65, start["y"] + 25, steps=4)
        page.mouse.move(
            end["x"] + end["width"] / 2, end["y"] + end["height"] / 2, steps=25
        )
        expect(target).to_have_attribute("data-over", "true")
        page.screenshot(
            path=local / "drop.png", clip={"x": 0, "y": 0, "width": 1000, "height": 400}
        )
        with page.expect_response(
            lambda r: "/placements/" in r.url and r.request.method == "PATCH"
        ) as patch:
            page.mouse.up()
        assert patch.value.ok
        expect(card).to_have_count(0)
        [returned] = request.get(path + "/tasks").json()
        assert (
            returned["id"] == original["id"]
            and returned["due"] is None
            and returned["priority"] == "high"
        )
        view("Бэклог")
        row.locator("a").click()
        expect(page.locator("[name=due]")).to_have_value("")
        print("Backlog OK")
    finally:
        for t in request.get(path + "/tasks").json():
            if t["title"] == title:
                assert request.delete(api + "/tasks/" + t["id"], headers=headers).ok
        assert request.delete(path, headers=headers).ok
        browser.close()
