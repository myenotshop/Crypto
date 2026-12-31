"""Count distinct sequences of splits in the conditional, rounded-millisecond planning model."""
import sys,io,runpy,contextlib
from functools import lru_cache
from collections import Counter
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    e=runpy.run_path(str(Path(__file__).resolve().with_name('layout.py')))
old=e['begins']
root=e['bound']
stop=e['N']
previous=set(zip(old,old[1:]+[stop]))
visits=set()
edges=set()
@lru_cache(None)
def suffix(i):
    if i!=root and (i in old or i==stop):return Counter({(i,0):1})
    visits.add(i)
    results=Counter()
    for j in e['possibilities'](i):
        assert i<j<=stop
        edges.add((i,j))
        for (final,k),cnt in suffix(j).items():
            results[final,k+1]+=cnt
    return results
s=suffix(root)
assert set(s)==set(e['outcomes'])
# Independent forward accumulation over the same edges.
counts=Counter({root:1})
for a,b in sorted(edges):counts[b]+=counts[a]
for (last,n),k in sorted(s.items()):
    print('rejoin',old.index(last) if last!=stop else len(old),'changed segment length',n,'paths',k)
    assert counts[last]==k
print('sequences',sum(s.values()),'possible starts before rejoin',len(visits),'edges',len(edges),'excluding old',len(edges-previous))
print('Distinct paths only, not distinct videos or probabilities. All same destinations shared by branches counted once per path.')
