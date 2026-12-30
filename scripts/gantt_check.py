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
        scroll = page.locator(".g-scroll")
        initial = scroll.evaluate("el=>el.scrollLeft")
        group_button = page.locator(".g-group-name button").first
        for expanded in ("false", "true"):
            group_button.click()
            expect(group_button).to_have_attribute("aria-expanded", expanded)
            assert scroll.evaluate("el=>el.scrollLeft") == initial
        page.screenshot(path=root / ".local/gantt-desktop.png")
        page.get_by_label("Показать задачи").select_option("dates")
        expect(page.locator(".g-track")).to_have_count(4)
        page.get_by_label("Показать задачи").select_option("unscheduled")
        expect(page.locator(".g-track")).to_have_count(1)
        page.get_by_label("Показать задачи").select_option("all")
        for group in ("assignee", "label", "none", "stage"):
            page.get_by_label("Группировка").select_option(group)
            expect(page.locator(".g-track")).to_have_count(5)
        for scale in ("Недели", "Месяцы", "Дни"):
            page.get_by_role("button", name=scale, exact=True).click()
            expect(page.locator(".g-scale [aria-pressed=true]")).to_have_text(scale)
        page.get_by_text("Сегодня", exact=True).click()
        row = page.locator(".g-task").filter(has_text="Разобрать отзывы")
        cell = page.locator(".g-ticks [data-today=true]").bounding_box()
        assert cell
        x, w = cell["x"] + cell["width"] / 2, cell["width"]

        def drag(a, b):
            rect = row.locator(".g-track").bounding_box()
            assert rect
            y = rect["y"] + 14
            with page.expect_response(
                lambda r: r.request.method == "PATCH" and ids[-1] in r.url
            ) as reply:
                page.mouse.move(a, y)
                page.mouse.down()
                page.mouse.move(b, y, steps=6)
                page.mouse.up()
            assert reply.value.ok
            expect(page.get_by_text("Отменить", exact=True)).to_be_visible()

        def dates(first, last):
            result = request.get(api + "/tasks/" + ids[-1]).json()
            assert result["start_date"] == str(today + timedelta(days=first)), result[
                "start_date"
            ]
            assert result["due"] == str(today + timedelta(days=last)), result["due"]

        drag(x + 5 * w, x + 2 * w)
        dates(2, 5)
        expect(page.locator(".g-bar")).to_have_count(5)
        drag(x + 3 * w, x + 4 * w)
        dates(3, 6)
        drag(x + 6.5 * w - 4, x + 7.5 * w - 4)
        dates(3, 7)
        drag(x + 2.5 * w + 4, x + 1.5 * w + 4)
        dates(2, 7)
        page.get_by_text("Отменить", exact=True).click()
        expect(page.locator(".g-toast")).to_have_count(0)
        dates(3, 7)
        page.reload()
        expect(page.locator(".g-bar")).to_have_count(5)
        page.locator(".g-name").first.click()
        expect(page.locator("input[name=start_date]")).to_have_value(str(today))
        page.keyboard.press("Escape")
        expect(page.get_by_role("dialog")).to_have_count(0)
        page.set_viewport_size({"width": 375, "height": 812})
        page.reload()
        expect(page.locator(".g-ticks [data-today=true]")).to_be_in_viewport()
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
