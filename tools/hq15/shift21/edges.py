"""Identify and repair sparse context in retrospective reading only, never alter prompts."""
from pathlib import Path
import runpy,io,contextlib
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    w=runpy.run_path(str(Path(__file__).with_name('windows.py')))
c,spans=w['c'],w['spans']
def short(i):
    a,b=spans[i-1]
    return [n for n in [a,a+1,b-1,b] if c[n][-1] in ('Так.','Ні.','Та ні.')]
matches={j:short(j) for j in range(1,379) if short(j)}
print('edge cue within first or last two',matches)
assert list(matches)==[62,63,117,122,330,331,332,374]
# Manually specified minimum passages to retain roles, not an automated truth label.
checks={488:(482,500),796:(786,810),1926:(1919,1929),1932:(1930,1940),1945:(1943,1949),2280:(2276,2286)}
def supplements(start,end):
    i=start
    while i<=end:
        candidates=w['windows'](i,i)
        last=max(candidates,key=lambda j:(spans[j-1][1],-j))
        yield last
        i=spans[last-1][1]+1
for n,(a,b) in checks.items():
    complete=[j for j in w['windows'](n,n) if spans[j-1][0]<=a and spans[j-1][1]>=b]
    cover=list(supplements(a,b))
    assert all(any(spans[j-1][0]<=i<=spans[j-1][1] for j in cover) for i in range(a,b+1))
    print(n,(a,b),'complete',complete,'cover',cover)
    for j,ids in matches.items():
        if n not in ids:continue
        x,y=spans[j-1]
        missing=sorted(set(range(a,b+1))-set(range(x,y+1)))
        print(' part',j,'missing',missing)
        for s in 'AB':
            p=w['get'](s,a,b)
            w['verify'](p,s,a,b,True)
            for k in missing:
                # A retained group of archive pages does not compensate for the absent cue.
                altered=p[:3]+(tuple(r for r in p[3] if r[0]!=k),)+p[4:]
                try:w['verify'](altered,s,a,b)
                except w['Incomplete']:pass
                else:raise AssertionError()
assert all(n in checks for v in matches.values() for n in v)
