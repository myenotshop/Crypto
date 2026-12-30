"""An independent verifier for ideal FIFO projections, not a test of OS dispatch."""
import sys,runpy,io,contextlib,hashlib
from pathlib import Path
from dataclasses import replace
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    e=runpy.run_path(str(Path(__file__).with_name('workcheck.py')))
assert hashlib.sha256(Path(sys.argv[2]).read_bytes()).hexdigest()=='9898e5f222d8547fd5bbe4e3286ffee0bdf47857f7f7bbb4c8ca73e84b46c7f2'
events=e['e']['run']
fixed,extra=e['fixed'],e['extra']
need=e['require']
# Archive sequence, distinct from the projection's chunk generator.
units=[[] for _ in range(4)]
for t,label,s in events:
    if label.startswith('zoom-'):
        assert units[0][-1]==[label.replace('zoom-','part-')]
        units[0][-1].append(label)
    elif label.startswith('part-'):units[0].append([label])
    else:units[1+int(label.split('-')[1])].append([label])
assert list(map(len,units))==[158,38,5,1]
def check(records,width,first,approved):
    need(type(approved)==int and width==approved)
    floor,elapsed=e['verify'](records,width,first)
    by_key={r.label:r for r in records}
    barrier=0
    for layer in units:
        free=[barrier]*width
        for group in layer:
            lane=by_key[group[0]].worker
            need(free[lane]==min(free))
            for label in group:
                r=by_key[label]
                need(r.worker==lane and r.start==free[lane])
                free[lane]=r.end
        barrier=max(free)
    need(abs(elapsed-(fixed-first+barrier)/1e9)<1e-6)
    return elapsed
def corrupt(records,width,first,approved):
    e['verify'](records,width,first)
    try:check(records,width,first,approved)
    except ValueError:return
    raise AssertionError('bad ideal projection accepted')
def remake(parts):
    clock=0
    for x in parts:
        yield replace(x,start=clock,end=clock+x.end-x.start)
        clock+=x.end-x.start
def total(w,f):
    batch=e['project'](w,f,False)
    return check(batch,w,f,w)
for first in (0,extra):
    raw=e['project'](1,first,False)
    index={x.label:i for i,x in enumerate(raw)}
    i,j=index['part-240'],index['part-247']
    assert raw[i+1].label=='zoom-240' and raw[j+1].label=='zoom-247'
    groups=[[raw[index[k]] for k in group] for group in units[0]]
    corrupt(list(remake(sum(groups[::-1],[])+raw[313:])),1,first,1)
    corrupt(list(remake(raw[:i+1]+raw[j:j+2]+raw[i+1:j]+raw[j+2:])),1,first,1)
    corrupt(list(remake(raw[:313]+raw[313:351][::-1]+raw[351:])),1,first,1)
    for w in range(1,9):
        batch=e['project'](w,first,False)
        assert check(batch[::-1],w,first,w)==check(batch,w,first,w)
        # Lane names have no priority at a tie.
        check([replace(x,worker=w-1-x.worker) for x in batch],w,first,w)
        gap=3600*10**9
        corrupt([replace(x,start=x.start+gap,end=x.end+gap) if x.label.startswith('roll-') else x for x in batch],w,first,w)
        if w>1:
            corrupt(batch,w,first,w-1)
            corrupt(raw,w,first,w)
            corrupt(e['project'](w,first,True),w,first,w)
print('valid 48 (including permuted input and renamed lanes), rejected 2 x (3+8+7*3) = 64 formerly valid variants')
for w in range(1,9):
    estimates=[total(w,extra*j//20) for j in range(21)]
    assert all(-1e-6<=a-b<=extra/20e9+1e-6 for a,b in zip(estimates,estimates[1:]))
    assert min(estimates)>1800
    print('width',w,'FIFO endpoints s, first 0 to',round(extra/1e9,3),round(estimates[0],3),round(estimates[-1],3))
print('Inter-write proxies only. Same order, zero dispatch gaps, all tasks in stage ready, no contention. No actual concurrency measured.')
