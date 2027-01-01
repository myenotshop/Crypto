from pathlib import Path
import urllib.request,zipfile,hashlib,json,time,sys
from concurrent.futures import ThreadPoolExecutor
folder=Path(sys.argv[1])
jobs=[('BTC',tf,'2023-%02d'%m) for tf,ms in [('6h',range(1,9)),('8h',range(1,9)),('30m',[4,5]),('2h',[2,3,4])] for m in ms]
jobs+=[('SUI','4h',m) for m in ['2024-11','2024-12','2025-01']]+[('BTC','1d',f'2021-0{m}') for m in range(1,6)]
def one(job):
 s,t,m=job
 p=folder/f'{s}-{t}-{m}.zip'
 fn=f'{s}USDT-{t}-{m}.zip'
 u=f'https://data.binance.vision/data/futures/um/monthly/klines/{s}USDT/{t}/{fn}'
 for a in range(3):
  try:
   if not p.exists():p.write_bytes(urllib.request.urlopen(u,timeout=15).read())
   z=zipfile.ZipFile(p); assert z.namelist()==[fn[:-3]+'csv'] and z.testzip() is None
   b=[l.split(',')[:5] for l in z.read(z.namelist()[0]).decode().splitlines() if l[0].isdigit()]
   print(p.name,len(b),hashlib.sha256(p.read_bytes()).hexdigest(),flush=True)
   return [[int(x[0])]+[round(float(v)*100000) for v in x[1:]] for x in b]
  except Exception as e:msg=str(e);time.sleep(1)
 raise ValueError((u,msg))
with ThreadPoolExecutor(6) as pool:r=list(pool.map(one,jobs))
json.dump({k:[x for (s,t,m),rows in zip(jobs,r) if t==tf for x in rows] for k,tf in [('SUI4h','4h'),('BTC','1d')]},open(folder/'extra.json','w'))
