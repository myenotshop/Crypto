"""Offline acceptance: use a built artifact with the optional 60-minute example."""
import json,os,sys,tempfile
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright
M=60000
NOW=1798020000000
with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
    args={'executable_path':os.environ['CHROMIUM']} if os.getenv('CHROMIUM') else {}
    b=pw.chromium.launch(**args)
    p=b.new_page(viewport={'width':1280,'height':800})
    p.set_default_timeout(3200)
    errors=[];calls=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    def api(route):
        u=urlsplit(route.request.url)
        if u.hostname!='fapi.binance.com':
            route.abort();return
        k=u.path.split('/')[-1];calls.append(k)
        if k=='time':data={'serverTime':now}
        elif k=='exchangeInfo':data={'symbols':[{'symbol':'ETHUSDT','status':'TRADING','contractType':'PERPETUAL'}]}
        elif k=='24hr':data=[dict(symbol='ETHUSDT',lastPrice=99,highPrice=102,lowPrice=96,priceChangePercent=0,quoteVolume=1e7,closeTime=now)]
        elif k=='klines':
            q=parse_qs(u.query)
            end=int(q['endTime'][0])+1
            step={'1m':1,'5m':5,'15m':15,'1h':60,'4h':240}[q['interval'][0]]*M
            begin=end-int(q['limit'][0])*step
            assert int(q.get('startTime',[begin])[0])==begin
            data=[]
            for t in range(begin,end,step):
                if broken and t==NOW+M:continue
                close=101 if t==NOW+4*M else 99
                data.append([t,99,102,98,close,20,t+step-1,2000])
        else:raise ValueError(k)
        route.fulfill(json=data,headers={'access-control-allow-origin':'*'})
    p.route('https://**/*',api)
    now=NOW-10000;broken=False
    p.add_init_script('Date.now=()=>window.fakeNow||'+str(now))
    p.goto(Path(sys.argv[1]).resolve().as_uri())
    assert p.locator('#rows .row').count()==6
    p.click('[data-symbol="ETHUSDT"]')
    p.click('#plOpen')
    assert p.input_value('#plCoin')=='ETHUSDT'
    for s in ['DOGE','XRP','SOL','LINK','BTC','ETH']:
        p.select_option('#plCoin',s+'USDT')
        assert p.input_value('#plCoin')==s+'USDT' and p.is_enabled('#plLock')
        p.click('#plLock')
        # Corrupt the as-yet unseen next price, then repaint at exactly the same cutoff.
        if s=='ETH':
            p.click('#plOne')
            p.click('#plReset')
            before=p.inner_html('#plGraph')
            js="()=>{const t=+document.getElementById('plTime').value; const b=historyData.ETHUSDT['1m'].find(a=>a[0]===t);b[2]*=100}"
            p.evaluate(js)
            p.click('#plOne')
            p.click('#plReset')
            assert before==p.inner_html('#plGraph')
            p.evaluate(js.replace('*=100','/=100'))
        p.click('#plOne')
        p.click('#plReset')
    p.select_option('#plCoin','STRKUSDT')
    assert p.inner_text('#plState')=='Ждём закрытия M5'
    for width in [320,375,800,1280]:
        p.set_viewport_size({'width':width,'height':780})
        assert p.evaluate("['#planDesk','.pl-left','.pl-side'].every(k=>{const a=document.querySelector(k);return a.scrollWidth<=a.clientWidth})")
    assert '0,05413' not in p.inner_text('#planDesk')
    p.click('#plFive')
    assert p.inner_text('#plState')=='Ждём закрытия M5'
    p.click('#plFinish')
    assert '12:09' in p.inner_text('#plHistory') and '0,05413' in p.inner_text('#plHistory')
    assert p.inner_text('#plState')=='План отменён' and p.is_disabled('#plOne')
    with p.expect_download() as event:p.click('#plExport')
    f=Path(temp)/'plan.json';event.value.save_as(f)
    saved=json.loads(f.read_text());assert saved['step']==10
    saved['result']={'state':'touch'};f.write_text(json.dumps(saved))
    p.click('#plReset')
    p.set_input_files('#plFile',f)
    p.wait_for_function("document.querySelector('#plState').textContent==='План отменён'")
    p.set_input_files('#plFile',{'name':'x.json','mimeType':'application/json','buffer':b'{}'})
    p.wait_for_function("document.querySelector('#plErr').textContent.length>0")
    assert p.inner_text('#plState')=='План отменён'
    p.click('#plReset')
    p.select_option('#plCoin','ETHUSDT')
    p.click('#plClose')
    p.click('#zone')
    p.click('#plOpen')
    p.set_input_files('#plFile',f)
    p.wait_for_function("document.querySelector('#plHistory').textContent.includes('10:09')")
    p.click('#plClose')
    assert not calls
    p.click('#market')
    p.wait_for_function("document.querySelector('#status').textContent!=='Запрос к Binance…'");print(calls,errors,p.inner_text('#message'),p.inner_text('#status'),flush=True)
    p.click('#plOpen')
    def ready():p.wait_for_function("!document.querySelector('#planDesk').classList.contains('pl-busy')")
    ready()
    assert p.input_value('#plCoin')=='ETHUSDT' and p.is_visible('#plCheck')
    for k,v in dict(Low=99,High=100,Stop=97,Trigger=100,T1=104,T2=106).items():
        p.fill('#pl'+k,str(v))
    p.click('#plLock');ready()
    assert p.inner_text('#plState')=='Ждём закрытия M5',p.inner_text('#plInfo')
    now=NOW+5*M+39000;p.evaluate('t=>window.fakeNow=t',now)
    p.click('#plCheck');ready()
    assert p.inner_text('#plState')=='Ждём закрытия M5'
    now+=1000;p.evaluate('t=>window.fakeNow=t',now)
    broken=True;p.click('#plCheck');ready()
    assert 'Сверка не выполнена' in p.inner_text('#plInfo')
    broken=False;p.click('#plCheck');ready()
    assert p.inner_text('#plState')=='Ждём ретеста'
    now+=M;p.evaluate('t=>window.fakeNow=t',now)
    p.click('#plCheck');ready()
    assert p.inner_text('#plState')=='Касание зоны' and p.is_disabled('#plCheck')
    assert not errors,errors
    print('Offline selection, archive x6, replay, mobile, JSON, clock, simulated manual verification and gap OK')
    b.close()
