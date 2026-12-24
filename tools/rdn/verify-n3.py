"""Offline check of every M1 result using the original zipped decimal data."""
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
        assert next(reader)=='hour,side,q,cancel,p1,p6,mae1,mae6,fast,slow,manual,unknown'.split(',')
        for j,line in enumerate(reader):
            h,side,q,*vals=map(int,line)
            assert (h,side)==(j//2,1 if j%2==0 else -1)
            w=frame[h*60+17:h*60+26]
            op=[r[0] for r in w]
            stop=op[0]-side*((op[0]+50)//100)
            if not all(r[3] for r in w):assert q==0 and not vals;missing+=1;continue
            if side*(op[1]-stop)<=0 or (w[0][2]<=stop if side==1 else w[0][1]>=stop):
                assert q==-1 and not vals;skipped+=1;continue
            assert q==(50 if h%2 else 60)
            def mae(d):
                extremes=[r[2 if side==1 else 1] for r in w[2:2+d]]+[op[2+d],op[2]]
                return max(side*(op[2]-v) for v in extremes)
            n=0 if h%4<2 else q//2
            assert vals==[op[2],op[3],op[8],mae(1),mae(6),q,q,n,n]
            samples.append((sym,h,side,q,*vals))
        assert j==1487
def stats(rows):
    def pct(k):
        vals=sorted(r[k]*10000/r[4] for r in rows)
        return dict(p95bp=round(vals[math.ceil(.95*len(rows))-1],3),p99bp=round(vals[math.ceil(.99*len(rows))-1],3),
                    maxbp=round(vals[-1],3),atLeast1pct=sum(x>=100 for x in vals))
    delta=[r[2]*(r[5]-r[6]) for r in rows]
    return dict(n=len(rows),oneMinute=pct(7),sixMinutes=pct(8),
                additional1pct=sum(r[7]*100<r[4]<=r[8]*100 for r in rows),
                earlierBetter=sum(x>0 for x in delta),laterBetter=sum(x<0 for x in delta),equal=delta.count(0))
n=len(samples)
assert n+skipped+missing==11904
print(json.dumps(dict(month='2025-10 UTC',bars=357120,archives=files,scheduled=11904,
    priorStop=skipped,missing=missing,eligible=n,scenarios=n*4,conditionalFlat=2*n,
    heldManual=n,heldUnknown=n,partialPerHoldClass=sum(r[-1]>0 for r in samples),
    delayedFirstHold=n,duplicateBlocked=n*2,failures=0,
    all=stats(samples),excludingOct10=stats([r for r in samples if r[1]//24!=9]),
    side={str(s):stats([r for r in samples if r[2]==s]) for s in (1,-1)},
    symbol={s:stats([r for r in samples if r[0]==s]) for s in symbols},
    notes=['Conditional price stress, not PnL or evidence of real cancellation frequencies.',
           'Per side and window, not independent observations. Excursion from cancel minute open.',
           'No fees, depth, slippage or observed response time. Manual and unknown stay unresolved.']),indent=2))
