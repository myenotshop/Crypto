"""Python 3.11+. Replays already opened archives. Usage in README."""
from pathlib import Path
import calendar,datetime as dt,sys,csv,zipfile,hashlib,json,io,math
from decimal import Decimal
from collections import Counter
from multiprocessing import Pool
from fractions import Fraction

def setup(root):
    global Mover
    for path in ['practice73','practice74/move','practice75','practice82']:
        sys.path.insert(0,str(Path(root)/path))
    from mover77 import Mover

def read(p):
    sym,month=p.name.split('-15m-')
    y,m=map(int,month[:-4].split('-'))
    start=calendar.timegm((y,m,1,0,0,0))*1000
    with zipfile.ZipFile(p) as z:
        if len(z.namelist())!=1: raise ValueError('bundle')
        r=csv.reader(io.StringIO(z.read(z.namelist()[0]).decode('utf-8-sig')))
        if next(r)[:9]!=['open_time','open','high','low','close','volume','close_time','quote_volume','count']:raise ValueError('columns')
        rows=list(r)
    if len(rows)!=96*calendar.monthrange(y,m)[1]:raise ValueError('partial')
    out=[]
    for i,x in enumerate(rows):
        t=int(x[0])
        if t!=start+900000*i or int(x[6])!=t+899999:raise ValueError('grid')
        o,h,l,c,v,q=[Decimal(x[j]) for j in (1,2,3,4,5,7)]
        if not all(z.is_finite() for z in (o,h,l,c,v,q)) or not (0<l<=min(o,c)<=max(o,c)<=h) or min(v,q,int(x[8]))<0:raise ValueError('invalid')
        vals=[int(z*10**10) for z in (o,h,l,c)]
        if any(z*10**10!=k for z,k in zip((o,h,l,c),vals)):raise ValueError('scale')
        out.append([t//1000,*vals,float(q),int(x[8])])
    return out

def detect(rows):
    m=Mover()
    for i,r in enumerate(rows):
        lines=[m.lead,m.guard]
        prev=len(m.log)
        m.add(r[:5])
        if len(m.log)==prev:continue
        ev=m.log[-1]
        if ev['kind'] not in ('продолжение','слом'):continue
        k=ev['kind']=='слом'
        z=lines[int(k)]
        assert z.price==ev['line'] and z.side==m.side and len(z.closed)==3 and z.closed[-1]==i
        yield i,'BOS' if k else 'CONF',m.side,z.price,list(z.closed)

def h1(rows):
    h=Mover();res=[]
    for i,r in enumerate(rows):
        if i%4==3:
            bars=rows[i-3:i+1]
            assert bars[0][0]%3600==0
            h.add([bars[0][0],bars[0][1],max(x[2] for x in bars),min(x[3] for x in bars),r[4]])
        res.append(h.direction())
    return res

def features(rows,h,event):
    i,kind,d,p,ks=event
    a=ks[0]
    if a<21:return
    xx=rows[a-20:a]
    candles=[rows[j] for j in ks]
    def tr(j):return max(rows[j][2],rows[j-1][4])-min(rows[j][3],rows[j-1][4])
    tr20=sum(tr(j) for j in range(a-20,a))
    if not tr20:return
    bd=lambda z:abs(z[4]-z[1])
    total=sum(map(bd,xx))
    basev=sum(u[5] for u in xx)
    frac=sum(min(Fraction(1),Fraction(max((b[1]-p)*d,(b[4]-p)*d),bd(b))) for b in candles)/3
    assert 0<frac<=1
    path=sum(abs(rows[j][4]-rows[j-1][4]) for j in range(a-20,a))
    net=abs(rows[a-1][4]-rows[a-21][4])
    impulse=(rows[i][4]-rows[a][1])*d
    body3=sum(map(bd,candles))
    vol3=sum(z[5] for z in candles)
    f=[total>0 and 80*body3>=15*total,frac>=Fraction(1,2),basev>0 and 40*vol3>=9*basev,20*impulse>=tr20,d==h[i],path>0 and 10*net>=3*path]
    return dict(side=d,kind=kind,t=rows[i][0]+900,level=p,ts1=rows[a][0],ts2=rows[ks[1]][0],h1dir=h[i],atr20sum=tr20,
        mask=sum(int(b)<<j for j,b in enumerate(f)),closes=int(all((r[4]-p)*d>0 for r in candles)),color=int(all((r[4]-r[1])*d>0 for r in candles)),
        body=20*body3/(3*total) if total else None,share=float(frac),vol=20*vol3/(3*basev) if basev else None,imp=20*impulse/tr20,er=net/path if path else 0)

def trade(r,i,d,tr20):
    entry=r[i+1][1]
    sl=20*entry-d*tr20
    tp=20*entry+2*d*tr20
    assert min(sl,tp)>0
    for j in range(i+1,i+17):
        _,o,h,l,c=r[j][:5]
        bad=20*(l if d>0 else h)
        good=20*(h if d>0 else l)
        if (20*o-sl)*d<=0:price,reason=20*o,'gap';break
        if (20*o-tp)*d>=0:price,reason=tp,'tp';break
        if (bad-sl)*d<=0:price,reason=sl,'both' if (good-tp)*d>=0 else 'sl';break
        if (good-tp)*d>=0:price,reason=tp,'tp';break
    else:price,reason=20*c,'time'
    g=d*(price-20*entry)/(20*entry)*10000
    turn=1+price/(20*entry)
    return dict(entry=entry,exit20=price,end=r[j][0]+900,reason=reason,gross=g,net=g-7*turn,stress=g-10*turn,
        inactive=int(any(not u[6] or u[5]<=0 for u in r[i+1:j+1])))
def process(p):
    sym,month=p.name[:-4].split('-15m-')
    meta=dict(name=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),reason='ok')
    try:r=read(p)
    except (ValueError,zipfile.BadZipFile) as e:
        meta['reason']=str(e);return meta,[]
    h=h1(r);res=[]
    counts=Counter()
    meta.update(bars=len(r),zeros=sum(not z[6] or z[5]<=0 for z in r))
    for ev in detect(r):
        i,kind,d,price,ks=ev
        counts['signals']+=1
        if i<200:counts['warm']+=1;continue
        if i+16>=len(r):counts['late']+=1;continue
        z=features(r,h,ev)
        if z is None:counts['missing']+=1;continue
        z.update(sym=sym,month=month,period='late' if month>='2026-10' else 'early',zero_before=int(any(u[6]==0 or u[5]<=0 for u in r[ks[0]-20:i+1])))
        z.update(trade(r,i,d,z['atr20sum']));res.append(z)
    meta.update(counts);meta['used']=len(res)
    return meta,res

def write(p,r):
    with open(p,'w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=sorted(set().union(*(x.keys() for x in r))),lineterminator='\n')
        w.writeheader();w.writerows(r)
if __name__=='__main__':
    root,old,new=sys.argv[1:4]
    files=[p for folder in (old,new) for p in sorted(Path(folder).glob('*-15m-*.zip'))]
    assert len(files)==len(set(p.name for p in files))==1094
    stats=[];results=[]
    with Pool(6,initializer=setup,initargs=(root,)) as pool:
        for m,e in pool.imap(process,files,chunksize=3):
            stats.append(m);results.extend(e)
            if len(stats)%100==0:print(len(stats),len(results),flush=True)
    write('inputs.csv',stats);write('events.csv',results)
    print(Counter(m['reason'] for m in stats),len(results))
