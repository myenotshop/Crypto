from urllib.request import urlopen
import concurrent.futures as cf
def url(k,s,d):
 base='https://data.binance.vision/data/'
 if k in ('spot','um'):
  i='5m' if k=='spot' else '1m'
  return base+('spot' if k=='spot' else 'futures/um')+f'/daily/klines/{s}USDT/{i}/{s}USDT-{i}-{d}.zip'
 return base+f'futures/um/daily/{k}/{s}USDT/{s}USDT-{k}-{d}.zip'
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import csv, time,sys
def get(job):
 k,s,d=job
 assert d=='2026-12-21' or d.startswith(('2025-05-','2025-06-'))
 u=url(k,s,d)
 f=Path('raw')/u.split('/')[-1]
 alt=Path('../study/cache')/f.name
 if alt.exists():f=alt
 for ext in ('','.CHECKSUM'):
  p=Path(str(f)+ext)
  if not p.exists():
   try:
    with urlopen(u+ext,timeout=16) as r:b=r.read(4000000)
    assert (b.startswith(b'PK') if not ext else len(b.split()[0])==64)
    p.write_bytes(b)
   except Exception as e:return (p.name,str(e))
 try:
  assert sha256(f.read_bytes()).hexdigest()==Path(str(f)+'.CHECKSUM').read_text().split()[0]
  with ZipFile(f) as z:assert z.testzip() is None
  return (f.name,'ok')
 except Exception as e:return(f.name,'broken '+str(e))
if __name__=='__main__':
 Path('raw').mkdir(exist_ok=True)
 syms=sorted(set(l.split()[0] for l in open('dates.txt')))
 r=[(k,s,'2026-12-21') for s in syms for k in ['bookDepth','metrics','um','spot']]
 source=Path('../early_volume/prior.csv')
 if not source.exists():source=Path('../early/prior.csv')
 prior=list(csv.DictReader(source.open()))
 seen=set()
 for l in sorted(prior,key=lambda x:x['strict'],reverse=True):
  for k in ['metrics','bookDepth']:
   j=(k,l['symbol'],l['time'][:10])
   if j not in seen:
    r.append(j);seen.add(j)
 if 'dec' in sys.argv:r=r[:4*len(syms)]
 if 'old' in sys.argv:r=r[4*len(syms):]
 with cf.ThreadPoolExecutor(28) as pool:
  for f in cf.as_completed([pool.submit(get,j) for j in r]):print(*f.result(),flush=True)
