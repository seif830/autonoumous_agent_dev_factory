from playwright.sync_api import sync_playwright

def browser_run(actions):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        for a in actions:
            if a["action"] == "goto":
                page.goto(a["url"])
            elif a["action"] == "click":
                page.click(a["selector"])
            elif a["action"] == "type":
                page.fill(a["selector"], a["text"])

        html = page.content()
        browser.close()

    return {"html": html}