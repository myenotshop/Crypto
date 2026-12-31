"""Which single change of a terminal punctuation bonus can change a boundary? Frozen picks only."""
import runpy,io,contextlib,bisect,sys,collections,functools
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    e=runpy.run_path(str(Path(__file__).with_name('planning.py')))
rows,shots,starts=e['rows'],e['picks'],e['begins']
assert len(starts)==378
times=[round(x['t']*1000) for x in shots]
assert all(a<b for a,b in zip(times,times[1:]))
def slot(t):return max(0,bisect.bisect_right(times,t)-1)
first={}
for x in rows:first.setdefault(slot(x['start_ms']),x['number'])
def weight(j):
    n=first.get(j)
    if not n or n==1:return 0
    a,b=rows[n-2:n]
    if b['start_ms']-a['end_ms']>=900:return 4
    return 2 if a['text'].rstrip().endswith(('.','?','!')) else 0
@functools.lru_cache(None)
def winners(scores):
    result=[]
    for m in range(4096):
        best=0
        winner=48
        for k,s in enumerate(scores):
            v=s+((m>>k)&1)
            if v and v>=best:
                best=v
                winner=k+36
        result.append(winner)
    return result
def evaluate(start,stop):
    if start+48>=len(times) or times[start+47]-times[start]>=180000:
        assert stop-start<=48
        return
    scores=tuple(weight(j) for j in range(start+36,start+48))
    choices=[i for i,x in enumerate(winners(scores)) if x==stop-start]
    assert choices
    for k,value in enumerate(scores):
        if value==4 or start+36+k not in first:continue
        new=scores[:k]+(2-value,)+scores[k+1:]
        ends=sorted({winners(new)[i] for i in choices})
        n=first[start+36+k]-1
        if ends==[stop-start]:status='same'
        elif stop-start in ends:status='variable'
        else:status='different'
        yield n,start,stop-start,k+36,status,ends
weight_cap=e['stats']([dict(r,frame=411613) for r in rows])
assert weight_cap[1]<34000
edits=[item for i,j in zip(starts,starts[1:]+[len(times)]) for item in evaluate(i,j)]
results=[x for x in edits if rows[x[0]-1]["text"].rstrip().endswith((".","?","!"))]
added=[x for x in edits if x not in results]
print("added punctuation",len(added),dict(collections.Counter(x[4] for x in added)))
assert len({x[0] for x in results})==len(results)
total=sum(r['text'].rstrip().endswith(('.','!','?')) for r in rows)
print('terminal punctuation',total,'eligible first-slot bonuses',len(results),'status',dict(collections.Counter(x[4] for x in results)))
print('different',[(n,starts.index(i),d,v) for n,i,d,k,s,v in results if s=='different'])
print('variable',[(n,starts.index(i)) for n,i,d,k,s,v in results if s=='variable'])
stamps=set(times)
print("rounding boundary coincidences",[x["number"] for x in rows if x["start_ms"] in stamps])
print('cue 1934',next(x for x in results if x[0]==1934))
print('Uses fixed ms and independent jump scores conditioned on old boundaries, does not enforce choose.')
assert len(set(n for n,*_ in edits))==len(edits)==529
assert all(first[a+k]==n+1 for n,a,d,k,s,v in edits)
assert len([x for x in edits if x[4]=='variable'])==218
assert len([x for x in edits if x[4]=='different'])==112
print("time-limited candidates",[(j,i,times[i+47]-times[i],starts[j+1]-i) for j,i in enumerate(starts[:-1]) if i+47<len(times) and times[i+47]-times[i]>=179999])
print('old saved length bounds before change',weight_cap,'longest window ms',max(times[min(i+47,len(times)-1)]-times[i] for i in starts))
print('all 2324 single punctuation toggles: different 112, conditional 218, same incl ineligible',2324-330)
assert [(j,i,bisect.bisect_left(times,times[i]+180000)-i) for j,i in enumerate(starts[:-1]) if i+47<len(times) and times[i+47]-times[i]>=180000]==[(61,2708,43)]
assert all(abs(t-times[i]-180000)>1 for i in starts for t in times[i:i+48])
assert starts[62]-starts[61]==43
assert len(times)-starts[-1]<=48
print('one time-limited block, 61, stops at 43; last block cannot take an optional earlier break')
