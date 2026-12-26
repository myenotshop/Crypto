import json,sys,math,statistics as st,collections
d=json.load(open(sys.argv[1],encoding='utf-8')); R=d['res']; at=d['at']*1000
H=3600000; FEE=0.10
def med(x): return st.median(x) if x else float('nan')
def corr(x,y):
    n=len(x); mx=sum(x)/n; my=sum(y)/n
    a=sum((p-mx)*(q-my) for p,q in zip(x,y)); b=math.sqrt(sum((p-mx)**2 for p in x)*sum((q-my)**2 for q in y))
    return a/b if b else 0
def slip(side,usd):   # проход по стакану (видно 100 уровней)
    need=usd; cost=0; qty=0
    for p,q in side:
        t=min(need,p*q); cost+=t; qty+=t/p; need-=t
        if need<=1e-9: return cost/qty
    return None
B=[0,1e6,3e6,1e7,3e7,1e8,3e8,1e9,1e15]; N=['<1','1-3','3-10','10-30','30-100','100-300','300-1000','>1000']
def bk(v):
    for i in range(len(N)):
        if v<B[i+1]: return i
btc={r[0]:r for r in R['BTCUSDT']['k']}
rows=collections.defaultdict(list); rv=collections.defaultdict(list)
for s,x in R.items():
    k=x['k']
    for i in range(48,len(k)-12):
        if (k[i][0]//H)%6: continue            # независимые окна по 6 часов, решение в начале часа i
        if k[i][0]-k[i-48][0]!=48*H or k[i+11][0]-k[i][0]!=11*H: continue
        v24=sum(r[5] for r in k[i-24:i]); v_prev=sum(r[5] for r in k[i-48:i-24])
        o=k[i][1]; w=k[i:i+6]; w12=k[i:i+12]
        rng=(max(r[2] for r in w)-min(r[3] for r in w))/o*100
        net=abs(w[-1][4]-o)/o*100
        rng12=(max(r[2] for r in w12)-min(r[3] for r in w12))/o*100
        ts=[r[0] for r in k[i-24:i]]
        c=corr([r[4]/r[1]-1 for r in k[i-24:i]],[btc[t][4]/btc[t][1]-1 for t in ts]) if all(t in btc for t in ts) else None
        past=sum((r[2]-r[3])/r[1] for r in k[i-24:i])/24*100
        rows[bk(v24)].append((rng,net,rng12,c,past,s,k[i][0]))
        if v_prev>0: rv[(bk(v24),min(3,int(v24/v_prev>=1)+int(v24/v_prev>=2)+int(v24/v_prev>=4)))].append(rng)
snap=collections.defaultdict(list)
for s,x in R.items():
    b,a=x['b'],x['a']; m=(b[0][0]+a[0][0])/2; sp=(a[0][0]-b[0][0])/m*100
    sl={}
    for u in (1000,5000,20000):
        p=slip(a,u); q=slip(b,u); sl[u]=None if p is None or q is None else (p-q)/m*100   # вход+выход, включая спред
    snap[bk(x['v24'])].append((sp,sl,s))
print('монет',len(R),'| с историей < 30 дн:',sum((at-x['on'])<30*864e5 for x in R.values()),'<180 дн:',sum((at-x['on'])<180*864e5 for x in R.values()))
ks=[r[0] for r in R['BTCUSDT']['k']]; print('часов',len(ks))
print('\nОборот24ч млн | монет сейчас | окон | ход6ч мед | p25 | чист6ч мед | ход12ч мед | доля окон ход>=3% | корр BTC мед | доля корр<0.5')
for i in range(len(N)):
    w=rows[i]
    if not w: continue
    r=sorted(x[0] for x in w); c=[x[3] for x in w if x[3] is not None and x[5]!='BTCUSDT']
    print(N[i],'|',len(snap[i]),'|',len(w),'|',*('%.2f |'%v for v in (med(r),r[len(r)//4],med([x[1] for x in w]),med([x[2] for x in w]),100*sum(v>=3 for v in r)/len(r),med(c) if c else float('nan'),100*sum(v<0.5 for v in c)/max(1,len(c)))))
print('\nСтакан: оборот | спред мед | p90 | вход+выход 1k | 5k | 20k (мед) | доля, где 20k не влезает в 100 уровней | издержки 5k + 0.10% как доля медианного хода 6ч')
for i in range(len(N)):
    w=snap[i]
    if not w: continue
    sp=sorted(x[0] for x in w); f=lambda u:[x[1][u] for x in w if x[1][u] is not None]
    print(N[i],'|','%.3f | %.3f | %.3f | %.3f | %.3f | %.0f%% | %.0f%%'%(med(sp),sp[int(.9*(len(sp)-1))],med(f(1000)),med(f(5000)),med(f(20000)),100*sum(x[1][20000] is None for x in w)/len(w),100*(med(f(5000))+FEE)/med([x[0] for x in rows[i]])))
print('\nРост оборота к прошлым суткам (<1, 1-2, 2-4, >=4) -> медианный ход 6ч (окон)')
for i in range(len(N)): print(N[i],[ '%.2f (%d)'%(med(rv[(i,j)]),len(rv[(i,j)])) for j in range(4) if rv[(i,j)]])
print('\nПрошлая волатильность (ср. часовой размах 24ч) -> следующий ход 6ч, оборот >=10 млн')
al=[x for i in range(3,8) for x in rows[i]]
for lo,hi in ((0,.5),(.5,1),(1,1.5),(1.5,2.5),(2.5,4),(4,99)):
    z=[x for x in al if lo<=x[4]<hi]
    if z: print(lo,'-',hi,'| окон',len(z),'| ход %.2f | чист %.2f'%(med([x[0] for x in z]),med([x[1] for x in z])))
print('\nПримеры монет'); 
for s in ('BTCUSDT','ETHUSDT','SOLUSDT','XRPUSDT','DOGEUSDT','ZECUSDT','HYPEUSDT'):
    if s in R:
        w=[x for i in rows for x in rows[i] if x[5]==s]; print(s,'оборот %.0f млн | ход6ч %.2f | чист %.2f | ход12ч %.2f | корр %.2f'%(R[s]['v24']/1e6,med([x[0] for x in w]),med([x[1] for x in w]),med([x[2] for x in w]),med([x[3] for x in w])))
print('\nУстойчивость: ход6ч мед, первая и вторая половина периода'); mid=sorted(x[6] for x in al)[len(al)//2]
for i in range(len(N)):
    a=[x[0] for x in rows[i] if x[6]<mid]; b=[x[0] for x in rows[i] if x[6]>=mid]
    if a and b: print(N[i],'%.2f / %.2f'%(med(a),med(b)))
v=[x['v24'] for x in R.values()]; print('\nсейчас оборот>=10/30/50/100/300/1000 млн:',[sum(y>=t*1e6 for y in v) for t in (10,30,50,100,300,1000)])
