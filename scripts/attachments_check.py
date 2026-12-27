"""Exercise attachments on a disposable board in a seeded local workspace."""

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
    title = "Добавить быстрый ввод идей"
    try:
        page.goto(api.removesuffix("/api/v1") + "/boards/" + board)

        page.locator(".newtask").first.click()
        page.locator(".sheet [name=title]").fill(title)
        page.locator(".sheet textarea").fill("Описание")
        page.locator(".sheet [name=priority]").select_option("high")
        picker = page.locator("input[type=file]")
        files = [
            {"name": "план.txt", "mimeType": "text/plain", "buffer": b"plan"},
            {
                "name": "notes.bin",
                "mimeType": "application/octet-stream",
                "buffer": b"notes",
            },
        ]
        picker.set_input_files(files)
        assert page.locator(".sheet").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
        page.route(
            "**/attachments",
            lambda route: route.fulfill(status=503, body="{}"),
            times=1,
        )
        page.get_by_text("Создать задачу", exact=True).click()
        page.get_by_text("Продолжить загрузку", exact=True).click()
        expect(page.locator(".sheet")).to_have_count(0)
        [task] = request.get(path + "/tasks").json()
        assert task["priority"] == "high" and task["description"] == "Описание"
        page.locator(".card").filter(has_text=title).click()
        link = page.get_by_role("link", name="план.txt")
        expect(link).to_be_visible()
        with page.expect_download() as downloaded:
            link.click()
        file = downloaded.value
        assert (
            file.suggested_filename == "план.txt"
            and file.path().read_bytes() == b"plan"
        )
        page.on("dialog", lambda dialog: dialog.accept())
        page.get_by_label("Удалить notes.bin").click()
        expect(page.get_by_role("link", name="notes.bin")).to_have_count(0)
        picker.set_input_files(files[1])
        expect(page.get_by_role("link", name="notes.bin")).to_be_visible()
        page.reload()
        expect(link).to_be_visible()
        assert page.locator(".sheet").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
        page.locator(".file-picker").scroll_into_view_if_needed()
        page.screenshot(path=local / "files.png")
        print("Attachments OK")
    finally:
        for t in request.get(path + "/tasks").json():
            if t["title"] == title:
                assert request.delete(api + "/tasks/" + t["id"], headers=headers).ok
        assert request.delete(path, headers=headers).ok
        browser.close()
