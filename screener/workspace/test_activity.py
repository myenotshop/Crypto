"""Check the integrated archive and journal with isolated profiles and a deterministic REST mock."""
import json,sys,os,time
from pathlib import Path
from urllib.parse import urlparse,parse_qs
from playwright.sync_api import sync_playwright
from tempfile import TemporaryDirectory
url=Path(sys.argv[1]).resolve().as_uri()
condition='ok'
clock=1748736003000
symbols=['BTCUSDT','ETHUSDT','SOLUSDT']
errors=[]
def mock(route):
    u=urlparse(route.request.url)
    q=parse_qs(u.query)
    if u.path.endswith('time'): data=dict(serverTime=clock)
    elif u.path.endswith('exchangeInfo'):
        data=dict(symbols=[dict(symbol=s,contractType='PERPETUAL',quoteAsset='USDT',status='TRADING') for s in symbols])
    elif u.path.endswith('24hr'):
        data=[dict(symbol=s,lastPrice='100',highPrice='103',lowPrice='98',quoteVolume='100000000',closeTime=clock-(211000 if condition=="old" and s=="BTCUSDT" else 0),priceChangePercent='2') for s in symbols if condition!="gone" or s!="BTCUSDT"]
        if condition=='empty':data=[]
    elif u.path.endswith('bookTicker'):
        data=[dict(symbol=s,bidPrice='99.99',askPrice='100.01',time=clock) for s in symbols if not(s=='ETHUSDT' and condition=='missing')]
    elif u.path.endswith('klines'):
        end=int(q['endTime'][0])+1
        step={'1m':60000,'5m':300000,'15m':900000,'1h':3600000,'4h':14400000}[q['interval'][0]]
        start=int(q.get('startTime',[end-32*step])[0])
        data=[]
        for t in range(start,end,step):
            spike=condition!='quiet' and q['symbol'][0]=='ETHUSDT' and end-t<=300000
            data.append([t,'100','102' if spike else '100.1','99.9','100','20',t+step-1,'90000' if spike else '25000'])
    else: raise AssertionError(u.path)
    route.fulfill(json=data,headers={'Access-Control-Allow-Origin':'*'})
with sync_playwright() as pw,TemporaryDirectory() as tmp:
    b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or None,headless=True,args=['--no-sandbox'])
    def page():
        pg=b.new_page(viewport={'width':1440,'height':900})
        pg.on('pageerror',lambda e:errors.append(str(e)))
        pg.set_default_timeout(4000)
        pg.add_init_script(f"Date.now=()=>Number(sessionStorage.now)||{clock}")
        pg.route('https://fapi.binance.com/**',mock)
        pg.goto(url)
        return pg
    p=page()
    p.click('#journal')
    assert p.locator('.event').count()==20
    p.locator('.event').first.click()
    assert '13:05' in p.inner_text('#asof'),p.inner_text('#asof')
    p.wait_for_timeout(150)
    p.screenshot(path='activity.png')
    for tf,t in [('4h','12:00'),('1h','13:00'),('15m','13:00')]:
        p.click('[data-tf="'+tf+'"]')
        assert t in p.inner_text('#asof')
    p.click('#nextBar')
    assert '13:10' in p.inner_text('#asof')
    p.click('#exitReplay')
    assert '06-01 00:00' in p.inner_text('#asof')
    p.click('#coins');p.click('[data-symbol=BTCUSDT]')
    print('Archive examples, replay and closed intervals OK')
    def market(pg):
        pg.click('#market');pg.wait_for_selector('#status.ok');pg.click('#journal')
    market(p)
    p.click('#coins')
    condition='old'
    p.click('#refreshBtn');p.wait_for_selector('#status.ok')
    assert p.is_visible('.aged') and '3 мин' in p.inner_text('#detail')
    condition='gone'
    p.click('#refreshBtn');p.wait_for_selector('#status.fail')
    assert 'BTC' in p.inner_text('#pair') and 'Нет данных по BTC' in p.inner_text('#message')
    condition='ok'
    p.click('#refreshBtn');p.wait_for_selector('#status.ok');p.click('#journal')
    def scan(state,delta=30000):
        global clock,condition
        clock+=delta;condition=state
        p.evaluate('(t)=>sessionStorage.now=t',clock)
        p.click('#scan')
        p.wait_for_selector('#scan:enabled')
        print(state,p.inner_text('#scanStatus'),p.inner_text('#notice'),p.inner_text('#episodes')[:140])
    def stored(pg):
        return pg.evaluate("JSON.parse(localStorage.getItem('sm.workspace.journal.1'))")
    scan('ok')
    first=stored(p)['ideas'][0]
    assert first['symbol']=='ETHUSDT' and first['seenCount']==1
    scan('ok');second=stored(p)
    assert len(second['ideas'])==1 and second['ideas'][0]['seenCount']==2 and second['ideas'][0]['id']==first['id']
    scan('empty')
    assert stored(p)==second and p.is_visible('#scanStatus.fail')
    scan('missing')
    assert stored(p)['ideas'][0]['noData']['count']==1
    scan('ok')
    assert 'noData' not in stored(p)['ideas'][0]
    scan('quiet',300000)
    assert stored(p)['ideas'][0]['state']=='closed'
    p.click('#onlyOpen')
    assert p.locator('.event').count()==0
    p.click('#onlyOpen')
    snapshot=stored(p)
    p.reload();p.wait_for_selector('#status.ok');p.click('#journal')
    assert p.locator('.event').count()==1 and stored(p)==snapshot
    with p.expect_download() as dl:p.click('#backup')
    file=Path(tmp)/'copy.json'
    dl.value.save_as(file)
    assert json.loads(file.read_text())['journal']==snapshot
    p.set_input_files('#file',file);p.wait_for_selector('#notice:visible')
    assert 'Перезапись отменена' in p.inner_text('#notice') and stored(p)==snapshot
    fresh=page();market(fresh)
    fresh.set_input_files('#file',file);fresh.wait_for_selector('.event')
    assert stored(fresh)==snapshot
    fresh.set_viewport_size({'width':390,'height':844})
    fresh.click('#showList')
    assert fresh.evaluate('document.body.scrollWidth<=innerWidth')
    fresh.locator('.event').first.click();fresh.wait_for_selector('#status.ok')
    assert 'ETH' in fresh.inner_text('#pair')
    fresh.evaluate("localStorage.setItem('sm.workspace.journal.1','invalid')")
    fresh.reload();fresh.wait_for_selector('#status.ok');fresh.click('#showList');fresh.click('#journal')
    assert fresh.is_disabled('#scan') and fresh.is_disabled('#restore')
    assert fresh.evaluate("localStorage.getItem('sm.workspace.journal.1')")=='invalid'
    assert not errors,errors
    print('Journal continuity, export, new profile recovery, conflicts, malformed storage and mobile OK')
    b.close()
