"""Effect of using submillisecond instead of archived ms on historical punctuation what-ifs."""
import bisect,io,runpy,contextlib,collections
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    e=runpy.run_path(str(Path(__file__).with_name('split_all.py')))
rows,shots,starts,times,slot,first,evaluate,weight,winners=(e[k] for k in ('rows','shots','starts','times','slot','first','evaluate','weight','winners'))
owners=e['e']['owners']
base={n:(s,v) for n,i,d,k,s,v in e['edits']}
intervals=list(zip(starts,starts[1:]+[len(times)]))
def affected(j):
    return {i for i,(a,b) in enumerate(intervals) if a+36<=j<a+48}
assert all(owners[r['number']]==bisect.bisect_right(starts,slot(r['start_ms']))-1 for r in rows)
# Each potential tie can affect at most one historical comparison. No such window has two.
known=set(times)
ambiguous={r['number']:slot(r['start_ms']) for r in rows if r['start_ms'] in known}
assert len(ambiguous)==18 and min(b-a for a,b in zip(ambiguous.values(),list(ambiguous.values())[1:]))>48
def affected_by(bounds):
    return {n:(s,v) for i in bounds for n,_,_,_,s,v in evaluate(*intervals[i]) if s!='same'}
def report(n,j):
    assert first[j]==n and j-1 not in first and first.get(j+1)!=n+1
    assert n==len(rows) or slot(rows[n]['start_ms'])>j
    if j==starts[owners[n]]:
        print(n,'earlier slot incompatible with saved owner')
        return {}
    window=affected(j)|affected(j-1)
    prior=affected_by(window)
    first[j-1]=first.pop(j)
    try:later=affected_by(window)
    finally:first[j]=first.pop(j-1)
    return {r:(prior.get(r),later.get(r)) for r in sorted(prior.keys()|later.keys()) if prior.get(r)!=later.get(r)}
diff={}
for n,j in ambiguous.items():
    delta=report(n,j)
    if delta:print('cue affected by moving start of',n,'one slot earlier (None = unchanged)',delta)
    assert not diff.keys()&delta.keys()
    diff.update(delta)
print('potential differences in edited length sets',sorted(diff))
total=collections.Counter()
for n in range(1,2325):
    results=diff.get(n,[base.get(n)])
    labels={r[0] if r else 'same' for r in results}
    total[next(iter(labels)) if len(labels)==1 else 'variable']+=1
assert set(diff)=={641,1823,2133} and total==dict(same=1994,different=112,variable=218)
print('pooled',dict(total))
print('Conditional on the archived selection, existing owners, fixed starts of speech, jump flags unconstrained by choose.')
