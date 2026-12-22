"""Run with python test_workspace.py <built html> <archive directory>. No network used."""
from pathlib import Path
from urllib.parse import urlparse,parse_qs
from playwright.sync_api import sync_playwright
import os,sys,time,csv,io,zipfile,hashlib

url=Path(sys.argv[1]).resolve().as_uri()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or None,headless=True,args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':900})
    p.set_default_timeout(3000)
    errors=[]
    p.on('pageerror',lambda err: errors.append(str(err)))
    p.goto(url)
    p.wait_for_selector('#rows .choose')
    assert p.locator('.choose').count()==6
    p.wait_for_timeout(120)
    p.screenshot(path='preview.png')
    click=p.click
    canv=lambda:p.locator('canvas').screenshot()
    first=canv()
    click('#more')
    assert canv()!=first
    click('#fit')
    assert canv()==first
    p.mouse.move(500,300)
    assert '05-31 23:45' not in p.inner_text('#ohlc')
    p.mouse.down();p.mouse.move(700,300);p.mouse.up();p.mouse.move(80,25)
    assert canv()!=first
    click('#fit')
    archive=p.evaluate('historyData')
    for s, periods in archive.items():
        file=Path(sys.argv[2])/(s+'-1m-2025-05.zip')
        assert hashlib.sha256(file.read_bytes()).hexdigest()==Path(str(file)+'.CHECKSUM').read_text().split()[0]
        with zipfile.ZipFile(file) as z, z.open(file.stem+'.csv') as data:
            raw=list(csv.reader(io.TextIOWrapper(data)))[1:]
        click('[data-symbol="'+s+'"]')
        for tf,n in [('1m',1),('5m',5),('15m',15),('1h',60),('4h',240)]:
            click('[data-tf="'+tf+'"]')
            assert p.is_hidden('#message') and s[:-4] in p.inner_text('#pair')
            for i,bar in enumerate(reversed(periods[tf])):
                r=raw[len(raw)-(i+1)*n:len(raw)-i*n]
                assert bar[:5]==[int(r[0][0]),float(r[0][1]),max(float(v[2]) for v in r),min(float(v[3]) for v in r),float(r[-1][4])],(s,tf,i)
                assert abs(bar[5]-sum(float(v[7]) for v in r))<0.0051,(s,tf,i)
    print('M1 vs M1/5/15/60/240',sum(len(v) for a in archive.values() for v in a.values()))
    p.fill('#find','abczz')
    assert p.locator('.choose').count()==0
    p.fill('#find','sol')
    click('[data-star="SOLUSDT"]');click('[data-symbol="SOLUSDT"]')
    p.fill('#find','')
    click('#fav')
    assert p.locator('.choose').count()==1
    click('#fav');click('[data-key="symbol"]')
    assert p.locator('.choose').first.get_attribute('data-symbol')=='BTCUSDT'
    p.reload()
    assert 'SOL' in p.inner_text('#pair') and p.get_attribute('#pin','aria-pressed')=='true'
    assert p.get_attribute('[data-tf="4h"]','aria-pressed')=='true'
    p.set_viewport_size({'width':390,'height':844})
    click('#showList');click('[data-symbol="ETHUSDT"]');click('[data-tf="1h"]')
    assert p.is_visible('#chart') and 'ETH' in p.inner_text('#pair')
    p.wait_for_timeout(150);p.screenshot(path='mobile.png')
    for width in [320,390,768,900,1366]:
        p.set_viewport_size({'width':width,'height':760})
        assert p.evaluate('document.body.scrollWidth<=innerWidth'),width
    print('Desktop, mobile viewport, sort, search, favorites, zoom, pan, reload OK')
    condition='ok'
    requests=[]
    def sim(route):
        query=urlparse(route.request.url)
        now=int(time.time()*1000)
        symbols=['BTCUSDT','ETHUSDT','SOLUSDT']
        if query.path.endswith('exchangeInfo'):
            data={'symbols':[dict(symbol=s,contractType='PERPETUAL',status='TRADING') for s in symbols]}
        elif query.path.endswith('time'):data={'serverTime':now}
        elif query.path.endswith('24hr'):
            data=[] if condition=='empty' else [dict(symbol=s,lastPrice='20',highPrice='21',lowPrice='15',priceChangePercent='2',quoteVolume='128000',closeTime=now) for s in symbols]
        else:
            q=parse_qs(query.query)
            end=int(q['endTime'][0])+1
            step={'1m':60000,'5m':300000,'15m':900000,'1h':3600000,'4h':14400000}[q['interval'][0]]
            assert end%step==0 and end<=now
            data=[[end-i*step,'17','21','15','20','22',end-(i-1)*step-1,'811'] for i in range(25,0,-1)]
            if condition=='hole':data.pop(3)
            if condition=='duplicate':data[4]=data[3]
            if condition=='future':data[-1][6]+=step
            if condition=='late' and q['symbol'][0]=='BTCUSDT':
                requests.append(route);return
        route.fulfill(json=data,headers={'Access-Control-Allow-Origin':'*'})
    p.route('https://fapi.binance.com/**',sim)
    click('#market');p.wait_for_selector('#status.ok')
    assert '811 USDT' in p.inner_text('#ohlc')
    p.reload();p.wait_for_selector('#status.ok')
    condition='late'
    click('[data-symbol="BTCUSDT"]');p.wait_for_timeout(60)
    click('[data-symbol="SOLUSDT"]');p.wait_for_selector('#status.ok')
    assert requests
    for route in requests:route.fulfill(json=[],headers={'Access-Control-Allow-Origin':'*'})
    p.wait_for_timeout(50)
    assert 'SOL' in p.inner_text('#pair') and p.is_hidden('#message')
    for condition in ['hole','duplicate','future','empty']:
        click('#refreshBtn');p.wait_for_selector('#status.fail')
        assert p.is_visible('#message') and p.inner_text('#ohlc')==''
    condition='ok'
    click('#refreshBtn');p.wait_for_selector('#status.ok')
    p.context.set_offline(True);p.wait_for_selector('#status.fail')
    p.context.set_offline(False);p.wait_for_selector('#status.ok')
    click('#archive');assert p.locator('.choose').count()==6
    assert not errors,errors
    print('Simulated exchange, stale reply, errors and connectivity OK')
    b.close()
