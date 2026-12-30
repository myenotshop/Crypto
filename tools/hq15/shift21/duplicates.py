"""Exact duplicate stress tests on pinned retrospective links. No redispatch."""
import sys,io,runpy,contextlib,collections
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    verified=runpy.run_path(str(Path(__file__).with_name('exact_window.py')))
e=verified['e']
c=e['c']
by_text=collections.defaultdict(list)
for n,a,b,t in c.values():by_text[t].append(n)
def distance(n,t):
    _,a,b,_=c[n]
    return max(0,a-t,t-b)
def state(n,t,lo,hi):
    _,a,b,_=c[n]
    return (int(n>=lo)+int(n>=hi),int(t>=a)+int(t>=b))
def accept(expected,row):
    return type(row)==tuple and len(row)==4 and all(type(x)==int for x in row[:3]) and type(row[3])==str and row==expected
for s,key in zip('AB',('Codex','Claude Code')):
    count=collections.Counter()
    where=set()
    closer=[]
    lo=1
    for i,(a,b) in enumerate(e['spans']):
        links,photos=e['projection'](i,s,key)
        hi=lo+len(e['parts'][i][key]['lines'])
        for n,k in links:
            stamp=photos[k]
            assert accept(c[n],c[n])
            count['links']+=1
            swaps=[m for m in by_text[c[n][-1]] if m!=n]
            count['alternatives anywhere']+=len(swaps)
            inside=[m for m in swaps if a<=m<=b]
            if inside:
                count['links with alternative']+=1
                where.add(i+1)
            for m in inside:
                count['alternatives inside']+=1
                assert c[m][-1]==c[n][-1]
                assert not accept(c[n],(m,*c[n][1:]))
                assert not accept(c[n],(n,*c[m][1:]))
                assert not accept(c[n],c[m])
                assert accept(c[m],c[m]) # self-consistency fails to bind original
                if (m,k) in links:count['also linked']+=1
                if state(n,stamp,lo,hi)==state(m,stamp,lo,hi):count['same classes']+=1
                if distance(m,stamp)<distance(n,stamp):
                    if (m,k) not in links:count['closer and not linked']+=1
                    closer.append((i+1,k,n,m,distance(n,stamp),distance(m,stamp),(m,k) in links))
        lo=hi
    count['parts with alternative']=len(where)
    assert lo==2325
    print(s,dict(count))
    print('closer duplicate: part,frame,linked,other,old distance ms,new distance ms,also linked',closer)
print('Archive protects recorded identity only. Semantics and frame alignment still open.')
