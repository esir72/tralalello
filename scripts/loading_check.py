"""Exercise slow startup, retry and connection loss against the local demo."""

import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

local = Path(__file__).resolve().parents[1] / ".local"
demo = json.loads((local / "demo.json").read_text(encoding="utf-8"))
api = demo["api"]
url = api.removesuffix("/api/v1") + "/boards"

with sync_playwright() as pw:
    for engine, width, height in [(pw.webkit, 390, 844), (pw.chromium, 1366, 768)]:
        browser = engine.launch()
        page = browser.new_page(
            viewport={"width": width, "height": height},
            has_touch=width < 500,
            is_mobile=width < 500,
        )
        page.set_default_timeout(8000)
        assert page.request.post(
            api + "/auth/login", headers={"X-Kanban": "web"}, data=demo["users"][0]
        ).ok
        pending = []
        page.route("**/api/v1/auth/me", lambda route: pending.append(route), times=1)
        page.goto(url, wait_until="domcontentloaded")
        expect(page.locator(".startup h1")).to_have_text("Тралалелло")
        page.wait_for_timeout(450)
        assert page.locator(".startup img").evaluate("img => img.naturalWidth > 0")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.screenshot(path=local / f"loading-{width}.png")
        page.emulate_media(reduced_motion="reduce")
        expect(page.locator(".startup img")).to_have_css("animation-name", "none")
        pending.pop().fulfill(status=503, json={})
        retry = page.get_by_role("button", name="Попробовать снова")
        expect(retry).to_be_visible()
        page.screenshot(path=local / f"retry-{width}.png")
        page.route("**/api/v1/boards", lambda route: pending.append(route), times=1)
        retry.click()
        expect(page.locator(".loading-board")).to_be_visible()
        pending.pop().continue_()
        page.get_by_label("Завершить обучение").click()
        page.locator(".tile").first.click()
        lane = page.locator(".lane").first
        expect(lane).to_be_visible()
        page.context.set_offline(True)
        notice = page.get_by_role("status").filter(has_text="Нет сети")
        expect(notice).to_contain_text("Нет сети")
        expect(lane).to_be_visible()
        page.screenshot(path=local / f"offline-{width}.png")
        page.context.set_offline(False)
        expect(notice).to_be_hidden()
        expect(lane).to_be_visible()
        browser.close()
        print(engine.name, "startup, retry, skeleton, offline and recovery OK")
