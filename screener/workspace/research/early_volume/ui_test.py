from pathlib import Path
import os,sys
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM'))
    p=b.new_page(offline=True)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(Path(sys.argv[1]).resolve().as_uri())
    p.set_default_timeout(3000)
    print(errors,p.inner_text('#kpis'))
    assert p.locator('#index option').count()==866
    assert p.locator("#chart rect").count()==25
    if os.getenv("PREVIEW") and p.locator("#chart rect").count():p.locator("#chart").screenshot(path="/tmp/chartHQ.png")
    p.click('#reveal')
    assert p.locator('#chart polyline').count()==2
    for w in [1250,390,320]:
        p.set_viewport_size({'width':w,'height':850})
        print(w,p.evaluate('document.body.scrollWidth'))
        if os.getenv('PREVIEW'): p.screenshot(path=f'/tmp/early{w}.png',full_page=True)
    p.click('#next')
    assert p.locator('#chart polyline').count()==0
    p.select_option('#which','all')
    assert p.locator('#index option').count()==5163
    p.select_option('#coin','NEAR')
    assert p.locator('#index option').count()==323
    p.select_option('#tf','60')
    p.select_option('#side','-1')
    p.select_option('#spot','1')
    if os.getenv("PREVIEW") and p.locator("#chart rect").count():p.locator("#chart").screenshot(path="/tmp/chartHQ.png")
    p.click('#reveal')
    print(p.inner_text('#story'))
    assert not errors
    b.close()
