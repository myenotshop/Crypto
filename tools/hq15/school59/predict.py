"""Collect first prefix predictions. No dates, later bars, labels or IDs to the student."""
from pathlib import Path
import sys,json
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/'school57'),str(here.parent/'school54')]
from draw import draw
from daily import read_daily
from discover import stepper
from school import history

def predict(seq):
    r=read_daily(seq,[86400*i for i in range(len(seq))])
    hi,lo=([p[2] for p in r['points'] if p[1]==side][-2:] for side in (1,2))
    tr=history(hi,lo)
    closures=[]
    for idx,side,price,known in r['points']:
        s=1 if side==1 else -1
        first=next((i for i in range(idx,len(seq)) if s*(seq[i][3]-price)>0),None)
        if first is not None and first+2<len(seq) and all(s*(x[3]-price)>0 for x in seq[first:first+3]):
            closures.append([idx,'H' if s==1 else 'L',first+3])
    return dict(H=[p[0] for p in r['points'] if p[1]==1],L=[p[0] for p in r['points'] if p[1]==2],
        trend=tr,triple=closures,filtered=list(stepper(seq)),structural='unverified')
def run(seq):
    steps=[predict(seq[:i]) for i in range(1,len(seq)+1)]
    for t,row in enumerate(steps,1):
        for side in 'HL':assert row[side]==[x for x in steps[-1][side] if x<t]
        assert row['triple']==[x for x in steps[-1]['triple'] if x[2]<=t]
    return steps
if __name__=='__main__':
    print(json.dumps({k:run(seq) for k,s,d,seq in draw(sys.argv[1])},sort_keys=True))
