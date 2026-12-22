"""Run from the implementation directory with python -B review/accept.py."""
from math import isclose
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import level as L
import run as pilot
from cases import fixture, expected, CASES, START
from oracle import atr_at,check_level,settle,match,enumerate_zones
from datetime import datetime
from collections import Counter

def eq(x,y):
    assert isclose(float(x),float(y),rel_tol=2e-8,abs_tol=1e-8),(x,y)

def examples():
    n=0
    for name in CASES:
        for d in (1,-1):
            m=[L.Bar(*r) for r in fixture(name,d)]
            if d<0: m=L.mirror(m)
            events=L.scan(m).signals
            assert bool(events)==(CASES[name][0] is not None),(name,d,events)
            if events:
                assert len(events)==1 and events[0].k==81 and events[0].independent,(name,d,events)
                z=events[0].zone
                assert z.p_known==START+69*L.M5 and z.active_at==START+81*L.M5
                eq(z.price,100*d)
                eq(z.a,2)
                eq(L.volume_ratio(m,81),3)
                out=L.outcomes(m,81,z.lo,z.hi,z.a,lambda t:None)
            for arm in 'AB':
                for goal in ('3%','2R'):
                    tr=out[arm,'3pct' if goal=='3%' else goal][0] if events else None
                    want=expected(name,d,arm,goal)
                    if want is None: assert tr is None,(name,d,arm,tr)
                    else:
                        assert tr is not None,(name,d,arm)
                        got=((tr.entry_t-START)//L.M5,d*tr.entry,d*tr.stop,d*tr.target,
                             d*tr.exit,tr.cost_r,tr.pct)
                        for x,y in zip(got,want[:-1]): eq(x,y)
                        assert bool(tr.flag)==(name=='both')
                        if name=='timeout': assert tr.exit_t==tr.entry_t+72*L.M5
                    n+=1
    print('Implementation, synthetic combinations:',n)

def millis(s):
    return int(datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()*1000)

