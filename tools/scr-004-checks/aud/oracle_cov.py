# Независимый пересчёт: без sel.py и coverage.py, другой способ (словари времени, Decimal, полный перебор)
import csv,zipfile,sys,json,statistics as st,collections,math,datetime as dt
from decimal import Decimal as D
A,O=sys.argv[1:3]; M5=300000; days=sys.argv[3:]
def load(s,d):
    with zipfile.ZipFile(f'{A}/{s}-5m-{d}.zip') as z: t=z.read(z.namelist()[0]).decode().splitlines()
    return {int(x[0]):tuple(D(x[k]) for k in(1,2,3,4,7)) for x in (l.split(',') for l in t) if x[0].isdigit()}
L=[r for r in csv.DictReader(open(A+'/listed.csv',encoding='utf8'),delimiter=';') if r['loaded']=='1']
S=list(csv.DictReader(open(O+'/signals.csv',encoding='utf8'),delimiter=';')); G=list(csv.DictReader(open(O+'/grid.csv',encoding='utf8'),delimiter=';'))
for d in days:
    d0=int(dt.datetime.fromisoformat(d+'T00:00+00:00').timestamp()*1000); y=(dt.date.fromisoformat(d)-dt.timedelta(1)).isoformat()
    K={r['symbol']:{**load(r['symbol'],y),**load(r['symbol'],d)} for r in L if r['day']==d}
    P=collections.defaultdict(set); liq=collections.defaultdict(set)
    for s,k in K.items():
        for T in range(d0,d0+215*M5+1,M5):
            w=[k.get(T-j*M5) for j in range(1,14)]
            if None in w: continue
            if sum(k[t][4] for t in range(T-288*M5,T,M5) if t in k)<10**7: continue
            med=st.median(x[4] for x in w[1:])
            if med==0: continue
            liq[s].add(T); o,h,l,c,q=w[0]
            if q>=100000 and q>=2*med and (h-l)*100>=o: P[s].add(T)
    sig=set()
    for s,p in P.items():
        last=-10**15
        for T in sorted(p):
            if T>d0 and T-M5 not in p and T-last>=72*M5: last=T; sig.add((s,T))
    mine={(r['symbol'],int(r['T'])) for r in S if r['day']==d}
    def hit(s,T):
        w=[K[s].get(T+j*M5) for j in range(1,73)]
        return None if None in w else max(max(x[1] for x in w)/w[0][0]-1,1-min(x[2] for x in w)/w[0][0])*100>=3
    bad=sum((r['hit']=='1')!=hit(r['symbol'],int(r['T'])) for r in S if r['day']==d)+sum((r['c_hit']=='1')!=hit(r['control'],int(r['T'])) for r in S if r['day']==d and r['control'])
    peek=sum(1 for r in S if r['day']==d and r['control'] and any(int(r['T'])-71*M5<=t<=int(r['T']) for t in P[r['control']]))
    e=b=n=0
    for h in range(6,18):
        T=d0+h*3600000
        for s in K:
            if T in liq[s]:
                x=hit(s,T)
                if x is None: continue
                n+=1; e+=x; b+=x and any(T-72*M5<t<=T for t in P[s])
    g=[r for r in G if r['day']==d and r['back']=='6']; f=lambda k:sum(int(r[k]) for r in g)
    print(d,'сигналы',len(sig),'=',len(mine),sig==mine,'| исходы расх.',bad,'| контроль был в списке раньше',peek,'| сетка',(n,e,b),(f('n'),f('events'),f('both')),(n,e,b)==(f('n'),f('events'),f('both')),flush=True)
