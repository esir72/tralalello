"""Check owner and guest invite flows on a disposable board. Never log invite URLs."""

import json
from pathlib import Path
from secrets import token_hex

from playwright.sync_api import expect, sync_playwright

local = Path(__file__).resolve().parents[1] / ".local"
demo = json.loads((local / "demo.json").read_text(encoding="utf-8"))
api = demo["api"]
base = api.removesuffix("/api/v1")
headers = {"X-Kanban": "web"}
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    owner = browser.new_page(viewport={"width": 360, "height": 800})
    guest = browser.new_page(viewport={"width": 390, "height": 844})
    for page in [owner, guest]:
        page.set_default_timeout(10000)
    request = owner.request
    assert request.post(api + "/auth/login", headers=headers, data=demo["users"][0]).ok
    title = "Приглашение " + token_hex(4)
    bid = request.post(
        api + "/boards",
        headers=headers,
        data={"title": title, "icon": "box", "color": "#0685de"},
    ).json()
    path = api + "/boards/" + bid
    try:
        owner.add_init_script("""Object.defineProperty(navigator,'clipboard',{
            value:{writeText:async value=>{window.copied=value}}
        })""")
        owner.goto(base + "/boards/" + bid)
        owner.get_by_role("button", name="Завершить обучение").click()
        owner.get_by_label("Пригласить", exact=True).click()
        create = owner.get_by_text("Создать ссылку", exact=True)
        create.click()
        field = owner.get_by_label("Ссылка-приглашение")
        link = field.input_value()
        assert link.startswith(base + "/invite#")
        assert owner.locator(".modal").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
        owner.keyboard.press("Escape")
        owner.get_by_label("Пригласить", exact=True).click()
        owner.get_by_text("Отозвать", exact=True).click()
        expect(owner.get_by_text("Отозвать", exact=True)).to_have_count(0)
        guest.goto(link)
        expect(
            guest.get_by_text("Войдите или создайте аккаунт", exact=False)
        ).to_be_visible()
        guest.locator("input[type=email]").fill(demo["users"][1]["email"])
        guest.locator("input[type=password]").fill(demo["users"][1]["password"])
        guest.get_by_text("Войти", exact=True).click()
        expect(guest.get_by_role("alert")).to_contain_text("отозвана")
        create.click()
        url = field.input_value()
        assert url != link
        owner.get_by_label("Скопировать приглашение").click()
        expect(owner.get_by_text("Скопировано", exact=True)).to_be_visible()
        assert owner.evaluate(
            "window.copied === document.querySelector('input[readonly]').value"
        )
        guest.goto(url)
        expect(guest.get_by_role("heading", name=title)).to_be_visible()
        assert len(request.get(path + "/members").json()) == 1
        guest.get_by_text("Присоединиться", exact=True).click()
        expect(guest.get_by_label("Участники", exact=True)).to_be_visible()
        assert guest.url == base + "/boards/" + bid
        expect(owner.get_by_text("Отозвать", exact=True)).to_have_count(0)
        assert len(request.get(path + "/members").json()) == 2
        guest.goto(url)
        expect(guest.get_by_role("alert")).to_contain_text("использована")
        print("Invite links OK")
    finally:
        assert request.delete(path, headers=headers).ok
        browser.close()
