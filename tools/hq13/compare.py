"""Read previously committed decisions. Only then construct the two counterfactual paths."""
from collections import Counter
from fractions import Fraction
from gate import ROOT,dump,digest,require,json
from freeze import freeze
from risk import ENTRY,evaluate

def outcomes(frozen):
    for case,frame in sorted(frozen.items()):
        for sign in ((1,-1) if case[0]=='0' else (-1,1)):
            path=[ENTRY+sign*i*8 for i in range(1,6)]
            for fee in (0,7,14):
                for mode,plan in sorted(frame['plans'].items()):
                    result=evaluate(plan,path,fee)
                    yield dict(case=case,sign=sign,fee=fee,mode=mode,common=frame['common'],
                               proof=frame['proof'],plan=digest(plan),path=path,**result)

def summarize(rows):
    require(rows and len({(x['case'],x['sign']) for x in rows})==len(rows),'invalid trial set')
    require(all(r['net'] is not None and r['dd'] is not None for r in rows),'unresolved price')
    require(all(r['net']==r['gross']-r['fees'] for r in rows),'unbalanced')
    totals={k:sum(r[k] for r in rows) for k in ('filled','gross','net','fees')}
    return dict(attempts=len(rows),actions=dict(Counter(r['action'] for r in rows)),
                mean_per_attempt=str(Fraction(totals['net'],len(rows))),
                mean_gross_per_fill=str(Fraction(totals['gross'],totals['filled'])) if totals['filled'] else None,
                worst_dd=max(r['dd'] for r in rows),**totals)

def report(rows):
    require(len(rows)==384,'missing cases')
    out={}
    for fee in (0,7,14):
        for scope,include in {'all':lambda r:True,'common':lambda r:r['common'],
                              'second_common':lambda r:r['common'] and r['case'][0]=='1',
                              'up':lambda r:r['sign']==1,'down':lambda r:r['sign']==-1}.items():
            selected=[r for r in rows if r['fee']==fee and include(r)]
            grouped={m:[v for v in selected if v['mode']==m] for m in 'WBPH'}
            require(all([(v['case'],v['proof'],v['sign'],v['path']) for v in subset]==
                    [(v['case'],v['proof'],v['sign'],v['path']) for v in grouped['B']]
                    for subset in grouped.values()),'unpaired rows')
            x={m:summarize(grouped[m]) for m in grouped}
            for mode,ctrl in [('H','B'),('H','P'),('P','B'),('H','W')]:
                diff={k:x[mode][k]-x[ctrl][k] for k in ('gross','fees','net')}
                require(diff['gross']-diff['fees']==diff['net'],'bridge')
                x[mode+'-'+ctrl]=diff
            out[scope+'_'+str(fee)]=x
    return out

def run():
    frozen=json.loads((ROOT/'plans.json').read_bytes())
    require(frozen==freeze(),'plans changed')
    rows=list(outcomes(frozen))
    return rows,report(rows)
if __name__=='__main__':
    import sys
    folder=__import__('pathlib').Path(sys.argv[1])
    records,totals=run()
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/'attempts.jsonl').open('x') as out:
        for item in records:print(dump(item),file=out)
    with (folder/'result.json').open('x') as out:print(dump(totals),file=out)
