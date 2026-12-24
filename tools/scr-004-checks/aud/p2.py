import json,urllib.request as u,re
from decimal import Decimal as D
from concurrent.futures import ThreadPoolExecutor as T
def raw(x):
    try:return u.urlopen(x,timeout=25).read()
    except Exception as e:return 'ERR %s'%e
def rpi(s):
    d=raw(f'https://fapi.binance.com/fapi/v1/aggTrades?symbol={s}&limit=1000')
    if isinstance(d,str):return s+d
    d=json.loads(d);q=n=dq=dn=D(0);z=0
    for r in d:
        v=D(r['p'])*D(r['q']);w=D(r['p'])*D(r['nq']);g=-1 if r['m'] else 1;q+=v;n+=w;dq+=g*v;dn+=g*w;z+=v!=w
    return f"{s}: {len(d)} агрегатов за {(d[-1]['T']-d[0]['T'])/1000:.0f} с, с RPI {z}, доля RPI в обороте {100*(q-n)/q:.2f}%, дельта q {dq:.0f}, дельта nq {dn:.0f}"
def ls(x):
    d=raw(x)
    if isinstance(d,str):return x+' '+d
    f=re.findall(r'href="([^"]+)"',d.decode('utf8','replace'));return f"{x} n={len(f)} {f[1:3]} .. {f[-2:]}"
J=[(rpi,s) for s in('BTCUSDT','ETHUSDT','SOLUSDT','XRPUSDT','DOGEUSDT','LINKUSDT')]+[(ls,f'https://quote-saver.bycsi.com/orderbook/{c}/{s}/') for c in('linear','spot') for s in('BTCUSDT','ETHUSDT')]+[(ls,'https://public.bybit.com/trading/ETHUSDT/')]
with T(5) as t:print(*t.map(lambda j:j[0](j[1]),J),sep='\n')
