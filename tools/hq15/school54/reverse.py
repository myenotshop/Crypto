"""First continuation after an observed BOS. Input is prior state and a visible prefix."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'school53'))
from school import valid,mem

def reverse(side,provisional,bars):
    if side not in ('UP','DOWN') or type(provisional)!=int or provisional<=0:
        raise ValueError('invalid preceding state')
    out=dict(extreme=None,line=provisional,point=None,at=None,reason='forming',trade=False)
    s=1 if side=='UP' else -1
    a,b=(1,2) if s==1 else (2,1)
    top=None
    path=[]
    closes=[]
    for i,row in enumerate(bars,1):
        if not valid(row) or (i>1 and row[0]!=bars[i-2][3]):return dict(out,reason='invalid')
        o,h,l,c=row
        if s*(row[b]-provisional)<=0:return dict(out,reason='prior_boundary')
        if o==c:return dict(out,reason='flat')
        value=s*row[a]
        if top is None or (out['extreme'] is None and value>top):
            top,index=value,i
            path=[]
            continue
        if out['extreme'] is None:
            if value==top:return dict(out,reason='tie')
            if s*(c-o)<0:
                if path and s*(c-path[-1])>=0:return dict(out,reason='uncertain_step')
                path.append(c)
                if len(path)==mem['counter'][0]:
                    out.update(extreme=index,known=i,reason='wait_for_confirmation')
            continue
        if s*c==top:return dict(out,reason='tie')
        if s*c>top:
            closes.append(i)
        elif closes:return dict(out,reason='return')
        elif value>top:out['reason']='wick'
        if len(closes)==mem['hypothesis'][1]:
            start=closes[0]-1
            prices=[s*r[b] for r in bars[index:start]]
            best=min(prices)
            if prices.count(best)!=1 or any(s*r[b]<=best for r in bars[start:i]):
                return dict(out,reason='unresolved_anchor')
            return dict(out,point=index+prices.index(best)+1,line=s*best,at=i,reason='confirmed')
    return out

if __name__=='__main__':
    for line in sys.stdin:print(json.dumps(reverse(*json.loads(line))))
