import urllib.request as u,urllib.parse as p,re
from concurrent.futures import ThreadPoolExecutor as T
B="https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?"
def get(**k):
    return u.urlopen(B+p.urlencode(k),timeout=30).read().decode()
def dirs(x): return re.findall(r'<Prefix>([^<]+)</Prefix>',get(delimiter='/',prefix=x))[1:]
def rng(x):
    m='';first=last=None;n=0
    while True:
        t=get(prefix=x,marker=m) if m else get(prefix=x)
        c=[(a,s) for a,s in re.findall(r'<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>',t) if a.endswith('.zip')]
        ks=re.findall(r'<Key>([^<]+)</Key>',t)
        if c: first=first or c[0]; last=c[-1]; n+=len(c)
        if '<IsTruncated>true' not in t or not ks: break
        m=ks[-1]
    f=lambda z:(z[0].split('/')[-1],round(int(z[1])/1e6,2)) if z else None
    return f"{x} n={n} {f(first)} .. {f(last)}"
J=[lambda y=y:(y,[d.split('/')[-2] for d in dirs(y)]) for y in ("data/futures/um/daily/","data/futures/um/monthly/","data/spot/daily/","data/futures/cm/daily/","data/option/daily/")]
R=["data/futures/um/daily/%s/ETHUSDT/"%k for k in("bookDepth","bookTicker","liquidationSnapshot","metrics","trades","aggTrades")]+["data/futures/um/monthly/bookTicker/ETHUSDT/","data/futures/um/monthly/fundingRate/ETHUSDT/","data/futures/cm/daily/liquidationSnapshot/ETHUSD_PERP/","data/spot/daily/trades/ETHUSDT/","data/spot/daily/klines/ETHUSDT/1s/"]
J+=[lambda y=y:rng(y) for y in R]
def s(f):
    try:return f()
    except Exception as e:return 'ERR %r'%e
with T(6) as t: print(*t.map(s,J),sep='\n')
