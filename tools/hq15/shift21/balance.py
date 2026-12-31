"""Toy timing sensitivity using verified historical write gaps. No application or client."""
from pathlib import Path
import runpy,io,contextlib
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    e=runpy.run_path(str(Path(__file__).with_name('workcheck.py')))
def swap_pass(groups,width,cost):
    # Keep dependent board/zoom pairs inseparable and all levels separated.
    loads=[0]*width
    lanes=[[] for _ in loads]
    for g in sorted(groups,key=lambda g:-cost[g]):
        i=loads.index(min(loads))
        lanes[i].append(g)
        loads[i]+=cost[g]
    rounds=0
    while rounds<100:
        best=0
        for i in range(width):
            for j in range(width):
                gap=loads[i]-loads[j]
                if gap<=0:continue
                for x in lanes[i]:
                    for y in lanes[j]+[()]:
                        delta=cost[x]-cost.get(y,0)
                        gain=delta*(gap-delta)
                        if gain>best:best=gain;proposal=i,j,x,y,delta
        if not best:break
        i,j,x,y,delta=proposal
        lanes[i].remove(x)
        lanes[j].append(x)
        if y:
            lanes[j].remove(y)
            lanes[i].append(y)
        loads[i]-=delta
        loads[j]+=delta
        rounds+=1
    return lanes
def test(first,w):
    gaps=dict(e['orig'],**{'part-220':first})
    units=[(f'part-{i}',f'zoom-{i}') if f'zoom-{i}' in gaps else (f'part-{i}',) for i in range(220,378)]
    work=[units]+[[(k,) for k in gaps if k.startswith(f'roll-{i}-')] for i in range(3)]
    elapsed=0
    items=[]
    for groups in work:
        costs={g:sum(gaps[k] for k in g) for g in groups}
        lanes=swap_pass(groups,w,costs)
        for i,lane in enumerate(lanes):
            t=elapsed
            for group in lane:
                for label in group:
                    items.append(e['Item'](label,i,t,t+gaps[label]))
                    t+=gaps[label]
        elapsed=max(r.end for r in items)
    return e['verify'](items,w,first)
for f in [0,20,40,50,55,60,65,70,e['extra']/1e9]:
    first=round(f*1e9)
    floor,guess=test(first,8)
    old=e['verify'](e['project'](8,first,False),8,first)[1]
    print('allocatable s',round(f,3),'floor',round(floor,3),'old',round(old,3),'swaps',round(guess,3),'margin to 1800',round(1800-guess,3))
print('Hindsight workload only. Costs are unknown at dispatch. No real requests or evidence of actual speedup.')
