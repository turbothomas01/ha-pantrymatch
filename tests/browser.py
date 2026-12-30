from pathlib import Path

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 320, "height": 700})
    page.set_default_timeout(3000)
    page.goto(Path("preview.html").resolve().as_uri())
    assert page.locator("ha-card").count() == 3
    assert not page.locator("#list").count()
    assert page.locator("a img").count() >= 1
    page.locator("summary").first.click()
    page.get_by_label("Sugar", exact=True).uncheck()
    page.locator(".add").first.click()
    assert page.evaluate("lists") == {
        "todo.shopping": [],
        "todo.other": ["Milk", "Butter"],
    }
    assert page.locator("pantrymatch-panel").evaluate(
        "(e)=>e.scrollWidth<=e.clientWidth"
    )
    page.locator("#limit").select_option("0")
    assert page.locator("ha-card").count() == 1
    page.locator("#limit").select_option("3")
    assert page.locator("#settings, #settings-form").count() == 0
    page.get_by_text("I made this", exact=False).first.click()
    page.locator("input[type=number]").first.fill("1")
    page.locator("form button[type=submit]").first.click()
    page.get_by_text("Deducted: Basil").wait_for()
    b.close()
    print("Mobile, filters, selective add and duplicate check passed")
