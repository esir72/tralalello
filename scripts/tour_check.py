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

        def step(title, shot=None):
            expect(tip.locator("h2")).to_have_text(title)
            page.wait_for_timeout(270)
            if shot:
                page.screenshot(path=local / f"tour-{width}-{shot}.png")
            assert tip.evaluate("""el=>{
              const a=el.getBoundingClientRect(),b=document.querySelector('.tour-light').getBoundingClientRect()
              return a.right<=innerWidth && a.left>=0 && a.bottom<=innerHeight+1 && a.top>=0 &&
               (a.bottom<=b.top || b.bottom<=a.top || a.left>=b.right || b.left>=a.right)
            }"""), title

        def primary():
            tip.locator(".primary").click()

        step("Начнём с доски", "home")
        primary()
        step("Добавьте задачу", "add")
        primary()
        expect(page.locator(".sheet")).to_be_visible()
        expect(tip).to_have_count(0)
        page.keyboard.press("Escape")
        step("Удерживайте карточку" if mobile else "Всё о задаче", "task")
        primary()
        expect(page.locator(".sheet")).to_be_visible()
        page.keyboard.press("Escape")
        if mobile:
            step("Как работают свайпы", "zones")
            primary()
            step("Смените колонку", "switch")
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
    fresh.goto(base + "/boards")
    tip = fresh.locator(".tour-tip")
    expect(tip).to_contain_text("Создайте первую доску")
    tip.locator(".primary").click()
    expect(fresh.get_by_role("dialog")).to_be_visible()
    fresh.keyboard.press("Escape")
    tip.get_by_text("Пропустить").click()
    fresh.reload()
    expect(fresh.get_by_text("Пока нет досок")).to_be_visible()
    expect(tip).to_have_count(0)
    assert fresh.request.post(api + "/auth/logout", headers=headers).ok
    print("New account and skip OK")
    browser.close()
