"""Check mobile board navigation on the seeded local stack without changing tasks."""

import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

local = Path(__file__).resolve().parents[1] / ".local"
demo = json.loads((local / "demo.json").read_text(encoding="utf-8"))
api = demo["api"]
user = demo["users"][0]

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(
        viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True
    )
    page.set_default_timeout(10000)
    assert page.request.post(
        api + "/auth/login",
        headers={"X-Kanban": "web"},
        data={k: user[k] for k in ("email", "password")},
    ).ok
    page.goto(api.removesuffix("/api/v1") + "/boards")
    page.get_by_role("button", name="Завершить обучение").click()
    page.locator(".tile").filter(has_text="Продуктовый спринт").click()
    page.locator(".card").first.wait_for()
    lanes = page.locator(".lane")
    count = lanes.count()
    assert count >= 3

    def aligned(index: int) -> None:
        page.wait_for_function(
            """i => {
              const box = document.querySelector('.lanes');
              const lane = box.children[i].getBoundingClientRect();
              return Math.abs(lane.x-box.getBoundingClientRect().x)<1 &&
                Math.abs(lane.width-box.clientWidth)<1;
            }""",
            arg=index,
        )

    cdp = page.context.new_cdp_session(page)

    def swipe(dx: int, dy: int, fraction=0.55) -> None:
        rect = lanes.nth(1).locator(".cards").bounding_box()
        assert rect
        x, y = rect["x"] + rect["width"] * fraction, rect["y"] + rect["height"] * 0.7
        for i in range(11):
            cdp.send(
                "Input.dispatchTouchEvent",
                {
                    "type": "touchMove" if i else "touchStart",
                    "touchPoints": [{"x": x + dx * i / 10, "y": y + dy * i / 10}],
                },
            )
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})

    aligned(0)
    toolbar = page.locator(".toolbar")
    search = toolbar.get_by_label("Поиск на доске", exact=True)
    filters = toolbar.get_by_role("button", name="Фильтры доски")
    expect(search).to_be_hidden()
    top = lanes.first.bounding_box()
    assert top and top["y"] < 175
    print("Column top:", top["y"])
    toolbar.get_by_role("button", name="Поиск задач на текущей доске").click()
    expect(search).to_be_focused()
    search.fill("Поиск")
    filters.click()
    expect(search).to_be_hidden()
    priority = toolbar.get_by_label("Приоритет")
    expect(priority).to_be_visible()
    priority.select_option("high")
    filters.click()
    expect(filters).to_have_text("1")
    expect(priority).to_be_hidden()
    filters.click()
    toolbar.get_by_text("Сбросить", exact=False).click()
    filters.click()
    expect(lanes.first.get_by_label("Предыдущая колонка")).to_be_disabled()
    lanes.first.get_by_label("Следующая колонка").click()
    aligned(1)
    page.screenshot(path=local / "mobile-columns.png")
    swipe(0, -145, 0.94)
    page.wait_for_function("document.querySelectorAll('.cards')[1].scrollTop>0")
    aligned(1)
    swipe(-182, 0)
    aligned(2)
    lanes.nth(2).get_by_label("Предыдущая колонка").click()
    aligned(1)
    lanes.nth(1).get_by_label("Выбрать колонку").select_option(index=count - 1)
    aligned(count - 1)
    expect(lanes.last.get_by_label("Следующая колонка")).to_be_disabled()
    page.get_by_text("Список", exact=True).click()
    expect(page.locator(".column-switcher")).to_have_count(0)
    page.get_by_text("Доска", exact=True).click()
    page.set_viewport_size({"width": 320, "height": 680})
    aligned(0)
    filters.click()
    assert toolbar.evaluate("el=>el.scrollWidth<=el.clientWidth")
    assert toolbar.evaluate("""el=>el.querySelector('select').getBoundingClientRect().top >=
      el.querySelector('.toggle').getBoundingClientRect().bottom""")
    filters.click()
    assert lanes.first.evaluate("el=>el.scrollWidth<=el.clientWidth")
    page.set_viewport_size({"width": 1440, "height": 900})
    expect(page.locator(".column-switcher").first).to_be_hidden()
    expect(search).to_be_visible()
    expect(priority).to_be_visible()
    expect(lanes.nth(1)).to_be_in_viewport()
    browser.close()
    print("Mobile board navigation OK")
