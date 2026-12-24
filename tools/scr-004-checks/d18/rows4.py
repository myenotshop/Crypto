import io,zipfile,datetime as dt,collections; from decimal import Decimal as D
def R(p): z=zipfile.ZipFile(p); return io.TextIOWrapper(z.open(z.namelist()[0]),newline='')
f=lambda t:dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).strftime('%H:%M:%S.%f')[:-3]
pv=None;g=collections.Counter();gh=collections.Counter();big=0;mxq=D(0)
for l in R('zip/fut-trades.zip'):
    x=l.rstrip().split(',')
    if not x[0].isdigit(): continue
    i=int(x[0])
    if pv is not None and i!=pv+1: g[i-pv-1]+=1; gh[f(int(x[4]))[:2]]+=i-pv-1
    pv=i; q3=float(x[3]);
    if abs(float(x[1])*float(x[2])-q3)>1e-3:
        w=D(x[1])*D(x[2]); print('строка',x[0],f(int(x[4])),x[5],'цена',x[1],'кол-во',x[2],'произведение',w,'quote_qty',x[3],'разница',w-D(x[3]),'в долях 2^31/100:',(w-D(x[3]))/(D(2**31)/100),'2^32/100:',(w-D(x[3]))/(D(2**32)/100))
    elif q3>big: big=q3
print('крупнейшая верная сделка',big,'| дыры в номерах: длина→число',sorted(g.items(),key=lambda z:-z[1])[:6],'макс',max(g),'| по часам UTC, больше всего',gh.most_common(5))
