"""Offline UI integration tests with the synthetic pinned replay only."""
from clock import *
from tempfile import TemporaryDirectory

import subprocess, shutil
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent/'dev73'))
from probe import inventory, COMMIT
src=Path(sys.argv[1]).resolve()
inventory(src,COMMIT)
def verify(ok):
    if not ok:raise ValueError('check failed')
def kyiv(s):
    return label(datetime.fromisoformat(s+'+00:00'),zone('Europe/Kyiv')[0])
verify(kyiv('2026-10-25T00:30')=='2026-10-25 03:30:00.000+03:00')
verify(kyiv('2026-10-25T01:30')=='2026-10-25 03:30:00.000+02:00')
verify(kyiv('2026-03-29T00:59:59.999').endswith('02:59:59.999+02:00'))
verify(kyiv('2026-03-29T01:00').endswith('04:00:00.000+03:00'))
verify(kyiv('2026-01-31T22:00').startswith('2026-02-01 00:00'))
for day,hour in [('03-02',16),('03-16',15),('04-06',16)]:
    t=datetime.fromisoformat('2026-'+day+'T09:30').replace(tzinfo=zone('America/New_York')[0])
    verify(t.astimezone(zone('Europe/Kyiv')[0]).hour==hour)
    print(day,'09:30 NY',label(t,zone('Europe/Kyiv')[0]))
print('fall repeat / spring gap / date rollover OK')
with TemporaryDirectory() as d:
    root=Path(d)
    out=root/'view.html'
    subprocess.run([sys.executable,'-B',src/'build.py',root/'profile',out],check=True,stdout=subprocess.DEVNULL)
    plan=(root/'profile/decision.json').read_bytes()
    p=json.loads(plan)
    print('timeline',[(k,p[k]) for k in FIELDS])
    for k,v in [('priceTime',None),('priceTime',p['priceTime']//1000),('received',p['at']+1),('verified',p['at']+1),('at',p['decision']+1),('priceTime',True)]:
        try:snapshot(dict(p,**{k:v}))
        except ValueError:continue
        raise ValueError(k)
    print('missing / wrong units / bool / late receipt / late check / late snapshot rejected')
    raw=out.read_text()
    try:render(raw,dict(p,episode='changed'))
    except ValueError:pass
    else:raise ValueError('wrong episode')
    view=root/'clock.html'
    view.write_text(render(raw,p))
    subprocess.run(['node',src/'replay_check.js',view],check=True)
    labels=root/'labels.json'
    labels.write_text(json.dumps(snapshot(p)))
    import os
    for local in ['Asia/Tokyo','America/New_York']:
        print('device',local,flush=True)
        subprocess.run(['node',base/'clock_test.js',view,labels],check=True,env=dict(os.environ,TZ=local))
    if '--layout' in sys.argv:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
            for width in [390,1360]:
                page=browser.new_page(viewport={'width':width,'height':850},timezone_id='Asia/Tokyo')
                errors=[]
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.goto(view.as_uri())
                page.locator('#pause').click(timeout=3000)
                page.locator('summary').click()
                def state():return [page.locator('#'+k).inner_html() for k in ['chart','history','times','clock','title','account','foot','track']]
                before=state()
                for k,z in snapshot(p).items():
                    page.locator('#schoolZone').select_option(k,timeout=3000)
                    verify(page.locator('#decisionLabel').inner_text().endswith(z['times'][4]))
                    verify(page.locator('#zoneLog b').all_text_contents()==z['times'])
                    verify(page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'))
                    verify(state()==before and not errors)
                print(width,'px, 6 zones, 5 timestamps, no chart or journal mutation, no overflow')
                page.close()
            browser.close()
    verify((root/'profile/decision.json').read_bytes()==plan)
    print('first decision unchanged')
