import json,glob,sys,collections,statistics as st,random,datetime as dt
u=lambda t:dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).strftime('%H:%M'); M5=300000
by={};nrec=0
for p in sorted(glob.glob(sys.argv[1]+'/*.ndjson')):
    for l in open(p,encoding='utf8'):
        r=json.loads(l)
        if r['kind']!='ok': print('ошибка записи: граница',u(r['T']) if r.get('T') else None,r.get('message','')[:80]); continue
        nrec+=1
        if r['T'] not in by or r['key']<by[r['T']]['key']: by[r['T']]=r
Ts=sorted(by);X={}
for T,r in by.items():
    c=r['cols']
    for w in r['rows']:
        d=dict(zip(c,w)); assert (d['symbol'],T) not in X; X[d['symbol'],T]=d
F=lambda d,k:float(d[k]) if d.get(k) is not None else None
print('расчётов',nrec,'границ',len(Ts),'строк',len(X),'пар',len({s for s,_ in X}),'дет. пар на границу',min(len(by[T]['rows']) for T in Ts),max(len(by[T]['rows']) for T in Ts))
print('статусы',dict(collections.Counter(d['status'] for d in X.values())))
def pos(s,T):
    b=[X.get((s,T-i*M5)) for i in range(12)]
    if any(x is None or x['high'] is None or x['low'] is None for x in b): return None
    h=max(F(x,'high') for x in b);l=min(F(x,'low') for x in b)
    return None if h<=l else ((F(b[0],'close')-l)/(h-l),100*(h/l-1))
def out(s,T,m):
    a,b=X.get((s,T)),X.get((s,T+m*60000)); return None if not b or b['close'] is None else 100*(F(b,'close')/F(a,'close')-1)
def exc(s,T):
    b=[X.get((s,T+i*M5)) for i in range(1,13)]
    if any(x is None or x['high'] is None for x in b): return None
    c=F(X[s,T],'close'); return 100*(max(F(x,'high') for x in b)/c-1),100*(min(F(x,'low') for x in b)/c-1)
P={k:pos(*k) for k in X}
def thin(K):
    last={};o=[]
    for s,T in sorted(K,key=lambda z:(z[1],z[0])):
        if s not in last or T-last[s]>=3600000: o.append((s,T)); last[s]=T
    return o
N=[k for k,d in X.items() if d['status']=='narrow_range']; Nk=[k for k in N if P[k]]
print('narrow_range: строк',len(N),'монет',len({s for s,_ in N}),'эпизодов',len(thin(N)),'| положение известно: строк',len(Nk),'монет',len({s for s,_ in Nk}),'эпизодов',len(thin(Nk)),'| первые 11 границ без 60 мин:',sum(T<Ts[0]+11*M5 for _,T in N))
C=[k for k in Nk if P[k][0]<=.25]; Ce=thin(C)
print('нижняя четверть: строк',len(C),'монет',len({s for s,_ in C}),'эпизодов',len(Ce),'| четверти всех строк',dict(sorted(collections.Counter(min(3,int(P[k][0]*4)) for k in Nk).items())))
ctl=lambda T,lo=0,hi=2,q=.25,low=True:[(s,t) for (s,t),d in X.items() if t==T and s!='BTCUSDT' and d['status']=='normal_volume' and F(d,'range')<1 and P[s,t] and (P[s,t][0]<=q or not low) and lo<=F(d,'ratio')<hi]
Kall=[k for T in Ts for k in ctl(T)]; print('контроль: строк',len(Kall),'монет',len({s for s,_ in Kall}),'эпизодов',len(thin(Kall)))
f=lambda x:None if x is None else round(x,3)
def cmpr(name,E,cf,m,perm=False):
    d=[];a=[];g=[];miss=noc=0
    for s,T in E:
        if s=='BTCUSDT': continue
        y=out(s,T,m)
        if y is None: miss+=1; continue
        k=[z for z in (out(*q,m) for q in cf(s,T) if q[0]!=s) if z is not None]
        if not k: noc+=1; continue
        a.append(y);d.append(y-st.median(k));g.append((y,k))
    if not a: print(name,m,'нет данных',miss,noc);return
    r=f'{name} | {m} мин | случаев {len(a)} границ {len({T for s,T in E if out(s,T,m) is not None})} без исхода {miss} без контроля {noc} | ход средн {st.mean(a):+.3f}% медиана {st.median(a):+.3f}% плюс {sum(x>0 for x in a)} | медиана контроля (средн) {st.mean(st.median(k) for _,k in g):+.3f}% | разность средн {st.mean(d):+.3f} медиана {st.median(d):+.3f} п.п. лучше контроля {sum(x>0 for x in d)}'
    if perm:
        random.seed(7);o=st.mean(d);c=0;n=20000;pools=[[y]+k for y,k in g]
        # перестановка: случайный член пула против медианы остальных
        pre=[[z-st.median(q[:i]+q[i+1:]) for i,z in enumerate(q)] for q in pools]
        for _ in range(n): c+=abs(st.fmean(random.choice(q) for q in pre))>=abs(o)
        r+=f' | перестановка p={(c+1)/(n+1):.3f}'
    print(r)
