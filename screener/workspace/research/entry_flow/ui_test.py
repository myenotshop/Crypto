import sys, os
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"), args=["--no-sandbox"])
    p = b.new_page(viewport={"width": 1240, "height": 1080})
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.context.set_offline(True)
    p.set_default_timeout(4000)
    p.goto(Path(sys.argv[1]).resolve().as_uri())
    print(p.locator("#coverage").inner_text(), p.locator("#score").inner_text())
    for w in [1240, 390, 320]:
        p.set_viewport_size({"width": w, "height": 1080})
        p.wait_for_timeout(80)
        assert p.evaluate("document.documentElement.scrollWidth") <= w
        p.screenshot(path=f"check{w}.png")
        if w == 1240:
            im = Image.open(f"check{w}.png")
            im.thumbnail((640, 560))
            im.save("sm.png")
    assert p.locator("svg g").count() == 19
    p.click("#blind")
    assert p.locator("svg g").count() == 13
    p.click("#next")
    p.click("#prev")
    p.select_option("#period", "05")
    p.click('tr[data-k="base"] button')
    assert "3493" in "".join(p.locator("#coverage").inner_text().split())
    p.click('tr[data-k="all3"] button')
    for pool in ["bad", "drop", "saved", "lost", "pass"]:
        p.select_option("#pool", pool)
        assert p.locator("svg g").count() == 13
    p.select_option("#symbol", "ETH")
    p.select_option("#direction", "1")
    p.select_option("#depth", "1")
    p.click("#reset")
    p.select_option("#mode", "r")
    assert "ретест" in p.locator("#level").inner_text()
    p.select_option("#period", "06")
    assert p.locator("svg g").count() == 19
    p.click("#reset")
    with p.expect_download() as d:
        p.click("#csv")
    print("export", len(d.value.path().read_text().splitlines()) - 1)
    assert not errors, errors
    b.close()
