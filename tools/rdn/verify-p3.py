"""Independent arithmetic from raw Binance USD-M 5m archives. No network."""
import csv,hashlib,io,json,sys,zipfile,math
from decimal import Decimal
from pathlib import Path
if not __debug__:raise RuntimeError('run with assertions')
src,out=map(Path,sys.argv[1:])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads(Path(__file__).with_name('results-n3').joinpath('qa-sources.json').read_text())['m5']
files={}
samples=[]
gaps=[]
for symbol in ['BTCUSDT','ETHUSDT']:
    f=src/(symbol+'-5m-2025-01.zip')
    assert sha(f)==manifest[symbol]['sha256']
    with zipfile.ZipFile(f) as z:
        assert z.namelist()==[f.stem+'.csv']
        raw=list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]))))
    assert len(raw)==8928
    frame=[]
    for i,b in enumerate(raw):
        t=1735689600000+i*300000
        assert int(b['open_time'])==t and int(b['close_time'])==t+299999
        vals=[Decimal(b[k])*1000000 for k in ['open','high','low','close']]
        assert all(v>0 and v==int(v) for v in vals)
        o,h,l,c=map(int,vals)
        assert h>=max(o,c) and l<=min(o,c)
        ok=int(b['count'])>0 and Decimal(b['volume'])>0
        if not ok:gaps.append(dict(symbol=symbol,time=t))
        frame.append((o,h,l,ok))
    p=out/(symbol[:3]+'.csv')
    files[symbol]=dict(source=f.name,sha256=sha(f),result=sha(p))
    with p.open() as stream: rows=list(csv.reader(stream))
    assert len(rows)==1489
    assert rows.pop(0)=='hour,side,price,mark5,mark15,adverse15,n,remaining,pause,takeover,between,late,unknown'.split(',')
    for j,r in enumerate(rows):
        h,side=j//2,(-1 if j%2 else 1)
        assert list(map(int,r[:2]))==[h,side]
        w=frame[12*h+8:12*h+12]
        if not all(x[-1] for x in w):
            assert r[2:]==['gap']
            continue
        o=w[0][0]
        prices=[o,w[3][0]]+[x[2 if side==1 else 1] for x in w[:3]]
        adverse=max((o-v)*side for v in prices)
        n=[1,20,40,59][h%4]
        assert list(map(int,r[2:]))==[o,w[1][0],w[3][0],adverse,n,60-n,60-n,0,0,0,0]
        samples.append((symbol,h,side,o,adverse))
def score(rows):
    bp=sorted(10000*r[4]/r[3] for r in rows)
    return dict(n=len(rows),atLeast100bp=sum(x>=100 for x in bp),
                p95bp=round(bp[math.ceil(.95*len(rows))-1],4),maxbp=round(max(bp),4))
n=len(samples)
print(json.dumps(dict(period='2025-01 UTC :40 to :55',bars=17856,files=files,zeroTradeBars=gaps,
    scheduled=2976,excluded=2976-n,eligible=n,scenarios=n*5,entryHolds=n*5,
    pauseProtectionAllowed=n*4,priorStopsUnaffected=n*5,
    firstSends=n*3,immediateTakeoverHolds=n,betweenHolds=n,lateHolds=n,
    missingCauseHolds=n,retrySends=n,conditionalFlat=n,
    all=score(samples),bySide={str(s):score([r for r in samples if r[2]==s]) for s in [-1,1]},
    bySymbol={s:score([r for r in samples if r[0]==s]) for s in files},
    notes=['Model decisions tested by JS assertions. Python independently checks data, row completeness and sizes.',
           'Both directions on same window, five artificial paths. Exposure per price path if still open, not account PnL.',
           'Prices and excursions scaled by 1e6. Zero sent on retry does not prove a position is closed.']),indent=2))
