import sys,csv,io,zipfile,json,datetime as dt
from decimal import Decimal as D
S,O=sys.argv[1:3]; D0=1747526400000; R=[(int(r[0]),D(r[1]),D(r[2]),D(r[3]),int(r[4])) for r in list(csv.reader(open(O+'/eth-tape-1m.csv')))[1:]]; J=json.load(open(S+'/oi/second.json'))
print('минут',len(R),'сетка полная',[r[0] for r in R]==list(range(D0,D0+86400000,60000)),'| второй расчёт совпал',len(J)==len(R) and all([D(a) for a in J[str(r[0])][:3]]+[J[str(r[0])][3]]==list(r[1:]) for r in R),'| покупки ≤ оборот',all(0<=r[3]<=r[2] for r in R))
print('сутки: объём',sum(r[1] for r in R),'оборот',sum(r[2] for r in R),'покупки',sum(r[3] for r in R),'агрегатов',sum(r[4] for r in R))
z=zipfile.ZipFile(S+'/a1run/zip/ETHUSDT-15m-2025-05.zip'); C={int(x['open_time']):x for x in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]))) if D0<=int(x['open_time'])<D0+86400000}
bad=[]; tot=[D(0)]*3
for i in range(96):
    g=R[i*15:i*15+15]; x=C[g[0][0]]; e=[D(x[k])-sum(r[j] for r in g) for j,k in((1,'volume'),(2,'quote_volume'),(3,'taker_buy_quote_volume'))]; tot=[a+c for a,c in zip(tot,e)]
    if any(e): bad.append(dt.datetime.fromtimestamp(g[0][0]/1000,dt.timezone.utc).strftime('%H:%M'))
print('M15 точно',96-len(bad),'из 96, отличаются',bad,'| за сутки свечи − лента',*tot)
old=[l.split(',') for l in open(S+'/oi/eth-m1-int.csv')]; print('час 16:30–17:30 с прежним файлом:',all((D(a[5])+D(a[6]),D(a[5]),D(a[7])+D(a[8]))==(r[2],r[3],r[1]) for a in old for r in R if r[0]==int(a[0])))
for r in R[1045:1050]: print(dt.datetime.fromtimestamp(r[0]/1000,dt.timezone.utc).strftime('%H:%M'),*r)
for s in('eth','btc'):
    M=dict(l.strip().split(',') for l in list(open(f'{O}/{s}-oi-5m.csv'))[1:]); z=zipfile.ZipFile(f'{S}/oi/zip/{s.upper()}USDT-metrics-2025-05-18.zip'); X={str(int(dt.datetime.strptime(x['create_time']+'+0000','%Y-%m-%d %H:%M:%S%z').timestamp()*1000)):x for x in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0])))}
    print(s,'OI меток',len(M),'сетка',list(map(int,M))==list(range(D0,D0+86400000,300000)),'= исходнику',M.keys()==X.keys() and all(D(M[t])==D(X[t]['sum_open_interest']) for t in M),{h:M[str(D0+(int(h[:2])*60+int(h[3:]))*60000)] for h in('16:25','16:30','17:20','17:25','17:30')})
