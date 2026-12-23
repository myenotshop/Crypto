"""Verify stored flow snapshots, manual and automatic requests and archive no-look-ahead."""
import sys,os,json,tempfile
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright
M=60000
T=1798020000000
now=T+45000
calls=[]
def api(route):
    u=urlsplit(route.request.url)
    assert u.hostname in ('fapi.binance.com','api.binance.com')
    q=parse_qs(u.query)
    k=u.path.split('/')[-1]
    calls.append(k)
    if k=='time':data={'serverTime':now}
    elif k=='aggTrades':
        t=int(q['endTime'][0])+1
        data=[dict(a=1,T=t-2,m=False,p='100',q='600'),dict(a=2,T=t-1,m=True,p='100',q='400')]
    elif k=='openInterestHist':
        t=int(q['endTime'][0])+5*M
        data=[dict(symbol='ETHUSDT',timestamp=t-j*M,sumOpenInterest=x) for j,x in [(20,'100'),(5,'104'),(0,'99999')]]
    elif k=='klines':
        t=int(q['endTime'][0])+1
        n=int(q['limit'][0])
        step=M if u.hostname=='fapi.binance.com' else 5*M
        data=[[i,100,101,99,100,1000,i+step-1,100000,1,600,60000] for i in range(t-n*step,t,step)]
    else:raise ValueError(k)
    route.fulfill(json=data,headers={'access-control-allow-origin':'*'})
with tempfile.TemporaryDirectory() as temp,sync_playwright() as pw:
    b=pw.chromium.launch(**({'executable_path':os.environ['CHROMIUM']} if os.getenv('CHROMIUM') else {}))
    p=b.new_page()
    p.set_default_timeout(4000)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.route('https://**/*',api)
    p.add_init_script('Date.now=()=>window.fakeNow||'+str(now))
    p.goto(Path(sys.argv[1]).resolve().as_uri())
    p.click('#journal')
    seen=0
    for i in range(20):
        for side in [1,-1]:
            p.locator('.scAction').nth(i).click()
            assert p.locator('#flowSignal .fGrid>div').count()==4
            p.click(f'#scOptions [data-side="{side}"]')
            assert p.is_hidden('#flowConfirm')
            p.click('#plFinish')
            if p.is_visible('#flowConfirm'):
                assert p.locator('#flowConfirm .fGrid>div').count()==4
                seen+=1
            p.click('#plReset');assert p.is_hidden('#flowConfirm')
            p.click('#plClose')
    assert seen==17 and not calls
    print('OK 40 archive sides, 17 reveals only after confirmation')
    p.evaluate("""t=>{
        const rows=Array.from({length:65},(_,i)=>[t+(i-65)*60000,100,101,99,100,i>=60?100000:10000]);
        const src={rows,coin:'ETHUSDT',market:true,at:t+45000,id:'ETHUSDT-'+(t+45000)+'-1',
                   T:t,tick:.01,rules:'0.1',version:'range-demo-1',venue:'Binance USD-M'};
        window.dispatchEvent(new CustomEvent('scenario',{detail:{src,editable:false}}))
    }""",T)
    assert not calls
    p.click('#flowSignal button')
    p.wait_for_selector('#flowSignal .fGrid')
    assert '+4%' in p.inner_text('#flowSignal') and 'Нет данных' not in p.inner_text('#flowSignal')
    p.click('#scClose')
    p.click('#wOpen');p.check('#flowAuto')
    now=T+5*M+45000
    p.evaluate("""t=>{window.fakeNow=t+45000;FlowUI.confirm({coin:'ETHUSDT',source:{},rows:[[t-60000,100,101,99,100,100000]]},t)}""",T+5*M)
    p.wait_for_function("document.querySelector('#flowCount').textContent.startsWith('2 ')")
    p.reload();p.click('#wOpen')
    assert not p.is_checked('#flowAuto')
    with p.expect_download() as event:p.click('#flowSave')
    path=Path(temp)/'flow.json';event.value.save_as(path)
    records=json.loads(path.read_text())['items']
    assert sorted(r['T'] for r in records)==[T,T+5*M]
    assert all(r['oi']==[4,100] and r['tape']==[20000,100000] and r['cvd']==[300000,1500000] for r in records)
    assert not errors,errors
    print('OK market snapshot, opt-in, capture, no auto restart, export')
    b.close()
