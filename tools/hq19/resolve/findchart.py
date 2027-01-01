"""Сопоставление только открытых иллюстраций и цен. Выбор по геометрии, время и инструмент заранее неизвестны."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import datetime,timezone
import json,sys,urllib.request,zipfile,hashlib,numpy as np
d=Path('vault/chartcache');d.mkdir(exist_ok=True)
def get(k):
 s,m=k;tf='1m';file=f'{s}USDT-{tf}-{m}.zip';p=d/file
 try:
  if not p.exists():
   with urllib.request.urlopen(f'https://data.binance.vision/data/futures/um/monthly/klines/{s}USDT/{tf}/{file}',timeout=35) as resp:raw=resp.read()
   if not raw.startswith(b'PK'):raise ValueError('zip')
   p.write_bytes(raw)
  with zipfile.ZipFile(p) as z:
   a=np.loadtxt(z.open(p.stem+'.csv'),delimiter=',',skiprows=1,usecols=(0,2,3))
  if a[0,0]>1e14:a[:,0]/=1000
  return a
 except Exception as e:print(file,type(e).__name__,flush=True);return np.empty((0,3))
def dot(x,h,l):
 n=len(h)
 def rolling(v):
  c=np.r_[0,np.cumsum(v)];return c[n:]-c[:-n]
 y,z=x[:,1]-x[0,1],x[:,2]-x[0,1];var=rolling(y*y+z*z)-rolling(y+z)**2/(2*n)
 m=np.mean([h,l]);h=h-m;l=l-m
 return (np.correlate(y,h)+np.correlate(z,l))/np.sqrt(np.maximum(1e-12,var)*np.sum(h*h+l*l))
def work(s,ms):
 with ThreadPoolExecutor(5) as e:a=np.vstack(list(e.map(get,[(s,m) for m in ms])))
 if not len(a):return
 print(s,len(a),'minute bars',flush=True);a[:,0]//=60000
 src=json.load(open('vault/pix.json'))
 sys.path.insert(0,'vault/tools/hq19/l1_4/source')
 from digitize import read,ink,candles
 step,cuts=read(ink('02.3'),1555,1992,110,695,(4.10,4.60))
 src['02.3 импульсный']['rows']=candles(cuts)[0]
 print('pitch',step,'candles',len(cuts))
 for name in ('02.3 импульсный','02.3 боковик','02.4 рост'):
  u=np.array(src[name]['rows']);h,l=u[:,2],u[:,3];best=[]
  for tf in ([1,3,5,10,15,20,30,45,60,90,120,180,240,360,480,720,1440] if name.endswith('импульсный') else [120 if 'боковик' in name else 30]):
   b=np.r_[0,1+np.flatnonzero(np.diff(a[:,0]//tf))]
   x=np.stack([a[b,0],np.maximum.reduceat(a[:,1],b),np.minimum.reduceat(a[:,2],b)],axis=1)
   if len(x)<len(h):continue
   for inv in [0,1]:
    v=dot(x,h,l) if not inv else dot(x,-l,-h)
    v[x[len(h)-1:,0]-x[:len(v),0]!=(len(h)-1)*tf]=-2
    k=int(v.argmax());best.append((float(v[k]),tf,inv,datetime.fromtimestamp(x[k,0]*60,timezone.utc).isoformat()))
  print(s,name,sorted(best,reverse=True)[:5],flush=True)
if __name__=='__main__':
 for coin in sys.argv[1].split(','):work(coin,[f'{m//12}-{m%12+1:02}' for m in range(int(sys.argv[2])*12,int(sys.argv[3])*12)])
