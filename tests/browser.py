from pathlib import Path

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 320, "height": 700})
    page.set_default_timeout(3000)
    page.goto(Path("preview.html").resolve().as_uri())
    assert page.locator("ha-card").count() == 2
    page.locator("summary").click()
    assert page.locator(".add").is_disabled()
    page.locator("#list").select_option("todo.other")
    page.get_by_label("Sugar", exact=True).uncheck()
    page.locator(".add").click()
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
    page.locator("#settings").click()
    page.locator("#priority").check()
    page.locator("#default_list").select_option("todo.other")
    page.locator("#days").fill("5")
    page.get_by_text("Save settings", exact=True).click()
    page.get_by_text("Use soon:", exact=False).first.wait_for()
    assert page.locator("#list").input_value() == "todo.other"
    page.locator("#settings").click()
    assert page.locator("#days").input_value() == "5"
    page.locator("#cancel").click()
    b.close()
    print("Mobile, filters, selective add and duplicate check passed")
