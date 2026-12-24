import sys,csv,io,zipfile,hashlib,datetime as dt
from fractions import Fraction as F
from decimal import Decimal as D
S=sys.argv[1]; D0=1747526400000; m=60000; P=S+'/wa/tools/tape-oi/2025-05-18/'
rd=lambda p:(lambda z:list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0])))))(zipfile.ZipFile(p))
K=rd(S+'/fb/zip/ETHUSDT-1m-2025-05-18.zip'); assert [int(x['open_time']) for x in K]==list(range(D0,D0+86400000,m))
for f,h in(('eth-tape-1m.csv','5162debda1f2067e90f720e56d63bf1b52c29044b1fbb9b51dc33c4fede1efd9'),('eth-oi-5m.csv','af30565c0e8cc11e2d1e38a07be74245bf4fb1cf18a2db12c5fbbf15fd1ac545')): assert hashlib.sha256(open(P+f,'rb').read()).hexdigest()==h
tape={int(r['t']):r for r in csv.DictReader(open(P+'eth-tape-1m.csv'))}; oi={int(r['t']):D(r['oi']) for r in csv.DictReader(open(P+'eth-oi-5m.csv'))}
Q=[x for x in rd(S+'/a1run/zip/ETHUSDT-15m-2025-05.zip') if D0<=int(x['open_time'])<D0+86400000]; ok=0
for i,x in enumerate(Q):
    g=K[i*15:i*15+15]; ok+=(D(g[0]['open']),max(D(y['high']) for y in g),min(D(y['low']) for y in g),D(g[-1]['close']),sum(D(y['quote_volume']) for y in g),sum(D(y['taker_buy_quote_volume']) for y in g))==tuple(D(x[k]) for k in('open','high','low','close','quote_volume','taker_buy_quote_volume'))
print('M1 → M15 совпали',ok,'из 96')
# способ 1: номера минут, дроби
def one():
    o,h,l,c=([F(x[k]) for x in K] for k in('open','high','low','close')); d=[2*F(x['taker_buy_quote_volume'])-F(x['quote_volume']) for x in K]; R=[]; nxt=0
    for T in range(65,1406,5):
        if T<nxt: continue
        hi=max(h[T-65:T-5]); lo=min(l[T-65:T-5]); s=1 if c[T-1]>hi else -1 if c[T-1]<lo else 0
        if not s: continue
        nxt=T+35; L=hi if s>0 else lo; fake=any(s*(c[T+k-1]-L)<=0 for k in(5,10,15)); e,x=o[T+1],o[T+31]; q=x/e
        t=tape[D0+(T-1)*m]; td=2*F(t['takerBuyQuote'])-F(t['quote']); cd=sum(d[T-15:T]); a,b=oi[D0+(T-5)*m],oi[D0+(T-20)*m]
        R.append((T,s,L,fake,10000*s*(q-1)-4*(1+q),s*td>0,s*cd>0,a>b,td,cd,a-b,e,x))
    return R
# способ 2: сначала собрать M5, потом Decimal по меткам времени
def two():
    B={}
    for x in K:
        t=int(x['open_time']); k=t-t%300000; b=B.setdefault(k,[D(x['high']),D(x['low']),None]); b[0]=max(b[0],D(x['high'])); b[1]=min(b[1],D(x['low'])); b[2]=D(x['close'])
    M={int(x['open_time']):x for x in K}; R=[]; last=None; T=D0+65*m
    while T<=D0+1405*m:
        pr=[B[T-300000*k] for k in range(2,14)]; cl=B[T-300000][2]; up=max(b[0] for b in pr); dn=min(b[1] for b in pr)
        if (last is None or T-last>=35*m) and (cl>up or cl<dn):
            last=T; long=cl>up; L=up if long else dn; aft=[B[T+300000*k][2] for k in range(3)]; fake=min(aft)<=L if long else max(aft)>=L
            e,x=D(M[T+m]['open']),D(M[T+31*m]['open']); gross=(x-e)/e if long else (e-x)/e; net=gross*10000-D(4)*(e+x)/e
            buy=D(tape[T-m]['takerBuyQuote']); sell=D(tape[T-m]['quote'])-buy; w=[M[T-j*m] for j in range(1,16)]; cb=sum(D(y['taker_buy_quote_volume']) for y in w); cs=sum(D(y['quote_volume']) for y in w)-cb
            R.append(((T-D0)//m,1 if long else -1,L,fake,net,(buy>sell) if long else (sell>buy),(cb>cs) if long else (cs>cb),oi[T-5*m]>oi[T-20*m]))
        T+=5*m
    return R
A,B2=one(),two(); print('два расчёта совпали:',len(A)==len(B2) and all(a[:2]==b[:2] and a[2]==F(b[2]) and a[3]==b[3] and abs(a[4]-F(b[4]))<F(1,10**15) and a[5:8]==b[5:8] for a,b in zip(A,B2)))
hm=lambda T:f'{T//60:02d}:{T%60:02d}'
for a in A: print(hm(a[0]),'LONG ' if a[1]>0 else 'SHORT','уровень',float(a[2]),'вход',float(a[11]),'выход',float(a[12]),'ложный' if a[3] else 'удержан','%.4f'%a[4],'лента',int(a[5]),'CVD',int(a[6]),'OI',int(a[7]),'| Δленты %.0f CVD %.0f ΔOI %s'%(a[8],a[9],a[10]))
for n,f in(('без фильтра',lambda a:1),('лента',lambda a:a[5]),('CVD',lambda a:a[6]),('OI',lambda a:a[7]),('все',lambda a:a[5] and a[6] and a[7])):
    for w,g in((n,[a for a in A if f(a)]),('  отброшены: '+n,[a for a in A if not f(a)])):
        if g: r=sorted(float(a[4]) for a in g); print(w,'| сигналов',len(g),'ложных',sum(a[3] for a in g),'(%.1f%%)'%(100*sum(a[3] for a in g)/len(g)),'средний %.6f б.п.'%(float(sum(a[4] for a in g)/len(g))),'медиана %.2f'%((r[len(r)//2]+r[(len(r)-1)//2])/2),'плюсовых',sum(v>0 for v in r),'мин/макс %.1f/%.1f'%(r[0],r[-1]),'LONG',sum(a[1]>0 for a in g))
print('все фильтры:',[hm(a[0]) for a in A if a[5] and a[6] and a[7]])
