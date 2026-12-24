import json,random,datetime as dt
from fractions import Fraction as F
from decimal import Decimal
Q=900_000; DAY=86_400_000; D0=int(dt.datetime(2025,5,18,tzinfo=dt.timezone.utc).timestamp()*1000)
hm=lambda s,d=0:D0+d*DAY+(int(s[:2])*60+int(s[3:]))*60_000
def mk(flat,rows): return [[D0-DAY+i*Q]+flat for i in range(92)]+[[D0-4*Q+i*Q]+r for i,r in enumerate(rows)]
COIN=mk([100,100,100,100,1000,10,500],[[100,102,99,101,2010,20,1200],[101,103,100,102,3045,30,1500],[102,102,100,101,2020,20,800],[101,104,101,104,4120,40,3000],
 [104,105,103,104,1040,10,500],[104.5,106,104,106,2100,20,1500],[106,106,104,105,3150,30,1000],[105,108,105,107,4260,40,3000],[107,110,107,109,5430,50,4000],[109,200,50,150,120000,1000,100000]])
BTC=mk([100000]*4+[1000000,10,500000],[[100000,100300,99900,100200,2002000,20,1100000],[100200,100400,100100,100100,2004000,20,900000],[100100,100200,99700,99800,2999400,30,1000000],[99800,100500,99800,100400,4008000,40,2500000],
 [100400,100600,100200,100500,1004000,10,600000],[100450,100500,100000,100100,2004000,20,800000],[100100,100900,100100,100800,3015000,30,2000000],[100800,101000,100600,100700,2016000,20,1000000],[100700,101300,100700,101200,4040000,40,3000000],[101200,150000,50000,60000,90000000,1000,1000000]])
f=lambda x:F(Decimal(str(x)))
# способ 1: словарь по времени, точные дроби
def one(rows,T):
    m={}
    for r in rows:
        if r[0]%Q or r[0] in m: raise ValueError('повтор или граница')
        m[r[0]]=[f(x) for x in r[1:]]
    w=[m.get(T-k*Q) for k in(4,3,2,1)]; last=T-Q; d=[m.get(t) for t in range(last-last%DAY,T,Q)]
    ok=None not in w; o=dict(ret=None,turn=None,delta=None,vwap=None)
    if ok: o.update(ret=(w[3][3]/w[0][0]-1)*100,turn=sum(r[4] for r in w),delta=sum(2*r[6]-r[4] for r in w))
    if None not in d and sum(r[5] for r in d)>0: o['vwap']=sum(r[4] for r in d)/sum(r[5] for r in d)
    return o
def snap(c,b,T):
    if T%Q: raise ValueError('T не на границе M15')
    x,y=one(c,T),one(b,T); return dict(coin=x,btc=y,diff=None if None in(x['ret'],y['ret']) else x['ret']-y['ret'])
# способ 2: один проход по ряду со счётчиком непрерывности и накоплением
def pas(rows,T):
    s=q=b=0; n=0; day=None; good=False; h=[]; prev=None
    for t,o_,hi,lo,c,qv,bv,tb in sorted(rows):
        if t+Q>T: break
        if prev is None or t!=prev+Q: h=[]; good=False
        if t//DAY!=day: day=t//DAY; q=b=0; good=t%DAY==0
        q+=f(qv); b+=f(bv); h=(h+[(f(o_),f(c),f(qv),f(tb))])[-4:]; prev=t
    r=dict(ret=None,turn=None,delta=None,vwap=None)
    if prev!=T-Q: return r
    if len(h)==4: buy=sum(x[3] for x in h); tot=sum(x[2] for x in h); r.update(ret=(h[3][1]-h[0][0])*100/h[0][0],turn=tot,delta=buy-(tot-buy))
    if good and b: r['vwap']=q/b
    return r
