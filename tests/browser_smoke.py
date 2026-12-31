from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1440, "height": 960})
    page.on("pageerror", lambda err: print("ERROR", err, flush=True))
    page.set_default_timeout(10000)

    def click(name):
        page.get_by_role("button", name=name, exact=True).first.click()

    def shot(name):
        page.wait_for_timeout(1600)
        page.screenshot(path="browser-" + name + ".png")

    page.goto("http://127.0.0.1:8501/")
    page.get_by_text("Welcome back").wait_for()
    shot("login")
    click("Admin")
    page.get_by_text("Recent transactions").wait_for()
    shot("home")
    page.locator("nav button").filter(has_text="Review queue").click()
    page.locator("tbody tr").first.click()
    click("Compare models")
    page.get_by_text("Only logistic", exact=False).wait_for()
    shot("case")
    click("Close")
    click("Risk map")
    shot("map")
    click("Model lab")
    page.get_by_text("Gradient boosting", exact=True).wait_for()
    click("Reports")
    with page.expect_download() as dl:
        click("PDF")
    assert dl.value.suggested_filename == "FraudShield.pdf"
    click("Sign out")
    click("Customer")
    page.get_by_text("My account").wait_for()
    page.set_viewport_size({"width": 390, "height": 844})
    shot("phone")
    click("Send money")
    click("Request verification code")
    code = page.locator("#otp").inner_text()
    page.locator("input[name=code]").fill(code)
    click("Confirm transfer")
    page.get_by_text("Transfer to priya", exact=True).first.wait_for()
    shot("transfer")
    print("PASS browser workflows", flush=True)
    b.close()
