import sys,csv,io,zipfile,datetime as dt,statistics as st
from decimal import Decimal as D
S=sys.argv[1]; u=lambda *a:int(dt.datetime(*a,tzinfo=dt.timezone.utc).timestamp()*1000); D0=u(2025,5,18); Q=900_000; T=u(2025,5,18,17,30); f=lambda t:dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).strftime('%H:%M:%S.%f')[:-3]
def rd(p): z=zipfile.ZipFile(p); return io.TextIOWrapper(z.open(z.namelist()[0]),newline='')
# лента: целые числа, цена ×100, объём ×1000 → оборот ×1e5
N=86400; qb=[0]*N; qs=[0]*N; bb=[0]*N; bs=[0]*N; last=[None]*N; cnt=[0]*N; n=bad=back=idgap=tgap=0; pi=pl=pt=None; edge={T:[]}; lowt=None; first=None
IN=[]
r=rd(S+'/oi/zip/ETHUSDT-aggTrades-2025-05-18.zip'); next(r)
for line in r:
    a,p,q,fi,la,t,m=line.rstrip().split(','); P=round(float(p)*100); V=round(float(q)*1000); a=int(a); fi=int(fi); la=int(la); t=int(t); n+=1
    if pi is not None: idgap+=a!=pi+1; tgap+=fi!=pl+1; back+=t<pt
    pi,pl,pt=a,la,t; first=first or t
    if not D0<=t<D0+86400000: bad+=1; continue
    i=(t-D0)//1000; w=P*V
    if m in('true','True'): qs[i]+=w; bs[i]+=V
    else: qb[i]+=w; bb[i]+=V
    last[i]=P; cnt[i]+=la-fi+1
    if abs(t-T)<=60: edge[T].append((t-T,p,q,m))
    if T-Q<=t<T and (lowt is None or P<lowt[1]): lowt=(t,P)
print('строк ленты',n,'| вне суток',bad,'| разрывов номеров',idgap,'| разрывов номеров сделок',tgap,'| время назад',back,'|',f(first),f(pt))
t_=list(csv.DictReader(rd(S+'/a1run/zip/ETHUSDT-15m-2025-05.zip'))); C={int(x['open_time']):x for x in t_ if D0<=int(x['open_time'])<D0+86400000}
def win(a,b): s=slice((a-D0)//1000,(b-D0)//1000); return sum(qb[s]),sum(qs[s]),sum(bb[s]),sum(bs[s]),sum(cnt[s])
ok=0; dif=[]
for t,x in sorted(C.items()):
    b,s,vb,vs,c=win(t,t+Q); e=(D(b+s)/100000-D(x['quote_volume']),D(b)/100000-D(x['taker_buy_quote_volume']),D(vb+vs)/1000-D(x['volume']),c-int(x['count']))
    if any(e): dif.append((f(t)[:5],*map(str,e)))
    else: ok+=1
print('M15 совпали точно',ok,'из',len(C),'| расхождения',len(dif),dif[:12])
b,s,vb,vs,c=win(T-4*Q,T); print('окно 16:30–17:30: оборот',D(b+s)/100000,'дельта',D(b-s)/100000,'сделок',c)
B,Z,x,y,_=win(D0,T); print('VWAP дня из ленты',round(float(D(B+Z)/100/D(x+y)),8))
print('у границы T, мс от T:',edge[T][:0] or [e for e in edge[T] if e[0]<0][-3:],'|',[e for e in edge[T] if e[0]>=0][:3])
for sh in(-1,1): z=win(T-4*Q+sh*1000,T+sh*1000); print('сдвиг окна на',sh,'с: дельта меняется на',D(z[0]-z[1]-b+s)/100000)
print('минимум свечи 17:15:',f(lowt[0]),lowt[1]/100); a=T-Q; c1=(lowt[0]-D0)//1000*1000+D0
p1=win(a,c1); p2=win(c1,T); print('дельта до секунды минимума',round((p1[0]-p1[1])/1e11,1),'млн; с неё до 17:30',round((p2[0]-p2[1])/1e11,1),'млн'); print('по минутам, млн:',[(17*60+15+k,round((lambda z:(z[0]-z[1])/1e11)(win(a+k*60000,a+k*60000+60000)),1),last[(a-D0)//1000+k*60+59] and last[(a-D0)//1000+k*60+59]/100) for k in range(15)])
# OI
px=last[:]; 
for i in range(1,N): px[i]=px[i] or px[i-1]
for s in('ETHUSDT','BTCUSDT'):
    R=list(csv.DictReader(rd(f'{S}/oi/zip/{s}-metrics-2025-05-18.zip'))); ts=[int(dt.datetime.fromisoformat(x['create_time']).replace(tzinfo=dt.timezone.utc).timestamp()*1000) for x in R]
    so=sorted(ts); full=set(range(D0,D0+86400000,300000)); print(s,'строк',len(R),'| по порядку в файле:',ts==so,'| повторов',len(ts)-len(set(ts)),'| вне сетки 5 мин',len(set(ts)-full),'| первая',f(so[0]),'последняя',dt.datetime.fromtimestamp(so[-1]/1000,dt.timezone.utc),'| нет моментов',[f(t)[:5] for t in sorted(full-set(ts))],'| пустых',sum(v=='' for x in R for v in x.values()),'| нулевых OI',sum(float(x['sum_open_interest'])==0 for x in R))
    M=dict(zip(ts,R))
    for t in(T-3600000,T-900000,T-300000,T,T+300000): x=M.get(t); print('  ',f(t)[:5],x and (x['sum_open_interest'].rstrip('0'),x['sum_open_interest_value'].rstrip('0'),x['sum_taker_long_short_vol_ratio']))
    if s=='ETHUSDT':
        I=[((t-D0)//1000,float(x['sum_open_interest_value'])/float(x['sum_open_interest'])*100) for t,x in M.items() if D0+900000<=t<D0+86400000-900000]
        E=sorted((st.median(abs(px[i+k]/v-1)*1e4 for i,v in I),k) for k in range(-600,601,5) ); print('   сдвиг цены OI, с (медиана ошибки, б.п.):',[(k,round(e,2)) for e,k in E[:5]],'| при 0:',round([e for e,k in E if k==0][0],2),'| при -300:',round([e for e,k in E if k==-300][0],2),'при +300:',round([e for e,k in E if k==300][0],2))
        for nm,k in(('5 мин ДО метки',-300),('5 мин ПОСЛЕ метки',0),('10–5 мин до',-600)):
            d=[]
            for t,x in M.items():
                a=t+k*1000
                if D0<=a and a+300000<=D0+86400000: z=win(a,a+300000); d.append(abs(z[2]/z[3]/float(x['sum_taker_long_short_vol_ratio'])-1))
            print('   соотношение покупок/продаж,',nm,': медиана ошибки %.4f%%, совпало до 0,01%%: %d из %d'%(st.median(d)*100,sum(v<1e-4 for v in d),len(d)))
