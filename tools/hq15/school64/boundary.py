"""Study-only input boundary. Delta of two closes is not structural direction."""
from decimal import Decimal
import json,sys
def inspect(rows):
    if len(rows)<2:raise ValueError('too short')
    bars=[]
    for r in rows:
        if len(r)!=5 or type(r[0])!=int or r[0]%900:raise ValueError('timestamp')
        if bars and r[0]!=bars[-1][0]+900:raise ValueError('gap')
        o,h,l,c=[Decimal(str(p)) for p in r[1:]]
        if not 0<l<=min(o,c)<=max(o,c)<=h:raise ValueError('invalid bar')
        bars.append((r[0],o,h,l,c))
    start,last=bars[0][-1],bars[-1][-1]
    return {'close_time':bars[-1][0]+900,'change':int(last>start)-int(last<start),
            'phase':None,'cycle':None,'trend':None,
            'missing':['phase_evidence','actor_action','purpose','causal_link']}
if __name__=='__main__':
    for line in sys.stdin:print(json.dumps(inspect(json.loads(line)),separators=(',',':')))
