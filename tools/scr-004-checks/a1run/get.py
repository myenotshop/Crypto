import sys,hashlib,urllib.request as u,pathlib,concurrent.futures as cf
O=pathlib.Path(sys.argv[1]); P=['BTCUSDT','ETHUSDT','SOLUSDT','XRPUSDT','DOGEUSDT','LINKUSDT']
def g(a):
    s,m=a; n=f'{s}-15m-2025-{m:02d}.zip'; B=f'https://data.binance.vision/data/futures/um/monthly/klines/{s}/15m/{n}'
    z=u.urlopen(B,timeout=30).read(); c=u.urlopen(B+'.CHECKSUM',timeout=30).read(); w=c.decode().split(); h=hashlib.sha256(z).hexdigest()
    if w!=[h,n]: return n,'НЕ СОШЛАСЬ',len(z)
    (O/n).write_bytes(z); (O/(n+'.CHECKSUM')).write_bytes(c); return n,'ok',len(z)
R=list(cf.ThreadPoolExecutor(6).map(g,[(s,m) for s in P for m in range(2,6)]))
print('файлов',len(R),'хеши сошлись',sum(r[1]=='ok' for r in R),'байт',sum(r[2] for r in R),[r for r in R if r[1]!='ok'])
