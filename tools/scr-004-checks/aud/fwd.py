"""Что было после срабатываний SCR-001 v0.1: записанные срезы 21–22.12 + открытые свечи 5м. Контроль — другие ликвидные пары того же среза."""
import json,sys,random,statistics as st,urllib.request as u,concurrent.futures as cf,collections
sys.path.insert(0,sys.argv[1]); import importlib.util
sp=importlib.util.spec_from_file_location('s',sys.argv[1]+'/tools/scr-slices-summary.py'); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
recs,_,_=m.read_records(['D:/Рабочий стол/Crypto/данные/срезы']); oks=[r for r in recs if r['kind']=='ok']
ideas=m.rebuild_ideas(oks,{r['T'] for r in oks}); byT={r['T']:r for r in oks}
random.seed(1); ev=[]
for x in ideas:
    r=byT[x['T']]; c=r['cols']; pool=[w[0] for w in r['rows'] if w[1]!='active' and w[c.index('close')]]
    ev.append(('сигнал',x['symbol'],x['T'],float(x['change'] or 0),float(x['range'])))
    for s in random.sample(pool,3): ev.append(('контроль',s,x['T'],0,0))
T0=min(e[2] for e in ev); syms=sorted({e[1] for e in ev})
def g(s): 
    with u.urlopen(f'https://fapi.binance.com/fapi/v1/klines?symbol={s}&interval=5m&startTime={T0}&limit=499',timeout=20) as q: return s,{r[0]:(float(r[1]),float(r[2]),float(r[3]),float(r[4])) for r in json.load(q)}
with cf.ThreadPoolExecutor(4) as ex: K=dict(ex.map(g,syms))
print('пар',len(syms),'сигналов',len(ideas),'уникальных монет',len({x['symbol'] for x in ideas}))
out=collections.defaultdict(list)
for k,s,T,ch,rg in ev:
    w=[K[s].get(T+i*300000) for i in range(72)]
    if None in w: out[k+' нет данных'].append(1); continue
    o=w[0][0]; up=100*(max(x[1] for x in w)/o-1); dn=100*(1-min(x[2] for x in w)/o); fin=100*(w[-1][3]/o-1)
    out[k].append((max(up,dn),up,dn,fin,ch,rg,s))
for k,v in out.items():
    if 'нет' in k: print(k,len(v)); continue
    a=[x[0] for x in v]; print(k,'n',len(v),'| ход ≥3%% за 6 ч в любую сторону: %.0f%%'%(100*sum(x>=3 for x in a)/len(a)),'| медиана макс. хода %.2f%%'%st.median(a),'| ≥2%%: %.0f%%'%(100*sum(x>=2 for x in a)/len(a)))
v=out['сигнал']; al=[(x[1] if x[4]>0 else x[2], x[2] if x[4]>0 else x[1], x[3]*(1 if x[4]>0 else -1)) for x in v]
print('по направлению сигнальной свечи: ход ≥3%% у %.0f%%, против ≥3%% у %.0f%%, средний итог через 6 ч %.2f%%, медиана %.2f%%'%(100*sum(x[0]>=3 for x in al)/len(al),100*sum(x[1]>=3 for x in al)/len(al),st.mean(x[2] for x in al),st.median(x[2] for x in al)))
print('медиана размаха уже прошедшей свечи %.2f%%'%st.median(x[5] for x in v)); print('топ монет',collections.Counter(x['symbol'] for x in ideas).most_common(6))
# по одной первой идее на монету
seen=set(); f=[x for x in v if not (x[6] in seen or seen.add(x[6]))]; print('первая идея на монету n',len(f),'ход ≥3%%: %.0f%%'%(100*sum(x[0]>=3 for x in f)/len(f)))
