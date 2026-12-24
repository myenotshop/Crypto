"""Python cross-check of the price windows and delayed residual stress, no network."""
import json, csv, hashlib, sys, zipfile, io, math
from datetime import datetime, timezone
from pathlib import Path
from decimal import Decimal as D, ROUND_FLOOR
if not __debug__: raise RuntimeError("run without -O")
src,folder=map(Path,sys.argv[1:3])
out=json.loads((folder/'summary.json').read_text())
assert set(out['files'])=={sym+'USDT' for sym in ('BTC','ETH','SOL','XRP','DOGE','LINK')}
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def near(n):return int((n+D('0.5')).to_integral_value(rounding=ROUND_FLOOR))
def bp(n,p):return D(near(n*1000000/p))/100
def totals(rows):
    valid=[r for r in rows if r[2]>0]
    stats=dict(scheduled=len(rows),priorStop=sum(r[2]<0 for r in rows),
               missing=sum(r[2]==0 for r in rows),eligible=len(valid))
    for j,d in enumerate([1,5,15]):
        delta=sorted(r[3+3*j] for r in valid)
        risk=sorted(r[4+3*j] for r in valid)
        stats[str(d)]=dict(stopTouched=sum(int(r[5+3*j]) for r in valid),worse=sum(x<0 for x in delta),
            worstBp=float(delta[0]),medianBp=float(delta[(len(delta)-1)//2]),
            p95AdverseBp=float(risk[math.ceil(len(risk)*.95)-1]),maxAdverseBp=float(risk[-1]))
    return stats
all_rows=[]
all_paths=[]
for symbol,file in out['files'].items():
    path=src/file['name']
    assert digest(path)==file['sha256']==Path(str(path)+'.CHECKSUM').read_text().split()[0]
    result=folder/(symbol+'.csv')
    assert digest(result)==file['csvSha256']
    with zipfile.ZipFile(path) as z:
        assert z.namelist()==[path.stem+'.csv']
        bars={}
        for i,r in enumerate(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0])))):
            t=int(r['open_time'])
            assert t==1759276800000+60000*i and int(r['close_time'])==t+59999
            bars[t]=tuple(D(r[k]) for k in ('open','high','low','volume','count'))
    assert len(bars)==44640==file['bars']
    rows=[]
    with result.open() as f:
        for i,record in enumerate(csv.reader(f)):
            h,s,q=map(int,record[:3])
            assert (h,s)==(i//2,1 if i%2==0 else -1)
            t0=1759276800000+h*3600000
            b=[bars[t0+j*60000] for j in range(17)]
            p=b[0][0];v=b[1][0]
            stop=p-s*D(near(p*10000))/1000000
            def adverse(m): return m[2] if s==1 else m[1]
            want=0 if any(min(m[3:])<=0 for m in b) else -1 if min((adverse(b[0])-stop)*s,(v-stop)*s)<=0 else 60-10*(h%2)
            assert q==want
            expected=[h,s,q]
            if q>0:
                for d in (1,5,15):
                    end=b[d+1][0]
                    worst=min([s*adverse(m) for m in b[1:1+d]]+[s*end])
                    expected.extend([bp(s*(end-v),v),bp(s*v-worst,v),int(worst<=s*stop)])
                all_paths.append((symbol,h,s,q,b,stop,expected))
            assert expected==list(map(D,record)),(symbol,record,expected)
            rows.append(expected)
    assert len(rows)==1488 and totals(rows)==out['bySymbol'][symbol]
    all_rows.extend(rows)
assert totals(all_rows)==out['total']
for side,k in [(1,'long'),(-1,'short')]:
    assert totals([r for r in all_rows if r[1]==side])==out['bySide'][k]
assert len(all_paths)*3==out['fillBranches']
# Separate sensitivity study. At +1 min the simulated emergency exit fills
# half, and cancellation of the remainder is confirmed. No additional order.
# If manual intervention is delayed until +5/+15, measure the adverse price
# movement on just the remaining quantity. Compare to a hypothetical +2 mark.
sensitivity={}
# Exploratory sensitivity, selected after noticing the largest move on Oct 10.
other_days=[r for r in all_rows if r[0]//24!=9]
recovered={d:sum(r[2]>0 and r[k]==1 and r[k-2]>0 for r in all_rows) for d,k in [(1,5),(5,8),(15,11)]}
partial={sym:[] for sym in out['files']}
for sym,h,s,q,b,stop,expected in all_paths:
    partial[sym].append([h,s,q//2])
for d in [2,5,15]:
    paths=[];exact=0;indexes={sym:0 for sym in partial}
    for sym,h,s,q,b,stop,expected in all_paths:
        ref=b[2][0]
        worst=min([s*(m[2] if s==1 else m[1]) for m in b[2:d+1]]+[s*b[d+1][0]])
        exact+=int((s*ref-worst)*100>=ref)
        partial[sym][indexes[sym]].extend([bp(s*ref-worst,ref),bp((b[d+1][0]-ref)*s,ref)])
        indexes[sym]+=1
        paths.append((bp(s*ref-worst,ref),bp((b[d+1][0]-ref)*s,ref),sym,h,s,q//2))
    risk=sorted(x[0] for x in paths)
    mx,delta,sym,h,s,remaining=max(paths)
    sensitivity[d]=dict(count=len(risk),adverseAtLeast100bp=exact,
        p95AdverseBp=float(risk[math.ceil(.95*len(risk))-1]),maxAdverseBp=float(mx),
        worstPath=dict(symbol=sym,direction=s,remaining=remaining,
            hourUTC=datetime.fromtimestamp(1759276800+3600*h,timezone.utc).isoformat()),
        closeWorse=sum(x[1]<0 for x in paths))
for sym,rows in partial.items():
    with (folder/(sym+'-partial.csv')).open('w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['hourIndexUTC','side','remaining','adverseBp2','signedBp2','adverseBp5','signedBp5','adverseBp15','signedBp15'])
        writer.writerows(rows)
print(json.dumps(dict(excludingOct10=totals(other_days),touchedThenImprovedVsFault=recovered,sourceRows=len(all_rows),windows=len(all_rows)//2,eligible=len(all_paths),
    priceBranchChecks=3*len(all_paths),mismatches=0,checked=['zip','csv','time','preexisting stop','all per-side price columns','all group statistics'],
    partialScenario='half remaining after confirmed cancellation at +1 min; reference +1 open; horizons since fault, in minutes; hypothetical only',
    partialStress=sensitivity),indent=2))
