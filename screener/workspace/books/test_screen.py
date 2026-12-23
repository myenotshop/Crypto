import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    p=b.new_page(offline=True)
    errors=[]
    p.on("pageerror",lambda e: errors.append(str(e)))
    p.on("request",lambda r: errors.append(r.url[:80]) if r.url.startswith('http') else None)
    p.goto(Path(sys.argv[1]).resolve().as_uri())
    p.set_default_timeout(2500)
    for w in [320,390,1360,768,1024]:
        p.set_viewport_size(dict(width=w,height=800))
        print(w,p.evaluate('''()=>[document.body.scrollWidth,document.querySelector(".fTop").scrollWidth]'''))
        p.click('#obOpen')
        assert p.locator('#ob .obQty').count()==20
        assert p.locator("#obSpot i").first.is_visible()
        assert p.locator("#obSpot .obSpread").bounding_box()["y"] == p.locator("#obPerp .obSpread").bounding_box()["y"]
        assert p.eval_on_selector("#ob","e=>e.clientWidth===e.scrollWidth")
        print(p.eval_on_selector('#ob','e=>[e.clientWidth,e.scrollWidth]'))
        p.select_option('#obCase','gap')
        assert p.locator('#obSpot .obQty').count()==0 and p.locator('#obPerp .obQty').count()==10
        assert 'недоступно' in p.inner_text('#obBasis')
        p.click('#obBack')
        assert p.locator('#obSpot .obQty').count()==10
        for i in range(10):
            p.click('#obForward')
            assert not p.locator('#obSpot .obQty').count()
        p.click('#obForward')
        assert p.locator('#obSpot .obQty').count()==10
        p.select_option('#obCase','none')
        assert not p.locator('#obSpot .obQty').count()
        p.select_option('#obCase','normal')
        p.select_option('#obSpeed','20')
        p.click('#obPlay')
        p.wait_for_function('Number(document.getElementById("obAt").value)>310')
        p.click('#obClose')
        p.wait_for_function('document.getElementById("obPlay").innerText==="Пуск"')
    p.click('#fExit')
    p.click('#fOpen')
    assert p.locator('#fLab').is_visible()
    print('errors',errors[:6])
    assert not errors
    b.close()
