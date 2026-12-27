"""Exercise compact labels on a disposable board in a seeded local workspace."""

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
    try:
        cols = request.get(path + "/columns").json()
        labels = [
            "Дизайн",
            "Разработка",
            "Тестирование",
            "Продукт",
            "Исследование",
            "Баг",
            "Бэкенд",
            "Фронтенд",
        ]
        for title, n in [("Согласовать макет профиля", 3), ("Подготовить релиз", 8)]:
            data = {
                "title": title,
                "cid": cols[0]["id"],
                "fields": {
                    "priority": "high",
                    "assignee": "keep",
                    "labels": labels[:n],
                    "checklist": [],
                    "due": None,
                },
            }
            assert request.post(path + "/tasks", headers=headers, data=data).ok
        page.set_viewport_size({"width": 1440, "height": 920})
        page.goto(api.removesuffix("/api/v1") + "/boards/" + board)
        strips = page.locator(".label-strip")
        expect(strips).to_have_count(11)
        assert (
            len(
                set(
                    strips.evaluate_all(
                        "els=>els.map(e=>getComputedStyle(e).backgroundColor)"
                    )
                )
            )
            == 8
        )
        expect(strips.first).to_have_css("height", "8px")
        cards = page.locator(".cards").first
        cards.screenshot(path=local / "labels-compact.png")
        toggle = page.locator(".label-toggle").first
        toggle.click()
        expect(page.locator(".sheet")).to_have_count(0)
        expect(page.locator(".card-labels .label")).to_have_count(11)
        cards.screenshot(path=local / "labels-expanded.png")
        page.reload()
        expect(toggle).to_have_attribute("aria-pressed", "true")
        page.keyboard.press(";")
        expect(strips).to_have_count(11)
        toggle.press("Enter")
        expect(toggle).to_have_attribute("aria-pressed", "true")
        page.set_viewport_size({"width": 360, "height": 800})
        toggle.click()
        expect(strips).to_have_count(11)
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.locator(".card strong").first.click()
        expect(page.locator(".sheet")).to_be_visible()
        page.keyboard.press("Escape")
        page.locator(".toggle").get_by_text("Список", exact=True).click()
        expect(page.locator(".listrow .label")).to_have_count(11)
        print("Compact labels OK")
    finally:
        for t in request.get(path + "/tasks").json():
            assert request.delete(api + "/tasks/" + t["id"], headers=headers).ok
        assert request.delete(path, headers=headers).ok
        browser.close()
