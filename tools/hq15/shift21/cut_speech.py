"""Index punctuation continuations. Do not infer completion, speaker or semantic scope from punctuation."""
import runpy,io,contextlib,collections
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    w=runpy.run_path(str(Path(__file__).with_name('windows.py')))
c,spans,oracle=(w[k] for k in ('c','spans','oracle'))
def stop(n):return c[n][3].rstrip().endswith(('.','!','?'))
def enclosing(n):
    a=b=n
    while a>1 and not stop(a-1):a-=1
    while b<len(c) and not stop(b):b+=1
    return a,b
def visible(a,b):
    result=tuple(j for j,(x,y) in enumerate(spans,1) if x<=a<=b<=y)
    assert result==tuple(sorted(set.intersection(*(oracle[i] for i in range(a,b+1)))))
    return result
def edges():
    observations=collections.Counter()
    missing=collections.defaultdict(list)
    stats=collections.defaultdict(list)
    for i,(lo,hi) in enumerate(spans,1):
        for side,n,d in [('left',lo,-1),('right',hi,1)]:
            a,b=enclosing(n)
            if (a==lo if d==-1 else b==hi):continue
            found=visible(a,b)
            delta=lo-a if d==-1 else b-hi
            observations[side]+=1
            observations[side+' adjacent']+=i+d in found
            observations[side+' any']+=bool(found)
            if i+d not in found:missing[side].append((i,a,b,found))
            stats[side].append((delta,i,a,b))
            if d==1 and i in (117,167,168,169,235,272,313,342):print('cut',i,n,'span',a,b,'complete windows',found)
    print('cuts',dict(observations))
    for side,items in stats.items():
        print(side,'added lines',sorted(collections.Counter(x[0] for x in items).items()),'largest',max(items))
        print('no direct neighbour',missing[side])
def check(zones):
    for a,b in zones:
        records=[]
        for s in 'AB':
            data=w['get'](s,a,b)
            w['verify'](data,s,a,b,True)
            records.append(len(data[5]))
        print('meaning review',a,b,'windows fully containing',visible(a,b),'all hits',len(w['windows'](a,b)),'archived records',records)
if __name__=='__main__':
    edges()
    check([(855,866),(1088,1104),(1092,1096),(1099,1104),(1600,1612),(1603,1611),(2027,2045),(2036,2044),(782,810),(1416,1446),(1807,1824),(2131,2148)])
