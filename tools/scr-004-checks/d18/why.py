# слияние агрегатов и сделок фьючерса/спота по ID: время, цена, объём, сторона; перенос через минуту
import sys,io,zipfile,pickle,collections,datetime as dt
from decimal import Decimal as D
mk=sys.argv[1]; U=1000 if mk=='spot' else 1; DS=int(dt.datetime(2025,5,18,tzinfo=dt.timezone.utc).timestamp()*1000)*U; M=60000*U
ap='../oi/zip/ETHUSDT-aggTrades-2025-05-18.zip' if mk=='fut' else 'zip/spot-agg.zip'
def rows(p):
    z=zipfile.ZipFile(p)
    for l in io.TextIOWrapper(z.open(z.namelist()[0]),newline=''):
        x=l.rstrip('\r\n').split(',')
        if x[0].isdigit(): yield x
def I(s,k): a,_,b=s.partition('.'); return int(a+b.rstrip('0').ljust(k,'0'))
T=rows(f'zip/{mk}-trades.zip'); cur=next(T); st=collections.Counter(); moved=[0]*1440; movd=[0]*1440; cnt=[0]*1440; dur=collections.Counter(); mx=0; orphan=0; ow=0; multi=[]; val=0;odd=[]
for a in rows(ap):
    f,l,t=int(a[3]),int(a[4]),int(a[5]); g=[]
    while cur and int(cur[0])<f: orphan+=1; odd.append(cur); cur=next(T,None)
    while cur and int(cur[0])<=l: g.append(cur); cur=next(T,None)
    st['агрегатов']+=1; st['сделок внутри']+=len(g); st['номеров в диапазонах']+=l-f+1; st['агрегатов с дырой в номерах']+=len(g)!=l-f+1
    if not g: st['пустой агрегат']+=1; continue
    ts=[int(x[4]) for x in g]; st['время=первая']+=t==ts[0]; st['время=последняя']+=t==ts[-1]; st['разброс>0']+=ts[-1]>ts[0]; mx=max(mx,ts[-1]-ts[0])
    st['цена/сторона не совпали']+=any(I(x[1],2)!=I(a[1],2) or x[5][0].lower()!=a[6][0].lower() for x in g); st['объём не совпал']+=sum(I(x[2],4) for x in g)!=I(a[2],4)
    ma=(t-DS)//M; s=1 if a[6][0] in 'fF' else -1; cnt[ma]+=l-f+1
    for x in g: cnt[(int(x[4])-DS)//M]-=1
    ms_=[(y-DS)//M for y in ts]
    if any(m!=ma for m in ms_):
        st['агрегатов через границу минуты']+=1; z=0
        for m,x in zip(ms_,g):
            if m!=ma: w=I(x[1],2)*I(x[2],4); moved[ma]+=w; moved[m]-=w; movd[ma]+=s*w; movd[m]-=s*w; z+=w; st['сделок в чужой минуте']+=1; st['куда: агрегат раньше сделки']+=ma<m
        multi.append((z,ma,s))
while cur: orphan+=1; odd.append(cur); cur=next(T,None)
for x in odd: m=(int(x[4])-DS)//M; w=I(x[1],2)*I(x[2],4); moved[m]-=w; movd[m]-=w*(1 if x[5][0] in 'fF' else -1); cnt[m]-=1
P=pickle.load(open(f'{mk}-agg.pkl','rb')); R=P['rows']; z=[0]*10
print(mk,dict(st),'| сделок вне агрегатов',orphan,'| макс. разброс внутри агрегата',mx/U,'мс')
print('  перенос объясняет ошибку: оборота',sum(moved[m]==R.get(m,z)[5] for m in range(1440)),'дельты',sum(movd[m]==R.get(m,z)[9] for m in range(1440)),'числа сделок',sum(cnt[m]==R.get(m,z)[6] for m in range(1440)),'минут из 1440; минут с ошибкой оборота',sum(x!=0 for x in moved),'дельты',sum(x!=0 for x in movd))
print('  крупнейшие переносы (USDT, минута UTC, сторона):',[(str(D(a)/10**6),'%02d:%02d'%divmod(m,60),s) for a,m,s in sorted(multi,reverse=True)[:4]],'| сумма |перенесённого|',D(sum(a for a,_,_ in multi))/10**6)
dl=P['delta'];k=P['kdelta'];e=[abs(a-b) for a,b in zip(dl,k)]
print('  ошибка дельты к обороту минуты: макс %.4f%%'%max(100*x/q for x,q in zip(e,P['q'])),'| смена знака:',[('%02d:%02d'%divmod(m,60),str(D(dl[m])/10**6),str(D(k[m])/10**6)) for m in range(1440) if (dl[m]>0)!=(k[m]>0)])
for w in(5,15,60): print(f'  окна {w} мин с ошибкой дельты:',sum(sum(dl[i:i+w])!=sum(k[i:i+w]) for i in range(0,1440,w)),'из',1440//w)
