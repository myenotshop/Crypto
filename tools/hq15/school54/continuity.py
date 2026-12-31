"""Technical replay on contiguous dated candles. Track rival crossings, never infer a trade."""
from pathlib import Path
import sys,json
from datetime import datetime,timezone
sys.path.insert(0,str(Path(__file__).resolve().parent))
from market import load
from daily import scan,read_daily

def day(t):
    return datetime.fromtimestamp(t,timezone.utc).date().isoformat()

def guard(seq,dates):
    if not dates or dates!=[dates[0]+86400*i for i in range(len(seq))] or dates[0]%86400:raise ValueError('timeline')
    out=scan(seq,dates)
    if 'points' not in out['first']:raise ValueError('input')
    piv=out['first']['points']
    audit=[]
    for h in out['hits']:
        i,j,u=h['origin'],h['anchor'],h['known']
        mid=[p for p in piv if i<p[0]<j]
        if len(mid)!=1:raise ValueError('pivot chain')
        bound=mid[0][2]
        side=1 if h['trend']=='UP' else -1
        opposite=[k+1 for k in range(j,u) if side*(seq[k][3]-bound)<0]
        # These are local points, not a proven structural line. Preserve the
        # conflict for review instead of treating every opposite move as a BOS.
        audit.append(dict(start=day(dates[i-1]),known=day(dates[u-1]),
              anchor=day(dates[j-1]),edge=day(dates[h['point']-1]),
              direction=h['trend'],counter_count=len(h['counter']),
              other_side_closes=len(opposite),status='prior_crossing_review' if opposite else 'needs_label',
              score=None,trade=False))
    return audit

def verify(seq,dates):
    expected=guard(seq,dates)
    # Check every candidate onset, earlier cutoff, each monthly boundary
    # and the full series. The timestamps, prior conflicts and roles must persist.
    stops={len(seq),*range(30,len(seq),30)}
    for x in expected:
        idx=next(i for i,t in enumerate(dates) if day(t)==x['known'])
        stops.update([idx,idx+1])
    for n in sorted(stops):
        assert guard(seq[:n],dates[:n])==[x for x in expected if x['known']<=day(dates[n-1])]
    return dict(records=expected,checkpoints=len(stops))

if __name__=='__main__':
    results={}
    for sym in ('BTC','ETH','SOL'):
        data=load(Path(sys.argv[1]),sym)
        t=[1672531200+i*86400 for i in range(len(data))]
        results[sym]=verify(data,t)
    print(json.dumps(results,indent=2))
