import sys,csv,io,zipfile,hashlib,json,re,datetime as dt
from decimal import Decimal as D
S=sys.argv[1]; src=open(S+'/snap/ref.py',encoding='utf8').read().split('cut=lambda')[0]; exec(src)
T=int(dt.datetime(2025,5,18,17,30,tzinfo=dt.timezone.utc).timestamp()*1000); R={}
for s in('ETHUSDT','BTCUSDT'):
    p=f'{S}/a1run/zip/{s}-15m-2025-05.zip'; assert hashlib.sha256(open(p,'rb').read()).hexdigest()==open(p+'.CHECKSUM').read().split()[0]
    with zipfile.ZipFile(p) as z: t=list(csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())))
    if s=='ETHUSDT': print('поля:',t[0])
    # t,o,h,l,c,quote_volume(7),volume(5),taker_buy_quote(10)
    R[s]=[[int(r[0])]+[D(r[i]) for i in(1,2,3,4,7,5,10)] for r in t if r[0].isdigit()]
    d=[r for r in R[s] if T-T%DAY<=r[0]<T]; print(s,'хеш файла верен; свечей дня до T',len(d),'из 70; vwap каждой свечи внутри low–high:',all(r[3]<=r[5]/r[6]<=r[2] for r in d))
    for r in d[-4:]: print('  ',dt.datetime.fromtimestamp(r[0]/1000,dt.timezone.utc).strftime('%H:%M'),*r)
a=snap(R['ETHUSDT'],R['BTCUSDT'],T); assert a==snap2(R['ETHUSDT'],R['BTCUSDT'],T); print('T',T)
for n in('coin','btc'): print(n,{k:round(float(v),8) for k,v in a[n].items()})
print('diff',round(float(a['diff']),8))
for n,s in(('coin','ETHUSDT'),('btc','BTCUSDT')):
    c=[r for r in R[s] if r[0]==T-Q][0][4]; print(s,'close',c,'к VWAP %',round(float(F(c)/a[n]['vwap']-1)*100,6),'доля дельты в обороте %',round(float(a[n]['delta']/a[n]['turn'])*100,4))
