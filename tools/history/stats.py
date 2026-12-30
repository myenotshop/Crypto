"""Prespecified pooled estimands. Values in basis points of initial notional."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from scan import *

def source(scanroot,out):
    check((scanroot/'pin.json').read_bytes()==(HERE/'pin.json').read_bytes(),'decision list')
    meta=json.loads((HERE/'pin.json').read_text())
    pins=json.loads((out/'outcomes.json').read_text())
    records=[];counts=Counter()
    for sym in sorted(SYMBOLS):
        d=scanroot/(sym+'.csv')
        check(sha(d.read_bytes())==meta['inputs'][sym]['sha256'],'snapshot')
        p=out/(sym+'.csv')
        check(sha(p.read_bytes())==pins[sym],'outcome')
        with p.open() as data,d.open() as f:
            rows=csv.DictReader(data)
            for s in csv.DictReader(f):
                t=int(s['t']);phase=int(t>=MID)
                counts[phase,'snapshots']+=1
                if s['status'] in k.NO_DATA:counts[phase,'unknown_current']+=1
                if s['status'] not in k.SIGNALS:continue
                a=next(rows)
                check(int(a['t'])==t and a['label']==s['label'] and a['reason']==s['reason'],'alignment')
                check(int(a['p'])==(s['label']=='REPEAT') and int(a['h'])==(s['reason']=='up_after_break')
                      and int(a['known'])==(s['label']!='UNKNOWN'),'flags')
                counts[phase,'raw']+=1
                counts[phase,'raw_'+s['label']]+=1
                for lag in (1,2):
                    j=str(lag)
                    if not a['entry'+j]:
                        counts[phase,'lost'+j]+=1;continue
                    entry=int(a['entry'+j]);exitprice=int(a['exit'+j])
                    check(abs(float(a['gross'+j])-(exitprice-entry)*10000/entry)<1e-8,'gross')
                    records.append((sym,t,lag,int(a['known']),int(a['p']),int(a['h']),
                        int(a['exit_at'+j]),int(a['stop'+j]),float(a['gross'+j]),float(a['adverse'+j])))
            check(next(rows,None) is None,'trailing data')
    return np.array(records,dtype=[('sym','U16'),('t','i8'),('lag','i1'),('known','?'),('p','?'),('h','?'),
                    ('exit','i8'),('stop','?'),('g','f8'),('adverse','f8')]),counts

def unique(a):
    busy={}
    for row in a:
        # Conservative: don't decide again at the instant the prior exit becomes known.
        if row['t']>busy.get(row['sym'],0):
            busy[row['sym']]=row['exit']+M
            yield row

def metric(a):
    n=len(a)
    if not n:return dict(n=0)
    g=a['g']
    return dict(n=n,days=len(np.unique(a['t']//D)),stops=int(a['stop'].sum()),
        gross_sum=float(g.sum()),mean_gross=float(g.mean()),mean_net=float(g.mean()-14),
        win_fraction=float((g>14).mean()),median_net=float(np.median(g)-14),
        p01_net=float(np.percentile(g,1)-14),p99_net=float(np.percentile(g,99)-14),
        worst_net=float(g.min()-14),max_intraminute_adverse=float(a['adverse'].max()),
        stops_beyond_30bp=int((a['stop']&(g< -30)).sum()),net_proportional=float((g-7*(2+g/10000)).mean()))

def nets(a,flat=7):
    h=a['h'];p=a['p'];g=a['g']
    def avg(x):return float(x.mean()) if len(x) else None
    return dict(H_B=avg((g-2*flat)*(h.astype(int)-1)),H_W=avg((g-2*flat)*h),
                H_P=avg((g-2*flat)*(h.astype(int)-p.astype(int))),B_W=avg(g-2*flat),
                P_W=avg((g-2*flat)*p),gross_selection=avg(g[h]-avg(g)) if len(a) else None)

def bootstrap(a,left,right,block=1):
    # Keep inactive dates. All instruments share day weights.
    days=(right-left)//D
    bucket=(a['t']-left)//D
    g=a['g'];h=a['h'].astype(int)
    rng=np.random.default_rng(5005)
    draw=rng.integers(0,days,size=(5000,(days+block-1)//block))
    ids=((draw[:,:,None]+np.arange(block))%days).reshape(5000,-1)[:,:days]
    def total(v):
        return np.bincount(bucket,weights=v,minlength=days)[ids].sum(axis=1)
    n=total(np.ones(len(a)));hits=total(h);gross=total(g);select=total(g*h)
    if n.min()==0 or hits.min()==0:return None
    val={'H_B':(select-gross+14*(n-hits))/n,'H_W':(select-14*hits)/n,
         'gross_selection':select/hits-gross/n}
    return {k:np.quantile(v,[0.025,0.975]).tolist() for k,v in val.items()}

def summary(a):
    return {m:metric(x) for m,x in [('B',a),('P',a[a['p']]),('H',a[a['h']])]}

def phase(data,c,i,left,right):
    raw=data[(data['t']>=left)&(data['t']<right)]
    all_b=raw[raw['lag']==1]
    a=all_b[all_b['known']]
    delayed=raw[(raw['lag']==2)&raw['known']]
    # Same T keys for lag comparisons, never silently compare unlike rows.
    key=lambda r:r['sym']+str(r['t'])
    both=set(map(key,a))&set(map(key,delayed))
    def comparable(v):return v[np.array([key(r) in both for r in v],dtype=bool)]
    horizon=a[(a['t']+(a['lag'].astype('i8')*M))//3600000==(a['t']+6*M)//3600000]
    interval=bootstrap(a,left,right)
    counts={name:n for (period,name),n in c.items() if period==i}
    expected=(right-left)//S*len(SYMBOLS)
    check(counts['snapshots']==expected,'calendar')
    coverage=(expected-c[i,'unknown_current']-c[i,'raw_UNKNOWN']-c[i,'lost1'])/expected
    main=summary(a)
    enough=coverage>=.99 and main['H']['n']>=200 and main['H']['days']>=20
    result='insufficient' if not enough or interval is None else ('research_only' if all(v[0]>0 for v in interval.values()) else 'failed')
    def signature(x):
        return sha(''.join(f"{r['sym']},{r['t']},{int(r['p'])},{int(r['h'])},{r['exit']}\n" for r in x).encode())
    return dict(counts=counts,coverage=coverage,all_B=metric(all_b),main=main,
                signature=signature(a),paired=nets(a),ci95=interval,block7=bootstrap(a,left,right,7),
                outcome=result,costs={str(j):nets(a,j) for j in (0,7,14)},
                symbols={s:summary(a[a['sym']==s]) for s in SYMBOLS},
                leave_out={s:nets(a[a['sym']!=s]) for s in SYMBOLS},
                common_lag_1=summary(comparable(a)),common_lag_2=summary(comparable(delayed)),
                excluding_hours=summary(horizon),
                nonoverlap={m:metric(np.array(list(unique(x)),dtype=x.dtype)) for m,x in
                            [('B',a),('P',a[a['p']]),('H',a[a['h']])]})

def calculate(scanroot,out):
    data,counts=source(scanroot,out)
    return [phase(data,counts,0,START,MID),phase(data,counts,1,MID,END)]
if __name__=='__main__':
    print(json.dumps(calculate(*map(Path,sys.argv[1:])),sort_keys=True,allow_nan=False,indent=1))
