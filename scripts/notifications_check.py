"""Check live notifications against a seeded local stack. Delete only the temporary card."""

import json
from pathlib import Path
from secrets import token_hex

from playwright.sync_api import expect, sync_playwright

local = Path(__file__).resolve().parents[1] / ".local"
demo = json.loads((local / "demo.json").read_text(encoding="utf-8"))
api = demo["api"]
base = api.removesuffix("/api/v1")
expect.set_options(timeout=12000)
headers = {"X-Kanban": "web"}

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chromium")
    pages = []
    for i, user in enumerate(demo["users"]):
        page = browser.new_page(viewport={"width": 390 if i else 1440, "height": 844})
        page.set_default_timeout(12000)
        page.context.grant_permissions(["notifications"], origin=base)
        assert page.request.post(
            api + "/auth/login",
            headers=headers,
            data={k: user[k] for k in ("email", "password")},
        ).ok
        page.goto(base + "/boards")
        page.locator(".tile").filter(has_text="Продуктовый спринт").click()
        page.locator(".card").first.wait_for()
        pages.append(page)
    def send_comment(page):
        button = page.get_by_role("button", name="Отправить", exact=True)
        expect(button.locator("svg")).to_be_visible()
        expect(button).to_have_text("")
        assert button.evaluate("b => b.offsetHeight === b.form.querySelector('input').offsetHeight")
        button.click()

    a, b = pages
    a.evaluate("""() => {
        window.received = [];
        window.Notification = new Proxy(Notification,{construct(target,args) {
          window.received.push(args[0]); return Reflect.construct(target,args);
        }})
    }""")
    a.locator(".noticebell:visible").click()
    a.get_by_text("Включить уведомления браузера", exact=True).click()
    a.keyboard.press("Escape")
    bid = a.url.split("/boards/")[1].split("?")[0]
    board = api + "/boards/" + bid
    title = "Уведомления " + token_hex(4)
    cid = a.request.get(board + "/columns").json()[0]["id"]
    task = (
        api
        + "/tasks/"
        + a.request.post(
            board + "/tasks", headers=headers, data=dict(title=title, cid=cid)
        ).json()
    )
    try:
        a.locator(".card").filter(has_text=title).click()
        who = b.request.get(api + "/auth/me").json()
        a.locator("select[name=assignee]").select_option(who["id"])
        a.locator(".sheet").get_by_text("Сохранить", exact=True).click()
        expect(b.locator(".notice-toast")).to_contain_text(title)
        b.locator(".noticebell:visible").click()
        b.locator(".notice-item").filter(has_text=title).first.click()
        b.get_by_label("Комментарий", exact=True).fill("Когда релиз?")
        send_comment(b)
        expect(a.locator(".notice-toast")).to_contain_text("Когда релиз?")
        assert "Новый комментарий" in a.evaluate("window.received")
        a.reload()
        a.locator(".noticebell:visible").click()
        row = a.locator(".notice-item").filter(has_text=title).first
        expect(row).to_have_attribute("data-unread", "true")
        a.screenshot(path=local / "notifications-desktop.png")
        row.click()
        expect(a.locator("article[data-target=true]")).to_contain_text("Когда релиз?")
        b.keyboard.press("Escape")
        a.get_by_label("Комментарий", exact=True).fill("@")
        a.get_by_text("@" + who["name"], exact=True).click()
        a.get_by_label("Комментарий", exact=True).press_sequentially("В пятницу")
        send_comment(a)
        expect(b.locator(".notice-toast")).to_contain_text("Вас упомянули")
        b.locator(".noticebell:visible").click()
        expect(b.locator(".notice-item").filter(has_text=title)).to_have_count(2)
        b.screenshot(path=local / "notifications-mobile.png")
        b.locator(".notice-item").filter(has_text=title).first.click()
        expect(b.locator("article[data-target=true]")).to_contain_text("В пятницу")
        print("Notifications OK")
    finally:
        assert a.request.delete(task, headers=headers).ok
        browser.close()
