"""Check popup transitions without making any changes to boards."""

import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

local = Path(__file__).resolve().parents[1] / ".local"
demo = json.loads((local / "demo.json").read_text(encoding="utf-8"))
api = demo["api"]
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page()
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    assert page.request.post(
        api + "/auth/login", headers={"X-Kanban": "web"}, data=demo["users"][0]
    ).ok
    page.goto(api.removesuffix("/api/v1") + "/boards")
    page.get_by_role("button", name="Завершить обучение").click()
    for reduced in (False, True):
        page.emulate_media(reduced_motion="reduce" if reduced else "no-preference")
        page.locator('[data-tour="create-board"]').first.click()
        modal = page.locator(".modal")
        expect(modal).to_have_css("animation-name", "none" if reduced else "popup-in")
        page.keyboard.press("Escape")
        expect(modal).to_have_count(0)
    page.emulate_media(reduced_motion="no-preference")
    page.locator('[data-tour="board"]').first.click()
    trigger = page.locator('[aria-label^="Колонка "]').first
    trigger.click()
    menu = page.locator(".menu")
    expect(menu).to_have_css("animation-name", "popup-in")
    page.keyboard.press("Escape")
    expect(menu).to_have_count(0)
    expect(trigger).to_be_focused()
    page.locator('[data-tour="add"]').first.click()
    sheet = page.locator(".sheet")
    expect(sheet).to_have_css("animation-name", "sheet-in")
    sheet.get_by_text("Отмена", exact=True).click()
    expect(sheet).to_have_count(0)
    page.set_viewport_size({"width": 390, "height": 844})
    card = page.locator(".card-content").first
    card.click()
    sheet.locator("textarea").first.wait_for()
    page.wait_for_timeout(300)
    # Inspect the exit at a fixed point to avoid timing-dependent frame counts.
    progress = sheet.evaluate("""async node => {
        const card = document.querySelector('.card-content')
        const top = card.getBoundingClientRect().top
        node.querySelector('[aria-label="Закрыть"]').click()
        const exit = node.getAnimations().find(a => a.effect.getTiming().fill === "forwards")
        exit.pause()
        exit.currentTime = exit.effect.getTiming().duration * .85
        const fraction = node.getBoundingClientRect().left / innerWidth
        exit.finish()
        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))
        return [fraction, card.getBoundingClientRect().top - top]
    }""")
    assert 0.9 < progress[0] <= 1 and abs(progress[1]) < 1, progress
    expect(sheet).to_have_count(0)
    assert not errors, errors
    browser.close()
    print("Dialog, reduced motion, menu focus and sheet OK")
