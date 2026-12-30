"""A causal boundary guard for school57. It has no permission to trade or give exam credit."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lesson import evaluate

def verdict(bars,anchor,side,prior,proof,t):
    """Only known structural levels can generate a break. Preserve competing views separately."""
    if not (0<prior<anchor<t<=len(bars)):raise ValueError('time order')
    if proof is None or not prior<proof<=anchor:
        return dict(state='unknown_role',known=None,credit=False,trade=False)
    sign=1 if side=='up' else -1
    level=bars[prior-1][2 if sign==1 else 1]
    first_close=None
    returned=None
    for i in range(anchor+1,t+1):
        current=evaluate(bars,anchor,side,prior,proof,i)
        if first_close is None and sign*(bars[i-1][3]-level)<0:first_close=i
        if returned:
            b=bars[i-1]
            if sign*(b[0]-level)<=0 or sign*(b[3]-level)<=0:
                return dict(state='review',known=i,written_close=first_close,credit=False,trade=False)
            continue
        if current['state']=='review' and current['geometry']=='other_body':
            # A single clean exit plus a return gives two bodies, not three.
            if first_close and i==first_close+1 and sign*(bars[i-1][3]-level)>0:
                returned=i
                continue
        if current['state'] in ('opposite_break','review'):
            return dict(current,written_close=first_close,known=i)
    if returned:return dict(state='no_three_yet',known=returned,written_close=first_close,credit=False,trade=False)
    return dict(current,written_close=first_close,known=t)
