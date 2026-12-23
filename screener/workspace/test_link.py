"""No network. Exercise the real scanner with a controlled exchange reply."""
import json, os, sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright
M=60000
T=1798020000000
url=Path(sys.argv[1]).resolve().as_uri()
now=T+45000
fault=''
calls=[]
errors=[]
def api(route):
    u=urlsplit(route.request.url)
    assert u.hostname=='fapi.binance.com' and route.request.method=='GET'
    k=u.path.split('/')[-1]
    calls.append(k)
    syms=['BTCUSDT','ETHUSDT']
    if k=='time':data={'serverTime':now}
    elif k=='exchangeInfo':
        data={'symbols':[dict(symbol=s,quoteAsset='USDT',status='TRADING',contractType='PERPETUAL',
                              filters=[dict(filterType='PRICE_FILTER',tickSize='0.01')]) for s in syms]}
    elif k=='24hr':
        data=[dict(symbol=s,lastPrice='100',highPrice='110',lowPrice='90',priceChangePercent='0',quoteVolume='12000000',closeTime=now) for s in syms]
    elif k=='bookTicker':
        data=[dict(symbol=s,time=now,bidPrice='99.99',askPrice='100.01') for s in syms]
    elif k=='klines':
        q=parse_qs(u.query)
        end=int(q['endTime'][0])+1
        step={'1m':1,'5m':5,'15m':15,'1h':60,'4h':240}[q['interval'][0]]*M
        start=int(q.get('startTime',[end-int(q['limit'][0])*step])[0])
        data=[]
        for t in range(start,end,step):
            qv='100000' if T-5*M<=t<T and q['symbol'][0]=='ETHUSDT' else '10000'
            l='95' if (fault=='revision' and t==T-M) or (fault=='guard' and t==T) else '99'
            data.append([t,'100','101',l,'100','20',t+step-1,qv])
    else:raise ValueError(k)
    route.fulfill(json=data,headers={'access-control-allow-origin':'*'})
with sync_playwright() as pw:
    args={'executable_path':os.environ['CHROMIUM']} if os.getenv('CHROMIUM') else {}
    browser=pw.chromium.launch(**args)
    p=browser.new_page()
    p.set_default_timeout(4200)
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.route('https://**/*',api)
    p.add_init_script('Date.now=()=>window.fakeNow||'+str(now))
    def clock(t):
        global now
        now=t
        p.evaluate('t=>window.fakeNow=t',t)
    def ready():p.wait_for_function("!document.querySelector('#planDesk').classList.contains('pl-busy')")
    def watch():return p.evaluate("JSON.parse(localStorage.getItem(Workspace.prefs+':watch1'))?.plans||[]")
    p.goto(url)
    p.click('#journal')
    assert p.locator('.scAction').count()==20
    for i in range(20):
        p.locator('.scAction').nth(i).click()
        assert p.locator('#scOptions article').count()==2
        p.click('#scClose')
    for side in ['1','-1']:
        p.locator('.scAction').first.click()
        for w in [320,375,800,1280]:
            p.set_viewport_size({'width':w,'height':800})
            assert p.evaluate("document.getElementById('scDesk').scrollWidth<=document.getElementById('scDesk').clientWidth")
        p.click('#scOptions [data-side="'+side+'"]')
        assert p.input_value('#plSide')==side and p.is_visible('#plOrigin')
        p.click('#plFive')
        hist=p.inner_text('#plHistory')
        p.click('#plOrigin')
        assert not p.locator('#scOptions button').count()
        p.click('#scClose')
        p.click('#plClose')
    p.reload();p.click('#wOpen');p.click('#wDrafts summary')
    assert p.locator('#wDrafts button').count()==2
    p.locator('#wDrafts button').filter(has_text='Шорт').click()
    assert p.inner_text('#plHistory')==hist and p.input_value('#plSide')=='-1'
    p.click('#plClose')
    assert not calls
    print('OK 20 offline events, two sides, mobile, no requests, resume')
    p.click('#market')
    p.wait_for_function("!document.querySelector('#plOpen').disabled")
    p.click('#plOpen');ready()
    p.fill('#plLow','99,')
    p.reload()
    p.click('#wOpen');p.click('#wDrafts summary')
    p.locator('#wDrafts button').filter(has_text='Рынок').first.click()
    assert p.input_value('#plLow')=='99,' and p.is_enabled('#plLock')
    p.click('#plClose');p.click('#journal');p.click('#autoScan')
    p.wait_for_function("document.querySelectorAll('.scAction').length===1||document.querySelector('#scanStatus').classList.contains('fail')")
    p.wait_for_function("!document.querySelector('#scan').disabled")
    print(p.inner_text('#scanStatus'),p.inner_text('#notice'),p.locator('.scAction').all_text_contents())
    assert p.locator('.scAction').count()==1
    assert p.inner_text('#pair').startswith('BTC')
    n=len(calls)
    p.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    assert len(calls)==n and p.get_attribute('#autoScan','aria-pressed')=='true'
    p.click('.scAction')
    assert p.inner_text('#scTitle').startswith('ETH')
    def attempt(side='1'):
        p.click('#scOptions [data-side="'+side+'"]')
        p.wait_for_function("!document.querySelector('#scOptions').inert")
    fault='revision';attempt()
    assert 'пересмотрены' in p.inner_text('#scError') and not watch(),p.inner_text('#scError')
    fault='';attempt()
    assert p.input_value('#plCoin')=='ETHUSDT' and len(watch())==1
    p.click('#plClose')
    p.click('.scAction');attempt()
    assert 'уже в списке' in p.inner_text('#scError') and len(watch())==1
    attempt('-1')
    assert len(watch())==2
    p.click('#plClose')
    clock(T+5*M)
    p.click('.scAction');attempt()
    assert 'устарело' in p.inner_text('#scError')
    p.click('#scClose')
    fault='guard'
    clock(T+6*M+45000)
    p.click('#wOpen');p.click('#wRun')
    p.wait_for_function("!document.querySelector('#wInfo').textContent.includes('Сверяем')")
    assert 'Сценарий снят до старта' in p.inner_text('#wCards'),p.inner_text('#wCards')
    assert len(watch()[0]['rows'])==5 and watch()[1]['blocked']
    p.reload();p.click('#wOpen')
    assert 'Сценарий снят до старта' in p.inner_text('#wCards')
    p.locator('#wCards button').filter(has_text='Событие').first.click()
    assert p.inner_text('#scTitle').startswith('ETH') and p.locator('#scOptions button').count()==0
    p.click('#scClose');p.click('#wClose');p.click('#journal')
    assert p.get_attribute('#autoScan','aria-pressed')=='false'
    clock(T+6*M+45000)
    p.click('#autoScan')
    p.wait_for_function("JSON.parse(localStorage.getItem(Workspace.journal)).lastApplied.T==="+str(T+5*M))
    p.click('#autoScan')
    assert p.get_attribute('#autoScan','aria-pressed')=='false'
    print('OK auto discovery, same block suppression, explicit restart and next M5')
    assert not errors,errors
    print('OK incomplete decimal, scan, BTC/ETH selection, revision, duplicate, expiry, pre-start cancellation, both directions and restore')
    browser.close()
