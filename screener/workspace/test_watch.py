"""Browser acceptance for HQ-WATCH. All public requests are intercepted."""
import json, os, sys, tempfile
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright
M=60000
T=1798020000000
url=Path(sys.argv[1]).resolve().as_uri()
with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
    args={'executable_path':os.environ['CHROMIUM']} if os.getenv('CHROMIUM') else {}
    browser=pw.chromium.launch(**args)
    ctx=browser.new_context()
    errors=[];calls=[]
    now=T-10000
    fault=''
    def api(route):
        u=urlsplit(route.request.url)
        assert u.hostname=='fapi.binance.com' and route.request.method=='GET'
        k=u.path.split('/')[-1]
        calls.append(k)
        if k=='time':data={'serverTime':now}
        elif k=='exchangeInfo':data={'symbols':[{'symbol':'ETHUSDT','status':'TRADING','contractType':'PERPETUAL'}]}
        elif k=='24hr':data=[dict(symbol='ETHUSDT',lastPrice=99,highPrice=102,lowPrice=96,priceChangePercent=0,quoteVolume=1e7,closeTime=now)]
        elif k=='klines':
            q=parse_qs(u.query)
            end=int(q['endTime'][0])+1
            step={'1m':1,'5m':5,'15m':15,'1h':60,'4h':240}[q['interval'][0]]*M
            start=end-int(q['limit'][0])*step
            assert int(q.get('startTime',[start])[0])==start
            data=[]
            if fault=='429':
                route.fulfill(status=429,body='limited',headers={'access-control-allow-origin':'*'})
                return
            for t in range(start,end,step):
                if fault=='gap' and t==T+5*M:continue
                c=101 if t==T+4*M else 99
                l=96 if t==T+5*M or (fault=='revision' and t==T) else 98
                data.append([t,99,102,l,c,20,t+step-1,2000])
            if fault=='dup':data[-1]=data[0]
        else:raise ValueError(k)
        route.fulfill(json=data,headers={'access-control-allow-origin':'*'})
    ctx.route('https://**/*',api)
    def page():
        a=ctx.new_page()
        a.set_default_timeout(4500)
        a.on('pageerror',lambda e:errors.append(str(e)))
        a.add_init_script('Date.now=()=>window.fakeNow||'+str(now))
        a.goto(url)
        return a
    p=page()
    def clock(n):
        global now
        now=T+n*M+40000
        for a in ctx.pages:a.evaluate('t=>window.fakeNow=t',now)
    def ready():
        p.wait_for_function("!document.querySelector('#planDesk').classList.contains('pl-busy')")
    def run():
        p.click('#wRun')
        p.wait_for_function("!document.querySelector('#wInfo').textContent.includes('Сверяем')")
    def plans(a=None):
        return (a or p).evaluate("JSON.parse(localStorage.getItem(Workspace.prefs+':watch1')).plans")
    def card():return p.inner_text('#wCards')
    def upload(data):
        p.evaluate("document.getElementById('wInfo').textContent=''")
        p.set_input_files('#wFile',{'name':'watch.json','mimeType':'application/json','buffer':json.dumps(data).encode()})
        p.wait_for_function("document.querySelector('#wInfo').textContent.length>0")
    def backup():
        with p.expect_download() as event:p.click('#wBackup')
        f=Path(temp)/'watch.json';event.value.save_as(f)
        return json.loads(f.read_text())
    p.click('[data-symbol="ETHUSDT"]')
    p.click('#market')
    p.wait_for_function("document.querySelector('#pair').textContent.includes('ETH')&&!document.querySelector('#plOpen').disabled")
    p.click('#plOpen');ready()
    for k,v in dict(Low=99,High=100,Stop=97,Trigger=100,T1=104,T2=106).items():
        p.fill('#pl'+k,str(v))
    p.click('#plLock');ready()
    assert 'Сохранено в браузере' in p.inner_text('#plInfo'),p.inner_text('#plInfo')
    p.click('#plList')
    first=backup()
    assert len(first['plans'])==1 and not first['plans'][0]['rows']
    p.get_by_text('Пауза',exact=True).click()
    assert p.is_disabled('#wRun')
    p.get_by_text('Продолжить',exact=True).click()
    for width in [320,375,480,650,1280]:
        p.set_viewport_size({'width':width,'height':800})
        assert p.evaluate("""['header','#wDesk','#wCards'].every(k=>{
           const e=document.querySelector(k);return e.scrollWidth<=e.clientWidth})"""),width
    p.click('#wClose');p.click('#archive')
    p.wait_for_function("document.querySelectorAll('#rows .row').length===6")
    p.click('#wOpen')
    clock(2);p.click('#wAuto')
    p.wait_for_function("document.querySelector('#wCards').textContent.includes('2 / 30')")
    p.reload()
    calls.clear()
    p.click('#wOpen')
    assert p.get_attribute('#wAuto','aria-pressed')=='false' and '2 / 30' in card() and not calls,calls
    q=page()
    q.click('#wOpen')
    clock(5)
    p.evaluate("Promise.allSettled([Watch.run(),Watch.run()])")
    assert len(plans()[0]['seen'])==1
    q.wait_for_function("document.querySelector('#wCards').textContent.includes('Ждём ретеста')")
    assert 'Пробой подтверждён' in card()
    p.get_by_text('Прочитано',exact=False).click()
    q.wait_for_function("!document.querySelector('#wCards').textContent.includes('Прочитано')")
    clock(9)
    for fault in ['gap','dup','429']:
        run()
        assert 'Сверка не выполнена' in card() and len(plans()[0]['rows'])==5,card()
    fault=''
    before=calls.count('klines')
    q.evaluate("void Watch.run()")
    p.evaluate("Watch.run()")
    p.wait_for_function("document.querySelector('#wCards').textContent.includes('План отменён')")
    assert calls.count('klines')==before+1
    assert 'обнаружено позже' in card()
    assert len(plans()[0]['seen'])==2 and len(plans()[0]['rows'])==6 and plans()[0]['read']==1
    after=backup()
    assert p.is_disabled('#wRun')
    p.get_by_text('На график',exact=True).click()
    assert p.inner_text('#plState')=='План отменён'
    p.click('#plClose');p.click('#wOpen')
    upload(first)
    assert backup()==after
    after['plans'][0]['rows'][1][0]=T
    upload(after)
    assert 'отклонён' in p.inner_text('#wInfo') and len(plans()[0]['rows'])==6
    print('OK capture, pause, widths, auto, restart, two tabs, gap/duplicate/429, delayed cancel, dedup, restore protection')
    q.close()
    def reset():
        p.evaluate("localStorage.removeItem(Workspace.prefs+':watch1')")
        p.reload();p.click('#wOpen');upload(first)
    # All possible interruptions before the sixth minute must give identical event identities.
    for cut in range(7):
        reset()
        if cut:
            clock(cut);run()
        p.reload();p.click('#wOpen')
        clock(12)
        if cut<6:run()
        assert len(plans()[0]['rows'])==6 and len(plans()[0]['seen'])==2
        p.get_by_text('На график',exact=True).click()
        if not cut:baseline=p.inner_text('#plHistory')
        assert baseline==p.inner_text('#plHistory')
    print('OK same event log for continuous verification and restarts after 0–6 bars')
    # Capture the timer callback without sleeping; exchange time stays controlled independently.
    reset();clock(1)
    p.evaluate("""()=>{const native=window.setTimeout;
      window.setTimeout=(fn,ms,...args)=>{
        if(fn.name==='tick'){window.timerTick=fn;window.delay=ms;return 0}
        return native(fn,ms,...args)
      }
    }""")
    p.click('#wAuto')
    p.wait_for_function("document.querySelector('#wCards').textContent.includes('1 / 30')")
    assert p.evaluate("window.delay") == 2000
    clock(2);p.evaluate("window.timerTick()")
    p.wait_for_function("document.querySelector('#wCards').textContent.includes('2 / 30')")
    p.evaluate("""()=>{Object.defineProperty(document,'hidden',{configurable:true,value:true});
                  document.dispatchEvent(new Event('visibilitychange'))}""")
    clock(3);n=len(calls);p.evaluate("window.timerTick()")
    assert len(calls)==n
    p.evaluate("""()=>{delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))}""")
    p.wait_for_function("document.querySelector('#wCards').textContent.includes('3 / 30')")
    p.click('#wAuto')
    n=len(calls);clock(4);p.evaluate("window.timerTick()")
    assert len(calls)==n
    print('OK timer, hidden pause, visible resume, explicit stop')
    reset()
    many=json.loads(json.dumps(first))
    base=many['plans'][0]
    many['plans']=[dict(base,id=f'{i:032x}',coin=coin+'USDT') for i,coin in enumerate(['BTC','SOL','DOGE','LINK','XRP','BNB','LTC'])]
    upload(many)
    assert len(plans())==8
    upload(dict(many,plans=[dict(base,id='a'*32)]))
    assert len(plans())==8 and 'отклонён' in p.inner_text('#wInfo')
    clock(12);run()
    assert all(len(a['seen'])==2 for a in plans())
    print('OK eight concurrent plans, rejected ninth')
    reset();clock(4);run();clock(6);fault='revision';run()
    assert 'Данные изменились' in card() and p.is_disabled('#wRun')
    a=backup()['plans'][0]
    assert a['rows'][0][3]==98 and a['alt'][0][3]==96
    p.reload();p.click('#wOpen')
    assert 'Данные изменились' in card()
    fault=''
    reset();clock(4);run()
    p.evaluate("()=>{Storage.prototype.setItem=()=>{throw Error('quota')}}")
    clock(6);run()
    assert 'только в этой вкладке' in card() and 'Сохранено' not in card()
    assert len(plans()[0]['rows'])==4 and len(backup()['plans'][0]['rows'])==6
    p.reload();p.evaluate("localStorage.setItem(Workspace.prefs+':watch1','oops')")
    p.reload();p.click('#wOpen')
    assert 'повреждено' in p.inner_text('#wAlert')
    upload(first)
    assert p.evaluate("localStorage.getItem(Workspace.prefs+':watch1')")=='oops'
    assert not errors,errors
    print('OK revised bar, quota fallback, damaged storage preserved')
    browser.close()
