"""Walk the real tour on a seeded board without changing project data."""

import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

local = Path(__file__).resolve().parents[1] / ".local"
demo = json.loads((local / "demo.json").read_text(encoding="utf-8"))
api = demo["api"]
base = api.removesuffix("/api/v1")
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    headers = {"X-Kanban": "web"}

    def tour(width):
        mobile = width < 760
        page = browser.new_page(
            viewport={"width": width, "height": 568 if width == 320 else 840},
            is_mobile=mobile,
            has_touch=mobile,
        )
        page.set_default_timeout(7000)
        assert page.request.post(
            api + "/auth/login", headers=headers, data=demo["users"][0]
        ).ok
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        writes = []
        page.on(
            "request", lambda r: writes.append(r.method) if r.method != "GET" else None
        )
        page.goto(base + "/boards")
        tip = page.locator(".tour-tip")
        expect(page.locator(".tile").first).to_be_visible()
        page.wait_for_timeout(350)
        expect(tip).to_have_count(0)
        if mobile:
            page.get_by_label("Открыть меню").click()
        page.get_by_role("button", name="Обучение", exact=True).click()

        number = 0

        def step(title, shot=None, *, delta=1):
            nonlocal number
            number += delta
            expect(tip.locator("h2")).to_have_text(title)
            page.wait_for_timeout(270)
            if number:
                total = 9 if mobile else 7
                expect(tip.locator("strong.grow")).to_have_text(
                    f"Шаг {number} из {total}"
                )
                expect(tip.locator(".tour-progress [data-active=true]")).to_have_count(
                    number
                )
            if shot:
                page.screenshot(path=local / f"tour-{width}-{shot}.png")
            if page.locator(".practice").count():
                expect(
                    page.locator(".practice-stage, .sample-board")
                ).to_be_in_viewport(ratio=0.99)
                expect(tip).to_be_in_viewport(ratio=0.99)
                return
            assert tip.evaluate("""el=>{
              const a=el.getBoundingClientRect()
              const b=document.querySelector('.tour-light').getBoundingClientRect()
              return a.right<=innerWidth && a.left>=0 && a.bottom<=innerHeight+1 && a.top>=0 &&
               (a.bottom<=b.top || b.bottom<=a.top || a.left>=b.right || b.left>=a.right)
            }"""), title

        def primary():
            tip.locator(".primary").click()

        step("Начнём с доски", "home", delta=0)
        primary()
        step("Добавьте задачу", "add")
        primary()
        expect(page.locator(".sheet")).to_be_visible()
        expect(tip).to_have_count(0)
        page.keyboard.press("Escape")
        if mobile:
            step("Смахните карточку", "zones")
            stage = page.locator(".practice-stage")
            card = stage.locator("[data-card-id]")
            cdp = page.context.new_cdp_session(page)

            def touch(kind, x=None, y=None):
                cdp.send(
                    "Input.dispatchTouchEvent",
                    {
                        "type": "touch" + kind,
                        "touchPoints": [] if x is None else [{"x": x, "y": y}],
                    },
                )

            def swipe(start, end):
                y = card.bounding_box()["y"] + 32
                touch("Start", start, y)
                for i in range(1, 9):
                    touch("Move", start + (end - start) * i / 8, y)
                touch("End")

            swipe(width / 2, 36)
            expect(stage.locator(".practice-page").nth(2)).to_be_in_viewport(ratio=0.98)
            stage.locator(".practice-page").nth(2).get_by_role("button").tap()
            expect(card).to_be_in_viewport(ratio=0.98)
            swipe(40, 120)
            expect(stage.locator(".swipe-confirm")).to_contain_text("Проверка")
            stage.locator(".swipe-confirm").tap()
            step("Удерживайте карточку", "task")
            expect(stage.get_by_role("status")).to_contain_text("Проверка")
            touch("Start", width / 2, card.bounding_box()["y"] + 30)
            menu = page.locator(".card-actions")
            expect(menu).to_be_visible()
            touch("End")
            menu.get_by_text("Готово", exact=True).tap()
            step("Повторим жесты?")
            expect(stage.get_by_role("status")).to_contain_text("Готово")
            swipe(width - 36, 34)
            expect(stage.get_by_role("status")).to_contain_text("Проверка")
            tip.get_by_label("Предыдущий шаг").click()
            step("Удерживайте карточку", delta=-1)
            primary()
            step("Повторим жесты?")
            primary()
            step("Смените колонку", "switch")
            if width == 390:
                touch("Start", width / 2, 610)
                for x in range(width // 2, 32, -14):
                    touch("Move", x, 610)
                touch("End")
            else:
                primary()
        else:
            step("Всё о задаче", "task")
            primary()
            expect(page.locator(".sheet")).to_be_visible()
            page.keyboard.press("Escape")
            step("Перетащите карточку", "desktop-drag")
            sample = page.locator(".sample-card")
            dest = page.locator(".sample-lane").last
            sample.hover()
            page.mouse.down()
            box = dest.bounding_box()
            page.mouse.move(box["x"] + 100, box["y"] + 65, steps=15)
            page.mouse.up()
            expect(dest.locator(".sample-card")).to_be_visible()
            expect(page.locator(".sample-board")).to_contain_text("Получилось")
            page.wait_for_timeout(100)
            sample.focus()
            page.keyboard.press("Space")
            expect(sample).to_have_attribute("data-dragging", "true")
            page.wait_for_timeout(80)
            page.keyboard.press("ArrowLeft")
            expect(page.locator(".sample-lane").first).to_have_attribute(
                "data-over", "true"
            )
            page.keyboard.press("Space")
            expect(
                page.locator(".sample-lane").first.locator(".sample-card")
            ).to_be_visible()
            page.wait_for_timeout(100)
            primary()
        step("Те же задачи списком", "list")
        page.locator("[data-tour=list]").click()
        step("Куда складывать идеи", "backlog")
        primary()
        step("Вернитесь на доску")
        primary()
        step("Найдите любую задачу", "search")
        primary()
        expect(page.get_by_role("dialog")).to_be_visible()
        page.keyboard.press("Escape")
        page.reload()
        expect(page.locator(".toolbar")).to_be_visible()
        expect(tip).to_have_count(0)
        if mobile:
            page.get_by_label("Открыть меню").click()
        page.get_by_role("button", name="Обучение", exact=True).click()
        number = 0
        step("Добавьте задачу")
        page.keyboard.press("Escape")
        expect(tip).to_have_count(0)
        assert not errors, errors
        assert not writes, writes
        assert page.request.post(api + "/auth/logout", headers=headers).ok
        page.close()
        print("Tour OK", width, flush=True)

    for width in (390, 1366, 320):
        tour(width)
    # Simulate the first visit without creating a real account or board.
    fresh = browser.new_page(
        viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True
    )
    fresh.set_default_timeout(5000)
    assert fresh.request.post(
        api + "/auth/login", headers=headers, data=demo["users"][0]
    ).ok
    fresh.route("**/api/v1/boards", lambda route: route.fulfill(json=[]))
    # Hide the real session until the signup form succeeds. No account is created.
    fresh.route("**/api/v1/auth/me", lambda route: route.fulfill(status=401), times=1)
    fresh.route("**/api/v1/auth/register", lambda route: route.fulfill(status=204))
    fresh.goto(base + "/boards")
    fresh.get_by_role("button", name="Создать аккаунт").click()
    fresh.locator('input[name="name"]').fill("Тест")
    fresh.locator('input[type="email"]').fill(demo["users"][0]["email"])
    fresh.locator('input[type="password"]').fill(demo["users"][0]["password"])
    fresh.get_by_role("button", name="Зарегистрироваться").click()
    tip = fresh.locator(".tour-tip")
    expect(tip).to_contain_text("Создайте первую доску")
    tip.locator(".primary").click()
    expect(fresh.get_by_role("dialog")).to_be_visible()
    fresh.keyboard.press("Escape")
    tip.get_by_text("Пропустить").click()
    fresh.reload()
    expect(fresh.get_by_text("Пока нет досок")).to_be_visible()
    fresh.wait_for_timeout(350)
    expect(tip).to_have_count(0)
    fresh.get_by_label("Открыть меню").click()
    fresh.get_by_role("button", name="Обучение", exact=True).click()
    expect(tip).to_be_visible()
    fresh.evaluate("localStorage.clear()")
    fresh.set_viewport_size({"width": 1366, "height": 800})
    fresh.reload()
    expect(fresh.get_by_text("Пока нет досок")).to_be_visible()
    fresh.wait_for_timeout(350)
    expect(tip).to_have_count(0)
    assert fresh.request.post(api + "/auth/logout", headers=headers).ok
    print("New account and skip OK")
    browser.close()
