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
        page.add_init_script("""window.pulses=[];
        Object.defineProperty(navigator,'vibrate',{configurable:true,value:ms=>window.pulses.push(ms)})""")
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

        def slide(end, start=302, dy=0, y=None):
            if y is None:
                y = card.bounding_box()["y"] + 24
            touch("Start", start, y)
            for i in range(1, 11):
                touch("Move", start + (end - start) * i / 10, y + dy * i / 10)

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
        sheet = page.locator(".sheet")
        title_input = sheet.locator('[name="title"]')
        expect(title_input).to_have_value(title)

        def settled():
            sheet.evaluate(
                "node => Promise.all(node.getAnimations().map(a => a.finished))"
            )
            expect(sheet).to_be_visible()

        settled()
        slide(108, 48, y=42)
        touch("End")
        # A second contact on the briefly exposed backdrop must not dismiss.
        touch("Start", 25, 145)
        touch("End")
        settled()
        slide(280, 95, y=145)
        touch("End")
        settled()
        slide(280, 48, y=42)
        touch("Cancel")
        settled()
        title_input.fill(title + "!")
        warnings = []

        def cancel_close(dialog):
            warnings.append(dialog.message)
            dialog.dismiss()

        page.once("dialog", cancel_close)
        slide(280, 48, y=42)
        touch("End")
        settled()
        assert warnings
        expect(title_input).to_have_value(title + "!")
        title_input.fill(title)
        comment = sheet.get_by_label("Комментарий", exact=True)
        comment.fill("Черновик")
        page.once("dialog", cancel_close)
        slide(280, 48, y=32)
        touch("End")
        settled()
        expect(comment).to_have_value("Черновик")
        assert len(warnings) == 2
        comment.fill("")
        sheet.evaluate("node => node.scrollTop = 0")
        slide(62, 48, dy=-240, y=400)
        touch("End")
        expect(sheet).to_be_visible()
        page.wait_for_function("document.querySelector('.sheet').scrollTop > 0")
        sheet.evaluate("node => node.scrollTop = 0")
        page.emulate_media(reduced_motion="reduce")
        slide(280, 48, y=42)
        touch("End")
        expect(page.locator(".sheet")).to_have_count(0)
        page.emulate_media(reduced_motion="no-preference")
        card.locator(".card-content").tap()
        expect(title_input).to_have_value(title)
        settled()
        slide(280, 48, y=42)
        touch("End")
        expect(sheet).to_have_count(0)
        # Below the last task and in an empty lane, both edges must page.
        lane_box = lanes.first.bounding_box()
        blank = lane_box["y"] + lane_box["height"] - 50
        for start, end, destination in [(387, 180, 1), (4, 195, 0)]:
            slide(end, start, y=blank)
            touch("End")
            aligned(destination)
            expect(page.locator(".swipe-confirm")).to_have_count(0)
        expect(lanes.first).to_contain_text(title)
        # The right margin and the rounded edge must not page, even with no previous lane.
        for start in [387, 363, 294]:
            slide(86, start, 32)
            touch("End")
            page.wait_for_timeout(300)
            aligned(0)
            expect(page.locator(".swipe-confirm")).to_have_count(0)
        slide(25, 270)
        touch("End")
        aligned(1)
        lanes.nth(1).get_by_label("Предыдущая колонка").click()
        aligned(0)
        confirm = page.locator(".swipe-confirm")
        slide(168, 4)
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
        slide(206, 386)
        touch("End")
        expect(confirm).to_contain_text(columns[0]["title"])
        moved(0, confirm.tap)
        lanes.nth(1).get_by_label("Предыдущая колонка").click()
        aligned(0)
        slide(350, 27)
        expect(card).to_have_attribute("data-ready", "true")
        page.screenshot(path=local / "full-swipe.png")
        moved(1, lambda: touch("End"))
        lanes.first.get_by_label("Следующая колонка").click()
        aligned(1)
        slide(42, 363)
        moved(0, lambda: touch("End"))
        lanes.nth(1).get_by_label("Предыдущая колонка").click()
        aligned(0)
        hold()
        touch("End")
        expect(menu).to_be_visible()
        expect(menu.locator("button:disabled")).to_have_count(1)
        assert page.evaluate("window.pulses") == [16]
        expect(menu.locator(".action-fan button")).to_have_count(6)
        for column in columns:
            expect(menu.get_by_text(column["title"], exact=True)).to_be_visible()
        page.wait_for_timeout(350)
        page.screenshot(path=local / "gesture-menu.png")
        moved(1, lambda: menu.get_by_text(columns[1]["title"]).tap())
        lanes.first.get_by_label("Следующая колонка").click()
        aligned(1)
        hold()
        touch("Cancel")
        expect(menu).to_have_count(0)
        added = request.put(
            path + "/columns",
            headers=headers,
            data={"title": "На согласовании", "color": "#485dda", "completed": False},
        )
        assert added.ok
        columns = request.get(path + "/columns").json()
        assert len(columns) == 5
        page.set_viewport_size({"width": 320, "height": 568})
        page.reload()
        page.evaluate(
            "delete navigator.vibrate; Object.defineProperty(navigator,'vibrate',{value:undefined})"
        )
        lanes.first.get_by_label("Следующая колонка").click()
        aligned(1)
        hold()
        touch("End")
        expect(menu.locator(".action-fan button")).to_have_count(7)
        page.wait_for_timeout(350)
        for button in menu.locator(".action-fan button").all():
            expect(button).to_be_in_viewport(ratio=0.98)
        page.screenshot(path=local / "gesture-more.png")
        menu.get_by_text("Все колонки").tap()
        options = page.locator(".column-options button")
        expect(options).to_have_count(5)
        page.get_by_label("Назад", exact=True).tap()
        menu.get_by_text("Все колонки").tap()
        moved(4, lambda: options.last.tap())
        lanes.nth(1).get_by_label("Выбрать колонку").select_option(index=4)
        aligned(4)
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
