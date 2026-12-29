"""Check live activity and independent read positions on temporary boards."""

import json
from pathlib import Path
from secrets import token_hex

from playwright.sync_api import expect, sync_playwright

local = Path(__file__).resolve().parents[1] / ".local"
demo = json.loads((local / "demo.json").read_text(encoding="utf-8"))
api = demo["api"]
assert api.startswith("http://localhost:")
headers = {"X-Kanban": "web"}
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 1366, "height": 850})
    a = browser.new_context().request
    b = page.request
    for client, user in zip((a, b), demo["users"], strict=True):
        assert client.post(api + "/auth/login", headers=headers, data=user).ok
    uid = b.get(api + "/auth/me").json()["id"]
    boards = []

    def create(name):
        bid = a.post(
            api + "/boards",
            headers=headers,
            data={
                "title": name + " " + token_hex(2),
                "icon": "rocket",
                "color": "#0685de",
            },
        ).json()
        path = api + "/boards/" + bid
        boards.append(path)
        assert a.post(
            path + "/members",
            headers=headers,
            data={"email": demo["users"][1]["email"]},
        ).ok
        return bid, path, a.get(path + "/columns").json()[0]["id"]

    def stats(client, bid):
        board = next(
            row for row in client.get(api + "/boards").json() if row["id"] == bid
        )
        return tuple(
            board[k]
            for k in ("new_tasks", "new_comments", "new_files", "latest_activity")
        )

    try:
        first, path, cid = create("Запуск продукта")
        second, other, cid2 = create("Редакция")
        page.goto(api.removesuffix("/api/v1") + "/boards")
        page.get_by_role("button", name="Завершить обучение").click()
        link = page.locator(f'.tile[href="/boards/{first}"]')
        nav = page.locator(f'.navitem[href="/boards/{first}"]')
        expect(link.locator(".board-activity")).to_have_count(0)
        tid = a.post(
            path + "/tasks",
            headers=headers,
            data={"title": "Готовим анонс", "cid": cid},
        ).json()
        task = api + "/tasks/" + tid
        assert a.post(
            task + "/comments", headers=headers, data={"message": "Первый вариант"}
        ).ok
        old = stats(b, first)[3]
        assert a.post(
            task + "/placements/" + second, headers=headers, data={"cid": cid2}
        ).ok
        assert a.post(
            task + "/comments", headers=headers, data={"message": "Согласовано"}
        ).ok
        assert a.post(
            task + "/attachments",
            headers=headers,
            multipart={
                "file": {
                    "name": "brief.txt",
                    "mimeType": "text/plain",
                    "buffer": b"brief",
                }
            },
        ).ok
        assert stats(a, first) == (0, 0, 0, None)
        assert stats(b, first)[:3] == (1, 2, 1)
        assert stats(b, second)[:3] == (1, 1, 1)
        for container in (link, nav):
            expect(container.locator(".board-activity b")).to_have_text(["1", "2", "1"])
        link.scroll_into_view_if_needed()
        page.screenshot(path=local / "activity.png")
        assert b.post(path + "/seen", headers=headers, data={"through": old}).ok
        assert stats(b, first)[:3] == (0, 1, 1)
        expect(nav.locator(".board-activity b")).to_have_text(["1", "1"])
        link.click()
        expect(page.locator(".card").first).to_be_visible()
        expect(nav.locator(".board-activity")).to_have_count(0)
        assert stats(b, first) == (0, 0, 0, None)
        assert stats(b, second)[:3] == (1, 1, 1)
        page.set_viewport_size({"width": 390, "height": 844})
        page.get_by_label("Открыть меню").click()
        expect(
            page.locator(f'.navitem[href="/boards/{second}"]:visible .board-activity b')
        ).to_have_text(["1", "1", "1"])
        assert a.delete(other + "/members/" + uid, headers=headers).ok
        assert b.post(
            other + "/seen", headers=headers, data={"through": old}
        ).status in (403, 404)
        assert not any(row["id"] == second for row in b.get(api + "/boards").json())
        print("Activity counters, snapshots, mobile menu and access OK")
    finally:
        for path in reversed(boards):
            assert a.delete(path, headers=headers).ok
        browser.close()
