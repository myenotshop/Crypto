import sys,urllib.request as u,hashlib,pathlib,time
from concurrent.futures import ThreadPoolExecutor as T
Z=pathlib.Path(sys.argv[1]);B='https://data.binance.vision/data/'
F={'fut-trades':'futures/um/daily/trades/ETHUSDT/ETHUSDT-trades-2025-05-18.zip','spot-trades':'spot/daily/trades/ETHUSDT/ETHUSDT-trades-2025-05-18.zip','spot-agg':'spot/daily/aggTrades/ETHUSDT/ETHUSDT-aggTrades-2025-05-18.zip','spot-1m':'spot/daily/klines/ETHUSDT/1m/ETHUSDT-1m-2025-05-18.zip','spot-1s':'spot/daily/klines/ETHUSDT/1s/ETHUSDT-1s-2025-05-18.zip','fut-1m':'futures/um/daily/klines/ETHUSDT/1m/ETHUSDT-1m-2025-05-18.zip'}
def g(kv):
    k,p=kv; f=Z/(k+'.zip')
    for a in range(4):
        try:
            c=u.urlopen(B+p+'.CHECKSUM',timeout=30).read().decode().split()
            if not f.exists() or hashlib.sha256(f.read_bytes()).hexdigest()!=c[0]: f.write_bytes(u.urlopen(B+p,timeout=100).read())
            h=hashlib.sha256(f.read_bytes()).hexdigest(); return k,f.stat().st_size,'SHA совпал' if h==c[0] else 'SHA НЕ СОВПАЛ',h[:12],c[1]
        except Exception as e: err=repr(e); time.sleep(2)
    return k,'ОШИБКА',err
with T(3) as t:
    for r in t.map(g,F.items()): print(*r)
