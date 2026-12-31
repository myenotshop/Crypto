"""Synthetic upper-group witnesses and timing sensitivity. No service calls or app execution."""
import io,runpy,contextlib,sys,itertools,functools,heapq
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    o=runpy.run_path(str(Path(__file__).with_name('overlap.py')))
reader=o['timing20'].load(Path(sys.argv[2]).read_bytes(),False)
flatten=reader['flatten']
notes=o['batches']
assert len(notes)==38
# The bounds used below are real frame bounds, upper summary fields are synthetic.
@functools.lru_cache(None)
def witness(i,j,target):
    first,last=notes[i][0]['first'],notes[j-1][-1]['last']
    v=dict(first=first,last=last,observations='',rules='',gaps='')
    left=target-len(flatten(v))
    for n,k in enumerate(('rules','gaps','observations')):
        length=left//(3-n)
        left-=length
        escaped=max(0,length-4200)
        v[k]='x'*(length-2*escaped)+'"'*escaped
        assert 0<len(v[k])<=4200
    assert left==0 and reader['validate'](v,first,last)==v
    dump=flatten(v)
    assert len(dump)==target
    return v,dump
@functools.lru_cache(None)
def weight(i,m):return witness(i,i+1,5000 if m==1 else 50000//m)
def build(sizes):
    rows=[]
    for m in sizes:
        rows.extend(weight(i,m) for i in range(len(rows),len(rows)+m))
    return rows
def split(sizes):
    # Same group_notes, with the canonical strings memoized by immutable input.
    rows=build(sizes)
    lengths=tuple(map(len,fast['group_notes'](rows)))
    assert sizes==lengths
    children=[]
    pos=0
    for m in sizes:
        children.append(rows[pos] if m==1 else witness(pos,pos+m,5000))
        pos+=m
    assert pos==38 and len(list(fast['group_notes'](children)))==1
    return rows
fast=o['timing20'].load(Path(sys.argv[2]).read_bytes(),False)
fast['flatten']=lambda x:x[1]
def families(carry):
    return [x+(1,)*carry for x in itertools.product(range(2,11),repeat=5) if sum(x)==38-carry]
def plain(v):
    return min(v[:-1])>=4
for single in [0,1]:
    all_groups=families(single)
    ordinary=[g for g in all_groups if plain(g)]
    print('singleton, all, last may be small with unescaped text',single,len(all_groups),len(ordinary))
    for g in all_groups:split(g)
    for g in [all_groups[0],ordinary[0],ordinary[-1]]:
        arr=split(g)
        assert tuple(map(len,reader['group_notes']([x[0] for x in arr])))==g
        print('example',g,'sum chars',[n*(50000//n if n>1 else 5000) for n in g])
    # For a plain short final pair/triple, no need to inflate it.
    for g in ordinary:
        rows=build(g)
        if g[-1] in (2,3):
            for i in range(38-g[-1],38):rows[i]=witness(i,i+1,5000)
        assert tuple(map(len,fast['group_notes'](rows)))==g
        assert all(len(raw)<=12500 for x,raw in rows)
def elapsed(sizes,first,width):
    # Jobs taken strictly in historical order per level. Singletons use no slot.
    gap=o['e']['dur']
    free=[0.]*width
    seen=set()
    def process(labels,t):
        t=max(min(free),t)
        for label in labels:
            assert label not in seen
            seen.add(label)
            t+=first if label=='part-220' else gap[label]
        heapq.heapreplace(free,t)
        return t
    completions=[0.]*220
    for i in range(220,378):
        labels=[f'part-{i}']
        if f'zoom-{i}' in gap:labels.append(f'zoom-{i}')
        completions.append(process(labels,0))
    lower=[process([f'roll-0-{k}'],max(completions[:10*(k+1)])) for k in range(38)]
    upper=[]
    count=0
    for i,m in enumerate(sizes):
        count+=m
        t=max(lower[:count+(m<10 and count<38)])
        upper.append(process([f'roll-1-{i}'],t) if m>1 else t)
    finish=process(['roll-2-0'],max(upper))
    assert len(seen)==357 and finish==max(free)
    return finish+o['e']['outside']+o['e']['extra']-first
for first in [0,o['e']['extra']]:
    for single in [0,1]:
        candidates=[(elapsed(g,first,8),g) for g in families(single)]
        if not single:
            assert all(abs(t-o['model'](8,first,True,g))<1e-6 for t,g in candidates)
        for restricted in (False,True):
            valid=[(t,g) for t,g in candidates if not restricted or plain(g)]
            print(round(first,3),'carry',single,'unescaped only',restricted,'min max <=1800 total',
                  round(min(valid)[0],3),round(max(valid)[0],3),sum(t<=1800 for t,g in valid),len(valid))
print('Artificial lengths. Inputs to group_notes only. Counts are neither probability nor throughput.')
