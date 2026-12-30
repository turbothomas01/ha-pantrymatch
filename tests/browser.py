from pathlib import Path

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 320, "height": 700})
    page.set_default_timeout(3000)
    page.goto(Path("preview.html").resolve().as_uri())
    heading = page.locator(".heading h2").inner_text()
    assert heading in [
        "What shall we cook?",
        "What’s on the menu?",
        "Hungry for ideas?",
        "Let’s raid the pantry!",
        "What takes your fancy?",
    ]
    assert not page.get_by_text("Matches check ingredient names", exact=False).count()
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
    toggle = page.get_by_role("button", name="Filters")
    search = page.locator('input[type="search"]')
    assert (
        toggle.count() == 1
        and search.is_hidden()
        and page.locator("#limit").is_hidden()
    )
    toggle.press("Enter")
    assert toggle.get_attribute("aria-expanded") == "true"
    search.fill("nomatch")
    assert page.locator(".heading h2").inner_text() == heading
    search.press("Escape")
    assert search.is_hidden() and toggle.evaluate("e=>e.matches(':focus')")
    assert toggle.inner_text() == "Filters (1)" and not page.locator("ha-card").count()
    toggle.click()
    assert search.input_value() == "nomatch"
    search.fill("")
    page.locator("#limit").select_option("0")
    assert page.locator("ha-card").count() == 1
    page.locator("#limit").select_option("3")
    assert page.locator("#settings, #settings-form").count() == 0
    page.get_by_text("I made this", exact=False).first.click()
    page.locator("input[type=number]").first.fill("1")
    page.locator("form button[type=submit]").first.click()
    page.get_by_text("Deducted: Basil").wait_for()
    page.reload()
    panel = page.locator("pantrymatch-panel")
    panel.evaluate(
        """el=>{el.data.meals=Array.from({length:12},(_,i)=>({...el.data.meals[0],title:'Meal '+i}));}"""
    )
    for n in range(1, 11):
        panel.evaluate("(el,n)=>{el.data.result_count=n;el.draw()}", n)
        assert page.locator("ha-card").count() == n
    toggle.click()
    search.fill("Meal 11")
    assert page.locator("ha-card").count() == 1
    b.close()
    print("Mobile, filters, selective add and duplicate check passed")
