"""Check owner-only deletion and task retention on temporary boards."""

import json
from pathlib import Path
from secrets import token_hex

from playwright.sync_api import expect, sync_playwright

local = Path(__file__).resolve().parents[1] / ".local"
demo = json.loads((local / "demo.json").read_text(encoding="utf-8"))
api = demo["api"]
headers = {"X-Kanban": "web"}
home = api.removesuffix("/api/v1") + "/boards"
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    a, b = [browser.new_page(viewport={"width": 390, "height": 844}) for i in range(2)]
    for p, u in zip([a, b], demo["users"], strict=True):
        p.set_default_timeout(10000)
        assert p.request.post(api + "/auth/login", headers=headers, data=u).ok
    req = a.request
    titles = ["Проверка " + token_hex(5) for i in range(2)]
    boards = []
    tasks = []
    try:
        for title in titles:
            res = req.post(
                api + "/boards",
                headers=headers,
                data={"title": title, "icon": "box", "color": "#0685de"},
            )
            assert res.ok
            boards.append(res.json())
        path = api + "/boards/" + boards[0]
        assert req.post(
            path + "/members",
            headers=headers,
            data={"email": demo["users"][1]["email"]},
        ).ok
        backlog = req.put(path + "/backlog", headers=headers).json()
        for title in titles:
            res = req.post(
                path + "/tasks", headers=headers, data={"title": title, "cid": backlog}
            )
            assert res.ok
            tasks.append(api + "/tasks/" + res.json())
        cid = req.get(api + "/boards/" + boards[1] + "/columns").json()[0]["id"]
        assert req.post(
            tasks[1] + "/placements/" + boards[1], headers=headers, data={"cid": cid}
        ).ok
        b.goto(home)
        b.get_by_role("button", name="Завершить обучение").click()
        b.locator(".tile").filter(has_text=titles[0]).wait_for()
        label = "Удалить доску " + titles[0]
        expect(b.get_by_label(label)).to_have_count(0)
        assert b.request.delete(path, headers=headers).status == 403
        a.goto(home)
        a.get_by_role("button", name="Завершить обучение").click()
        a.get_by_label(label).click()
        dialog = a.get_by_role("dialog")
        expect(dialog).to_contain_text(titles[0])
        a.screenshot(path=local / "delete-dialog.png")
        dialog.get_by_text("Отмена").click()
        a.locator(".tile").filter(has_text=titles[0]).click()
        a.get_by_label("Настройки доски").click()
        a.get_by_role("menuitem", name="Удалить доску").click()
        dialog.get_by_role("button", name="Удалить доску").click()
        expect(a).to_have_url(home)
        expect(a.locator(".tile").filter(has_text=titles[0])).to_have_count(0)
        assert req.get(tasks[0]).json()["placements"] == []
        assert any(t["title"] == titles[0] for t in req.get(api + "/inbox").json())
        assert [p["board_id"] for p in req.get(tasks[1]).json()["placements"]] == [
            boards[1]
        ]
        a.get_by_label("Удалить доску " + titles[1]).click()
        dialog.get_by_role("button", name="Удалить доску").click()
        expect(a.locator(".tile").filter(has_text=titles[1])).to_have_count(0)
        print("Owner, cancel, deletion and retention OK")
    finally:
        for url in tasks:
            assert req.delete(url, headers=headers).ok
        for board in req.get(api + "/boards").json():
            if board["id"] in boards:
                assert req.delete(api + "/boards/" + board["id"], headers=headers).ok
        browser.close()
