# Открытые данные Binance USD-M, без ключей. Не больше ~900 веса в минуту: рядом работает скринер.
import json,time,urllib.request,sys,os
B='https://fapi.binance.com'; log=[]; out=sys.argv[1]
def get(path,w):
    while True:
        now=time.time(); log[:]=[x for x in log if x[0]>now-60]
        if sum(x[1] for x in log)+w<=900: break
        time.sleep(1)
    log.append((time.time(),w))
    for k in range(4):
        try:
            with urllib.request.urlopen(B+path,timeout=20) as r:
                if int(r.headers.get('X-MBX-USED-WEIGHT-1M','0'))>1700: time.sleep(20)
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (418,429): raise SystemExit('лимит биржи, стоп')
            time.sleep(2)
        except Exception: time.sleep(2)
    return None
info=get('/fapi/v1/exchangeInfo',1)
syms={s['symbol']:s['onboardDate'] for s in info['symbols'] if s['contractType']=='PERPETUAL' and s['quoteAsset']=='USDT' and s['status']=='TRADING'}
t24={x['symbol']:float(x['quoteVolume']) for x in get('/fapi/v1/ticker/24hr',40)}
res={}; fail=[]
for i,(s,on) in enumerate(sorted(syms.items(),key=lambda x:-t24.get(x[0],0))):
    k=get(f'/fapi/v1/klines?symbol={s}&interval=1h&limit=1000',5)
    d=get(f'/fapi/v1/depth?symbol={s}&limit=100',5)
    if not k or not d: fail.append(s); continue
    res[s]={'on':on,'v24':t24.get(s,0),'k':[[r[0]]+[float(x) for x in (r[1],r[2],r[3],r[4],r[7])] for r in k[:-1]],
            'b':[[float(p),float(q)] for p,q in d['bids']],'a':[[float(p),float(q)] for p,q in d['asks']]}
    if i%50==0: print(i,s,flush=True)
json.dump({'at':time.time(),'res':res,'fail':fail},open(os.path.join(out,'data.json'),'w'))
print('готово',len(res),'ошибок',len(fail),fail[:5])
