"""Compare file storage in a blank Chromium profile. No real journal involved."""
from playwright.sync_api import sync_playwright
from tempfile import TemporaryDirectory
from pathlib import Path
import os
with TemporaryDirectory() as d, sync_playwright() as pw:
    root=Path(d)
    browser=pw.chromium.launch(headless=True,executable_path=os.getenv('CHROMIUM') or None)
    print('Chromium',browser.version)
    ctx=browser.new_context()
    ctx.set_offline(True)
    for name in ['a.html','b.html','nested/c.html']:
        f=root/name
        f.parent.mkdir(exist_ok=True)
        f.write_text('<!doctype html><title>offline localStorage test</title>')
        p=ctx.new_page()
        p.goto(f.as_uri())
        print(name,'before',p.evaluate('localStorage.getItem("probe")'))
        p.evaluate('(s)=>localStorage.setItem("probe",s)',name)
    print('After', [p.evaluate('localStorage.getItem("probe")') for p in ctx.pages])
    other=browser.new_context()
    other.set_offline(True)
    p=other.new_page()
    p.goto((root/'a.html').as_uri())
    print('Clean context',p.evaluate('localStorage.getItem("probe")'))
    browser.close()
