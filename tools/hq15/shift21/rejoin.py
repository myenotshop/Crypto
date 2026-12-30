"""Two local end lengths for a changed terminal marker in 1934. Check where the plans rejoin."""
import runpy,io,contextlib,itertools
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    prior=runpy.run_path(str(Path(__file__).with_name('local_choice.py')))
e=prior['e']
a=e['bound']
shots=e['shots']
assert [s['i'] for s in shots[a+45:a+50]]==[347069,347070,347072,347073,347074]
ts={q['i']:round(q['t']*1000) for q in shots}
five=[i for i,t in ts.items() if 5780000-1<=t<=5785000+1]
assert all(5780001<ts[i]<5784999 for i in five if i!=346800) and ts[346800]==5780000
assert all(5784341<ts[i]<5787479 for i in five if i>=347069)
cues=e['rows']
assert [q['number'] for q in cues if q['start_ms']<=5785001 and q['end_ms']>=5779999]==[1933,1934,1935]
isolated=[346864,347052]
cluster=[347069,347070,347072,347073,347074]
local=list(ts)[a-20:a+90]
for i in isolated+cluster:
    assert i in five
    for midpoint in [(r['start_ms']+r['end_ms'])/2 for r in cues]+[5782500]:
        assert min(abs(ts[k]-midpoint) for k in local)<abs(ts[i]-midpoint)-1
for n,i in enumerate(isolated,1933):
    assert i-1 not in ts and i+1 not in ts
    assert cues[n-1]['start_ms']+1<ts[i]<cues[n-1]['end_ms']-1
assert all(k not in ts for k in (347068,347071,347075))
# A strong 5s peak must select its predecessor. Both isolated picks must be
# their cue maxima and cannot be the strong peak. Therefore the peak lies
# in the third cue. Test the two adjacent runs with a relaxed local automaton.
peak_candidates=[i for i in five if i-1 in ts and ts[i]>=5784339]
assert peak_candidates==[347070,347073,347074]
print('Strong 5s peak candidates',peak_candidates)
# q=0 quiet below .01, q=1 nonquiet below 2.5, q=2 strong.
# Third cue peak can also fall later. If in the selected cluster it is
# the same as the five-second maximum, since choose breaks ties to the left.
target={i-347000 for i in cluster}
def accepts(q,peak):
    if q[peak]!=2:return False
    picks={peak-1,peak}
    for i in range(69,76):
        if q[i]==2 and q[i-1]<2:picks.update([i-1,i])
    if not picks<=target:return False
    # Superset of pulse possibilities. Ignore time span and depth ratios.
    # A companion outside 68..75 may exist. A companion inside the interval
    # must also have a selected preceding frame, or else the pair is impossible.
    # The last nonquiet frame up to 68 cannot be a companion: 52 must
    # be a cue peak >= .15, and neither its predecessor nor any 53..68 is picked.
    active=[i for i in range(68,76) if q[i]]
    for i,j in zip([None]+active,active+[None]):
        if i is None:
            continue
        elif j is None:
            if i in target and i-1 in target and not q[i-1]:picks.update((i-1,i))
        elif {i-1,i,j-1,j}<=target and not q[i-1] and not q[j+1]:
            picks.update((i-1,i,j-1,j))
    return picks==target
cases=set()
for seq in itertools.product(range(3),repeat=8):
    q=dict(enumerate(seq,68))
    for peak in (70,73,74):
        if accepts(q,peak):cases.add((peak,q[70],q[72]))
print('relaxed peak and state at 70,72',sorted(cases))
assert len(cases)==4
assert cases and all(y==2 and z<2 for x,y,z in cases)
# If no strong value in the five seconds, 36..47 all have zero new score.
assert all(shots[a+i]['i'] in five for i in range(36,48))
assert e['winner'](a,0,True)==a+48
assert {e['winner'](a,m,True)-a for m in range(1024,2048)}=={46}
assert e['begins'][331]==a+91
for length in (46,48):
    assert set(e['possibilities'](a+length))=={a+91}
    flags=(e['hot']-{a+44})|({a+46} if length==46 else set())
    s=e['make'](shots,flags)
    before=e['run'](s,cues)
    after=e['run'](s,e['changed']())
    assert e['check'](before)==e['base']
    assert len(after[329]['shots'])==length
    altered=[i for i,(b,c) in enumerate(zip(e['signatures'](before),e['signatures'](after),strict=True)) if b!=c]
    print('length',length,'rejoin offset 91 at part 331; altered signatures',altered)
    assert altered==[329,330,331]
print('Indices start at zero. Rejoin conditioned on historical boundaries. Not a reconstruction of other scores or replies.')
