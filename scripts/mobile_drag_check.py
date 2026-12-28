"""Verify touch gestures and persisted placements on a disposable local board."""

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
    page = browser.new_page(
        viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True
    )
    page.set_default_timeout(10000)
    request = page.request
    assert request.post(api + "/auth/login", headers=headers, data=demo["users"][0]).ok
    board = request.post(
        api + "/boards",
        headers=headers,
        data={"title": "Перенос " + token_hex(5), "icon": "box", "color": "#0685de"},
    ).json()
    path = api + "/boards/" + board
    title = "Добавить быстрый ввод идей"
    try:
        columns = request.get(path + "/columns").json()
        tid = request.post(
            path + "/tasks",
            headers=headers,
            data={"title": title, "cid": columns[0]["id"]},
        ).json()
        page.goto(api.removesuffix("/api/v1") + "/boards/" + board)
        cdp = page.context.new_cdp_session(page)
        card = page.locator(".drag-card")
        menu = page.locator(".card-actions")
        bin_button = page.locator(".backlog-target")

        def touch(kind, x=None, y=None):
            cdp.send(
                "Input.dispatchTouchEvent",
                {
                    "type": "touch" + kind,
                    "touchPoints": [] if x is None else [{"x": x, "y": y}],
                },
            )

        lanes = page.locator(".lane")

        def aligned(i):
            expect(lanes.nth(i)).to_be_in_viewport(ratio=0.98)

        def hold():
            expect(card).to_be_in_viewport()
            box = card.bounding_box()
            touch("Start", 195, box["y"] + 24)
            expect(menu).to_be_visible()

        def slide(end, start=265):
            box = card.bounding_box()
            y = box["y"] + 24
            touch("Start", start, y)
            for i in range(1, 11):
                touch("Move", start + (end - start) * i / 10, y)

        def moved(i, release):
            with page.expect_response(
                lambda r: "/placements/" in r.url and r.request.method == "PATCH"
            ) as patch:
                release()
            assert patch.value.ok
            item = request.get(api + "/tasks/" + tid).json()
            assert item["placements"][0]["column_id"] == columns[i]["id"]
            expect(menu).to_have_count(0)
            expect(page.locator(".sheet")).to_have_count(0)
            expect(lanes.nth(i)).to_contain_text(title)

        aligned(0)
        expect(card).to_be_in_viewport()
        card.locator(".card-content").tap()
        expect(page.locator(".sheet")).to_be_visible()
        page.keyboard.press("Escape")
        expect(page.locator(".sheet")).to_have_count(0)
        slide(25, 195)
        touch("End")
        aligned(1)
        lanes.nth(1).get_by_label("Предыдущая колонка").click()
        aligned(0)
        confirm = page.locator(".swipe-confirm")
        slide(340)
        touch("End")
        expect(confirm).to_contain_text(columns[1]["title"])
        assert (
            request.get(api + "/tasks/" + tid).json()["placements"][0]["column_id"]
            == columns[0]["id"]
        )
        page.screenshot(path=local / "short-swipe.png")
        touch("Start", 275, card.bounding_box()["y"] + 24)
        touch("End")
        expect(confirm).to_have_count(0)
        expect(page.locator(".sheet")).to_have_count(0)
        page.route(
            "**/placements/*",
            lambda route: route.fulfill(
                status=409, json={"message": "Конфликт версий"}
            ),
            times=1,
        )
        slide(353)
        touch("End")
        expect(confirm).to_be_visible()
        confirm.tap()
        expect(page.get_by_text("Конфликт версий")).to_be_visible()
        expect(card).to_be_in_viewport()
        expect(page.locator(".gesture-notice")).to_have_count(0)
        slide(353)
        touch("End")
        moved(1, confirm.tap)
        aligned(0)
        lanes.first.get_by_label("Следующая колонка").click()
        aligned(1)
        slide(160)
        touch("End")
        expect(confirm).to_contain_text(columns[0]["title"])
        moved(0, confirm.tap)
        lanes.nth(1).get_by_label("Предыдущая колонка").click()
        aligned(0)
        slide(350, 52)
        expect(card).to_have_attribute("data-ready", "true")
        page.screenshot(path=local / "full-swipe.png")
        moved(1, lambda: touch("End"))
        lanes.first.get_by_label("Следующая колонка").click()
        aligned(1)
        slide(42, 330)
        moved(0, lambda: touch("End"))
        lanes.nth(1).get_by_label("Предыдущая колонка").click()
        aligned(0)
        hold()
        touch("End")
        expect(menu).to_be_visible()
        expect(menu.locator("button:disabled")).to_have_count(1)
        page.screenshot(path=local / "gesture-menu.png")
        moved(1, lambda: menu.get_by_text(columns[1]["title"]).tap())
        lanes.first.get_by_label("Следующая колонка").click()
        aligned(1)
        hold()
        touch("Cancel")
        expect(menu).to_have_count(0)
        hold()
        target = menu.locator('[data-action="backlog-drop"] span')
        box = target.bounding_box()
        touch("Move", box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        expect(menu.locator('[data-action="backlog-drop"]')).to_have_attribute(
            "data-hover", "true"
        )
        page.screenshot(path=local / "gesture-backlog.png")
        with page.expect_response(
            lambda r: "/placements/" in r.url and r.request.method == "PATCH"
        ) as patch:
            touch("End")
        assert patch.value.ok
        expect(card).to_have_count(0)
        bin_button.tap()
        expect(page.locator(".listrow")).to_contain_text(title)
        print("Touch gestures OK")
    finally:
        for t in request.get(path + "/tasks").json():
            if t["title"] == title:
                assert request.delete(api + "/tasks/" + t["id"], headers=headers).ok
        assert request.delete(path, headers=headers).ok
        browser.close()