def snap2(c,b,T): x,y=pas(c,T),pas(b,T); return dict(coin=x,btc=y,diff=None if x['ret'] is None or y['ret'] is None else x['ret']-y['ret'])
cut=lambda rows,*ts:[r for r in rows if r[0] not in ts]
A,B0,C=hm('01:15'),hm('00:00'),hm('00:15')
Z=lambda rows:[[r[0],r[4],r[4],r[4],r[4],0,0,0] if r[0]==hm('00:00') else r for r in rows]
cases={'1 обычный 01:15':(COIN,BTC,A),'2 T=00:00':(COIN,BTC,B0),'3 T=00:15':(COIN,BTC,C),
'4 01:15 нет BTC 00:30':(COIN,cut(BTC,hm('00:30')),A),'5 01:15 нет BTC 00:15 (первая)':(COIN,cut(BTC,hm('00:15')),A),'6 01:15 нет BTC 01:00 (последняя), 01:15 есть':(COIN,cut(BTC,hm('01:00')),A),
'7 01:15 нет BTC 00:00 (вне часа)':(COIN,cut(BTC,hm('00:00')),A),'8 00:15 нет BTC 23:45':(COIN,cut(BTC,hm('23:45',-1)),C),'9 00:00 нет BTC 17.05 10:00':(COIN,cut(BTC,hm('10:00',-1)),B0),'10 00:15 объём монеты 00:00 = 0':(Z(COIN),BTC,C)}
sh=lambda v:None if v is None else round(float(v),6)
for k,(c,b,T) in cases.items():
    r=snap(c,b,T); assert r==snap2(c,b,T),k
    assert r==snap([x for x in c if x[0]<T],[x for x in b if x[0]<T],T),('будущее',k)
    print(k,'|',*[f"{n}: "+' '.join(f'{a}={sh(v)}' for a,v in r[n].items()) for n in('coin','btc')],'| diff',sh(r['diff']))
for bad in(A+1,): 
    try: snap(COIN,BTC,bad); print('!!')
    except ValueError as e: print('ошибка верно:',e)
# случайные ряды с дырами
R=random.Random(7); n=nul=0
def rnd():
    out=[]
    for i in range(200):
        if R.random()<.02: continue
        p=[R.randint(90,110) for _ in range(4)]; b=R.choice([0]+[R.randint(1,50)]*9); q=b*p[0]; out.append([D0-DAY+i*Q,p[0],max(p),min(p),p[3],q,b,R.randint(0,q)])
    return out
for _ in range(60):
    c,b=rnd(),rnd()
    for T in range(D0-DAY+Q,D0+DAY+4*Q,Q*3):
        x=snap(c,b,T); assert x==snap2(c,b,T); n+=1; nul+=x['diff'] is None
        z=lambda s:[r if r[0]<T else [r[0]]+[v*7+1 for v in r[1:]] for r in s]; assert x==snap(z(c),z(b),T)
print('случайных моментов',n,'с пустой разницей',nul)
# типичные ошибки: что они покажут
m={r[0]:r for r in COIN}; g=lambda T:[m[T-k*Q] for k in(4,3,2,1)]
print('ошибки монеты 01:15: от прошлого close',sh((F(109)/104-1)*100),'| со свечой T',sh((F(150)/106-1)*100),'| VWAP по (h+l+c)/3',sh(sum(F(r[2]+r[3]+r[4])/3*r[6] for r in COIN if D0<=r[0]<A)/150),'| VWAP за 4 свечи',sh(F(sum(r[5] for r in g(A)),sum(r[6] for r in g(A)))),'| дельта без удвоения',sum(r[7] for r in g(A)))
kv=[r for r in COIN if D0-3*3600000<=r[0]<A]; print('VWAP с полуночи Киева 01:15',sh(F(sum(r[5] for r in kv),sum(r[6] for r in kv))),'| BTC разрыв №4: ходом 4 последних имеющихся',sh((F(101200)/F(100400)-1)*100),'| ноль вместо BTC даёт разницу',sh((f(109)/f(104.5)-1)*100))
for r in COIN+BTC: assert r[3]<=min(r[1],r[4]) and r[2]>=max(r[1],r[4]) and 0<=r[7]<=r[5] and r[3]<=r[5]/r[6]<=r[2],r
print('D0',D0); print(json.dumps({'coin':COIN[92:],'btc':BTC[92:]},separators=(',',':')))
