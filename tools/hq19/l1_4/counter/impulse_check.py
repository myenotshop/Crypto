import sys,zipfile,io,json
from datetime import datetime,timezone
import numpy as np
sys.path.insert(0,'tools/hq19/l1_4/source')
from digitize import read,ink
d=ink('02.3')
W=sys.argv[1]
def px(span):
    s,r=read(d,1555,1992,110,695,span);return s,r
def own(r):   # своя полоса: 3 точки у центра, самый тёмный связный кусок
    out=[]
    for c,*_ in r:
        x=int(round(c));v=d[110:695,x-1:x+2].sum(1);ys=np.flatnonzero(v>45)
        if not len(ys):out.append((np.nan,np.nan));continue
        runs=np.split(ys,np.flatnonzero(np.diff(ys)>5)[0:]+1);b=max(runs,key=lambda q:v[q].sum());out.append((-(b[0]+110),-(b[-1]+110)))
    return np.array(out,float)
def load(tf,m='2023-03',coin='BTC'):
    z=zipfile.ZipFile(f'{W}/find/{coin}-{tf}-{m}.zip');t=z.read(z.namelist()[0]).decode().splitlines()
    return np.array([[float(v) for v in l.split(',')[:5]] for l in t if l[:1].isdigit()])
# доля светлых промежутков между свечами: при верном шаге почти все
col=d[110:695].sum(0)
for span in ((2.3,5),(3.9,4.8),(4.1,4.6)):
    s,r=px(span);c=np.array([q[0] for q in r]);g=np.interp(c[:-1]+s/2,np.arange(len(col)),col);m=np.interp(c,np.arange(len(col)),col)
    print('поиск шага',span,'шаг',round(s,3),'свечей',len(r),'темнота между/по центру',round(g.mean()/m.mean(),3))
s,r=px((4.1,4.6));p=own(r);n=len(p)
def corr(a,p):
    x=a[:,2:4].ravel();y=p.ravel();return np.corrcoef(x,y)[0,1]
res=[]
for coin in ('BTC','ETH'):
  for tf in ('5m','15m','30m','1h','2h','4h'):
    try:a=load(tf,coin=coin)
    except Exception:continue
    for k in range(len(a)-n+1):res.append((corr(a[k:k+n],p),coin,tf,datetime.fromtimestamp(a[k,0]/1000,timezone.utc).isoformat()))
res.sort(reverse=True);print('лучшие в марте',res[:4])
a=load('30m');t0=datetime(2023,3,12,16,30,tzinfo=timezone.utc).timestamp()*1000;k=int(np.flatnonzero(a[:,0]==t0)[0]);q=a[k:k+n]
f=np.polyfit(q[:50,2:4].ravel(),p[:50].ravel(),1);e=np.abs(np.polyval(f,q[50:,2:4])-p[50:])
print('подгонка на 1–50, проверка на 51–100: макс ошибка px',round(e.max(),2),'средняя',round(e.mean(),2))
f=np.polyfit(q[:,2:4].ravel(),p.ravel(),1);e=np.abs(np.polyval(f,q[:,2:4])-p);print('все 100: макс',round(e.max(),2),'средняя',round(e.mean(),2))


print('сдвиг на ±1 свечу r',[round(corr(a[k+j:k+j+n],p),4) for j in (-1,0,1)])
# тела: верх и низ
up=q[:,4]>q[:,1]
B=np.array([[-u[3],-u[4]] for u in r],float);T=np.stack([q[:,[1,4]].max(1),q[:,[1,4]].min(1)],1);e=np.abs(np.polyval(f,T)-B);print('тела: медиана',np.median(e).round(2),'в пределах 3px',int((e<=3).sum()),'из 200')
# цвет
from PIL import Image
im=np.asarray(Image.open('учебная-база/img/file_00000000ec88720aa4c599cb39fb11b2.png').convert('RGB')).astype(float)
v=[]
for i,(c,*_) in enumerate(r):
    t,b=sorted([-np.polyval(f,q[i,1]),-np.polyval(f,q[i,4])]);
    if b-t<7:continue
    v.append((im[int(t)+3:int(b)-2,int(round(c))-1:int(round(c))+2].mean(),bool(up[i])))
print('крупных тел',len(v),'яркость растущих',sorted(round(x) for x,u in v if u)[:3],sorted(round(x) for x,u in v if u)[-3:],'падающих',sorted(round(x) for x,u in v if not u)[:3],sorted(round(x) for x,u in v if not u)[-3:])

