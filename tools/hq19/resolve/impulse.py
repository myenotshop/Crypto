"""Проверка адреса 02.3 по двум выгрузкам и соседнему рынку. Обучающих и экзаменационных файлов нет."""
import sys,hashlib,zipfile
from pathlib import Path
import numpy as np
from datetime import datetime,timezone
sys.path.insert(0,'vault/tools/hq19/l1_4/source')
from digitize import ink,read,candles,P,IMG
def raw(name,minutes=30):
 f=Path('vault/chartcache')/name
 print(name,hashlib.sha256(f.read_bytes()).hexdigest())
 with zipfile.ZipFile(f) as z:
  a=np.loadtxt(z.open(z.namelist()[0]),delimiter=',',skiprows=int(name!='spot30.zip'),usecols=range(5))
 t=datetime(2023,3,12,16,30,tzinfo=timezone.utc).timestamp()*1000
 a=a[(a[:,0]>=t)&(a[:,0]<t+100*1800000)]
 assert len(a)==3000//minutes and np.all(np.diff(a[:,0])==60000*minutes)
 if minutes==1:
  b=a.reshape(-1,30,5);a=np.stack([b[:,0,0],b[:,0,1],b[:,:,2].max(1),b[:,:,3].min(1),b[:,-1,4]],axis=1)
 return a
d=ink('02.3')
print(P['02.3'],hashlib.sha256((IMG/P['02.3']).read_bytes()).hexdigest())
s,r=read(d,1555,1992,110,695,(4.10,4.60))
assert len(r)==100
p=np.array(candles(r)[0])[:,2:4]
print('Шаг, центры первой и последней',round(s,4),r[0][0],r[-1][0])
def check(a):
 x=a[:,2:4].ravel();y=p.ravel()
 for cut in (200,100):
  k,b=np.polyfit(x[:cut],y[:cut],1)
  start=0 if cut==200 else cut
  err=np.abs(k*x[start:]+b-y[start:])
  print('fit',cut,'n',len(err),'r',round(float(np.corrcoef(x[start:],y[start:])[0,1]),6),'median/mean/max px',np.round([np.median(err),err.mean(),err.max()],2),'within 3px',int((err<=3).sum()))
 print('r high-low',round(float(np.corrcoef(a[:,2]-a[:,3],p[:,0]-p[:,1])[0,1]),5),'top3 ranges',np.argsort(a[:,3]-a[:,2])[:3]+1)
um=raw('um30.zip')
assert np.array_equal(um,raw('BTCUSDT-1m-2023-03.zip',1))
print('100 bars match OHLC',*[datetime.fromtimestamp(x/1000,timezone.utc).isoformat() for x in um[[0,-1],0]])
check(um);check(raw('spot30.zip'));check(raw('ETHUSDT-1m-2023-03.zip',1))
print('picture top3 ranges',np.argsort(p[:,1]-p[:,0])[:3]+1)
for i in np.argsort(p[:,1]-p[:,0])[:3]:
 print(i+1,datetime.fromtimestamp(um[i,0]/1000,timezone.utc).isoformat(),um[i,1:])
H,L=um[:,2].max(),um[:,3].min()
print('O H L C',um[0,1],H,L,um[-1,4],'net/span %',round(100*(um[-1,4]-um[0,1])/(H-L),2))
for j,k in [(0,49),(50,99)]:
 print(j+1,k+1,'high low',um[j:k+1,2].max(),um[j:k+1,3].min())
# У №11 широкая полоса захватывает левый край тела №12. Повторяем на ВСЕХ свечах, одним узким окном.
before=p.copy()
for i,(x,*_) in enumerate(r):
 strip=d[110:695,round(x)-1:round(x)+2].sum(1)
 ys=np.flatnonzero(strip>45)+110
 p[i]=2000-ys[0],2000-ys[-1]
print('№11 rows wide/narrow',2000-before[10],2000-p[10],'all centers BTC UM')
check(um)
print('all centers BTC spot')
check(raw('spot30.zip'))
