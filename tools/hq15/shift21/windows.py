"""Retrospective lookup over every historical window; no pruning by presence of links or numeric references."""
from pathlib import Path
import io,contextlib,runpy,json,sys,collections,bisect
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    m=runpy.run_path(str(Path(__file__).with_name('history.py')))
h=m['history']
e=m['e']
ref,index,c,parts,owner=(e[k] for k in ('ref','index','c','parts','owner'))
spans=e['e']['spans']
left,right=zip(*spans)
assert all(x<=y for axis in (left,right) for x,y in zip(axis,axis[1:]))
from bundle import address,read,Incomplete
def windows(lo,hi):
    if any(type(n)!=int or n not in c for n in (lo,hi)) or hi<lo:raise Incomplete()
    return tuple(range(1+bisect.bisect_left(right,lo),1+bisect.bisect_right(left,hi)))
stage_keys={(s,i):address(ref,s,i) for s in "AB" for i in range(1,len(parts)+1)}
def get(s,lo,hi):
    ids=windows(lo,hi)
    if type(s)!=str or s not in ("A","B"):raise Incomplete()
    keys=tuple(k for j in ids for k in stage_keys[s,j])
    return (s,lo,hi,tuple(c[n] for n in range(lo,hi+1)),ids,keys,tuple(ref[k] for k in keys))
def census():
    # Independent oracle from actual part bodies, frame times and immediate neighbours.
    expected={n:set() for n in c}
    next_id=1
    for j,p in enumerate(parts,1):
        core=p['Codex']['lines']
        images=p['Codex']['shown']
        lo=next_id
        hi=lo+len(core)
        for n,(_,a,b,text) in c.items():
            if (lo-1<=n<=hi or n<lo and b>=images[0][1]-30000 or n>=hi and a<=images[-1][1]+30000):
                expected[n].add(j)
        next_id=hi
    return expected
oracle=census()
def verify(pack,s,lo,hi,deep=False):
    if type(s)!=str or s not in ("A","B") or type(lo)!=int or type(hi)!=int or not (1<=lo<=hi<=len(c)):raise Incomplete()
    if type(pack)!=tuple or len(pack)!=7:raise Incomplete()
    side,start,end,rows,ids,keys,raw=pack
    if any(type(i)!=int for i in (start,end,lo,hi)) or (side,start,end)!=(s,lo,hi):raise Incomplete()
    if type(rows)!=tuple or any(type(r)!=tuple or tuple(map(type,r))!=(int,int,int,str) for r in rows):raise Incomplete()
    if rows!=tuple(c[n] for n in range(lo,hi+1)):raise Incomplete()
    required=tuple(sorted(set.union(*(oracle[n] for n in range(lo,hi+1)))))
    if type(ids)!=tuple or any(type(i)!=int for i in ids) or ids!=required:raise Incomplete()
    if keys!=tuple(k for j in required for k in address(ref,s,j)):raise Incomplete()
    if type(raw)!=tuple or any(type(blob)!=bytes for blob in raw) or raw!=tuple(ref[k] for k in keys):raise Incomplete()
    if deep:read(ref,keys,raw)
def checks():
    attempts=0
    for s in 'AB':
        sizes=[]
        by_final=by_history=0
        unlinked=0
        extra_no_history=0
        for n in c:
            q=get(s,n,n)
            verify(q,s,n,n)
            sizes.append(len(q[4]))
            linked={owner[n]}|{i for i,k in index[s,n]}
            past={owner[n]}|{i for i,k,t in h[s,n]}
            assert linked<=past<=set(q[4])
            by_final+=len(linked)
            by_history+=len(past)
            unlinked+=not index[s,n]
            extra_no_history+=not h[s,n] and len(q[4])>1
            for bad in (q[:4]+(tuple(sorted(linked)),)+q[5:] if linked!=set(q[4]) else q[:4]+(q[4][1:],)+q[5:],
                        q[:-2]+(q[-2][:-1],q[-1][:-1]),q[:3]+((),)+q[4:]):
                try:verify(bad,s,n,n)
                except Incomplete:attempts+=1
                else:raise AssertionError()
        print(s,'cue-part memberships: owner + final, plus withdrawn, all',by_final,by_history,sum(sizes))
        print('no final links, no links in either stage and multiple windows',unlinked,extra_no_history)
        print('number of parts per cue',dict(sorted(collections.Counter(sizes).items())))
        for lo,hi in e['e']['episodes']:
            verify(get(s,lo,hi),s,lo,hi)
        verify(get(s,1,len(c)),s,1,len(c),True)
    print('4648 individual, 274 episode and 2 complete history queries. Rejected',attempts)
    for n in [283,786,796,856,1001,1079,1233,1313,1952,2019,2163,2291]:print(n,'owner',owner[n],'windows',windows(n,n))
    print('Terms in prose are not interpreted. A complete set of historical windows need not contain a complete explanation.')
if __name__=='__main__':checks()
