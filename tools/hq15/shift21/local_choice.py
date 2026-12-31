"""A necessary-condition test for the local split. No pixels or model calls."""
import io,contextlib,runpy,hashlib,sys,itertools
from pathlib import Path
if not __debug__:raise RuntimeError()
root=Path(__file__).resolve().parent
assert hashlib.sha256(Path(sys.argv[5]).read_bytes()).hexdigest()=='fda6ac0dbcd87e006f59816069f40412c900163b3f65f7531b0b8b7953e7f7a1'
with contextlib.redirect_stdout(io.StringIO()):
    e=runpy.run_path(str(root/'layout.py'))
a=e['bound']
shots=e['shots']
times={s['i']:round(s['t']*1000) for s in shots}
X=347052
assert shots[a+44]['i']==X
observed=[n for n in times if 347025<=n<=347069]
assert observed==[347025,347038,347039,347040,X,347069]
cue=e['rows'][1933]
lo,hi=cue['start_ms'],cue['end_ms']
assert (lo,hi)==(5783160,5784340)
assert all(r['end_ms']<=lo for r in e['rows'][:1933])
assert all(r['start_ms']>=hi for r in e['rows'][1934:])
assert 5780000<lo<times[347025]-1 and times[X]+1<hi<5785000
# All four relevant selected images lie strictly inside both windows.
# Midpoint picks are excluded by a strictly nearer selected image, even with +/-0.5ms rounding.
for target in [(r['start_ms']+r['end_ms'])/2 for r in e['rows']]+[5782500]:
    for n in observed[1:-1]:
        assert min(abs(times[j]-target) for j in observed)<abs(times[n]-target)-1
print('selected cluster',[(n,times[n]) for n in observed])
print('No nearest-cue or 5s midpoint can account for the central four.')
# Suppose X strong. No selected neighbour, hence it is the cue peak (5s strong
# peak would also select X-1). Earlier scores in the cue are strictly lower.
# No 5s peak can be among 38,39,40. Thus all three have to be paired.
# No upward transition to strong can start at 41..52: all would select
# an unselected frame. Hence 40..52 strong. 38,39,40 need both edges.
def can_pair(left,right,following):
    # 0 quiet, 1 nonquiet below 2.5, 2 strong.
    onset=right==2 and left!=2
    pulse_end=right!=0 and following==0
    # First of the two pulse events. If the very next frame is non-quiet
    # it must be the second event, and that frame must be selected as well.
    pulse_start=left==0 and right!=0
    return onset or pulse_end or pulse_start
def possible(d38,d39,d40,d41):
    # Relax amplitude and time checks, retain only necessary conditions.
    edge1=can_pair(d38,d39,d40)
    edge2=can_pair(d39,d40,d41)
    if d40 and d41: # 41 not selected; a pulse beginning at 40 cannot select 41
        edge2=d40==2 and d39!=2
    # A pulse beginning at 39 with event 40 would require 41 quiet.
    if d40 and d41:edge1=d39==2 and d38!=2
    return edge1 and edge2
trials=list(itertools.product(range(3),repeat=2))
assert not any(possible(x,y,2,2) for x,y in trials)
assert possible(0,1,1,0)
assert possible(0,2,2,0)
print('If 347052 strong then 347040..347052 strong. Paired triple feasible in 0 of 9 cases for 347038,347039.')
dest={e['winner'](a,m,True)-a for m in range(4096) if not m&256}
assert 44 not in dest
print('remaining relaxed offsets',sorted(dest))
weights=e['e']['stats']([dict(r,frame=411613) for r in e['changed']()])
assert weights[1]<34000 and weights[2]<18000
print('six-digit frame field, max saved core, tentative upper bound, max saved context',weights)
print('Conditional on pinned choose, complete archived selection, same cue times and local split model. No original MAFD or actual new split inferred.')
