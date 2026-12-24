import json,sys,hashlib,pathlib,time,urllib.request as u,urllib.error,collections
from concurrent.futures import ThreadPoolExecutor as T
S=sorted({s for s,_ in json.load(open('../early/one.json'))['Ce']});D='2026-12-21';B='https://data.binance.vision/data/'
K={'fut':'futures/um/daily/klines/{s}/1m/{s}-1m-{d}.zip','spot':'spot/daily/klines/{s}/1m/{s}-1m-{d}.zip','oi':'futures/um/daily/metrics/{s}/{s}-metrics-{d}.zip','depth':'futures/um/daily/bookDepth/{s}/{s}-bookDepth-{d}.zip'}
def g(a):
    k,s=a;p=B+K[k].format(s=s,d=D);f=pathlib.Path('zip')/f'{k}-{s}.zip'
    for i in range(4):
        try:
            c=u.urlopen(p+'.CHECKSUM',timeout=20).read().decode().split()[0]
            if not f.exists(): f.write_bytes(u.urlopen(p,timeout=40).read())
            if hashlib.sha256(f.read_bytes()).hexdigest()==c: return k,s,'ok'
            f.unlink()
        except urllib.error.HTTPError as e:
            if e.code==404: return k,s,'404'
        except Exception: pass
        time.sleep(1+i)
    return k,s,'сбой'
def bybit(s):
    try: r=u.urlopen(u.Request(f'https://quote-saver.bycsi.com/orderbook/linear/{s}/{D}_{s}_ob200.data.zip',method='HEAD'),timeout=20); return s,True
    except Exception as e: return s,getattr(e,'code',repr(e)[:40])
with T(6) as t:
    R=list(t.map(g,[(k,s) for k in K for s in S])); Y=list(t.map(bybit,S))
print(len(S),collections.Counter((k,r) for k,_,r in R)); print('не ok:',[(k,s,r) for k,s,r in R if r!='ok']); print('Bybit ob200 HEAD:',sum(v is True for _,v in Y),'нет:',[(s,v) for s,v in Y if v is not True]); print('МБ',sum(p.stat().st_size for p in pathlib.Path('zip').iterdir())/1e6)
