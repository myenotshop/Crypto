"""Educational L1 copy. No key, labels, episode IDs, order interface or future input."""
from pathlib import Path
from fractions import Fraction
import json,sys,hashlib
ROOT=Path(__file__).resolve().parent
mem=json.loads((ROOT/'memory.json').read_bytes())
for path,version in mem['dependencies'].items():
    if hashlib.sha256((ROOT.parent/path).read_bytes()).hexdigest()!=version:raise ValueError(path)
sys.path.insert(0,str(ROOT.parents[1]))
from hq15.training35 import local_points as points
from hq15.training34 import structure
def rule(name):
    return json.loads((ROOT.parent/name/'practice_copy/memory.json').read_bytes())['rule']
price,local=rule('training34'),rule('training35')
def valid(b):
    return (type(b)==list and len(b)==4 and all(type(x)==int for x in b)
        and 0<b[2]<=min(b[0],b[3])<=max(b[0],b[3])<=b[1])

def history(highs,lows):
    if any(type(a)!=list or len(a)!=2 or not all(type(x)==int and x>0 for x in a) for a in [highs,lows]):
        return 'UNKNOWN'
    if any(h<=l for h,l in zip(highs,lows)):return 'UNKNOWN'
    return structure.trend(highs,lows,price)

def lesson(highs,lows,bars,*,prior=False):
    trend=history(highs,lows)
    out=dict(trend=trend,event=None,at=None,first_close=None,count=0,side=None,
             candidate=None,reason='inside',state='wait',return_after=None,trade=False)
    def defer(why):
        return dict(out,state='abstain',reason=why)
    if trend=='UNKNOWN':return defer('unknown_direction')
    if type(bars)!=list or not bars:return defer('no_data')
    high,low=highs[-1],lows[-1]
    if prior:
        if trend=='UP':low=lows[0]
        else:high=highs[0]
    if not valid(bars[0]) or not low<bars[0][0]<high:return defer('bad_start')
    sign=1 if trend=='UP' else -1
    out.update(CONF=high if sign==1 else low,BOS=low if sign==1 else high)
    units,threshold,reset=mem['hypothesis']
    side=0
    uncertain=None
    for i,b in enumerate(bars,1):
        if not valid(b):return defer('invalid')
        o,h,l,c=b
        if i>1 and o!=bars[i-2][3]:return defer('gap')
        if out['event']:
            if side*(c-level)<0 and not out['return_after']:out['return_after']=i
            continue
        if h>high and l<low:return defer('overlap')
        if o==c or c in (low,high) or o in (low,high):return defer('tie')
        hit=1 if max(o,c)>high else -1 if min(o,c)<low else 0
        if not hit:
            if side:
                uncertain='pause_duration'
                if reset:out['count']=0
            elif h>high or l<low:out['reason']='wick'
            elif h==high or l==low:out['reason']='touch'
            continue
        if side and hit!=side:return defer('opposite_side')
        side=hit
        level=high if side==1 else low
        out['side']='above' if side==1 else 'below'
        tag='R' if side*(c-level)<0 else 'X' if side*(o-level)<0 else 'B'
        if tag=='R':uncertain='unresolved_return'
        if tag!='R' and out['first_close'] is None:out['first_close']=i
        if tag in units:out['count']+=1
        out['reason']='insufficient_bodies'
        if out['count']>=threshold:
            out['candidate']='CONF' if side==sign else 'BOS'
            if uncertain:return defer(uncertain)
            out.update(event=out['candidate'],at=i,state='observed',reason='three_clear')
    if uncertain:return defer(uncertain)
    return out

