"""Every SRT row survives, even when there are no final SRT-image hypotheses on either side."""
import runpy,contextlib,io,collections,re,json
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    w=runpy.run_path(str(Path(__file__).with_name('windows.py')))
c,h,idx,owned,ref=(w[k] for k in ('c','h','index','owner','ref'))
def runs(numbers):
    out=[]
    for n in sorted(numbers):
        if not out or out[-1][-1]+1!=n:out.append([])
        out[-1].append(n)
    return out
now={n for n in c if not idx['A',n] and not idx['B',n]}
ever={n for n in c if h['A',n] or h['B',n]}
before={n for n in c if any(op!='added' for s in 'AB' for _,_,op in h[s,n])}
gained=set(c)-before-now
lost=before&now
assert now&ever==lost and lost=={786,1001,2019,2291}
print('absent both finals, absent throughout, vanished, appeared',len(now),len(now-ever),len(lost),len(gained))
print('absent both, duration of SRT intervals ms',sum(c[n][2]-c[n][1] for n in now),'overlap not discounted')
for n in sorted(lost):
    print('cue',n,'owner',owned[n],'A',h['A',n],'B',h['B',n],'windows',w['windows'](n,n))
    assert sum(bool(h[s,n]) for s in 'AB')==1
    for s in 'AB':
        w['verify'](w['get'](s,n,n),s,n,n,True)
absent=runs(now)
print('longest runs',sorted([(len(g),g[0],g[-1]) for g in absent],reverse=True)[:12])
print('all runs',len(absent),'isolated',sum(len(g)==1 for g in absent))
print('parts entirely without final links on own cues',[(i,L[0],L[-1]) for i,p in enumerate(w['parts'],1) if (L:=p['Codex']['lines']) and set(L)<=now])
keep={s:{n for n in c if idx[s,n]} for s in 'AB'}
for name,allowed in [('A',keep['A']),('B',keep['B']),('either',set.union(*keep.values())),('both',set.intersection(*keep.values()))]:
    print(name,'kept',len(allowed),'lost in selected passages',[(a,sorted(set(range(a,b+1))-allowed)) for a,b in [(782,810),(996,1006),(2017,2025),(2287,2308)]])
assert all(set(range(a,b+1))<=now for a,b in [(603,634),(2092,2115),(2291,2301)])
assert {n for n in range(2017,2026) if n in now}=={2017,2019}
assert {n for n in range(2287,2309) if n in now}==set(range(2291,2302))
for a,b in [(603,634),(2092,2115),(2017,2025),(2287,2308)]:
    for s in "AB":
        w['verify'](w['get'](s,a,b),s,a,b,True)
print('Empty final links are not evidence of missing words or proof of semantic coverage.')
