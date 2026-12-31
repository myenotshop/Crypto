"""Cross-boundary cue and link accounting, including links outside the adjacent part."""
from pathlib import Path
import io,runpy,contextlib,collections,sys
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    e=runpy.run_path(str(Path(__file__).with_name('linkage.py')))
c,parts=e['c'],e['parts']
owned={n:i for i,p in enumerate(parts,1) for n in p['Codex']['lines']}
assert set(owned)==set(c)
bounds={i:p['Codex']['shown'][0][1] for i,p in enumerate(parts,1)}
def edges(n):
    _,a,b,_=c[n]
    return [i for i,t in bounds.items() if a<t<b]
cross={n:edges(n) for n in c if edges(n)}
assert len(cross)==234 and all(v==[owned[n]+1] for n,v in cross.items())
print('crossing cues, owners, recipients',len(cross),len(set(owned[n] for n in cross)),len(set(t[0] for t in cross.values())))
print('closest second boundary',min((bounds[owned[n]+2]-c[n][2],n) for n in cross if owned[n]+2 in bounds))
coverage={}
signature={}
for s,key in zip('AB',('Codex','Claude Code')):
    by=collections.defaultdict(set)
    count=collections.Counter()
    overlap=collections.defaultdict(set)
    for i in range(1,379):
        links,photos=e['projection'](i-1,s,key)
        for n,k in links:
            by[n].add(i)
            count[i-owned[n]]+=1
            if (i<=220)!=(owned[n]<=220):overlap[i<=220].add((n,k))
    print(s,'distance distribution parts, count of links',sorted(count.items()))
    print('links crossing 220 from older replies',len(overlap[True]),'from later replies',len(overlap[False]))
    coverage[s]=[{n for n in c if any(abs(i-owned[n])<=d for i in by[n])} for d in (0,1,2,378)]
    print(s,'only beyond adjacent',sorted(coverage[s][-1]-coverage[s][1]))
    signature[s]={n:(owned[n] in by[n],owned[n]+1 in by[n]) for n in cross}
    print(s,'crossing cue linked by owner, next',sorted(collections.Counter(signature[s].values()).items()))
    print('only next of the two',sorted(n for n,k in signature[s].items() if k==(False,True)))
    print('unlinked in these two but linked elsewhere',sorted(n for n,k in signature[s].items() if k==(False,False) and by[n]))
for d,A,B in zip((0,1,2,'all'),coverage['A'],coverage['B']):
    print(d,'A B intersection union neither',len(A),len(B),len(A&B),len(A|B),len(set(c)-(A|B)))
print('same two flags',sum(signature['A'][n]==signature['B'][n] for n in cross))
print('neither line in owner or next',[n for n in cross if not any(signature['A'][n]+signature['B'][n])])
print('no links to a crossing cue anywhere on either line',sorted(cross.keys()-(coverage['A'][-1]|coverage['B'][-1])))
print('A link is an archived hypothesis. Cue intervals do not establish continuous speech.')
assert [len(coverage[s][1]) for s in 'AB']==[1550,1679]
assert all(coverage[s][1]==coverage[s][-1] for s in 'AB')
assert [len(coverage[s][1]-coverage[s][0]) for s in 'AB']==[20,7]
for s,key in zip('AB',('Codex','Claude Code')):
    full={(i,n,k) for i in range(1,379) for n,k in e['projection'](i-1,s,key)[0]}
    far={(i,n,k) for i,n,k in full if abs(i-owned[n])>1}
    assert len(far)==(1277 if s=='A' else 189)
    assert len({(n,k) for i,n,k in full})==len(full)
    print(s,'lost beyond one neighbour',len(far),'affected cue ids',len({n for i,n,k in far}),'affected parts',len({i for i,n,k in far}))
    print('nearest-distance=1 only',sorted(coverage[s][1]-coverage[s][0]))
