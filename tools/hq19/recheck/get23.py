from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
import sys,zipfile,time,hashlib
folder=Path(sys.argv[1]);folder.mkdir(exist_ok=True)
def get(job):
 s,m=job;p=folder/(s+'USDT-15m-2023-%02d.zip'%m)
 url=f'https://data.binance.vision/data/futures/um/monthly/klines/{s}USDT/15m/{p.name}'
 for _ in range(3):
  try:
   if not p.exists():
    b=urlopen(url,timeout=20).read()
    assert b[:2]==b'PK';p.write_bytes(b)
   with zipfile.ZipFile(p) as z:assert z.testzip() is None and z.namelist()==[p.stem+'.csv']
   return (p.name,hashlib.sha256(p.read_bytes()).hexdigest())
  except Exception as e:msg=str(e);time.sleep(.5)
 return p.name,msg
with ThreadPoolExecutor(8) as pool:
 for r in pool.map(get,[(s,m) for s in 'LTC BCH XRP LINK ADA DOGE DOT ATOM AVAX UNI'.split() for m in range(1,13)]):print(*r,flush=True)
