"""Construct compatible scene scores; not original measurements."""
import sys,runpy,contextlib,io,bisect
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    e=runpy.run_path(str(Path(__file__).with_name('planning.py')))
plan,rows,shots,blocks,begins,base=[e[k] for k in ('plan','rows','picks','blocks','begins','base')]
timestamps=[s['t'] for s in shots]
def run(shots,rows):
    return plan(None,dict(count=411614,picks=shots,cues=rows))
def check(result):
    return [(r['first'],r['last'],tuple(x['number'] for x in r['lines'])) for r in result]
def make(target,hot):
    return [dict(s,change=3 if i in hot else 0) for i,s in enumerate(target)]
hot=set(begins[1:])
prior=run(make(shots,hot),rows)
print(len(prior),len(base))
print('mismatches',[(j,o[:2],b[:2]) for j,(o,b) in enumerate(zip(check(prior),base)) if o!=b][:4])
assert check(prior)==base
boundary=begins[330]
def changed(prefix=False):
    return [dict(r,text=('[fixture] '+r['text'] if prefix else r['text']+' [fixture]')) if r['number']==1934 else r for r in rows]
def counts(result):
    a={b[0]:b for b in base}
    b={q[0]:q for q in check(result)}
    lost=[i for i,z in enumerate(base) if b.get(z[0])!=z]
    new=[i for i,z in enumerate(check(result)) if a.get(z[0])!=z]
    return len(result),len(lost),len(new),lost[:4],lost[-1:]
for flag in [True,False]:
    decisions=hot if flag else hot-{boundary}
    s=make(shots,decisions)
    old=run(s,rows)
    assert check(old)==base and check(run(s,changed(True)))==base
    new=run(s,changed(False))
    print('at 330',flag,'parts,lost,new,first,last',counts(new))
weights={}
seen=set()
for k,r in enumerate(rows[1:],1):
    i=bisect.bisect_right(timestamps,r['start_ms']/1000)-1
    if i in seen:continue
    seen.add(i)
    weights[i]=4 if r['start_ms']-rows[k-1]['end_ms']>=900 else 2 if rows[k-1]['text'].rstrip().endswith(('.','?','!')) else 0
from functools import lru_cache
N=len(shots)
assert weights[boundary]==2
assert all(timestamps[min(i+47,N-1)]-timestamps[i]<180 for i in range(begins[329],N))
def winner(start,mask,new):
    if start+48>=N:return min(start+48,N)
    score=0
    limit=start+48
    for k in range(12):
        j=start+36+k
        value=(0 if new and j==boundary else weights.get(j,0))+((mask>>k)&1)
        if value and value>=score:limit,score=j,value
    return limit
# All old full search windows in the suffix. Each is disjoint from the next one.
windows={}
bound=begins[329]
for i,start in enumerate(begins[329:-1],329):
    assert start+48<N
    feasible=[mask for mask in range(4096) if winner(start,mask,False)==begins[i+1]]
    assert feasible
    windows[start+36]=feasible
assert min(b-a for a,b in zip(windows,list(windows)[1:]))>=36
@lru_cache(None)
def possibilities(start):
    if start+48>=N:return {N:{}}
    left=start+36
    overlap=[x for x in windows if abs(left-x)<12]
    assert len(overlap)<=1
    old=overlap[0] if overlap else None
    options={}
    if old is not None:
        common=sorted(set(range(left,left+12))&set(range(old,old+12)))
        keep=sum(1<<(x-left) for x in common)
        for m in windows[old]:
            options[sum(((m>>(x-old))&1)<<(x-left) for x in common)]=m
    ends={}
    for mask in range(4096):
        if old is not None and mask&keep not in options:continue
        end=winner(start,mask,True)
        if end in ends:continue
        assign={left+i:(mask>>i)&1 for i in range(12)}
        if old is not None:
            match=options[mask&keep]
            assign.update({old+i:(match>>i)&1 for i in range(12)})
        ends[end]=assign
    return ends
# Future windows begin at least 36 later. No old 12-position window can constrain two of them.
@lru_cache(None)
def paths(start):
    if start>bound and start in begins:return {(start,0):[]}
    if start==N:return {(N,0):[]}
    out={}
    for end,assignment in possibilities(start).items():
        for (rejoin,num),rest in paths(end).items():
            final=rejoin,num+1
            if final not in out:out[final]=[(end,assignment)]+rest
    return out
outcomes=paths(bound)
print('possible first lengths',sorted(k-bound for k in possibilities(bound)))
print('first rejoined block starts',sorted(begins.index(k) if k in begins else 378 for k in set(x[0] for x in outcomes)))
import json
def signatures(r):
    return [json.dumps([b['first'],b['last'],[x['i'] for x in b['shots']],b['lines'],b['context']],ensure_ascii=False,sort_keys=True) for b in r]
original=signatures(prior)
assert len(set(original))==378
stats=[]
for (end,num),route in sorted(outcomes.items()):
    assign={}
    for k,chosen in route:
        assert not assign.keys()&chosen.keys()
        assign.update(chosen)
    decisions=(hot-assign.keys())|{j for j,b in assign.items() if b}
    candidate=make(shots,decisions)
    assert check(run(candidate,rows))==base
    assert check(run(candidate,changed(True)))==base
    trial=run(candidate,changed(False))
    length=[len(r['shots']) for r in trial]
    assert num==len(route)
    altered=signatures(trial)
    by_content=len(set(altered)-set(original))
    by_position=sum(i>=len(original) or q!=original[i] for i,q in enumerate(altered))
    stats.append((by_content,by_position,len(altered)))
    assert by_position>=by_content
    assert all(original[i]==altered[i] for i in range(329))
    assert [sum(length[:j]) for j in range(330,330+len(route))]==[k for k,_ in route]
    print('verified witness first rejoin',begins.index(end) if end in begins else 378,'layouts',counts(trial)[:3],'changed by content and position',by_content,by_position)
print('variants by rejoin and number of splits',len(stats),'max new input signatures, positional misses, total',tuple(map(max,zip(*stats))))
print('Assumes archived rounded times, fixed captions and picks except suffix at 1934. Jump flags free subject to old layout, not a physical reconstruction.')
