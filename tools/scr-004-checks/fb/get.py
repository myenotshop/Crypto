import sys,hashlib,time,urllib.request as u,urllib.error,pathlib
O=pathlib.Path(sys.argv[1]); n='ETHUSDT-1m-2025-05-18.zip'; B='https://data.binance.vision/data/futures/um/daily/klines/ETHUSDT/1m/'+n
def get(a):
    for k in range(4):
        try: return u.urlopen(a,timeout=30).read()
        except urllib.error.HTTPError as e:
            if e.code!=503 or k==3: raise
            time.sleep(2+3*k)
z,c=get(B),get(B+'.CHECKSUM'); h=hashlib.sha256(z).hexdigest(); assert c.decode().split()==[h,n]; (O/n).write_bytes(z); (O/(n+'.CHECKSUM')).write_bytes(c); print('M1 хеш верен',h,len(z),'байт')
