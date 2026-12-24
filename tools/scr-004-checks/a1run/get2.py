import sys,hashlib,time,urllib.request as u,urllib.error,pathlib
O=pathlib.Path(sys.argv[1]); P=['BTCUSDT','ETHUSDT','SOLUSDT','XRPUSDT','DOGEUSDT','LINKUSDT']; again=0
def get(a):
    global again
    for k in range(4):
        try: return u.urlopen(a,timeout=30).read()
        except urllib.error.HTTPError as e:
            if e.code!=503 or k==3: raise
            again+=1; time.sleep(2+3*k)
ok=n=0
for s in P:
    for m in range(2,6):
        f=f'{s}-15m-2025-{m:02d}.zip'; B=f'https://data.binance.vision/data/futures/um/monthly/klines/{s}/15m/{f}'
        if not (O/(f+'.CHECKSUM')).exists():
            z,c=get(B),get(B+'.CHECKSUM'); (O/f).write_bytes(z); (O/(f+'.CHECKSUM')).write_bytes(c)
        ok+=(O/(f+'.CHECKSUM')).read_text().split()==[hashlib.sha256((O/f).read_bytes()).hexdigest(),f]; n+=(O/f).stat().st_size
print('хеши сошлись',ok,'из 24; байт',n,'; повторов после 503:',again,'; файлов в папке',len(list(O.iterdir())))
