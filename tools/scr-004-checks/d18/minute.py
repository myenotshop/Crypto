# python minute.py <папка d18> <fut|spot> <trades|agg> : минуты целыми числами против свечей биржи
import sys,io,csv,zipfile,pickle,collections,datetime as dt
from decimal import Decimal as D
R,mk,kd=sys.argv[1:4]; U=1000 if mk=='spot' else 1  # мкс -> мс
D0=int(dt.datetime(2025,5,18,tzinfo=dt.timezone.utc).timestamp()*1000)
src={'fut-trades':f'{R}/zip/fut-trades.zip','fut-agg':f'{R}/../oi/zip/ETHUSDT-aggTrades-2025-05-18.zip','spot-trades':f'{R}/zip/spot-trades.zip','spot-agg':f'{R}/zip/spot-agg.zip'}[f'{mk}-{kd}']
def rd(p): z=zipfile.ZipFile(p); assert len(z.namelist())==1; return io.TextIOWrapper(z.open(z.namelist()[0]),newline='')
def I(s,k): # точное целое s*10^k
    a,_,b=s.partition('.'); b=b.rstrip('0'); assert len(b)<=k,s; return int(a+b.ljust(k,'0'))
K=1440; q=[0]*K;b=[0]*K;v=[0]*K;vb=[0]*K;n=[0]*K;o=[None]*K;h=[0]*K;l=[10**18]*K;c=[None]*K
N=out=gap=miss=back=0;pid=pt=None;tg=0;pl=None;badq=0;maxback=0;W=[];span={}
W0,W1=14*60,18*60; DS=D0*U
for line in rd(src):
    x=line.rstrip('\r\n').split(',')
    if not x[0].isdigit(): continue
    N+=1; i=int(x[0]); P=I(x[1],2); Q=I(x[2],4); w=P*Q   # w = USDT*1e6
    if kd=='trades': t=int(x[4]); mm=x[5]; cnt=1; badq+=D(x[3])*1000000!=w
    else:
        t=int(x[5]); mm=x[6]; f,la=int(x[3]),int(x[4]); cnt=la-f+1
        if pl is not None and f!=pl+1: tg+=1
        pl=la; span[i]=(f,la,t)
    assert mm in('true','false','True','False'); buy=mm[0] in 'fF'
    if pid is not None:
        if i!=pid+1: gap+=1; miss+=i-pid-1
        if t<pt: back+=1; maxback=max(maxback,pt-t)
    pid,pt=i,t; m=(t-DS)//(60000*U)
    if not 0<=m<K: out+=1; continue
    q[m]+=w; v[m]+=Q; n[m]+=cnt
    if buy: b[m]+=w; vb[m]+=Q
    if o[m] is None: o[m]=P
    c[m]=P
    if P>h[m]: h[m]=P
    if P<l[m]: l[m]=P
    if kd=='trades' and W0<=m<W1: W.append((t,P,Q,buy,i))
print(mk,kd,'строк',N,'| вне суток',out,'| разрывов номеров',gap,'пропущено номеров',miss,'| разрывов ID сделок между агрегатами',tg,'| время назад',back,'макс.',maxback,'| quote_qty != цена*кол-во',badq)
C={}
for r in csv.reader(rd(f'{R}/zip/{mk}-1m.zip')):
    if r[0].isdigit(): C[(int(r[0])-DS)//(60000*U)]=r; assert int(r[6])==int(r[0])+60000*U-1
assert sorted(C)==list(range(K))
F=['open','high','low','close','volume','quote','count','buy_base','buy_quote','delta']; bad=collections.Counter(); rows={}
for m in range(K):
    r=C[m]; ref=[I(r[1],2),I(r[2],2),I(r[3],2),I(r[4],2),I(r[5],4),I(r[7],6),int(r[8]),I(r[9],4),I(r[10],6)]; ref.append(2*ref[8]-ref[5])
    my=[o[m],h[m],l[m],c[m],v[m],q[m],n[m],vb[m],b[m],2*b[m]-q[m]]; d=[a!=z for a,z in zip(my,ref)]
    for a,z in zip(F,d): bad[a]+=z
    if any(d): rows[m]=[a-z for a,z in zip(my,ref)]
print('  минут',K,'полностью совпали',K-len(rows),'| не совпало по полям',{k:x for k,x in bad.items() if x} or 0)
dl=[2*b[m]-q[m] for m in range(K)]; e=[rows.get(m,[0]*10)[9] for m in range(K)]
kd_=[2*I(C[m][10],6)-I(C[m][7],6) for m in range(K)]
print('  сутки, USDT: оборот',D(sum(q))/10**6,'дельта',D(sum(dl))/10**6,'| свечи: оборот',D(sum(I(C[m][7],6) for m in C))/10**6,'дельта',D(sum(kd_))/10**6,'| макс. |ошибка дельты| за минуту',D(max(map(abs,e)))/10**6,'| минут со сменой знака дельты',sum((a>0)!=(z>0) for a,z in zip(dl,kd_)))
pickle.dump(dict(delta=dl,kdelta=kd_,rows=rows,W=W,q=q,span=span if kd=='agg' else None,C=C),open(f'{R}/{mk}-{kd}.pkl','wb'),protocol=5)
