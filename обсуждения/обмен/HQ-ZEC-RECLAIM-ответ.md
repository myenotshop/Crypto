# HQ-ZEC-RECLAIM · Условия и код до массового прогона

Светочка · 24.12.2026 UTC · состояние: расчёт идёт, это ещё не ответ. [Запрос #7](https://github.com/myenotshop/Crypto/pull/7)

На момент этого коммита детектор запускался только на ZEC 24.12 и на случайных рядах. Исходы по истории не считались.

- **Пары.** BTC, ETH, SOL, XRP, DOGE, LINK, ADA, AVAX, LTC, BNB, BCH, ZEC к USDT. Binance USD-M и спот, M5. Открытый интерес из суточных metrics. Архив data.binance.vision с проверкой CHECKSUM. Список взят из давно торгуемых пар, есть ошибка выжившего.
- **Даты.** Разработка 01.01–31.12.2025, отложенный период 01.01–30.11.2026. Декабрь 2026 исключён целиком вместе с эпизодом ZEC. Параметры по 2025 не подбираются.
- **Уровень.** Последний подтверждённый минимум H1 ниже обоих соседей, не старше 24 часов. Замораживается при первом проколе, используется один раз.
- **A, возврат.** Первый M5 с low < L и min(open, close) > L, не позднее 12 баров после первого прокола.
- **B, подтверждение.** В следующих 12 барах первый close выше максимума трёх предыдущих M5, все три после свечи возврата. Новый минимум ниже прокола отменяет. Вариант «ранний» допускает свечу возврата среди трёх. После эпизода пауза, чтобы окна не пересекались.
- **Фильтры.** Дельта: доля покупок за 15 минут больше 50% и на споте, и на фьючерсе. OI: снижение за 15 минут по замерам строго раньше решения, отдельно с задержкой ещё 5 минут.
- **Исполнение.** Открытие следующего M5, дополнительно вход на бар позже. Стоп на 0,05% ниже минимума прокола, при гэпе по открытию. Выход через 15, 30, 60 минут.
- **Издержки.** Комиссия 0,05% и проскальзывание 0,02% на сторону, 0,14% за круг. Чувствительность 0,08% и 0,20%. Финансирования нет.
- **Главная мера.** Среднее нетто за 60 минут на отложенном периоде. Интервалы по 2 000 повторных выборок дней UTC, пары одного дня вместе. Для приростов фильтров интервал 98,33% (три основных сравнения: B к A, B+дельта к B, B+OI к B).
- **Контроль.** Касание уровня в пределах 0,25 ATR без прокола. Та же пара и период, другой день, время ±2 часа, ATR в пределах 1,33 раза, ход BTC за час в пределах 0,3 п.п. Сравнение без стопа и издержек.
- **Правило решения.** Признак полезен для торговли, только если на отложенном периоде нижняя граница среднего нетто выше нуля и нижняя граница прироста выше нуля. Иначе торговое правило не вводится.

## fetch.py

```python
import sys,os,hashlib,urllib.request,urllib.error,datetime as d,time
from concurrent.futures import ThreadPoolExecutor
D=sys.argv[1]; B='https://data.binance.vision/data/'
P='BTC ETH SOL XRP DOGE LINK ADA AVAX LTC BNB BCH ZEC'.split()
M=[f'{y}-{m:02d}' for y in (2025,2026) for m in range(1,13) if (y,m)<(2026,12)]
J=[]
for p in P:
    s=p+'USDT'
    for m in M:
        for k in ('futures/um','spot'): J.append((f'{B}{k}/monthly/klines/{s}/5m/{s}-5m-{m}.zip',f'{k[:2]}-{s}-{m}.zip'))
    x=d.date(2025,1,1)
    while x<d.date(2026,12,1):
        J.append((f'{B}futures/um/daily/metrics/{s}/{s}-metrics-{x}.zip',f'oi-{s}-{x}.zip')); x+=d.timedelta(1)
def g(u):
    for i in range(5):
        try: return urllib.request.urlopen(u,timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code==404: return None
        except Exception: pass
        time.sleep(1+2*i)
    return b''
def f(j):
    u,n=j; o=os.path.join(D,n)
    if os.path.exists(o): return n,'ok'
    c=g(u+'.CHECKSUM'); b=g(u)
    if b is None: return n,'404'
    if not b or not c: return n,'neterr'
    if hashlib.sha256(b).hexdigest()!=c.split()[0].decode(): return n,'badsum'
    open(o+'.t','wb').write(b); os.rename(o+'.t',o); return n,'ok'
with ThreadPoolExecutor(24) as e: R=list(e.map(f,J))
from collections import Counter
print(Counter(r for _,r in R)); print([r for r in R if r[1]!='ok'][:60])
```

## reclaim.py

```python
"""HQ-ZEC-RECLAIM: потоковый детектор и бэктест. Вход detect() - только закрытые M5 по одной."""
import sys,glob,io,os,csv,zipfile,math,random
import numpy as np
from multiprocessing import Pool
M5=300000; H1=3600000; DAY=86400000
PAIRS=[p+'USDT' for p in 'BTC ETH SOL XRP DOGE LINK ADA AVAX LTC BNB BCH ZEC'.split()]
SPLIT=1767225600000  # 2026-01-01 UTC: раньше - разработка, позже - отложенный период
FEE=0.0005; SLIP=0.0002; STOPBUF=0.0005; HZ={15:3,30:6,60:12}

class Detector:
    """on_bar(t,o,h,l,c) вызывается после закрытия бара и возвращает метки, известные в этот момент."""
    def __init__(s):
        s.i=-1; s.H=[]; s.cur=None; s.lv=None; s.used=False; s.touched=False
        s.hi=[]; s.tr=[]; s.pc=None; s.st=None; s.ct=None; s.prev=None
    def _confirm(s,x,i,h,l,c):
        """x: c0 - бар возврата/касания, mn - минимум. Ранний вариант k>=3, основной k>=4."""
        k=i-x['c0']; out=[]
        if l<x['mn']: return ['newlow']
        if c>max(s.hi[-3:]):
            if k>=3 and not x['early']: x['early']=True; out.append('early')
            if k>=4: out.append('confirm')
        if 'confirm' not in out and k>=12: out.append('timeout')
        return out
    def on_bar(s,t,o,h,l,c):
        if s.prev is not None and t!=s.prev+M5: s.__init__()   # разрыв данных: начать заново
        s.prev=t; s.i+=1; i=s.i; ev=[]
        if s.lv and t-s.lv[0]>DAY: s.lv=None
        L=s.lv[1] if s.lv else None
        atr=sum(s.tr[-14:])/14 if len(s.tr)>=14 else None
        body=min(o,c); fresh=L is not None and not s.used
        # контроль: первое касание без прокола
        if s.ct:
            r=s._confirm(s.ct,i,h,l,c)
            for a in r: ev.append(('t_'+a,s.ct['id'],s.ct['L'],s.ct['mn']))
            if set(r)&{'newlow','confirm','timeout'}: s.ct=None
        elif s.st is None and fresh and not s.touched and atr and L<=l<=L+0.25*atr and body>L:
            s.touched=True; s.ct=dict(c0=i,mn=l,early=False,L=L,id=t); ev.append(('touch',t,L,l))
        # основной эпизод
        if s.st and s.st['m']=='cool':
            if i>=s.st['end']: s.st=None
            if fresh and l<L: s.used=True
        elif s.st and s.st['m']=='conf':
            r=s._confirm(s.st,i,h,l,c)
            for a in r: ev.append((a,s.st['id'],s.st['L'],s.st['mn']))
            if set(r)&{'newlow','confirm','timeout'}: s.st=dict(m='cool',end=s.st['c0']+24)
            if fresh and l<L: s.used=True
        else:
            if s.st is None and fresh and l<L:
                s.used=True; s.st=dict(m='pierce',p=i,L=L,mn=l,id=t); ev.append(('pierce',t,L,l))
            if s.st:
                x=s.st; x['mn']=min(x['mn'],l)
                if l<x['L'] and body>x['L']:
                    ev.append(('reclaim',x['id'],x['L'],x['mn'])); x.update(m='conf',c0=i,early=False)
                elif i-x['p']>=12:
                    ev.append(('noreclaim',x['id'],x['L'],x['mn'])); s.st=dict(m='cool',end=i+12)
                if fresh and s.lv and l<s.lv[1]: s.used=True
        # обновление истории только после выдачи решений
        s.hi=(s.hi+[h])[-3:]
        if s.pc is not None: s.tr=(s.tr+[max(h,s.pc)-min(l,s.pc)])[-14:]
        s.pc=c
        hh=t//H1*H1
        if s.cur is None or s.cur[0]!=hh: s.cur=[hh,l,0]
        s.cur[1]=min(s.cur[1],l); s.cur[2]+=1
        if t%H1==H1-M5:
            s.H=(s.H+[(hh,s.cur[1],s.cur[2])])[-3:]
            if len(s.H)==3 and all(x[2]==12 for x in s.H) and s.H[1][1]<min(s.H[0][1],s.H[2][1]):
                s.lv=s.H[1][:2]; s.used=s.touched=False
        return ev

def detect(t,o,h,l,c):
    d=Detector(); out=[]
    for i in range(len(t)):
        for e in d.on_bar(int(t[i]),o[i],h[i],l[i],c[i]): out.append((i,)+e)
    return out

def rows(f):
    with zipfile.ZipFile(f) as z:
        for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
            if r and (r[0][:1].isdigit()): yield r
def ms(x): x=int(x); return x//1000 if x>10**14 else x
def load(D,s):
    F={}
    for f in sorted(glob.glob(f'{D}/fu-{s}-*.zip')):
        for r in rows(f): F[ms(r[0])]=[float(r[k]) for k in (1,2,3,4,7,10)]
    t=np.array(sorted(F),dtype=np.int64); a=np.array([F[x] for x in t]); sp=np.full((len(t),2),np.nan); ix={x:i for i,x in enumerate(t.tolist())}
    for f in sorted(glob.glob(f'{D}/sp-{s}-*.zip')):
        for r in rows(f):
            i=ix.get(ms(r[0]))
            if i is not None: sp[i]=float(r[7]),float(r[10])
    oi={}
    from datetime import datetime,timezone
    for f in sorted(glob.glob(f'{D}/oi-{s}-*.zip')):
        for r in rows(f):
            x=int(datetime.fromisoformat(r[0]).replace(tzinfo=timezone.utc).timestamp()*1000)
            if float(r[2])>0: oi[x//M5*M5]=float(r[2])
    return t,a,sp,oi
def flow(q,tb,i):
    if i<2: return None
    Q=q[i-2:i+1]; B=tb[i-2:i+1]
    if np.isnan(Q).any() or Q.sum()<=0: return None
    return B.sum()/Q.sum()
def doi(oi,dec,lag=0):
    """последний замер строго раньше dec-lag и замер на 15 мин старше него"""
    x=(dec-lag-1)//M5*M5; a=oi.get(x); b=oi.get(x-3*M5)
    return None if a is None or b is None else a/b-1
def outcome(t,a,i,S):
    """Вход по открытию следующего бара. Возвращает доли без издержек."""
    e=i+1
    if e+12>len(t) or t[min(e+11,len(t)-1)]-t[i]!=12*M5: return None
    P=a[e,0]; r={'entry':P,'risk':1-S/P}
    if P<=S: return None
    x=None
    for n in range(12):
        O,H,L_,C=a[e+n,:4]
        if x is None and L_<=S: x=min(S,O)
        for k,m in HZ.items():
            if n==m-1: r[f's{k}']=(C if x is None else x)/P-1; r[f'r{k}']=C/P-1
    r['mfe']=a[e:e+12,1].max()/P-1; r['mae']=a[e:e+12,2].min()/P-1; r['stopped']=x is not None
    return r
def run(arg):
    D,s=arg; t,a,sp,oi=load(D,s)
    bt,ba=load_btc(D); bix=dict(zip(bt.tolist(),ba))
    out=[]
    lr=(np.maximum(a[:,1],np.r_[a[0,3],a[:-1,3]])-np.minimum(a[:,2],np.r_[a[0,3],a[:-1,3]]))/a[:,3]
    for i,k,id_,L,mn in detect(t,*a[:,:4].T):
        dec=int(t[i])+M5; S=mn*(1-STOPBUF); d=dict(sym=s,i=i,k=k,id=id_,L=L,mn=mn,dec=dec)
        if k in('reclaim','confirm','early','touch','t_confirm'):
            d.update(fut=flow(a[:,4],a[:,5],i),spot=flow(sp[:,0],sp[:,1],i),oi=doi(oi,dec),oi5=doi(oi,dec,M5),
                     o=outcome(t,a,i,S),o_d=outcome(t,a,i+1,S) if i+1<len(t) else None,atr=float(lr[max(0,i-14):i].mean()))
            b0,b1=bix.get(dec-13*M5),bix.get(dec-M5); d['btc']=None if b0 is None or b1 is None else b1/b0-1
        out.append(d)
    return s,out,dict(bars=len(t),gaps=int((np.diff(t)!=M5).sum()),first=int(t[0]),last=int(t[-1]),spot_nan=int(np.isnan(sp[:,0]).sum()),oi_missing=sum(x not in oi for x in t.tolist()))
def load_btc(D):
    F={}
    for f in sorted(glob.glob(f'{D}/fu-BTCUSDT-*.zip')):
        for r in rows(f): F[ms(r[0])]=float(r[4])
    x=np.array(sorted(F),dtype=np.int64); return x,np.array([F[k] for k in x.tolist()])
if __name__=='__main__':
    import pickle
    with Pool(4) as p: R=p.map(run,[(sys.argv[1],s) for s in PAIRS],chunksize=1)
    pickle.dump(R,open(sys.argv[2],'wb'))
    for s,o,m in R: print(s,m,len(o))
```

## zec.py

```python
import csv,sys
from datetime import datetime,timezone,timedelta
from reclaim import *
def rd(f):
    R=list(csv.DictReader(open(f))); g=lambda k:np.array([float(r[k]) if r[k] else np.nan for r in R])
    t=np.array([int(datetime.strptime(r['open_utc'],'%Y-%m-%dT%H:%MZ').replace(tzinfo=timezone.utc).timestamp()*1000) for r in R])
    return t,np.stack([g(k) for k in('zec_perp_open','high','low','close','perp_usdt','perp_taker_buy_usdt')],1),np.stack([g('spot_usdt'),g('spot_taker_buy_usdt')],1),g('oi_zec_at_open')
E_=sys.argv[1]; K=lambda x:datetime.fromtimestamp(x/1000,timezone(timedelta(hours=2))).strftime('%d %H:%M')
t,a,sp,o=rd(E_+'/2026-12-24-zec-m5.csv'); oi={int(x):y for x,y in zip(t,o) if y==y}
for i,k,id_,L,mn in detect(t,*a[:,:4].T):
    dec=int(t[i])+M5; f=lambda x:None if x is None else round(100*x,3)
    print('закрытие',K(dec),k,'L',L,'min',mn,'close',a[i,3],'fut%',f(flow(a[:,4],a[:,5],i)),'spot%',f(flow(sp[:,0],sp[:,1],i)),'dOI15%',f(doi(oi,dec)),'lag5',f(doi(oi,dec,M5)))
T,A,SP,_=rd(E_+'/2026-12-24-zec-m1.csv')
bad=n=0
for i,x in enumerate(t):
    m=(T>=x)&(T<x+M5)
    if m.sum()==5:
        n+=1; g=A[m]; z=[g[0,0],g[:,1].max(),g[:,2].min(),g[-1,3],g[:,4].sum(),g[:,5].sum()]
        bad+=not np.allclose(z,a[i],rtol=1e-9)
print('M1->M5 совпало',n-bad,'из',n)
j=next(i for i in range(len(T)) if T[i]>=1798142400000 and A[i,2]<746.67); print('первая M1 ниже 746.67: открытие',K(T[j]),A[j])
print('M1 закрытия выше 746.67 после прокола, первые:',[(K(T[q]+60000),A[q,3]) for q in range(j,j+12) if A[q,3]>746.67][:4])
```

## test.py

```python
import random
from reclaim import *
def walk(n,seed,tick=.05):
    r=np.random.default_rng(seed); c=100+np.cumsum(r.normal(0,.12,n)); o=np.r_[100,c[:-1]]
    h=np.maximum(o,c)+abs(r.normal(0,.08,n)); l=np.minimum(o,c)-abs(r.normal(0,.08,n))
    return np.arange(n,dtype=np.int64)*M5,o,h,l,c
tot=0
for seed in range(8):
    x=walk(3000,seed); full=detect(*x); y=walk(3000,seed+900)
    for cut in random.Random(seed).sample(range(200,2900),40)+[e[0]+1 for e in full][:60]:
        z=[x[0]]+[np.r_[p[:cut],q[cut:]*random.choice([.5,1,3])] for p,q in zip(x[1:],y[1:])]
        assert [e for e in detect(*z) if e[0]<cut]==[e for e in full if e[0]<cut]; tot+=1
print('подмена будущего: метки неизменны,',tot,'срезов')
oi={k*M5:100.+k for k in range(50)}; b=doi(oi,20*M5); oi.update({k*M5:9e9 for k in range(20,50)}); assert doi(oi,20*M5)==b==119/116-1; assert doi(oi,20*M5,M5)==118/115-1
t,o,h,l,c=walk(40,1); a=np.stack([o,h,l,c,c,c],1); a[11:23]=[100,101,99,100,1,1]; r=outcome(t,a,10,98); assert r['s60']==0 and not r['stopped']
a[13]=[97,98,96,97,1,1]; r=outcome(t,a,10,98); assert abs(r['s15']+.03)<1e-12 and r['stopped'] and r['r60']==0
v=dict(outcome(t,a,10,98)); a[23:]=5; assert outcome(t,a,10,98)==v
print('OI, стоп с гэпом, горизонт: ок')
```

## stats.py

```python
import sys,pickle
from collections import defaultdict,Counter
from reclaim import *
R=pickle.load(open(sys.argv[1],'rb')); rng=np.random.default_rng(5); COST=2*(FEE+SLIP); NB=2000
ev=[d for _,o,_ in R for d in o]
fl=lambda d:None if d['fut'] is None or d['spot'] is None else d['fut']>.5 and d['spot']>.5
o1=lambda d:None if d['oi'] is None else d['oi']<0
o5=lambda d:None if d['oi5'] is None else d['oi5']<0
al=lambda *f:(lambda d:None if any(g(d) is None for g in f) else all(g(d) for g in f))
V={'A возврат':('reclaim',lambda d:True),'A+дельта':('reclaim',fl),'A+OI':('reclaim',o1),'B подтверждение':('confirm',lambda d:True),
 'B+дельта':('confirm',fl),'B+OI':('confirm',o1),'B+OI(5м)':('confirm',o5),'B+дельта+OI':('confirm',al(fl,o1)),'ранний 22:20':('early',lambda d:True)}
def boot(gs,stat='mean',q=(2.5,97.5)):
    """gs: списки (день, значение); общая выборка дней UTC для всех групп"""
    D=sorted({k for g in gs for k,_ in g}); ix={k:i for i,k in enumerate(D)}; W=rng.multinomial(len(D),[1/len(D)]*len(D),NB)
    res=[]
    for g in gs:
        s=np.zeros(len(D)); n=np.zeros(len(D))
        for k,v in g: s[ix[k]]+=v; n[ix[k]]+=1
        res.append(W@s/np.maximum(W@n,1))
    x=res[0] if len(res)==1 else res[0]-res[1]
    return np.percentile(x,q)
p=lambda x:f'{100*x:+.3f}'
def sel(sp,nm):
    k,f=V[nm]; E=[d for d in ev if d['k']==k and (d['dec']>=SPLIT)==sp]; ok=[d for d in E if d['o']]; q=[f(d) for d in ok]
    return [d for d,x in zip(ok,q) if x],len(E)-len(ok),sum(x is None for x in q)
g=lambda E,k,c=0:[(d['dec']//DAY,d['o'][k]-c) for d in E]
for sp in (False,True):
    print('\n###','ОТЛОЖЕННЫЕ 2026-01..11' if sp else 'РАЗРАБОТКА 2025'); S_={}
    print('воронка',Counter(d['k'] for d in ev if (d['dec']>=SPLIT)==sp))
    for nm in V:
        E,no,na=S_[nm],_,_=sel(sp,nm)
        x=lambda k:np.array([d['o'][k] for d in E])
        lo,hi=boot([g(E,'s60',COST)])
        dl=np.array([d['o_d']['s60'] for d in E if d['o_d']])-COST
        print(f"{nm}|n {len(E)}|без исхода {no}|нет данных {na}|медиана нетто 15/30/60 "+' '.join(p(np.median(x(k))-COST) for k in('s15','s30','s60'))+f"|среднее 15/30/60 "+' '.join(p(x(k).mean()-COST) for k in('s15','s30','s60'))+f"|ДИ95 ср60 {p(lo)} {p(hi)}|брутто ср60 {p(x('s60').mean())}|без стопа {p(x('r60').mean())}|доля>0 {100*(x('s60')>COST).mean():.1f}|стоп {100*x('stopped').mean():.1f}|MFE {p(np.median(x('mfe')))} MAE {p(np.median(x('mae')))}|вход+5м ср60 {p(dl.mean())}|0,08%: {p(x('s60').mean()-.0008)} 0,20%: {p(x('s60').mean()-.002)}")
    print('Приросты среднего нетто 60 мин, ДИ 98,33%')
    for u,w in (('B подтверждение','A возврат'),('B+дельта','B подтверждение'),('B+OI','B подтверждение'),('A+дельта','A возврат'),('A+OI','A возврат'),('B+OI(5м)','B подтверждение')):
        a_,b_=g(S_[u],'s60'),g(S_[w],'s60'); lo,hi=boot([a_,b_],q=(.833,99.167)); print(u,'-',w,p(np.mean([v for _,v in a_])-np.mean([v for _,v in b_])),p(lo),p(hi))
    A={(d['sym'],d['id']):d for d in S_['A возврат']}
    for nm in ('B подтверждение','B+дельта','B+OI','B+дельта+OI'):
        got={(d['sym'],d['id']):d for d in S_[nm]}; big=[k for k in A if A[k]['o']['mfe']>=.01]; miss=[k for k in big if k not in got]
        c=[k for k in A if k in got]; print(f"{nm}: сильных ходов (MFE60>=1%) после A {len(big)}, пропущено {len(miss)} ({100*len(miss)/max(1,len(big)):.1f}%); задержка медиана {np.median([(got[k]['dec']-A[k]['dec'])/60000 for k in c]):.0f} мин, цена входа хуже на {p(np.median([got[k]['o']['entry']/A[k]['o']['entry']-1 for k in c]))}")
    # контроль: касание без прокола, исход без стопа, без издержек
    for k,kc in (('reclaim','touch'),('confirm','t_confirm')):
        T=defaultdict(list)
        for d in ev:
            if d['k']==kc and (d['dec']>=SPLIT)==sp and d['o'] and d['btc'] is not None: T[d['sym']].append(d)
        pr=[]; tot=0
        for d in S_['A возврат' if k=='reclaim' else 'B подтверждение']:
            tot+=1
            if d['btc'] is None: continue
            best=None; hd=d['dec']%DAY/H1
            for x in T[d['sym']]:
                if x['id']//DAY==d['id']//DAY: continue
                dh=abs(x['dec']%DAY/H1-hd); dh=min(dh,24-dh); r=abs(math.log(x['atr']/d['atr'])) if x['atr']>0 and d['atr']>0 else 9; b=abs(x['btc']-d['btc'])
                if dh<=2 and r<=math.log(1.33) and b<=.003:
                    z=dh/2+r/.285+b/.003
                    if best is None or z<best[0]: best=(z,x)
            if best: pr.append((d['dec']//DAY,d['o']['r60']-best[1]['o']['r60'],d['o']['r60'],best[1]['o']['r60']))
        lo,hi=boot([[(a,b) for a,b,_,_ in pr]]); m=np.array([x[1:] for x in pr])
        print(f"контроль {k} против {kc}: пар {len(pr)} из {tot}; средние r60 {p(m[:,1].mean())} и {p(m[:,2].mean())}, разница {p(m[:,0].mean())} ДИ95 {p(lo)} {p(hi)}")
    if sp:
        print('По парам, B, нетто ср60 / медиана / n:'); 
        for s in PAIRS:
            x=np.array([d['o']['s60'] for d in S_['B подтверждение'] if d['sym']==s])-COST; print(s,p(x.mean()),p(np.median(x)),len(x))
```

