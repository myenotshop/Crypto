import sys,hashlib,time,urllib.request as u,urllib.error,pathlib,concurrent.futures as cf,zipfile
O=pathlib.Path(sys.argv[1]); B='https://data.binance.vision/data/futures/um/daily/'; L=['metrics/ETHUSDT/ETHUSDT-metrics-2025-05-18.zip','metrics/BTCUSDT/BTCUSDT-metrics-2025-05-18.zip','aggTrades/ETHUSDT/ETHUSDT-aggTrades-2025-05-18.zip']
def get(a):
    for k in range(4):
        try: return u.urlopen(a,timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code!=503 or k==3: raise
            time.sleep(2+3*k)
def g(p):
    n=p.split('/')[-1]; z,c=get(B+p),get(B+p+'.CHECKSUM'); h=hashlib.sha256(z).hexdigest(); (O/n).write_bytes(z); (O/(n+'.CHECKSUM')).write_bytes(c)
    with zipfile.ZipFile(O/n) as f: i=f.infolist(); head=f.open(i[0]).read(420).decode()
    return n,len(z),h,'хеш верен' if c.decode().split()==[h,n] else 'НЕ СОШЁЛСЯ',[(x.filename,x.file_size) for x in i],head
for r in cf.ThreadPoolExecutor(3).map(g,L): print(*r[:5]); print(r[5]); print()
