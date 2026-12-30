"""Exercise desktop board panning on the seeded stack without moving tasks."""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

demo = json.loads(
    (Path(__file__).parents[1] / ".local/demo.json").read_text(encoding="utf-8")
)
api = demo["api"]
headers = {"X-Kanban": "web"}

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 1080, "height": 720})
    user = demo["users"][0]
    assert page.request.post(
        api + "/auth/login",
        headers=headers,
        data={k: user[k] for k in ("email", "password")},
    ).ok
    try:
        page.goto(api.removesuffix("/api/v1") + "/boards")
        page.locator(".tile").filter(has_text="Продуктовый спринт").click()
        strip = page.locator(".lanes")
        page.locator(".card").first.wait_for()
        mouse = page.mouse

        def offset() -> int:
            return strip.evaluate("el => el.scrollLeft")

        for selector in (
            ".card-content",
            ".lanehead",
            ".boardspace h1",
            ".toolbar",
            ".lanes",
        ):
            strip.evaluate("el => el.scrollLeft = 0")
            box = page.locator(selector).first.bounding_box()
            assert box
            x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            if selector == ".lanes":
                first = page.locator(".lane").first.bounding_box()
                assert first
                x = first["x"] + first["width"] + 6
            mouse.move(x, y)
            mouse.down(button="middle")
            mouse.move(x - 100, y + 15, steps=4)
            assert offset() == 100, (selector, offset())
            mouse.move(x - 40, y)
            assert offset() == 40
            assert not page.locator(".dragging").count()
            mouse.up(button="middle")
            mouse.move(x, y)
            assert offset() == 40 and not page.locator("[data-panning]").count()
        mouse.down(button="middle")
        page.evaluate("window.dispatchEvent(new Event('blur'))")
        mouse.move(x - 60, y)
        mouse.up(button="middle")
        assert offset() == 40
        card = page.locator(".card-content").first
        card.hover()
        mouse.down()
        mouse.move(530, 360, steps=6)
        page.locator(".dragging").first.wait_for(state="attached", timeout=2500)
        page.keyboard.press("Escape")
        mouse.up()
        page.locator(".dragging").first.wait_for(state="detached")
        card.hover()
        mouse.wheel(0, 100)
        page.wait_for_function(
            "document.querySelector('.cards').scrollTop > 0", timeout=2500
        )
        card.click()
        page.get_by_role("dialog").first.wait_for(timeout=4000)
        print("Desktop board panning OK")
    finally:
        page.request.post(api + "/auth/logout", headers=headers)
        browser.close()
