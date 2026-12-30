"""Breakpoints for ONE unknown serialized length, lower level only. No application or model."""
from pathlib import Path
import io,runpy,contextlib,collections,sys,json
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    r=runpy.run_path(str(Path(__file__).with_name('revisions_zoom.py')))
from timing20 import load,encode
code=Path(sys.argv[5]).read_bytes()
reader=load(code,False)
fast=load(code,False)
fast['flatten']=lambda p:p[1]
N=378
def cut(points):
    result=[]
    start=total=0
    for j,value in enumerate(points):
        if j>start and (j-start==10 or total+value>52000):
            result.append((start,j))
            start=j
            total=0
        total+=value
    return tuple(result+[(start,len(points))])
def bounds(sizes,j):
    # Group containing j starts at its old start or at j itself.
    # Other groups cannot depend on this length except through that group's end.
    start=j//10*10
    exits=set()
    for a in {start,j}:
        for end in range(j+1,min(N,a+10)+1):
            exits.add(52001-(sum(sizes[a:end])-sizes[j]))
    return sorted({1,52001}|{x for x in exits if 1<x<=52000})
def audit(side):
    notes=[{k:p[r['sides'][side]][k] for k in ('first','last','observations','rules','gaps')} for p in r['parts']]
    raws=[reader['flatten'](p) for p in notes]
    sizes=list(map(len,raws))
    base=cut(sizes)
    assert [notes[a:b] for a,b in base]==list(reader['group_notes'](notes))
    assert tuple(b-a for a,b in base)==(10,)*37+(8,)
    ids=list(enumerate(raws))
    totals=collections.Counter()
    over_one=collections.Counter()
    minchange=[]
    def revised(j,n):
        vals=sizes.copy()
        vals[j]=n
        actual=cut(vals)
        selected=ids.copy()
        selected[j]=(j,'x'*n)
        check=tuple((g[0][0],g[-1][0]+1) for g in fast['group_notes'](selected))
        assert check==actual
        return actual
    for j in range(N):
        g=j//10
        a,b=base[g]
        margin=52000-sum(sizes[a:b])
        boundary=sizes[j]+margin
        assert revised(j,boundary)==base and revised(j,boundary+1)!=base
        minchange.append((margin+1,j+1,boundary))
        cuts=bounds(sizes,j)+[52002]
        patterns=set()
        for x,y in zip(cuts,cuts[1:]):
            groups=revised(j,x)
            assert groups==revised(j,y-1) and groups[:g]==base[:g]
            patterns.add(groups)
            totals['intervals']+=1
            currents=[pos for pos,(l,h) in enumerate(groups) if h-l>1]
            invalid=[pos for pos in currents if pos>=len(base) or base[pos]!=groups[pos] or pos==g]
            if len(invalid)>1 and x<=12600:over_one[j+1]+=1
        totals['patterns']+=len(patterns)
        if j+1 in (1,117,196,235,302,313,317,354,358,378):
            print(side,j+1,'old/max unchanged/first extra',sizes[j],boundary,margin+1,
                  'distinct layouts',len(patterns),'first different',revised(j,boundary+1)[g:g+2])
    print(side,dict(totals),'smallest extra, part, max unchanged',min(minchange),
          'positions possibly affecting >1 merge at length <=12600',len(over_one))
    print(side,'max groups length',max(sum(sizes[a:b]) for a,b in base))
    return notes
if __name__=='__main__':
    for side in 'AB':audit(side)
    print('Intervals include infeasible replies. Same grouping does not imply identical requests.')
