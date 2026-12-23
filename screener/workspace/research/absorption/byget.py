from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zipfile import ZipFile
import gzip,hashlib
def download(job):
 s,k=job
 fn=f'2026-12-21_{s}USDT_ob200.data.zip' if k=='book' else f'{s}USDT2026-12-21.csv.gz'
 u=('https://quote-saver.bycsi.com/orderbook/linear/' if k=='book' else 'https://public.bybit.com/trading/')+s+'USDT/'+fn
 f=Path('raw')/fn
 try:
  if not f.exists():
   with urlopen(u,timeout=80) as r:
    print(fn,r.headers.get('content-length'),flush=True)
    if int(r.headers.get('content-length',0))>180000000: return
    with open(str(f)+'.part','wb') as out:
     for i in range(181):
      z=r.read(1000000)
      if not z:break
      out.write(z)
     else:return
    Path(str(f)+'.part').rename(f)
  if k=='book':
   with ZipFile(f) as z:print(fn,z.namelist()[:1],z.open(z.namelist()[0]).read(100))
  else:print(fn,gzip.open(f).read(150))
  print(fn,hashlib.sha256(f.read_bytes()).hexdigest(),flush=True)
 except Exception as e:print(fn,e,flush=True)
with ThreadPoolExecutor(4) as t:list(t.map(download,[(s,k) for s in ['POWER','SKY','ENA','STRK'] for k in ['book']]))
