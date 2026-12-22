"""Summaries and paired, circular seven-calendar-day bootstrap. Standard library only."""
from datetime import date,timedelta
from statistics import mean,median
from collections import Counter,defaultdict
from math import sqrt
import csv,random,sys,hashlib,json
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
DAYS=[(date(2025,2,17)+timedelta(days=i)).isoformat() for i in range(103)]
assert DAYS[-1]=='2025-05-30'
def read(path):
    with path.open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f,delimiter=';'))
def write(path,rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter=';',lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def group(data,key):
    a=defaultdict(list)
    for r in data: a[r[key]].append(r)
    return a
def f(x):return round(x,9)
def effect(records,key):
    dates=group(records,'day')
    daytot=[sum(r[key] for r in dates[d]) for d in DAYS]
    counts=[len(dates[d]) for d in DAYS]
    n=sum(counts)
    g=sum(c>0 for c in counts)
    m=sum(daytot)/n
    se=sqrt(g/(g-1)*sum((s-m*c)**2 for s,c in zip(daytot,counts)))/n
    # Joint row counts and sums preserve weighting by signals, not daily averages.
    rng=random.Random(20261222)
    size=len(DAYS)
    def blocks(values,width):
        twice=values*2
        return [sum(twice[i:i+width]) for i in range(size)]
    sv,cv=blocks(daytot,7),blocks(counts,7)
    count,tail=divmod(size,7)
    st,ct=blocks(daytot,tail),blocks(counts,tail)
    draws=[]
    for _ in range(10000):
        a=b=0
        for _ in range(count):
            i=rng.randrange(size)
            a+=sv[i]; b+=cv[i]
        j=rng.randrange(size)
        draws.append((a+st[j])/(b+ct[j]))
    draws.sort()
    return dict(metric=key,estimate=f(m),se_day=f(se),ci025=f(draws[249]),ci975=f(draws[9749]))
def summary(label,records):
    filled=[r for r in records if r['fill']]
    return dict(scope=label,n=len(records),fills=len(filled),win=sum(r['net']>0 for r in filled),
                target=sum(r['reason']=='цель' for r in filled),
                stop=sum(r['reason']=='стоп' for r in filled),timeout=sum(r['reason']=='срок' for r in filled),
                net=f(mean(r['net'] for r in records)),gross=f(mean(r['gross'] for r in records)),
                per_entry=f(mean(r['net'] for r in filled)) if filled else '',
                cost_per_entry=f(mean(r['fee'] for r in filled)) if filled else '',
                control=f(mean(r['control'] for r in records)),diff=f(mean(r['diff'] for r in records)),
                R_per_signal=f(mean(r['r'] for r in records)))
def main(src,dst):
    dst.mkdir(parents=True,exist_ok=False)
    meta=json.loads((src/'manifest.json').read_text())
    for name,digest in meta['outputs'].items():
        assert hashlib.sha256((src/name).read_bytes()).hexdigest()==digest
    rows=read(src/'outcomes.csv')
    C=read(src/'controls.csv')
    signals=[r for r in read(src/'signals.csv') if int(r['independent'])]
    assert len(C)==len(signals)==len(rows)//8
    at={(r['id'],r['role'],r['entry'],r['exit']):r for r in rows}
    assert len(at)==len(rows)
    groups=[]; cis=[]; ledger=[]; split=[]
    seen=set(); unique=set()
    for r in sorted(signals,key=lambda x:(x['signal_t'],x['id'])):
        key=(r['symbol'],r['control_t'])
        if key not in seen: unique.add(r['id'])
        seen.add(key)
    for arm in 'AB':
        for goal in ('3pct','2R'):
            sample=[]
            for s in signals:
                i=s['id']
                r=at[i,'signal',arm,goal]
                ref=at[i,'control',arm,goal]
                a=at[i,'signal','A',goal]
                net=float(r['pct']);base=float(ref['pct'])
                fill=int(r['traded'])
                fee=100*float(r['cost'])/float(r['entry_price']) if fill else 0.0
                assert abs(net+fee-(100*(1 if r['side']=='long' else -1)*(float(r['exit_price'])/float(r['entry_price'])-1) if fill else 0))<1e-7
                sample.append(dict(id=i,day=r['day'],month=r['day'][:7],side=r['side'],pair=r['symbol'],
                            net=net,control=base,diff=net-base,fee=fee,gross=net+fee,r=float(r['r']),
                            fill=fill,reason=r['reason'],delta=net-float(a['pct']),instant=float(a['pct'])))
                if arm=='B' and goal=='3pct':
                    ledger.append(dict(id=i,day=r['day'],control=s['control_t'],immediate=a['pct'],retest=r['pct'],
                                      entered=fill,benchmark=ref['pct'],difference=f(net-base),outcome=r['reason'] or r['status']))
            tags=dict(arm=arm,goal=goal)
            def add(title,x):groups.append({**tags,**summary(title,x)})
            add('all',sample)
            for col in ('month','pair','side'):
                for k,g in sorted(group(sample,col).items()):add(k,g)
            for pair in sorted(group(sample,'pair')):
                add('without_'+pair,[x for x in sample if x['pair']!=pair])
            add('new4',[x for x in sample if x['pair'] not in ('BTCUSDT','ETHUSDT')])
            add('unique_controls',[x for x in sample if x['id'] in unique])
            best=max(group(sample,'day').items(),key=lambda kv:sum(x['net'] for x in kv[1]))[0]
            add('without_best_'+best,[x for x in sample if x['day']!=best])
            for key in ['net','diff']+(['delta'] if arm=='B' else []):
                cis.append({**tags,**effect(sample,key)})
            if arm=='B':
                for fill in (0,1):
                    g=[x for x in sample if x['fill']==fill]
                    split.append(dict(goal=goal,entered=fill,n=len(g),immediate=f(mean(x['instant'] for x in g)),
                      retest=f(mean(x['net'] for x in g)),contribution=f(sum(x['delta'] for x in g)/len(sample))))
    diag=dict(controls=len(C),unique_pair_times=len(unique),
              median_distance=median(float(r['dist']) for r in C),
              **{k:sum(int(r[k]) for r in C) for k in ['forward_same','forward_any','range_greater','volume_greater']})
    for name,data in [('summary',groups),('intervals',cis),('decomposition',split),('primary',ledger),('balance',[diag])]:
        write(dst/(name+'.csv'),data)
    (dst/'manifest.json').write_bytes((src/'manifest.json').read_bytes())
    with ZipFile(dst/'audit.zip','x') as z:
        for path in sorted(src.glob('*.csv')):
            z.writestr(ZipInfo(path.name,(2026,12,22,0,0,0)),path.read_bytes(),compress_type=ZIP_DEFLATED)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
