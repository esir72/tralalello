"""Check global task lookup across seeded boards in desktop and phone layouts."""

import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

local = Path(__file__).resolve().parents[1] / ".local"
demo = json.loads((local / "demo.json").read_text(encoding="utf-8"))
api = demo["api"]
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.set_default_timeout(10000)
    request = page.request
    assert request.post(
        api + "/auth/login", headers={"X-Kanban": "web"}, data=demo["users"][0]
    ).ok
    boards = request.get(api + "/boards").json()
    task = next(
        t
        for t in request.get(api + "/tasks?limit=100").json()
        if t["placements"] and len(t["title"]) > 30
    )
    number = str(task["number"])
    other = next(
        b for b in boards if all(p["board_id"] != b["id"] for p in task["placements"])
    )
    url = api.removesuffix("/api/v1") + "/boards/" + other["id"]
    page.goto(url)
    page.get_by_role("button", name="Завершить обучение").click()
    local_field = page.get_by_label("Поиск на доске", exact=True)
    local_field.fill("#" + number)
    local_field.press("Enter")
    expect(page.locator(".sheet [name=title]")).to_have_value(task["title"])
    page.keyboard.press("Escape")
    page.keyboard.press("Control+k")
    search = page.get_by_label("Поиск", exact=True)
    expect(search).to_have_count(1)
    search.fill(number)
    hits = page.locator(".modal a")
    expect(hits).to_have_count(1)
    expect(hits).to_contain_text(task["title"])
    search.fill("№ " + number)
    search.press("Enter")
    expect(page.locator(".sheet [name=title]")).to_have_value(task["title"])
    page.keyboard.press("Escape")
    page.set_viewport_size({"width": 360, "height": 800})
    page.locator(".bottom-nav .searchbutton").click()
    expect(hits.first).to_be_visible()
    assert page.locator(".modal a small").evaluate_all(
        """els=>els.length>0&&els.every(el=>el.offsetHeight<=parseFloat(getComputedStyle(el).lineHeight)+1)"""
    )
    assert page.locator(".modal").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
    page.screenshot(path=local / "search.png")
    search.fill(task["title"])
    expect(hits.first).to_contain_text(task["title"])
    search.fill("#0")
    expect(page.get_by_text("Ничего не найдено")).to_be_visible()
    browser.close()
    print("Cross-board search OK")
