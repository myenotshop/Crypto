"""Check the integrated archive and journal with isolated profiles and a deterministic REST mock."""
import json,sys,os,time
from pathlib import Path
from urllib.parse import urlparse,parse_qs
from playwright.sync_api import sync_playwright
from tempfile import TemporaryDirectory
url=Path(sys.argv[1]).resolve().as_uri()
condition='ok'
clock=1748736003000
symbols=['BTCUSDT','ETHUSDT','SOLUSDT','币USDT']
errors=[]
minute_requests=[]
def mock(route):
    u=urlparse(route.request.url)
    q=parse_qs(u.query)
    if u.path.endswith('time'): data=dict(serverTime=clock)
    elif u.path.endswith('exchangeInfo'):
        data=dict(symbols=[dict(symbol=s,contractType='PERPETUAL',quoteAsset='USDT',status='TRADING') for s in symbols])
    elif u.path.endswith('24hr'):
        data=[dict(symbol=s,lastPrice='100',highPrice='103',lowPrice='98',quoteVolume='500000' if s=='币USDT' else '100000000',closeTime=clock-(211000 if (condition=="old" and s=="BTCUSDT") or s=='币USDT' else 0),priceChangePercent='2') for s in symbols if condition!="gone" or s!="BTCUSDT"]
        if condition=='empty':data=[]
    elif u.path.endswith('bookTicker'):
        data=[dict(symbol=s,bidPrice='99.99',askPrice='100.01',time=clock) for s in symbols if not(s=='ETHUSDT' and condition=='missing')]
    elif u.path.endswith('klines'):
        end=int(q['endTime'][0])+1
        step={'1m':60000,'5m':300000,'15m':900000,'1h':3600000,'4h':14400000}[q['interval'][0]]
        if step==60000: minute_requests.append((int(q['startTime'][0]),end))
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
        pg=b.new_context(viewport={'width':1440,'height':900}).new_page()
        pg.on('pageerror',lambda e:errors.append(str(e)))
        pg.set_default_timeout(4000)
        pg.add_init_script(f"Date.now=()=>Number(sessionStorage.now)||{clock}")
        pg.route('https://fapi.binance.com/**',mock)
        pg.goto(url)
        return pg
    p=page()
    p.click('#zone')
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
    assert p.locator('.aged').count()==2 and '3 мин' in p.inner_text('#detail')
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
        return pg.evaluate("JSON.parse(localStorage.getItem(Workspace.journal))")
    assert 'уточняются' in p.inner_text('#asof')
    scan('ok',0)
    assert 'уточняет свечу' in p.inner_text('#scanStatus') and not minute_requests and not stored(p)
    scan('ok',37000)
    assert len(minute_requests)==3 and 'уточняются' not in p.inner_text('#asof')
    assert all(v in p.inner_text('#scanStatus') for v in ['всего пар 4','по минутам 3','без данных 0','совпадений 1'])
    p.click('#coins');p.click('[data-symbol="币USDT"]');p.wait_for_selector('#status.ok')
    assert 'Оборот 24 ч ниже' in p.inner_text('#detail') and '3 мин' in p.inner_text('#detail')
    p.click('[data-symbol="BTCUSDT"]');p.wait_for_selector('#status.ok');p.click('#journal')
    first=stored(p)['ideas'][0]
    assert first['symbol']=='ETHUSDT' and first['seenCount']==1
    # Two simultaneous tabs share an origin. Force lock contention for a newer sample.
    another=p.context.new_page()
    another.route('https://fapi.binance.com/**',mock)
    another.add_init_script(f"Date.now=()=>{clock}")
    another.goto(url)
    another.wait_for_selector('#status.ok')
    another.click('#journal')
    assert stored(another)==stored(p)
    another.evaluate("() => {navigator.locks.request(Workspace.journal,()=>new Promise(r=>window.unlock=r))}")
    another.wait_for_function('!!window.unlock')
    clock+=30000
    p.evaluate('(t)=>sessionStorage.now=t',clock)
    p.click('#scan')
    p.wait_for_function("() => navigator.locks.query().then(x=>x.pending.length>0)")
    assert stored(p)['ideas'][0]['seenCount']==1
    another.evaluate('window.unlock()')
    p.wait_for_selector('#scan:enabled')
    assert stored(another)==stored(p)
    another.close()
    assert len(minute_requests)==6 and all(y-x==65*60000 for x,y in minute_requests)
    second=stored(p)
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
    p.click('#pin')
    with p.expect_download() as dl:p.click('#backup')
    file=Path(tmp)/'copy.json'
    dl.value.save_as(file)
    assert json.loads(file.read_text())['journal']==snapshot
    p.set_input_files('#file',file);p.wait_for_selector('#notice:visible')
    assert 'Перезапись отменена' in p.inner_text('#notice') and stored(p)==snapshot
    fresh=page();market(fresh)
    bad=json.loads(file.read_text())
    bad['journal']['ideas'][0]['symbol']='<bad>'
    malformed=Path(tmp)/'invalid.json'
    malformed.write_text(json.dumps(bad))
    fresh.set_input_files('#file',malformed)
    fresh.wait_for_selector('#notice:visible')
    assert stored(fresh) is None

    fresh.set_input_files('#file',file);fresh.wait_for_selector('.event')
    assert stored(fresh)==snapshot
    fresh.set_viewport_size({'width':390,'height':844})
    fresh.click('#showList')
    assert fresh.evaluate('document.body.scrollWidth<=innerWidth')
    fresh.locator('.event').first.click();fresh.wait_for_selector('#status.ok')
    assert 'ETH' in fresh.inner_text('#pair')
    fresh.evaluate("localStorage.setItem(Workspace.journal,'invalid')")
    fresh.reload();fresh.wait_for_selector('#status.ok');fresh.click('#showList');fresh.click('#journal')
    assert fresh.is_disabled('#scan') and fresh.is_disabled('#restore')
    assert fresh.evaluate("localStorage.getItem(Workspace.journal)")=='invalid'
    # No local storage write is permitted upon a damaged read or a simulated quota error.
    no_space=page();market(no_space)
    no_space.evaluate('''() => {
      const write = Storage.prototype.setItem;
      Storage.prototype.setItem = function(k,v){
        if(k===Workspace.journal)throw new DOMException('no quota','QuotaExceededError');
        return write.call(this,k,v)
      }
    }''')
    no_space.click('#scan')
    no_space.wait_for_selector('#scanStatus.fail')
    assert stored(no_space) is None and 'Не удалось записать' in no_space.inner_text('#scanStatus')
    assert json.loads(file.read_text())['settings']['stars']==['BTCUSDT']
    for code in ('negative','future','bars','timeframe','threshold','change','overlap','missing_last'):
        bad=json.loads(file.read_text())
        x=bad['journal']['ideas'][0]
        if code=='negative': x['metrics']['q5']=-100
        if code=='future': x['blocksSeen']=[x['T']+86400000]
        if code=='bars': x['frame']['asset'][-1][3]=105
        if code=='threshold': x['metrics']['spread']='0.5'
        if code=='change': x['metrics']['change']='1.75'
        if code=='missing_last':
            x.update(state='open',closedAt=None,closedT=None,closeReason=None)
        if code=='overlap':
            duplicate=dict(x,id=x['id']+'2')
            bad['journal']['ideas'].append(duplicate)
            bad['journal']['seq']+=1
        if code=='timeframe': bad['settings']['tf']=['5m']
        malformed.write_text(json.dumps(bad))
        pg=page();market(pg)
        pg.set_input_files('#file',malformed)
        pg.wait_for_selector('#notice:visible')
        assert 'Копия не загружена' in pg.inner_text('#notice') and stored(pg) is None
        pg.context.close()
    legacy=json.loads(file.read_text())
    del legacy['journal']['ideas'][0]['frame'],legacy['settings']
    malformed.write_text(json.dumps(legacy))
    pg=page();market(pg)
    pg.set_input_files('#file',malformed);pg.wait_for_selector('.event')
    assert stored(pg)==legacy['journal'] and 'Без снимка' in pg.inner_text('#episodes')
    pg.context.close()
    pg=page();market(pg)
    pg.set_input_files('#file',file);pg.wait_for_selector('.event')
    assert pg.inner_text('#zone')=='UTC' and pg.get_attribute('#pin','aria-pressed')=='true'
    pg.context.close()
    scan('ok',300000)
    original=stored(p)['ideas'][-1]
    for n in (1,2):
        scan('missing',300000)
        waiting=stored(p)['ideas'][-1]
        assert waiting['id']==original['id'] and waiting['state']=='open'
        assert waiting['noData']['count']==n and not waiting.get('missedBlocks')
    scan('ok',300000)
    resumed=stored(p)['ideas'][-1]
    assert resumed['id']==original['id'] and resumed['seenCount']==2 and 'noData' not in resumed
    assert 'Разрыв' not in p.inner_text('#episodes')
    scan('missing',86400000)
    held=stored(p)['ideas'][-1]
    assert held['state']=='open' and held['noData']['count']==1 and held['seenCount']==2 and held['missedBlocks']==287
    scan('missing',30000)
    assert stored(p)['ideas'][-1]['noData']['count']==2
    scan('ok',30000)
    after=stored(p)
    assert len(after['ideas'])==3 and after['ideas'][1]['closeReason']=='interrupted'
    assert after['ideas'][2]['seenCount']==1 and '287' in p.inner_text('#episodes')
    frame=after['ideas'][2]['frame']
    assert len(frame['asset'])==len(frame['btc'])==65
    p.context.set_offline(True);p.unroute('https://fapi.binance.com/**')
    p.reload();p.wait_for_selector('#status.fail');p.click('#journal')
    traffic=[]
    p.on('request',lambda req:traffic.append(req.url))
    p.locator('.event').first.click();p.wait_for_selector('#frameBar:visible')
    assert 'ETH' in p.inner_text('#pair') and p.is_disabled('#scan')
    assert p.is_disabled('[data-tf="1h"]')
    p.click('#framePeer');p.click('[data-tf="5m"]');p.click('#zone')
    assert 'BTC' in p.inner_text('#pair') and 'Киев' in p.inner_text('#frameTime')
    assert p.evaluate("[Workspace.stamp(Date.UTC(2025,0,1)),Workspace.stamp(Date.UTC(2025,6,1))]")==['2025-01-01 02:00','2025-07-01 03:00']
    p.click('#coins')
    assert p.locator('#rows .choose').count()==2 and p.is_hidden('#summary') and p.is_hidden('#detail')
    assert '65 минут' in p.inner_text('#partial')
    p.click('[data-symbol="ETHUSDT"]')
    assert 'ETH' in p.inner_text('#pair') and p.is_visible('#frameBar')
    assert not traffic and stored(p)==after
    import shutil
    other=Path(tmp)/'other.html'
    shutil.copyfile(sys.argv[1],other)
    pg=p.context.new_page();pg.goto(other.as_uri())
    assert stored(pg) is None and pg.evaluate('Workspace.journal')!=p.evaluate('Workspace.journal')
    assert stored(p)==after
    print('24h gap, offline asset/BTC, invalid backups, legacy import, stars, Kyiv winter/summer, separate paths OK')
    assert not errors,errors
    print('Journal continuity, export, new profile recovery, conflicts, malformed storage and mobile OK')
    b.close()
