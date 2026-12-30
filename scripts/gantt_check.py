"""Check task scheduling on a disposable board in the local demo."""

import json
from datetime import date, timedelta
from pathlib import Path
from secrets import token_hex

from playwright.sync_api import expect, sync_playwright

root = Path(__file__).parents[1]
demo = json.loads((root / ".local/demo.json").read_text(encoding="utf-8"))
api = demo["api"]
assert api.startswith(("http://localhost:", "http://127.0.0.1:"))
headers = {"X-Kanban": "web"}

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 1280, "height": 780})
    page.set_default_timeout(6000)
    request = page.request

    def post(path, body):
        response = request.post(api + path, headers=headers, data=body)
        assert response.ok, response.status
        return response.json()

    post("/auth/login", demo["users"][0])
    bid = post(
        "/boards",
        {"title": "План релиза " + token_hex(3), "color": "#2378BD", "icon": "rocket"},
    )
    path = "/boards/" + bid
    ids = []
    try:
        cols = request.get(api + path + "/columns").json()
        today = date.today()
        for i, title in enumerate(
            [
                "Согласовать макеты",
                "Разработка",
                "Проверка релиза",
                "Релиз",
                "Разобрать отзывы",
            ]
        ):
            props = {
                "priority": "normal",
                "labels": ["Продукт"],
                "checklist": [],
                "assignee": "keep",
                "due": str(today + timedelta(days=2 + i * 2)) if i < 4 else None,
                "start_date": str(today + timedelta(days=i * 2))
                if i in (0, 2)
                else None,
            }
            ids.append(
                post(
                    path + "/tasks",
                    {
                        "title": title,
                        "cid": cols[[0, 1, 2, 3, 2][i]]["id"],
                        "fields": props,
                    },
                )
            )
        # Exercise the same placement endpoint used by drag-and-drop.
        move = api + "/tasks/" + ids[3] + "/placements/" + bid
        for version, stage in enumerate([1, 3], 1):
            assert request.patch(
                move,
                headers=headers,
                data={"cid": cols[stage]["id"], "version": version},
            ).ok
        page.goto(api.removesuffix("/api/v1") + path)
        page.get_by_role("button", name="Гант", exact=True).click()
        expect(page.locator(".g-bar")).to_have_count(4)
        expect(page.locator(".g-actual")).to_have_count(2)
        expect(page.locator(".g-done")).to_have_count(1)
        page.get_by_text("Только с датами").click()
        expect(page.locator(".g-track")).to_have_count(4)
        page.get_by_text("Только с датами").click()
        page.screenshot(path=root / ".local/gantt-desktop.png")
        rect = (
            page.locator(".g-task")
            .filter(has_text="Разобрать отзывы")
            .locator(".g-track")
            .bounding_box()
        )
        assert rect
        x, y, w = rect["x"], rect["y"] + 14, rect["width"] / 14
        page.mouse.move(x + 6.5 * w, y)
        page.mouse.down()
        page.mouse.move(x + 3.5 * w, y, steps=6)
        page.mouse.up()
        expect(page.locator("input[name=start_date]")).to_have_value(
            str(today + timedelta(days=2))
        )
        expect(page.locator("input[name=due]")).to_have_value(
            str(today + timedelta(days=5))
        )
        page.get_by_role("button", name="Сохранить", exact=True).click()
        expect(page.locator(".g-bar")).to_have_count(5)
        page.reload()
        expect(page.locator(".g-bar")).to_have_count(5)
        page.locator(".g-name").first.click()
        expect(page.locator("input[name=start_date]")).to_have_value(str(today))
        page.keyboard.press("Escape")
        expect(page.get_by_role("dialog")).to_have_count(0)
        page.set_viewport_size({"width": 375, "height": 812})
        page.reload()
        expect(page.locator(".g-header span")).to_have_count(7)
        page.screenshot(path=root / ".local/gantt-mobile.png")
        for width in (320, 375, 430):
            page.set_viewport_size({"width": width, "height": 812})
            assert page.locator(".toolbar").evaluate(
                "el=>el.scrollWidth<=el.clientWidth+1"
            ), width
        page.locator(".g-track").first.click()
        page.get_by_text("Убрать даты").click()
        expect(page.locator(".g-bar")).to_have_count(4)
        expect(page.locator(".g-actual")).to_have_count(2)
        row = page.locator(".g-task").filter(has_text="Разработка")
        row.locator(".g-track").click()
        page.locator("input[name=due]").fill(str(today - timedelta(days=1)))
        page.get_by_role("button", name="Сохранить", exact=True).click()
        expect(row.locator(".g-late")).to_be_visible()
        expect(row.locator(".g-overdue")).to_have_text("+1 д.")
        print("Gantt scheduling OK")
    finally:
        for tid in ids:
            request.delete(api + "/tasks/" + tid, headers=headers)
        request.delete(api + path, headers=headers)
        request.post(api + "/auth/logout", headers=headers)
        browser.close()
