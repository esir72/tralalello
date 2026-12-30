"""Verify board icon selection and persistence on a disposable board."""

import json
from pathlib import Path
from secrets import token_hex

from playwright.sync_api import expect, sync_playwright

local = Path(__file__).resolve().parents[1] / ".local"
demo = json.loads((local / "demo.json").read_text(encoding="utf-8"))
api = demo["api"]
headers = {"X-Kanban": "web"}
title = "Иконки " + token_hex(6)
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    page.set_default_timeout(7000)
    request = page.request
    assert request.post(api + "/auth/login", headers=headers, data=demo["users"][0]).ok
    try:
        page.goto(api.removesuffix("/api/v1") + "/boards")
        page.locator('[data-tour="create-board"]:visible').first.tap()
        dialog = page.get_by_role("dialog")
        dialog.locator('input[name="title"]').fill(title)
        icons = dialog.get_by_role("group", name="Иконка доски")
        options = set()
        for category in ("Работа", "Жизнь", "Знаки", "Техника"):
            dialog.get_by_role("button", name=category, exact=True).tap()
            options.update(icons.locator("button").evaluate_all("bs=>bs.map(b=>b.title)"))
        assert len(options) == 48
        icons.get_by_label("Робот").tap()
        for width in (320, 1366, 390):
            page.set_viewport_size({"width": width, "height": 844})
            assert dialog.evaluate("n=>n.scrollWidth<=n.clientWidth")
            assert icons.evaluate("n=>n.scrollWidth<=n.clientWidth")
            page.screenshot(path=local / f"board-icons-{width}.png")
        dialog.get_by_role("button", name="Создать", exact=True).tap()
        expect(page.locator("header h1")).to_have_text(title)
        expect(page.locator("header .lucide-bot")).to_be_visible()
        page.get_by_label("Настройки доски").tap()
        page.get_by_role("menuitem", name="Изменить доску").tap()
        expect(icons.get_by_label("Робот")).to_have_attribute("aria-pressed", "true")
        dialog.get_by_role("button", name="Жизнь").tap()
        icons.get_by_label("Палитра").tap()
        dialog.get_by_text("Сохранить", exact=True).tap()
        expect(page.locator("header .lucide-palette")).to_be_visible()
        page.reload()
        expect(page.locator("header .lucide-palette")).to_be_visible()
        print("48 icons, mobile and desktop layout, create and edit OK")
    finally:
        for board in request.get(api + "/boards").json():
            if board["title"] == title:
                assert request.delete(api + "/boards/" + board["id"], headers=headers).ok
        request.post(api + "/auth/logout", headers=headers)
        browser.close()
