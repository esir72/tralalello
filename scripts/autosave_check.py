"""Check autosave on dismissal on a disposable board in the local demo."""

import json
from pathlib import Path
from secrets import token_hex

from playwright.sync_api import expect, sync_playwright

root = Path(__file__).parents[1]
demo = json.loads((root / ".local/demo.json").read_text(encoding="utf-8"))
api = demo["api"]
assert api.startswith(("http://localhost:", "http://127.0.0.1:"))
headers = {"X-Kanban": "web"}

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 1280, "height": 780})
    page.set_default_timeout(6000)
    request = page.request

    def post(path, body):
        response = request.post(api + path, headers=headers, data=body)
        assert response.ok, response.status
        return response.json()

    post("/auth/login", demo["users"][0])
    bid = post(
        "/boards",
        {
            "title": "Автосохранение " + token_hex(3),
            "color": "#2378BD",
            "icon": "rocket",
        },
    )
    path = "/boards/" + bid
    ids = []
    try:
        cols = request.get(api + path + "/columns").json()
        tid = post(
            path + "/tasks",
            {
                "title": "Макеты",
                "cid": cols[0]["id"],
                "fields": {
                    "start_date": "2027-01-10",
                    "due": "2027-01-15",
                    "priority": "normal",
                    "labels": [],
                    "checklist": [],
                    "assignee": "keep",
                },
            },
        )
        ids.append(tid)
        url = api.removesuffix("/api/v1") + path + "?task=" + tid
        endpoint = api + "/tasks/" + tid
        form = page.locator(".task-editor")
        title = form.locator("[name=title]")
        close = page.get_by_role("button", name="Закрыть", exact=True)
        for i in range(5):
            if i == 3:
                page.set_viewport_size({"width": 390, "height": 812})
            page.goto(url)
            expect(title).to_have_value("Макеты" if i < 2 else f"Правка {i - 1}")
            expect(form.locator("input[type=date]")).to_have_count(1)
            deadline = form.get_by_label("Дедлайн")
            if i == 2:
                deadline.fill("2027-01-05")
            if i == 3:
                deadline.fill("")
            before = request.get(endpoint).json()["version"]
            if i:
                title.fill(f"Правка {i}")
            if i == 1:
                page.keyboard.press("Escape")
            elif i == 2:
                page.mouse.click(15, 100)
            elif i == 3:
                page.locator(".sheet").evaluate("""el=>{
                    const moves = [["touchstart",50], ["touchmove",320], ["touchend",320]];
                    for (const [type,x] of moves) {
                        const touch = new Touch({identifier:1,target:el,clientX:x,clientY:100});
                        el.dispatchEvent(new TouchEvent(type,{bubbles:true,touches:[touch]}));
                    }
                }""")
            elif i == 4:
                page.route(
                    endpoint,
                    lambda route: (
                        route.fulfill(status=409, json={"detail": "Конфликт"})
                        if route.request.method == "PATCH"
                        else route.continue_()
                    ),
                )
                close.click()
                expect(
                    page.get_by_text("Закрыть без сохранения", exact=True)
                ).to_be_visible()
                expect(title).to_have_value("Правка 4")
                page.unroute(endpoint)
                close.click()
            else:
                close.click()
            expect(form).to_have_count(0)
            saved = request.get(endpoint).json()
            assert saved["due"] == (
                "2027-01-15" if i < 2 else "2027-01-05" if i == 2 else None
            )
            assert saved["start_date"] == ("2027-01-10" if i < 2 else None)
            assert saved["version"] == before + bool(i)
            assert saved["title"] == (f"Правка {i}" if i else "Макеты")
        print("Autosave OK")
    finally:
        for tid in ids:
            request.delete(api + "/tasks/" + tid, headers=headers)
        request.delete(api + path, headers=headers)
        request.post(api + "/auth/logout", headers=headers)
        browser.close()
