"""Countercheck against choosing by known completion time. Metadata visible before review only."""
import sys,runpy,io,contextlib,json,statistics,random
from pathlib import Path
if not __debug__:raise RuntimeError()
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from affected import source,parse
with contextlib.redirect_stdout(io.StringIO()):e=runpy.run_path(str(here/'workcheck.py'))
rows=parse(Path(sys.argv[2]).read_bytes())
meta=source(Path(sys.argv[3]),'48e6dc4c6ed71cb03f852f5951fb96c66efc6f9f60dc8e825c922f29f54d41aa')
parts=[r['Codex'] for h in meta['chunks'] for r in source(Path(sys.argv[4])/(h+'.json'),h)]
# Lines are identical on both sides by affected.py. No previous outputs or zoom decisions in ranking.
features={i:dict(pictures=len(p['shown']),sheets=(len(p['shown'])+3)//4,
                 cues=len(p['lines']),chars=sum(len(rows[n][-1]) for n in p['lines']),
                 duration=p['shown'][-1][1]-p['shown'][0][1]) for i,p in enumerate(parts)}
assert len(parts)==378
def simulate(order,first,w):
    assert sorted(order)==list(range(220,378))
    cost=dict(e['orig'],**{'part-220':first})
    time=0
    trace=[]
    for level in [order]+[[k for k in cost if k.startswith(f'roll-{d}-')] for d in range(3)]:
        free=[time]*w
        for index in level:
            u=free.index(min(free))
            for k in ([f'part-{index}',f'zoom-{index}'] if type(index)==int else [index]):
                if k not in cost:continue
                trace.append(e['Item'](k,u,free[u],free[u]+cost[k]))
                free[u]+=cost[k]
        time=max(free)
    return e['verify'](trace,w,first)[1]
order=list(range(220,378))
heuristics=dict(original=order)
for field in features[220]:
    heuristics[field]=sorted(order,key=lambda i:-features[i][field])
cases=[(w,t) for w in (2,4,8) for t in (0,e['extra'])]
print('simulated seconds, 2 4 8 places, first task assigned 0 and 70.213 s of remainder; max regret vs original')
reference=[simulate(order,t,w) for w,t in cases]
for mode,seq in heuristics.items():
    scores=[simulate(seq,t,w) for w,t in cases]
    print(mode,*[round(x,2) for x in scores],round(max(x-y for x,y in zip(scores,reference)),2))
for first in (0,e['extra']):
    rng=random.Random(310026)
    samples=[simulate(rng.sample(order,len(order)),first,8) for _ in range(300)]
    print('order sensitivity at 8 (min/median/max, count <=1800)',*[round(x,2) for x in (min(samples),statistics.median(samples),max(samples))],sum(s<=1800 for s in samples))
print('Only last 158 parts, 155 with zoom, historical merge order retained. No ranking uses duration of a call or model output.')
