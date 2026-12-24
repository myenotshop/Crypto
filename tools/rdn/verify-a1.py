"""Recompute price paths from raw archives and score A1 vs delayed A2 proxies, offline."""
import hashlib, math, csv, io, json, sys, zipfile, statistics
from pathlib import Path
from decimal import Decimal as D
if not __debug__:raise RuntimeError("assertions required")
src,out=map(Path,sys.argv[1:3])
symbols='BTC ETH SOL XRP DOGE LINK BNB SUI'.split()
files={}; samples=[]; skipped=missing=0
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for sym in symbols:
    p=src/(sym+'USDT-1m-2025-10.zip')
    sha=digest(p)
    assert sha==Path(str(p)+'.CHECKSUM').read_text().split()[0]
    with zipfile.ZipFile(p) as z:
        assert z.namelist()==[p.stem+'.csv']
        frame=[]
        for i,row in enumerate(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0])))):
            assert int(row['open_time'])==1759276800000+60000*i and int(row['close_time'])==1759276859999+60000*i
            vals=[D(row[c])*1000000 for c in ['open','high','low','close']]
            assert all(v>0 and v==int(v) for v in vals)
            o,h,l,c=map(int,vals);assert h>=max(o,c) and l<=min(o,c)
            frame.append((o,h,l,D(row['volume'])>0 and int(row['count'])>0))
    assert len(frame)==44640
    path=out/(sym+'.csv')
    files[sym]=dict(zip=p.name,sha256=sha,csv=digest(path))
    with path.open() as f:
        reader=csv.reader(f)
        assert next(reader)==['hour','side','q','first','retry','owner5','owner15','mae2','mae5','mae15']
        for j,line in enumerate(reader):
            h,side,q,*observed=map(int,line)
            assert (h,side)==(j//2,1 if j%2==0 else -1)
            w=frame[h*60:h*60+17]
            op=[r[0] for r in w]
            extreme=lambda r:r[2] if side==1 else r[1]
            stop=op[0]-side*((op[0]+50)//100)
            if not all(r[3] for r in w):assert q==0 and not observed;missing+=1;continue
            if min(extreme(w[0])*side,op[1]*side)<=stop*side:assert q==-1 and not observed;skipped+=1;continue
            assert q==60-10*(h%2)
            marks=[op[k] for k in (2,3,6,16)]
            risk=[]
            for k in [3,6,16]:
                worst=min([op[k]*side]+[extreme(r)*side for r in w[2:k]])
                risk.append(side*op[2]-worst)
            assert observed==marks+risk,(sym,h,side)
            samples.append((sym,h,side,q,*observed))
        assert j==1487
def quantile(xs,p):
    return round(sorted(xs)[math.ceil(len(xs)*p)-1],4)
def score(rows):
    res={'n':len(rows)}
    for k,d in enumerate([2,5,15]):
        # All bps relative to the opening price at the first failure.
        risk=[r[8+k]*10000/r[4] for r in rows]
        a={'adverse100bp':sum(r[8+k]*100>=r[4] for r in rows),
           'mae95bp':quantile(risk,.95),'mae99bp':quantile(risk,.99),'maxAdverseBp':round(max(risk),4)}
        if k:
            # Positive if the earlier mark is more favorable to the residual.
            delta=[r[2]*(r[5]-r[5+k])*10000/r[4] for r in rows]
            a.update(retryBetter=sum(x>0 for x in delta),waitBetter=sum(x<0 for x in delta),
                tie=sum(x==0 for x in delta),medianEdgeBp=round(statistics.median(delta),4),
                meanEdgeBp=round(statistics.mean(delta),4),p05EdgeBp=quantile(delta,.05),p95EdgeBp=quantile(delta,.95),
                meanEdgeAfterExtraCostBp={str(c):round(statistics.mean(delta)-c,4) for c in (5,20)},
                additional100bp=sum(r[8]*100<r[4]<=r[8+k]*100 for r in rows))
        res[str(d)]=a
    return res
assert len(samples)+skipped+missing==len(symbols)*31*24*2
print(json.dumps(dict(archives=files,month='2025-10 UTC',bars=len(symbols)*44640,
    scheduled=len(symbols)*31*48,priorStop=skipped,missing=missing,priceMismatches=0,
    scenarios=len(samples)*2,all=score(samples),original6=score([r for r in samples if r[0] in symbols[:6]]),
    added2=score([r for r in samples if r[0] in symbols[6:]]),
    excludingOct10=score([r for r in samples if r[1]//24!=9]),
    bySide={str(s):score([r for r in samples if r[2]==s]) for s in (1,-1)},
    bySymbol={s:score([r for r in samples if r[0]==s]) for s in symbols},
    notes=['Identical price paths for partial cancellation and rejection, counted once for market statistics.',
      'All fills, failures, reaction times, venue records and latency are hypothetical.',
      'Price deltas before costs. Extra 5/20 bps cost scenarios are sensitivity assumptions, not observations.',
      'Conditional on complete execution. No response leaves position unknown and retry unavailable.']),indent=2))
