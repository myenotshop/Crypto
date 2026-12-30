"""Can priority based solely on known inputs shorten the fixed historical tail? No application jobs."""
from pathlib import Path
import io,contextlib,runpy,sys,hashlib,heapq,statistics,random,collections,json
if not __debug__:raise RuntimeError()
base=Path(__file__).resolve().parent
with contextlib.redirect_stdout(io.StringIO()):
    a=runpy.run_path(str(base/'exact_window.py'))
    paths=sys.argv[:]
    try:
        sys.argv=sys.argv[:1]+sys.argv[4:6]
        b=runpy.run_path(str(base/'workcheck.py'))
    finally:sys.argv=paths
assert hashlib.sha256(Path(sys.argv[5]).read_bytes()).hexdigest()=='9898e5f222d8547fd5bbe4e3286ffee0bdf47857f7f7bbb4c8ca73e84b46c7f2'
e=a['e']
encode=a['encode']
def predictors(i):
    p=e['parts'][i]['Codex']
    a1,b1=e['spans'][i]
    picks=[[k,a['stamp'](t)] for k,t in p['shown']]
    source=dict(lines=[a['rows'][n] for n in p['lines']],context=[a['rows'][n] for n in range(a1,b1+1) if n not in p['lines']],shots=picks)
    tmp=a['template']
    text=tmp['bounds'].format(lo=p['first'],hi=p['last'])+tmp['guide']+tmp['board']+tmp['links']
    fmt=dict(tmp['fmt'],first=p['first'],last=p['last'],links=[],anchors=[picks[0][0]],detail=[])
    payload=b'\n'.join((text.encode(),encode(fmt),encode(source)))
    expected=json.loads(e['ref']['B','part-'+str(i)])['input']
    assert a['digest'](('B'+a['KEY']).encode()+payload)==expected
    return len(payload.decode()),len(picks),(len(picks)+3)//4
ids=tuple(range(220,378))
features={i:predictors(i) for i in ids}
def ranked(subset,feature,block):
    return tuple(i for start in range(0,len(subset),block) for i in sorted(subset[start:start+block],key=lambda j:-features[j][feature]))
orders={'FIFO':ids}
for column,label in enumerate(('characters','pictures','sheets')):
    for block in [16,158]:orders[label+str(block)]=ranked(ids,column,block)
assert all(tuple(sorted(order))==ids for order in orders.values())
# Work durations first consulted after fixing all permutations.
fixed,extra,ns,dur=(b[k] for k in ('fixed','extra','us','orig'))
def pair(i,f):return dur.get('part-'+str(i),f)+dur.get('zoom-'+str(i),0)
def evaluate(order,w,f):
    t=0
    trace=[]
    for layer in [[[f'part-{i}']+([f'zoom-{i}'] if f'zoom-{i}' in dur else []) for i in order]]+[[[k] for k in dur if k.startswith(f'roll-{d}-')] for d in range(3)]:
        free=[t]*w
        for chain in layer:
            lane=free.index(min(free))
            for label in chain:
                end=free[lane]+dur.get(label,f)
                trace.append(b['Item'](label,lane,free[lane],end))
                free[lane]=end
        t=max(free)
    return b['verify'](trace,w,f)[1]
def finish(order,w,f):
    slots=[0]*w
    for i in order:heapq.heapreplace(slots,slots[0]+pair(i,f))
    return max(slots)
for w in [1,2,4,6,8]:
    for f in [0,extra]:
        original=evaluate(ids,w,f)
        measured={k:evaluate(v,w,f) for k,v in orders.items()}
        gains=[round(original-t,3) for t in measured.values()]
        assert all(abs(original-measured[k]-(finish(ids,w,f)-finish(v,w,f))/ns)<1e-6 for k,v in orders.items())
        print(w,round(f/ns,3),round(original,3),'saved s vs FIFO',gains)
print('columns',list(orders))
rng=random.Random(20261231)
controls=[rng.sample(ids,len(ids)) for _ in range(1000)]
for f in [0,extra]:
    times=[finish(order,8,f) for order in controls]
    x=finish(ids,8,f)
    print('f',round(f/ns,3),'random orders relative to FIFO, seconds saved min median max',*[round((x-t)/ns,3) for t in (max(times),statistics.median(times),min(times))])
    print('random orders finishing earlier',[(k,sum(t<finish(o,8,f) for t in times)) for k,o in orders.items()])
    print('Pearson input vs pair durations',*[round(statistics.correlation([features[i][j] for i in ids],[pair(i,f) for i in ids]),4) for j in range(3)])
# Check the cost of shuffling small independent stretches. Same input orders, no extra jobs.
for w in (4,8):
    samples=collections.defaultdict(list)
    for pos in range(0,len(ids),32):
        subset=ids[pos:pos+32]
        if len(subset)<w:continue
        for name,o in orders.items():
            v=tuple(i for i in o if i in subset)
            samples[name].append(round((finish(subset,w,extra)-finish(v,w,extra))/ns,3))
    for key,v in samples.items():print(w,key,'local savings s',v)
print('All permutations are synthetic. Same requests and a barrier between levels. Reassembling by part ID is essential.')
