import sys,csv,io,zipfile,datetime as dt
S=sys.argv[1]; D0=int(dt.datetime(2025,5,18,tzinfo=dt.timezone.utc).timestamp()*1000); Q=900_000; f=lambda t:dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).strftime('%H:%M:%S.%f')[:-3]
def rd(p): z=zipfile.ZipFile(p); return io.TextIOWrapper(z.open(z.namelist()[0]),newline='')
X=[[0,0,0,0] for _ in range(96)]; G=[0]*96; near={}; gaps=[]; pl=pt=None; big=[]
r=rd(S+'/oi/zip/ETHUSDT-aggTrades-2025-05-18.zip'); next(r)
for line in r:
    a,p,q,fi,la,t,m=line.rstrip().split(','); t=int(t); fi=int(fi); la=int(la); w=round(float(p)*100)*round(float(q)*1000); V=round(float(q)*1000); k=(t-D0)//Q; b=m.lower()!='true'
    y=X[k]; y[0]+=w; y[1]+=w*b; y[2]+=V; y[3]+=la-fi+1
    if pl is not None and fi!=pl+1: G[k]+=fi-pl-1
    if pt is not None and t-pt>3000: big.append((f(pt),f(t)))
    e=(t+Q//2-D0)//Q*Q+D0; d=t-e
    if abs(d)<=300: near.setdefault(e,[]).append((d,w,b,V,la-fi+1))
    pl,pt=la,t
C={(int(x['open_time'])-D0)//Q:x for x in csv.DictReader(rd(S+'/a1run/zip/ETHUSDT-15m-2025-05.zip')) if D0<=int(x['open_time'])<D0+86400000}
E={k:(round(float(x['quote_volume'])*1e5)-X[k][0],round(float(x['taker_buy_quote_volume'])*1e5)-X[k][1],round(float(x['volume'])*1000)-X[k][2],int(x['count'])-X[k][3]) for k,x in C.items()}
print('сумма за сутки (свечи − лента): оборот',sum(e[0] for e in E.values())/1e5,'покупки',sum(e[1] for e in E.values())/1e5,'объём',sum(e[2] for e in E.values())/1e3,'сделок',sum(e[3] for e in E.values()),'| пропущенных номеров сделок',sum(G))
vol={k:e for k,e in E.items() if any(abs(v)>2 for v in e[:3])}; print('только счётчик сделок отличается:',sum(1 for k,e in E.items() if k not in vol and e[3]),'| отличается объём:',len(vol)); print('нет сделок дольше 3 с:',big[:6])
for k,e in sorted(vol.items()): print(' ',f(D0+k*Q)[:5],'оборот',e[0]/1e5,'покупки',e[1]/1e5,'сделок',e[3],'| номеров нет',G[k])
# объясняется ли переносом сделок через границу
cum=0; res=[]
for k in range(96):
    cum+=E[k][2]
    if k==95 or not cum: continue
    e=D0+(k+1)*Q; side=[x for x in near.get(e,[]) if (x[0]>=0)==(cum>0)]; side.sort(key=lambda x:abs(x[0])); s=0; hit=None
    for i,x in enumerate(side):
        s+=x[3]
        if s==abs(cum): hit=(i+1,x[0]); break
    single=[x[0] for x in side if x[3]==abs(cum)]
    res.append((f(e)[:5],cum/1000,'первые сделок/мс',hit,'одна сделка на мс',single[:2]))
print('переносы на границах:',len(res)); [print('  ',*x) for x in res]
