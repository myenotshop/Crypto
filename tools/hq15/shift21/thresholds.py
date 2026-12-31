"""Integer-ns sensitivity, not measurements of model runtime. Scope: one B tail and its summaries."""
from pathlib import Path
import heapq,itertools,io,contextlib,runpy
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    e=runpy.run_path(str(Path(__file__).with_name('overlap.py')))
scale=10**9
limit=1800*scale
baseline=12634107*10**6
events=e['e']['run']
dur={name:t-u for (u,_,_),(t,name,_) in zip(events,events[1:])}
fixed=baseline-sum(dur.values())
extra=round(e['e']['extra']*scale)
assert fixed==round((e['e']['outside']+e['e']['extra'])*scale)
groups=[g+(1,)*(sum(g)==37) for g in itertools.product(range(2,11),repeat=5) if sum(g) in [37,38]]
assert len(groups)==3675
def bounds(group):
    count=0
    for i,m in enumerate(group[:5]):
        count+=m
        yield min(38,count+(m<10))
needs={g:tuple(bounds(g)) for g in groups}
def first_levels(f,w):
    lanes=[0]*w
    ready=[0]*221
    for i in range(220,378):
        t=lanes[0]+dur.get(f'part-{i}',f)+dur.get(f'zoom-{i}',0)
        heapq.heapreplace(lanes,t)
        ready.append(max(t,ready[-1]))
    done=[0]
    for i in range(38):
        t=max(lanes[0],ready[min(378,10*(i+1))])+dur[f'roll-0-{i}']
        heapq.heapreplace(lanes,t)
        done.append(max(t,done[-1]))
    return lanes,done
upper=[dur[f'roll-1-{i}'] for i in range(5)]
def series(f,w=8):
    lanes,ready=first_levels(f,w)
    one={}
    for req in set(needs.values()):
        times=lanes[:]
        for n,t in zip(req,upper):
            heapq.heapreplace(times,max(times[0],ready[n])+t)
        one[req]=fixed-f+max(times)+dur['roll-2-0']
    return {g:one[k] for g,k in needs.items()}
def count(f):
    return sum(x<=limit for x in series(f).values())
def first_success(goal):
    a,b=-1,extra
    if count(b)<goal:return None
    while b-a>1:
        m=(a+b)//2
        if count(m)>=goal:b=m
        else:a=m
    assert count(b)>=goal and (not b or count(b-1)<goal)
    return b
print('fixed and available ns',fixed,extra,'unique readiness vectors',len(set(needs.values())))
prior=series(0)
for f in [0,extra//4,extra//2,extra*3//4,extra]:
    values=series(f)
    assert all(t<=prior[g] for g,t in values.items())
    print('f ns, successful, min/max ns',f,count(f),min(values.values()),max(values.values()))
    prior=values
goal=1
while goal<=len(groups):
    f=first_success(goal)
    print('minimum f for at least',goal,'variants:',f,'ns','successes at threshold',count(f) if f is not None else '-')
    if f is None:break
    assert count(f-1)==goal-1
    goal=count(f)+1
failed=[g for g,t in series(extra).items() if t>limit]
assert len(failed)==20
print('never reach 1800 at width 8',sorted(failed))
# New lower bound with a last summary blocking the final request. Merge levels may overlap.
tail=dur['roll-2-0']
for w in range(1,9):
    for f in [0,extra]:
        t=sum(dur.values())-tail+f
        bound=fixed-f+tail+(t+w-1)//w
        sample=series(f,w)
        assert min(sample.values())>=bound
        if w==1:assert set(sample.values())=={baseline}
        print(w,f,'work bound / first and last possible elapsed s in model',*[round(x/scale,6) for x in (bound,min(sample.values()),max(sample.values()))])
print('Changing f reassigns only the unallocated part, not the other service intervals. Counts are not probabilities.')
# Partition independently by readiness of fourth upper group, not its number of children.
for lo,hi,end in [(27,32,51976696900),(33,34,52475990100),(35,36,55398841300),(37,37,None)]:
    subset={g for g in groups if lo<=needs[g][3]<=hi}
    if end is not None:
        before=series(end-1)
        after=series(end)
        assert all(before[g]>limit>=after[g] for g in subset)
    else:assert set(failed)==subset
    print('fourth ready at',lo,hi,'count',len(subset),'first pass ns',end)
assert min(k[3] for k in needs.values())==27 and max(k[3] for k in needs.values())==37
