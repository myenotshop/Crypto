import json,sys,pathlib,random
from decimal import Decimal as D,getcontext; from collections import defaultdict,Counter; from datetime import datetime,timezone
getcontext().prec=40; hm=lambda t:datetime.fromtimestamp(t//1000,timezone.utc).strftime('%H:%M')
recs=[json.loads(l) for p in pathlib.Path(sys.argv[1]).glob('*.ndjson') for l in p.read_text('utf8').splitlines()]
ok=sorted((r for r in recs if r['kind']=='ok'),key=lambda r:(r['T'],r['key'])); g=defaultdict(list)
for r in ok:g[r['T']].append(r)
rep=[(hm(t),sum(a[2:10]!=b[2:10] and a[2]!=b[2] for a,b in zip(v[0]['rows'],v[1]['rows'])),sum(a[1]!=b[1] for a,b in zip(v[0]['rows'],v[1]['rows']))) for t,v in g.items() if len(v)>1]
print('повторы границы: (T, строк с другим q5, строк с другим статусом)',rep)
ser=defaultdict(dict);bad=Counter();delay=[]
for t,v in g.items():
    r=v[0];delay.append((r['evalAt']-t)/1000)
    for w in r['rows']:
        s,stt,q,md,ra,rg,sp,ch,t24,o,h,l,c,b,a,age,cor,miss,pr=w
        x=dict(st=stt,**{k:(None if z is None else D(z)) for k,z in zip(('q','md','ra','rg','sp','t24','o','h','l','c','b','a','age'),(q,md,ra,rg,sp,t24,o,h,l,c,b,a,age))}); ser[s][t]=x
        if None in(x['q'],x['md'],x['h'],x['b'],x['age']): bad['неполная строка']+=1; continue
        R=x['q']/x['md'];W=(x['h']-x['l'])/x['o']*100;P=(x['a']-x['b'])/((x['a']+x['b'])/2)*100
        e='stale' if x['age']>5 else 'low_24h' if x['t24']<10**7 else 'wide_spread' if P>D('0.1') else 'low_5m' if x['q']<100000 else 'normal_volume' if R<2 else 'narrow_range' if W<1 else 'active'
        bad['статус пересчитан верно' if e==stt else f'расхождение {stt}->{e}']+=1; x['R'],x['W']=R,W
print(dict(bad),'| задержка расчёта после T, с: мин %.0f медиана %.0f макс %.0f'%(min(delay),sorted(delay)[len(delay)//2],max(delay)))
M=300000
def box(s,t):
    z=[ser[s].get(t-M*i) for i in range(12)]
    if None in z or any(y['h'] is None for y in z): return None
    H,L=max(y['h'] for y in z),min(y['l'] for y in z); return (z[0]['c']-L)/(H-L) if H>L else None
jump=[abs(ser[s][t]['o']/ser[s][t-M]['c']-1)*100 for s in ser for t in ser[s] if t-M in ser[s] and ser[s][t]['o'] and ser[s][t-M]['c']]; print('стык блоков: пар',len(jump),'макс |open/пред.close-1| %.3f%%'%max(jump))
def eps(K):
    o=[];last={}
    for t,s in sorted((t,s) for s,t in K):
        if t-last.get(s,-10**15)>=12*M: last[s]=t;o.append((s,t))
    return o
nar=[(s,t) for s in ser for t,x in ser[s].items() if x['st']=='narrow_range'];low=[k for k in nar if (p:=box(*k)) is not None and p<=D('0.25')];E=eps(low)
one=json.load(open('one.json'));T=lambda a:sorted(map(tuple,a));print('совпало с первым расчётом: narrow',T(one['N'])==T(nar),'низ',T(one['C'])==T(low),'эпизоды',T(one['Ce'])==T(E),len(nar),len(low),len(E))
fw=lambda s,t,n:(ser[s][t+n*M]['c']/ser[s][t]['c']-1)*100 if t+n*M in ser[s] else None
med=lambda v:(lambda v,n:v[n//2] if n%2 else (v[n//2-1]+v[n//2])/2)(sorted(v),len(v))
con=lambda s,t:[z for z in ser if z not in('BTCUSDT',s) and t in ser[z] and (y:=ser[z][t])['st']=='normal_volume' and y['W']<1 and (p:=box(z,t)) is not None and p<=D('0.25')]
for n in(6,12):
    byT=defaultdict(list);raw=[]
    for s,t in E:
        y=fw(s,t,n);k=[v for z in con(s,t) if (v:=fw(z,t,n)) is not None]
        if y is not None and k: byT[t].append(y-med(k));raw.append(y)
    d=[x for v in byT.values() for x in v];b=[sum(v)/len(v) for v in byT.values()];random.seed(3);o=abs(sum(b)/len(b));c=sum(abs(sum(x*random.choice((-1,1)) for x in map(float,b))/len(b))>=float(o) for _ in range(20000))
    bs=sorted(sum(q:=[x for v in random.choices(list(byT.values()),k=len(byT)) for x in map(float,v)])/len(q) for _ in range(5000))
    print(n*5,'мин случаев',len(d),'ход %.3f'%(sum(raw)/len(raw)),'разность %.3f'%(sum(d)/len(d)),'| по границам',len(b),'среднее %.3f'%(sum(b)/len(b)),'p знаков %.3f'%(c/20000),'| 95%% интервал по границам [%.3f; %.3f]'%(bs[125],bs[4874]))
    # полчаса как блок
    h=defaultdict(list); [h[t//1800000].extend(v) for t,v in byT.items()]; print('    по получасам',{hm(a*1800000):(len(v),'%.2f'%(sum(v)/len(v))) for a,v in sorted(h.items())})
L=[(s,t) for s,t in E if fw(s,t,12) is not None]; en=[(ser[s][t+12*M]['c']/ser[s][t]['a']-1)*100 for s,t in L]
print('от ask в момент расчёта до close T+60: случаев',len(en),'средн %.3f медиана %.3f плюс %d'%(sum(en)/len(en),med(en),sum(x>0 for x in en)))
def act(K): v=[any(ser[s].get(t+i*M,{}).get('st')=='active' for i in range(1,13)) for s,t in K if t+12*M in ser[s]]; return sum(v),len(v)
cn=eps([(s,t) for s in ser for t,x in ser[s].items() if s!='BTCUSDT' and x['st']=='normal_volume' and x['W']<1 and (p:=box(s,t)) is not None and p<=D('0.25')])
print('ДОП. стали active за 60 мин: низ narrow',act(E),'контроль',act(cn),'все narrow',act(eps(nar)))
hid=Counter((x['st'],s) for s in ser for t,x in ser[s].items() if x.get('R',0)>=2 and x['W']<1 and x['st']!='narrow_range' and (p:=box(s,t)) is not None and p<=D('0.25'))
print('ДОП. рост>=2, размах<1, низ, но другая причина: строк',Counter({k:sum(v for (a,_),v in hid.items() if a==k) for k in {a for a,_ in hid}}),'монет',{k:sum(a==k for a,_ in hid) for k in {a for a,_ in hid}})
