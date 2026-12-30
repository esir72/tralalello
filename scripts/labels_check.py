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
        first = page.locator(".card").first
        other = page.locator(".card").nth(1)
        expect(first.locator(".label")).not_to_have_count(0)
        expect(other.locator(".label")).to_have_count(0)
        expect(other.locator(".label-strip")).not_to_have_count(0)
        cards.screenshot(path=local / "labels-expanded.png")
        page.reload()
        expect(toggle).to_have_attribute("aria-pressed", "true")
        expect(other.locator(".label")).to_have_count(0)
        toggle.press("Enter")
        expect(strips).to_have_count(11)
        page.set_viewport_size({"width": 360, "height": 800})
        page.locator(".card").filter(has_text="Согласовать").locator("strong").click()
        sheet = page.locator(".sheet")
        sheet.get_by_text("Выбрать метки", exact=True).click()
        options = sheet.locator(".label-option")
        expect(options).to_have_count(8)
        picker = sheet.locator(".label-picker")
        for width in (1440, 360):
            page.set_viewport_size({"width": width, "height": 800})
            assert options.evaluate_all("""els=>{
              const rows=new Set(els.map(e=>e.offsetTop))
              return rows.size>1 && rows.size<els.length
            }""")
            assert picker.evaluate("el=>el.scrollWidth<=el.clientWidth+1")
            picker.screenshot(path=local / f"label-chips-{width}.png")
        # Exercise the maximum label length with no convenient word breaks.
        label = options.first.locator("span")
        original = label.text_content()
        label.evaluate("(el,text)=>el.textContent=text", "Ш" * 40)
        assert options.first.evaluate("el=>el.scrollWidth<=el.clientWidth+1")
        assert picker.evaluate("el=>el.scrollWidth<=el.clientWidth+1")
        label.evaluate("(el,text)=>el.textContent=text", original)
        product = options.filter(has_text="Продукт")
        product.click()
        expect(product).to_have_attribute("aria-pressed", "true")
        search = page.get_by_label("Поиск или создание метки")
        search.fill("Архив")
        page.get_by_label("Цвет #55c594").click()
        with page.expect_response(
            lambda r: "/labels?" in r.url and r.request.method == "POST"
        ) as saved:
            page.get_by_text("Создать метку", exact=True).click()
            page.get_by_label("Снять метку Архив").click()
        assert saved.value.ok
        sheet.get_by_text("Выбрать метки", exact=True).click()
        expect(options.filter(has_text="Архив")).to_have_attribute("aria-pressed", "false")
        search.fill("Аналитика")
        page.get_by_label("Цвет #a58aec").click()
        page.locator(".label-picker").scroll_into_view_if_needed()
        page.screenshot(path=local / "picker.png")
        assert sheet.evaluate("el=>el.scrollWidth<=el.clientWidth+1")
        page.get_by_text("Создать метку", exact=True).click()
        page.get_by_text("Сохранить", exact=True).click()
        expect(sheet).to_have_count(0)
        expect(page.locator('[title="Аналитика"] .label-strip')).to_have_css(
            "background-color", "rgb(165, 138, 236)"
        )
        page.reload()
        page.locator(".newtask").first.click()
        sheet.locator("[name=title]").fill("Подключить отчёты")
        sheet.get_by_text("Выбрать метки", exact=True).click()
        expect(options.filter(has_text="Архив")).to_have_css(
            "background-color", "rgb(85, 197, 148)"
        )
        search.fill("аналитика")
        expect(sheet.locator(".label-option")).to_have_count(1)
        expect(sheet.get_by_text("Создать метку", exact=True)).to_have_count(0)
        sheet.locator(".label-option").click()
        search.fill("Тёмная")
        page.get_by_label("Свой цвет").fill("#123456")
        page.get_by_text("Создать метку", exact=True).click()
        sheet.get_by_text("Создать задачу", exact=True).click()
        expect(sheet).to_have_count(0)
        expect(page.locator('[title="Аналитика"] .label-strip')).to_have_count(2)
        expect(page.locator('[title="Тёмная"] .label-strip')).to_have_css(
            "background-color", "rgb(18, 52, 86)"
        )
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.locator(".toggle").get_by_text("Список", exact=True).click()
        expect(page.locator(".listrow .label")).to_have_count(15)
        page.set_viewport_size({"width": 1440, "height": 920})
        page.get_by_label("Метка", exact=True).select_option(label="Аналитика")
        expect(page.locator(".listrow")).to_have_count(2)
        print("Compact labels and picker OK")
    finally:
        for t in request.get(path + "/tasks").json():
            assert request.delete(api + "/tasks/" + t["id"], headers=headers).ok
        assert request.delete(path, headers=headers).ok
        browser.close()
