"""Offline integrity checks on scenario labels and deliberately incomplete inputs.
No estimates of any trader's win rate. All monetary examples here are synthetic.
"""
import csv,json,sys
from pathlib import Path
if not __debug__:raise RuntimeError("assertions required")
def inspect(expected,rows):
    reported=[(r['episode'],r['attempt']) for r in rows if r['kind']=='record']
    complete=expected is not None and len(set(reported))==len(reported) and set(reported)==expected
    return dict(complete=complete,rows=len(rows),episodes=len({r['episode'] for r in rows}),
        attempts=len(reported),alternatives=sum(r['kind']=='alternative' for r in rows),
        net_after_cost=sum(r['net'] for r in rows if r['kind']=='record') if complete else None)
expected={('sample',1),('sample',2)}
events=[dict(episode='sample',attempt=i,kind='record',net=n) for i,n in [(1,-55),(2,45)]]
alts=[dict(episode='sample',attempt=i,kind='alternative',net=123) for i in range(8)]
controls={k:inspect(e,r) for k,e,r in [('both',expected,events+alts),('omittedLoss',expected,events[1:]+alts),
    ('duplicate',expected,events+[events[1]]),('unknown',None,events),('alternativesOnly',expected,alts)]}
assert controls['both']==dict(complete=True,rows=10,episodes=1,attempts=2,alternatives=8,net_after_cost=-10)
assert all(not r['complete'] and r['net_after_cost'] is None for k,r in controls.items() if k!='both')
root=Path(sys.argv[1]);windows=set();paths=set();variants=set()
for sym in ['BTC','ETH']:
    with (root/(sym+'.csv')).open() as f:
        for row in csv.DictReader(f):
            if row['price']=='gap':continue
            key=(sym,int(row['hour']))
            windows.add(key)
            path=key+(int(row['side']),)
            assert path not in paths
            paths.add(path)
            for case in ['pause','takeover','between','late','unknown']:
                assert row[case]!=''
                variants.add(path+(case,))
assert (len(windows),len(paths),len(variants))==(1488,2976,14880)
print(json.dumps(dict(syntheticExamples=controls,priceWindows=len(windows),directionalPaths=len(paths),
    modeledAlternatives=len(variants),observedAccountTrades=0,
    note='No strategy statistics. Exact expected IDs require an independent record. Unknown coverage is not complete.'),indent=2))