def correction(trend,bars):
    """First strict counter-move example only. Track the extreme of the full segment."""
    if trend not in ('UP','DOWN') or not bars or not all(map(valid,bars)):return None
    s=1 if trend=='UP' else -1
    n,reset,orientation=mem['counter']
    chosen=[]
    for i,(o,h,l,c) in enumerate(bars,1):
        if (s*(c-o)<0)==(orientation=='against'):
            if chosen and s*(c-bars[chosen[-1]-1][3])>=0:return None
            chosen.append(i)
            if len(chosen)==n:
                field=1 if s==1 else 2
                peak=max(s*b[field] for b in bars[:i])
                ids=[k for k,b in enumerate(bars[:i],1) if s*b[field]==peak]
                if len(ids)!=1 or ids[0]>chosen[0]:return None
                return dict(kind='HH_candidate' if s==1 else 'LL_candidate',at=ids[0],
                       price=s*peak,known=i,counter=chosen)
        elif reset:chosen=[]
    return None

def depth(start,peak,edge):
    if start==peak:return None
    return dict(anchors=[start,peak],mid=str(Fraction(start+peak,2)),
                fraction=str(Fraction(peak-edge,peak-start)))

def trace(highs,lows,bars):
    """Track a pullback from the last known extreme. Event and subsequent outcome are separate."""
    out=lesson(highs,lows,bars)
    if not out['event']:return out
    s=1 if out['trend']=='UP' else -1
    if out['event']=='BOS':
        return dict(out,provisional_reverse_BOS=out['CONF'],known=out['at'])
    prefix=bars[:out['first_close']-1]
    if not prefix:return dict(out,role=None)
    k=2 if s==1 else 1
    edge=min(s*b[k] for b in prefix)*s
    ids=[i for i,b in enumerate(prefix,1) if b[k]==edge]
    if (len(ids)!=1 or any(s*(b[k]-edge)<=0 for b in bars[len(prefix):out['at']])
        or any((b[1]>highs[-1] if s==1 else b[2]<lows[-1]) for b in prefix)):
        return dict(out,role=None,role_reason='ambiguous_pullback')
    return dict(out,role='HL' if s==1 else 'LH',point=ids[0],level=edge,
            new_BOS=edge,known=out['at'],depth=depth(out['BOS'],out['CONF'],edge))

def raw(rows,t):
    """Unmarked, final SIM/M1 bars. Require alternating local pivots, no role supplied."""
    if type(rows)!=list or type(t)!=int or t<=0:return None
    piv=points.read(dict(rows=rows,t=t),price,local)
    if piv is None:return None
    base=dict(points=piv,trade=False,trend='UNKNOWN')
    if len(piv)<4:return base
    a=piv[:4]
    if len(set(i[0] for i in a))!=4 or ''.join(i[1] for i in a) not in ('hlhl','lhlh'):return base
    highs,lows=([i[2] for i in a if i[1]==s] for s in 'hl')
    trend=history(highs,lows)
    if trend=='UNKNOWN' or (trend=='UP')!=(a[2][1]=='h'):return base
    seq,_=points.AI.validate(points.AI.cut(rows,t,t),t,t)
    if any(b['received']!=b['end'] for b in seq):return base
    tail=[[b[k] for k in 'ohlc'] for b in seq[a[2][0]:]]
    # Fourth pivot is unconfirmed structure. Retain the previous opposite boundary.
    # Use the first two earlier highs/lows just for trend. A new BOS requires a CONF.
    up=trend=='UP'
    if any(b[2]<=lows[0] if up else b[1]>=highs[0] for b in tail):return base
    state=lesson(highs,lows,tail,prior=True)
    if state['event']!='CONF':return dict(base,trend=trend,reason=state['reason'])
    when=a[2][0]+state['at']
    if when<a[3][3]:return base
    k=2 if up else 1
    bound=state['first_close']-1
    if not bound:return base
    edge=(min if up else max)(b[k] for b in tail[:bound])
    ids=[j for j,b in enumerate(tail[:state['at']]) if b[k]==edge]
    if len(ids)!=1 or ids[0]>=bound or any((b[k]<edge if up else b[k]>edge) for b in tail[bound:state['at']]):return base
    return dict(base,trend=trend,role='HL' if up else 'LH',point=a[2][0]+ids[0]+1,level=edge,
                known=when,trade=False)
if __name__=='__main__':
    for line in sys.stdin:print(json.dumps(lesson(*json.loads(line)),sort_keys=True))
