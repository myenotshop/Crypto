"""A single current CONF, next BOS, then a provisional opposite line. No order actions."""
from pathlib import Path
import sys,json
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))
from school import trace,mem,valid,history,raw,points,depth

def follow(highs,lows,bars):
    out={'events':[],'bos_line':None,'trade':False,'reason':'wait'}
    # Resolve first event on its own prefix, never from later bars.
    for i in range(1,len(bars)+1):
        first=trace(highs,lows,bars[:i])
        if first['state']=='abstain':
            return dict(out,reason=first['reason'])
        if first['event']:break
    else:return out
    out['events'].append([first['event'],i])
    if first['event']=='BOS':
        return dict(out,bos_line=first['provisional_reverse_BOS'],reason='provisional_only')
    if 'new_BOS' not in first:return dict(out,reason='no_safe_anchor')
    return after(out,bars,first['trend'],i,first['new_BOS'],first['point'])

def after(out,bars,trend,i,level,point):
    out.update(bos_line=level,point=point,known=i,reason='watch_break',bodies=0)
    s=1 if trend=='UP' else -1
    for j in range(i,len(bars)):
        if not valid(bars[j]):return dict(out,reason='invalid')
        o,h,l,c=bars[j]
        if o!=bars[j-1][3]:return dict(out,reason='gap')
        if o==c or level in (o,c):return dict(out,reason='tie')
        if s*(c-level)<0:
            out['bodies']+=1
        elif out['bodies']:
            return dict(out,reason='unresolved_return')
        if out['bodies']==mem['hypothesis'][1]:
            out['events'].append(['BOS',j+1])
            return dict(out,reason='new_pivot_required')
    return out

def unmarked(rows,t):
    if type(t)!=int or t<1 or type(rows)!=list:return dict(reason='invalid',trade=False)
    seq,faults=points.AI.validate(points.AI.cut(rows,t,t),t,t)
    if faults or any(b['received']!=b['end'] for b in seq):
        return dict(reason='incomplete',trade=False)
    candles=[[r[k] for k in 'ohlc'] for r in seq]
    if any(a[3]!=b[0] for a,b in zip(candles,candles[1:])):
        return dict(reason='gap',trade=False)
    # Pin the first confirmation. Later breaches must not erase it.
    for i in range(1,t+1):
        first=raw(seq[:i],i)
        if first and first.get('role'):
            if first['known']!=i:return dict(reason='unstable',trade=False)
            break
    else:return first
    return after(dict(events=[['CONF',i]],trade=False,role=first['role'],trend=first['trend']),
                 candles,first['trend'],i,first['level'],first['point'])

def aggregate(rows,t,width):
    """Aligned from slot 1. Only complete, final, contiguous units."""
    if type(width)!=int or width<1 or type(t)!=int or t<1:return None
    seq,issues=points.AI.validate(points.AI.cut(rows,t,t),t,t)
    if issues:return None
    out=[]
    for j in range(width,len(seq)+1,width):
        group=seq[j-width:j]
        out.append(dict(end=j,known=max(b['received'] for b in group),
                   bar=[group[0]['o'],max(b['h'] for b in group),min(b['l'] for b in group),group[-1]['c']]))
    return out
if __name__=='__main__':
    for line in sys.stdin:
        x=json.loads(line)
        print(json.dumps(unmarked(**x) if type(x)==dict else follow(*x),sort_keys=True))