base=lambda s,T:ctl(T)
for m in(30,60): cmpr('ГЛАВНОЕ С-К',Ce,base,m,True)
for m in(30,60):
    cmpr('рост контроля 0.5-1.5',Ce,lambda s,T:ctl(T,.5,1.5),m)
    cmpr('оборот24 в 2 раза',Ce,lambda s,T:[k for k in ctl(T) if .5<=F(X[k],'turnover24')/F(X[s,T],'turnover24')<=2],m)
    for q in(.2,.33): cmpr(f'низ {q}',thin([k for k in Nk if P[k][0]<=q]),lambda s,T,q=q:ctl(T,0,2,q),m)
    cmpr('narrow_range без низа',thin(Nk),lambda s,T:ctl(T,low=False),m)
nb=lambda s,T,m:None if out(s,T,m) is None else out(s,T,m)-out('BTCUSDT',T,m)
for m in(30,60):
    v=[z for k in Ce if k[0]!='BTCUSDT' and (z:=nb(*k,m)) is not None]; w=[z for k in thin(Kall) if (z:=nb(*k,m)) is not None]
    print('минус BTC',m,'С',len(v),f(st.mean(v)),f(st.median(v)),'К эпизоды',len(w),f(st.mean(w)),f(st.median(w)))
e=[z for k in Ce if (z:=exc(*k))];k_=[z for k in thin(Kall) if (z:=exc(*k))]
for n,z in(('С',e),('К',k_)): print('макс вверх/вниз 60 мин',n,len(z),'медианы',f(st.median(x[0] for x in z)),f(st.median(x[1] for x in z)),'дошли +1%:',sum(x[0]>=1 for x in z),'+2%:',sum(x[0]>=2 for x in z),'+3%:',sum(x[0]>=3 for x in z),'-1%:',sum(x[1]<=-1 for x in z))
print('СЛУЧАИ (UTC): монета T рост оборотM5 размахM5 p размах60 ход30 ход60 вверх/вниз медианаК30/60')
for s,T in Ce:
    d=X[s,T];k=[[z for q in ctl(T) if q[0]!=s and (z:=out(*q,m)) is not None] for m in(30,60)]
    print(s,u(T),round(F(d,'ratio'),2),round(F(d,'q5')),f(F(d,'range')),round(P[s,T][0],2),f(P[s,T][1]),f(out(s,T,30)),f(out(s,T,60)),tuple(map(f,exc(s,T) or ())),[f(st.median(z)) if z else None for z in k],'n',len(k[1]),'спред',f(F(d,'spread')))
print('BTC за отрезок',[(u(T),f(100*(F(X['BTCUSDT',T],'close')/F(X['BTCUSDT',Ts[0]],'close')-1))) for T in Ts[::9]])
json.dump({'N':sorted(N),'C':sorted(C),'Ce':sorted(Ce)},open('one.json','w'))
