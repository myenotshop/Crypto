"""Run on the offline export with Playwright and Chromium."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import sys,shutil

with sync_playwright() as api:
    browser=api.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('google-chrome'),args=['--no-sandbox'])
    for width,height in ((1240,860),(390,844),(320,720)):
        page=browser.new_page(viewport=dict(width=width,height=height))
        errors=[]
        page.on('pageerror',lambda err: errors.append(str(err)))
        page.on('request',lambda req: errors.append(req.url) if not req.url.startswith('file:') else None)
        page.clock.install()
        page.goto(Path(sys.argv[1]).resolve().as_uri())
        assert not errors,errors
        assert page.locator('#list tr').count()==3
        assert page.locator('#report').is_hidden()
        assert 'TEST-A#1' in page.locator('#symbol').inner_text()
        assert 'Итог после' not in page.locator('body').inner_text()
        for i in range(8):
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),width
            if i==2:
                page.click('#pause')
                clock=page.locator('#clock').inner_text()
                page.reload()
                assert page.locator('#clock').inner_text()==clock
                assert page.locator('#pause').inner_text()=='Продолжить'
                page.click('#pause')
            if i<7:
                page.clock.fast_forward(3700 if not i else 1900)
        assert page.locator('#report').is_visible()
        assert '+6' in page.locator('#title').inner_text()
        assert '107' in page.locator('#account').inner_text()
        page.reload()
        assert '+6' in page.locator('#title').inner_text()
        if len(sys.argv)>2:
            page.screenshot(path=sys.argv[2]+'/'+str(width)+'.png',full_page=True)
        page.click('#restart')
        page.click('#next')
        assert page.locator('#pause').inner_text()=='Продолжить'
        assert not errors,errors
        print(width,height,'OK')
        page.close()
    browser.close()
