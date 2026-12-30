"""Counterfactual overlapping the old write intervals. No dispatch or clients."""
import sys,io,runpy,contextlib,heapq,itertools
from pathlib import Path
if not __debug__:raise RuntimeError()
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
from affected import source
import timing20
with contextlib.redirect_stdout(io.StringIO()): e=runpy.run_path(str(base/'bottleneck.py'))
manifest=source(Path(sys.argv[3]),'48e6dc4c6ed71cb03f852f5951fb96c66efc6f9f60dc8e825c922f29f54d41aa')
data=[p['Claude Code'] for h in manifest['chunks'] for p in source(Path(sys.argv[4])/(h+'.json'),h)]
notes=[{k:p[k] for k in ('first','last',*timing20.FIELDS)} for p in data]
group=timing20.load(Path(sys.argv[2]).read_bytes(),False)['group_notes']
batches=list(group(notes))
assert [len(x) for x in batches]==[10]*37+[8]
for n in range(1,379):
    assert list(group(notes[:n]))[:n//10]==batches[:n//10]
assert [r for g in batches for r in g]==notes
def model(w,first,lower,upper=(),over=0):
    gap=e['dur']
    free=[0.]*w
    log={}
    def take(labels,ready):
        earliest=heapq.heappop(free)
        t=max(earliest,ready)
        for label in labels:
            assert label not in log
            v=(first if label=='part-220' else gap[label])*(1+over)
            log[label]=(t,t+v)
            t+=v
        heapq.heappush(free,t)
        return t
    done=[0.]*220
    for i in range(220,378):
        names=[f'part-{i}']
        if f'zoom-{i}' in gap:names.append(f'zoom-{i}')
        done.append(take(names,0))
    barrier=max(done)
    l0=[]
    for j in range(38):
        end=min(378,10*(j+1))
        ready=max(done[:end]) if lower else barrier
        l0.append(take([f'roll-0-{j}'],ready))
    # Historical upper batches unknown. A short batch needs the next note
    # to prove the size limit has been crossed, unless already at the end.
    last=0
    assert not upper or (len(upper)==5 and sum(upper)==38 and min(upper)>=2 and max(upper)<=10)
    for j in range(5):
        if upper:
            last+=upper[j]
            ready=max(l0[:last+(upper[j]<10)])
        else:ready=max(l0)
        take([f'roll-1-{j}'],ready)
    t=take(['roll-2-0'],max(free))
    assert set(log)==set(gap)|{'part-220'} and len(log)==357
    assert all(log[f'roll-0-{j}'][0]>=max(done[:(j+1)*10]) for j in range(38))
    return e['outside']+e['extra']-first+t
if __name__=='__main__':
    for w in range(1,9):
        for first in [0,e['extra']]:
            original=model(w,first,False)
            if not first:assert abs(original-e['simulate'](w,w,0))<1e-6
            values=[model(w,first,True),model(w,first,True,(8,8,8,8,6)),model(w,first,True,(10,10,10,6,2))]
            print(w,round(first,3),'baseline, lower overlap, illustrative upper I,II',*[round(x,3) for x in [original]+values])
    groups=[x for x in itertools.product(range(2,11),repeat=5) if sum(x)==38]
    for first in [0,e['extra']]:
        sample=[(model(8,first,True,g),g) for g in groups]
        print('first s',round(first,3),'compositions',len(sample),'min max',min(sample),max(sample),'<=1800',sum(t<=1800 for t,g in sample))
    print('Illustrative historical intervals. Assumes five nonsingleton batches at level two and no carry. Not probabilities.')
