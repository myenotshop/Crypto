"""Disjoint evidence passages. Historical only. Never inject a later answer into an earlier window."""
from pathlib import Path
import io,sys,runpy,contextlib,collections,json
if not __debug__:raise RuntimeError()
base=Path(__file__).resolve().parent
with contextlib.redirect_stdout(io.StringIO()):
    w=runpy.run_path(str(base/'windows.py'))
    original=runpy.run_path(str(base/'exact_window.py'))
from bundle import address,read,Incomplete
c,spans,ref=(w[k] for k in ('c','spans','ref'))
assert original['e']['ref']==ref and original['e']['c']==c and original['e']['spans']==spans
def strict(a,b):
    return type(a)==type(b) and (len(a)==len(b) and all(strict(x,y) for x,y in zip(a,b)) if type(a)==tuple else a==b)
def inputs(key,blocks):
    if type(key)!=str or key not in ('A','B') or type(blocks)!=tuple or not blocks:raise Incomplete()
    last=0
    for p in blocks:
        if type(p)!=tuple or len(p)!=2 or any(type(n)!=int for n in p):raise Incomplete()
        a,b=p
        if not last<a<=b<=len(c):raise Incomplete()
        last=b
def tagged(key,blocks):
    inputs(key,blocks)
    pages=sorted({i for a,b in blocks for i in w['windows'](a,b)})
    ranges=tuple(tuple(c[n] for n in range(a,b+1)) for a,b in blocks)
    omitted=tuple((x+1,y-1) for (_,x),(y,_) in zip(blocks,blocks[1:]) if x+1<y)
    answers=[]
    for i in pages:
        lo,hi=spans[i-1]
        seen=tuple((max(a,lo),min(b,hi)) if a<=hi and b>=lo else () for a,b in blocks)
        stages=w['stage_keys'][key,i]
        answers.append((i,(lo,hi),seen,tuple((k,ref[k]) for k in stages)))
    return key,blocks,ranges,omitted,tuple(answers)
def verify(packet,key,blocks,deep=False):
    inputs(key,blocks)
    if type(packet)!=tuple or len(packet)!=5:raise Incomplete()
    side,query,ranges,omitted,views=packet
    if not strict((side,query),(key,blocks)):raise Incomplete()
    targets=tuple(tuple(range(a,b+1)) for a,b in blocks)
    nums=set().union(*targets)
    if not strict(ranges,tuple(tuple(c[n] for n in group) for group in targets)):raise Incomplete()
    gaps=[]
    for n in range(min(nums),max(nums)+1):
        if n not in nums:
            if gaps and gaps[-1][1]==n-1:gaps[-1]=(gaps[-1][0],n)
            else:gaps.append((n,n))
    if not strict(omitted,tuple(gaps)):raise Incomplete()
    oracle=w['oracle']
    parts=sorted(set.union(*(oracle[n] for n in nums)))
    if type(views)!=tuple or len(views)!=len(parts):raise Incomplete()
    for j,row in zip(parts,views):
        if type(row)!=tuple or len(row)!=4:raise Incomplete()
        i,extent,seen,items=row
        if not strict(i,j):raise Incomplete()
        full=raw_windows[i]
        if not strict(extent,(full[0],full[-1])):raise Incomplete()
        for_visible=[]
        for group in targets:
            visible=[n for n in group if i in oracle[n]]
            for_visible.append((visible[0],visible[-1]) if visible else ())
        if not strict(seen,tuple(for_visible)):raise Incomplete()
        keys=address(ref,key,j)
        if not strict(items,tuple((k,ref[k]) for k in keys)):raise Incomplete()
        if deep:
            read(ref,keys,tuple(x[1] for x in items))
            original['checked'](j-1,full)
    return True
raw_windows={i:tuple(n for n in c if i in w['oracle'][n]) for i in range(1,379)}
assert all(v==tuple(range(v[0],v[-1]+1)) for v in raw_windows.values())
samples=[((2017,2022),(2032,2068),(2117,2127)),((780,810),),((1783,1804),),((1830,1830),),
         ((1740,1745),(1746,1753),(1919,1929),(1930,1940)),((782,808),),((1943,1949),(1950,1954),(1999,2003))]
def trial():
    count=collections.Counter()
    for key in 'AB':
        for blocks in samples:
            packet=tagged(key,blocks)
            assert verify(packet,key,blocks,True)
            _,_,ranges,omitted,views=packet
            if key=='A':
                print('selected',blocks,'excluded SRT',omitted,'relevant',[r[0] for r in views])
                for n,seg in enumerate(blocks):
                    print(' complete',seg,[i for i,extent,seen,items in views if seen[n]==seg])
            def reject(bad,tag):
                try:verify(bad,key,blocks)
                except Incomplete:count[tag]+=1
                else:raise AssertionError(tag)
            reject(('A' if key=='B' else 'B',)+packet[1:],'side')
            reject((key,((1,1),))+packet[2:],'question')
            reject(packet[:2]+((ranges[0][1:],)+ranges[1:],)+packet[3:],'missing cue')
            reject(packet[:2]+((((float(ranges[0][0][0]),*ranges[0][0][1:]),)+ranges[0][1:],)+ranges[1:],)+packet[3:],'float cue')
            if omitted:
                reject(packet[:3]+((),views),'gap hidden')
                reject(tagged(key,((blocks[0][0],blocks[-1][1]),)),'gap filled')
            for pos,row in enumerate(views):
                i,extent,seen,items=row
                def replace(v):return packet[:-1]+(views[:pos]+(v,)+views[pos+1:],)
                reject(replace((i,(extent[0],extent[1]+1),seen,items)),'unread line')
                reject(replace((i,extent,seen,items[:-1])),'stage')
                reject(replace((i,extent,seen,((items[0][0],items[0][1]+b' '),)+items[1:])),'altered bytes')
                reject(replace((i,extent,seen,views[pos-1][3])),'wrong part')
                reject(packet[:-1]+(views[:pos]+views[pos+1:],),'view omitted')
                if seen!=blocks:reject(replace((i,extent,blocks,items)),'claim entire')
    print('negative cases',sum(count.values()),dict(count))
    print('SRT exclusions refer only to selected text. Archived notes can mention other rows within their labelled windows.')
if __name__=='__main__':trial()