def audit(symbol,bars,minutes,**period):
    signals,results,counts,_=pilot.study(symbol,bars,minutes,**period)
    rows=[(b.t,b.o,b.h,b.l,b.c,b.v) for b in bars]
    fine={b.t:(b.t,b.o,b.h,b.l,b.c,b.v) for b in minutes}
    atr=atr_at(rows)
    base=rows[0][0]
    def idx(s): return (millis(s)-base)//300000
    blocked={1:set(),-1:set()}
    all_breaks=set()
    checkpoints=Counter()
    for d,b in [(1,bars),(-1,L.mirror(bars))]:
        until=-1
        events=L.scan(b).signals
        actual=[(z.k,(z.zone.p_open-base)//300000,(z.zone.q_open-base)//300000) for z in events]
        expected=enumerate_zones(rows,atr,d)
        assert actual==expected,(symbol,d,set(actual)^set(expected))
        checkpoints['all_month']+=len(actual)
        for event in events:
            k=event.k
            all_breaks.add(k)
            assert event.independent==(k>=until)
            if k>=until:
                blocked[d].update(range(k,k+72))
                until=k+72
    by_id={}
    for r in signals:
        s=idx(r['signal_t'])-1
        d=1 if r['side']=='long' else -1
        p,q=idx(r['pivot1_open']),idx(r['pivot2_open'])
        center,a=check_level(rows,atr,p,q,s,d)
        eq(center,r['level'])
        eq(a,r['atr'])
        assert idx(r['zone_active'])==q+9 and idx(r['pivot1_known'])==p+9
        eq(r['volume_ratio'],20*rows[s][5]/sum(row[5] for row in rows[s-20:s]))
        checkpoints['levels']+=1
        if not int(r['independent']): continue
        k=match(rows,atr,s,blocked[d]|all_breaks)
        assert k==(idx(r['control_t'])-1 if r['control_t'] else None),(r,k)
        checkpoints['matched']+=int(k is not None)
        by_id[r['id']]=s,k,d,center,a
    seen=set()
    for r in results:
        sid,role,arm,goal=(r[k] for k in ('id','role','entry','exit'))
        key=sid,role,arm,goal
        assert key not in seen
        seen.add(key)
        s,k,d,center,a=by_id[sid]
        if role=='control':
            factor=rows[k][4]/rows[s][4]
            center,a,s=center*factor,a*factor,k
        expected_row=settle(rows,s,center,a,d,arm,'3%' if goal=='3pct' else goal,fine)
        assert int(r['traded'])==int(expected_row is not None)
        if expected_row is None:
            eq(0,r['pct'])
            checkpoints['no_entry']+=1
            continue
        assert idx(r['entry_t'])==expected_row[0]
        for field,v in zip(('entry_price','stop','target','exit_price','cost_r','pct'),expected_row[1:-1]):
            eq(v,r[field])
        checkpoints['trades']+=1
    assert len(seen)==4*(len(by_id)+checkpoints['matched'])
    print(symbol,dict(checkpoints))
    return signals,results



def stress():
    """Repeatable synthetic month. No external data, no dependence on real outcomes."""
    import random
    rand=random.Random(20261222)
    rows=[]
    c=100
    for i in range(31*288):
        o=c
        c=o+rand.uniform(-0.35,0.35)
        rows.append(L.Bar(1735689600000+i*300000,o,max(o,c)+rand.random()*0.2,
                          min(o,c)-rand.random()*0.2,c,rand.uniform(1,20)))
    ss,rs=audit('SYNTH',rows,[])
    assert ss and rs
    for direction in (rows,L.mirror(rows)):
        full=L.scan(direction).signals
        key=lambda x:(x.k,x.zone.p_open,x.zone.q_open,x.zone.price,x.zone.a,x.independent)
        assert full
        for n in [200,500,1000,4000,6500,8000,full[-1].k,full[-1].k+1]:
            assert [key(x) for x in L.scan(direction[:n]).signals]==[key(x) for x in full if x.k<n]
    print('16 prefix comparisons OK')


def archives():
    from pathlib import Path
    from hashlib import sha256
    import csv,json
    manifest=json.loads(Path('results/manifest.json').read_text(encoding='utf-8'))
    for file,digest in manifest['code'].items():
        assert sha256(Path(file).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==digest
    for symbol in ('BTCUSDT','ETHUSDT'):
        rec=next(x for x in manifest['files'] if x['file'].startswith(symbol+'-5m'))
        path=Path('sample')/rec['file']
        bars,info=pilot.load(path,300000)
        assert info==rec,(info,rec)
        assert len(bars)==8928 and bars[0].t==1735689600000
        ss,rs=audit(symbol,bars,[])
        for name,items in [('signals',ss),('outcomes',rs)]:
            with open('results/'+name+'.csv',encoding='utf-8',newline='') as f:
                orig=[r for r in csv.DictReader(f,delimiter=';') if r['symbol']==symbol]
            assert len(orig)==len(items)
            for a,b in zip(orig,items):
                assert all(v==str(b.get(k,'')) for k,v in a.items()),(a,b)
    print('Both archives match published signals and outcomes')

def summary_checks():
    import csv
    from math import sqrt
    from statistics import mean
    from pathlib import Path
    def read(name):
        with Path('results',name+'.csv').open(encoding='utf-8',newline='') as f:
            return list(csv.DictReader(f,delimiter=';'))
    results=read('outcomes')
    table=read('summary')
    assert len(table)==20
    for line in table:
        rows=[r for r in results if r['entry']==line['entry'] and r['exit']==line['exit']
              and line['symbol'] in ('all',r['symbol']) and line['side'] in ('all',r['side'])]
        control={r['id']:float(r['pct']) for r in rows if r['role']=='control'}
        sample=[r for r in rows if r['role']=='signal']
        fills=[r for r in sample if int(r['traded'])]
        assert len(sample)==int(line['signals']) and len(fills)==int(line['trades'])
        risk=sorted(float(r['risk_pct']) for r in fills)
        if risk: eq(line['risk_pct_median'],(risk[(len(risk)-1)//2]+risk[len(risk)//2])/2)
        vals=[float(r['pct']) for r in sample]
        diff=[float(r['pct'])-control[r['id']] for r in sample]
        dates=[r['day'] for r in sample]
        days=sorted(set(dates))
        eq(line['pct_per_signal'],mean(vals))
        eq(line['pct_minus_control'],mean(diff))
        if fills: eq(line['pct_per_trade'],mean(float(r['pct']) for r in fills))
        for col,scores in [('pct_minus_control_se',diff),('pct_per_signal_se',vals)]:
            if len(days)<2: continue
            centered=[sum(x for d,x in zip(dates,scores) if d==day)-dates.count(day)*mean(scores)
                      for day in days]
            eq(line[col],sqrt(len(days)*sum(x*x for x in centered)/(len(days)-1))/len(sample))
        if line['symbol']=='all':
            omit=[(mean(x for x,d in zip(vals,dates) if d!=day),day) for day in days]
            print(line['entry'],line['exit'],'net',mean(vals),'diff',mean(diff),
                  'omit one day',min(omit),max(omit))
    print('Summary groups:',len(table))

if __name__=='__main__':
    examples()
    stress()
    archives()
    summary_checks()
