"""Check mobile navigation and ensure the last card stays accessible."""

import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

local = Path(__file__).resolve().parents[1] / ".local"
demo = json.loads((local / "demo.json").read_text(encoding="utf-8"))
api = demo["api"]
headers = {"X-Kanban": "web"}
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(
        viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True
    )
    page.set_default_timeout(7000)
    assert page.request.post(
        api + "/auth/login", headers=headers, data=demo["users"][0]
    ).ok
    page.goto(api.removesuffix("/api/v1") + "/boards")
    page.get_by_label("Завершить обучение").tap()
    nav = page.locator(".bottom-nav")
    page.locator(".tile").first.tap()
    expect(page.locator(".lane").first).to_be_visible()
    for width, height in [(390, 844), (320, 568), (760, 720)]:
        page.set_viewport_size({"width": width, "height": height})
        expect(nav.locator("[aria-current=page]")).to_have_text("Доски")
        assert nav.evaluate("""n=>{
          const box=n.getBoundingClientRect()
          return box.bottom<=innerHeight-12 && box.left>=12 && n.scrollWidth<=n.clientWidth &&
            [...n.children].every(c=>c.clientHeight>=44 && c.scrollWidth<=c.clientWidth)
        }""")
        assert nav.evaluate("""n=>getComputedStyle(n).backdropFilter.includes('blur')
          && [...n.children].every(c=>getComputedStyle(c).backgroundColor==='rgba(0, 0, 0, 0)')""")
        if width == 390:
            page.wait_for_timeout(350)
            page.screenshot(path=local / "mobile-bottom-nav.png")
        button = page.locator(".lane").first.locator(".newtask")
        button.evaluate("el=>el.scrollIntoView({block:'end',behavior:'instant'})")
        box = button.bounding_box()
        assert box["y"] + box["height"] <= nav.bounding_box()["y"] + 1
    page.set_viewport_size({"width": 390, "height": 844})
    # Capture transient states too: an input focused for a single frame
    # can already start opening the phone keyboard.
    page.evaluate("""() => {
      window.tabIssues = [];
      const dock = document.querySelector('.bottom-nav');
      const top = dock.getBoundingClientRect().top;
      function check() {
        if (document.querySelector('input:focus,textarea:focus,[role=dialog]'))
          tabIssues.push("unexpected input or dialog");
        if (document.querySelector("main").textContent.includes("Загрузка…"))
          tabIssues.push("loading flash");
        if (Math.abs(dock.getBoundingClientRect().top-top)>1)
          tabIssues.push("moving dock");
        window.tabFrame = requestAnimationFrame(check);
      }
      check();
    }""")
    for path in ("/inbox", "/mine", "/boards"):
        link = nav.locator(f'a[href="{path}"]')
        link.tap()
        expect(link).to_have_attribute("aria-current", "page")
        page.wait_for_function("""()=> {
          const n=document.querySelector('.bottom-nav')
          const active=n.querySelector('[aria-current=page]')
          const lens=new DOMMatrix(getComputedStyle(n,'::before').transform)
          return Math.abs(lens.m41+5-active.offsetLeft)<1
        }""")
    for path in ("/mine", "/inbox", "/boards") * 2:
        nav.locator(f'a[href="{path}"]').tap()
    expect(nav.locator('[aria-current="page"]')).to_have_text("Доски")
    issues = page.evaluate("() => {cancelAnimationFrame(tabFrame); return tabIssues}")
    assert not issues, set(issues)
    nav.locator(".searchbutton").tap()
    expect(page.get_by_label("Поиск", exact=True)).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.get_by_role("dialog")).to_have_count(0)
    page.set_viewport_size({"width": 1366, "height": 800})
    expect(nav).to_be_hidden()
    expect(page.locator("aside .searchbutton")).to_be_visible()
    page.request.post(api + "/auth/logout", headers=headers)
    browser.close()
    print("Bottom nav OK")
