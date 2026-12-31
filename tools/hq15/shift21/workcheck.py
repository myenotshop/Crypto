"""Offline interval accounting only. An in-memory list of hypothetical intervals, no dispatch."""
import sys,runpy,contextlib,io
from pathlib import Path
from dataclasses import dataclass,replace
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    e=runpy.run_path(str(Path(__file__).with_name('bottleneck.py')))
us=10**9
orig={k:round(t*us) for k,t in e['dur'].items()}
fixed=round((e['outside']+e['extra'])*us)
extra=round(e['extra']*us)
@dataclass(frozen=True)
class Item:
    label:str
    worker:int
    start:int
    end:int
def project(width,first,longest):
    prev=0
    out=[]
    chunks=[['part-'+str(i)]+(['zoom-'+str(i)] if 'zoom-'+str(i) in orig else []) for i in range(220,378)]
    costs=dict(orig,**{'part-220':first})
    for level in [chunks]+[[[k] for k in costs if k.startswith(f'roll-{d}-')] for d in range(3)]:
        ends=[prev]*width
        if longest:level.sort(key=lambda group:-sum(costs[k] for k in group))
        for group in level:
            u=ends.index(min(ends))
            for k in group:
                out.append(Item(k,u,ends[u],ends[u]+costs[k]))
                ends[u]+=costs[k]
        prev=max(ends)
    return out
def require(x):
    if not x:raise ValueError()
def verify(records,width,first):
    require(type(first)==int and 0<=first<=extra and type(width)==int and 1<=width<=8)
    expected={k:round((b-a)) for (a,_,_),(b,k,_) in zip(e['run'],e['run'][1:])}
    expected['part-220']=first
    items={r.label:r for r in records}
    require(len(records)==len(items)==357 and set(items)==set(expected))
    for x in records:
        require(all(type(v)==int for v in (x.start,x.end,x.worker)))
        require(0<=x.worker<width and x.start>=0 and x.end-x.start==expected[x.label])
        if x.label.startswith('zoom-'):
            parent=items[x.label.replace('zoom-','part-')]
            require(parent.worker==x.worker and parent.end<=x.start)
    for lane in range(width):
        spans=sorted((x.start,x.end) for x in records if x.worker==lane)
        require(all(b<=c for (_,b),(c,_) in zip(spans,spans[1:])))
    layers=[[x for x in records if x.label.startswith(('part-','zoom-'))]]
    layers.extend([x for x in records if x.label.startswith(f'roll-{d}-')] for d in range(3))
    require(list(map(len,layers))==[313,38,5,1])
    floor=fixed-first
    prev=0
    for layer in layers:
        require(min(x.start for x in layer)>=prev)
        prev=max(x.end for x in layer)
        bound=sum(expected[x.label] for x in layer)/width
        critical=max(expected[x.label] for x in layer)
        if layer is layers[0]:
            critical=max(expected['part-'+str(i)]+expected.get('zoom-'+str(i),0) for i in range(220,378))
        floor+=max(bound,critical)
    elapsed=fixed-first+prev
    require(elapsed>=floor-1)
    return floor/us,elapsed/us
def reject(batch,w,first):
    try:verify(batch,w,first)
    except ValueError:return 1
    raise AssertionError()
n=0
for first in [0,extra]:
    print('unassigned remainder attached to first part s',round(first/us,3))
    for w in range(1,9):
        spans=project(w,first,False)
        floor,base=verify(spans,w,first)
        _,sorted_time=verify(project(w,first,True),w,first)
        if first==0:assert abs(base-e['simulate'](w,w,0))<1e-6
        print(w,'floor, original order, longest-first',*[round(v,3) for v in (floor,base,sorted_time)])
        for x in spans:
            n+=reject([r for r in spans if r!=x],w,first)
            n+=reject([replace(r,end=r.end-1) if r==x else r for r in spans],w,first)
        for key in ['zoom-221','roll-0-2','roll-1-3','roll-2-0']:
            n+=reject([replace(r,start=0,end=r.end-r.start) if r.label==key else r for r in spans],w,first)
        n+=reject(spans+[spans[-1]],w,first)
        n+=reject([replace(r,worker=w) if r is spans[-1] else r for r in spans],w,first)
        n+=reject([replace(r,worker=True) if r is spans[-1] else r for r in spans],w,first)
        n+=reject([replace(r,start=-1,end=r.end-r.start-1) if r is spans[-1] else r for r in spans],w,first)
        if w>1:n+=reject([replace(r,worker=0) for r in spans],w,first)
print('inconsistent traces rejected',n,'zero runtime calls. Fixed inter-write gap proxies only.')
