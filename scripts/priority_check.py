"""Exercise priority ribbons and ordering on temporary cards in the seeded board."""

import json
from pathlib import Path
from secrets import token_hex

from playwright.sync_api import expect, sync_playwright

local = Path(__file__).resolve().parents[1] / ".local"
demo = json.loads((local / "demo.json").read_text(encoding="utf-8"))
api = demo["api"]
user = demo["users"][0]
headers = {"X-Kanban": "web"}
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 920})
    page.set_default_timeout(12000)
    request = page.request
    assert request.post(
        api + "/auth/login",
        headers=headers,
        data={k: user[k] for k in ("email", "password")},
    ).ok
    board = next(
        b
        for b in request.get(api + "/boards").json()
        if b["title"] == "Продуктовый спринт"
    )
    path = "/boards/" + board["id"]
    cid = request.get(api + path + "/columns").json()[0]["id"]
    prefix = token_hex(4)
    urls = []
    try:
        for i, priority in enumerate(["low", "normal", "high", "low"]):
            title = (
                [
                    "Сверить макет",
                    "Согласовать текст",
                    "Проверить оплату",
                    "Выбрать иконки",
                ][i]
                + " "
                + prefix
            )
            res = request.post(
                api + path + "/tasks",
                headers=headers,
                data={"title": title, "cid": cid},
            )
            assert res.ok
            urls.append(api + "/tasks/" + res.json())
            assert request.patch(
                urls[-1],
                headers=headers,
                data={
                    "title": title,
                    "description": "",
                    "version": 1,
                    "fields": {
                        "priority": priority,
                        "due": None,
                        "labels": [],
                        "checklist": [],
                        "assignee": "keep",
                    },
                },
            ).ok
        page.goto(api.removesuffix("/api/v1") + path + "?q=" + prefix)
        cards = page.locator(".lane").first.locator(".card")
        expect(cards).to_have_count(4)
        ribbons = """els => els.map(el=>{
            const mark = getComputedStyle(el, "::before");
            return [getComputedStyle(el).backgroundColor,
                    mark.content === "none" ? null : mark.backgroundColor];
        })"""
        white = "rgb(255, 255, 255)"
        expected = [
            [white, "rgb(228, 100, 112)"],
            [white, "rgb(81, 191, 162)"],
            [white, None],
            [white, None],
        ]
        assert cards.evaluate_all(ribbons) == expected
        page.locator(".lane").first.screenshot(path=local / "priorities.png")
        page.get_by_text("Список", exact=True).click()
        rows = page.locator(".listrow")
        expect(rows).to_have_count(4)
        assert rows.evaluate_all(ribbons) == expected
        rows.last.locator("a").click()
        page.locator("select[name=priority]").select_option("high")
        page.locator(".sheet").get_by_text("Сохранить", exact=True).click()
        expect(rows.nth(1)).to_have_attribute("data-priority", "high")
        page.get_by_text("Доска", exact=True).click()
        expect(cards.nth(1)).to_contain_text("Выбрать иконки")
        first = cards.first.bounding_box()
        second = cards.nth(1).bounding_box()
        assert first and second
        page.mouse.move(second["x"] + 50, second["y"] + 25)
        page.mouse.down()
        page.mouse.move(first["x"] + 50, first["y"] + 12, steps=15)
        with page.expect_response(
            lambda r: "/placements/" in r.url and r.request.method == "PATCH"
        ) as patch:
            page.mouse.up()
        assert patch.value.ok
        page.reload()
        expect(cards.first).to_contain_text("Выбрать иконки")
        print("Priority ribbons, sorting, editing and drag OK")
    finally:
        for url in urls:
            assert request.delete(url, headers=headers).ok
        browser.close()
