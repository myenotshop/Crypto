"""Local-turn practice, separate from the stricter three-counterbar reading."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sequence import unmarked,points,after,mem
from school import price,local as local_rule

def local_series(rows,t):
    result=unmarked(rows,t)
    if not result or not result.get('events'):return result
    data,_=points.AI.validate(points.AI.cut(rows,t,t),t,t)
    bars=[[r[k] for k in 'ohlc'] for r in data]
    s=1 if result['trend']=='UP' else -1
    leading,counter=(1,2) if s==1 else (2,1)
    audit=[]
    result['transfers']=audit
    start=result['events'][0][1]
    result['basis']='local_pivots_only'
    while start<len(bars):
        # Stop the old leg at its first break, ambiguous return, or continuation.
        limit=len(bars)
        if result['events'][-1][0]=='BOS':limit=result['events'][-1][1]-1
        best=start-1
        outside=[]
        anchor=None
        next_step=None
        for j in range(start,limit):
            o,h,l,c=bars[j]
            old=result['bos_line']
            if s*(c-old)<=0 or s*(o-old)<=0 or o==c:break
            if s*(bars[j][leading]-bars[best][leading])==0:break
            if anchor is None:
                if s*(bars[j][leading]-bars[best][leading])>0:
                    best=j
                    continue
                # Require a confirmed opposite pivot before a renewed breakout.
                if j-best<3:continue
                q=j-1
                if not all(s*(bars[k][counter]-bars[q][counter])>0 for k in [q-1,j]):continue
                anchor=q
            line=bars[best][leading]
            if s*(c-line)>0:
                outside.append(j)
                if len(outside)==mem['hypothesis'][1]:
                    cut=outside[0]
                    edge=min(s*r[counter] for r in bars[best+1:cut])*s
                    ids=[k for k in range(best+1,cut) if bars[k][counter]==edge]
                    if len(ids)!=1 or any(s*(b[counter]-edge)<=0 for b in bars[cut:j+1]):break
                    if s*(edge-old)<=0:break
                    strict=counter_check(result['trend'],bars[best+1:cut])['compatible']
                    next_step=(j+1,edge,ids[0]+1)
                    audit.append(dict(extreme=best+1,price=line,point=ids[0]+1,level=edge,known=j+1,
                            counter_reading='compatible' if strict else 'not_established'))
                    break
            elif outside or c==line or s*(bars[j][leading]-line)>0:break
        if next_step is None:break
        end,edge,point=next_step
        prior=[e for e in result['events'] if e[1]<end]
        result['events']=prior+[['CONF',end]]
        result=after(result,bars,result['trend'],end,edge,point)
        start=end
    return result

def counter_check(trend,part):
    s=1 if trend=='UP' else -1
    against=[b for b in part if s*(b[3]-b[0])<0]
    n=mem['counter'][0]
    stepped=all(s*(x[3]-y[3])>0 for x,y in zip(against,against[1:n]))
    return dict(counterbars=len(against),needed=n,compatible=len(against)>=n and stepped)

def series(rows,t):
    local=local_series(rows,t)
    if not local or not local.get('events'):return local
    seq,_=points.AI.validate(points.AI.cut(rows,t,t),t,t)
    bars=[[r[k] for k in 'ohlc'] for r in seq]
    pivots=points.read(dict(rows=rows,t=t),price,local_rule)
    extreme=pivots[2][0]
    side=1 if local['trend']=='UP' else -1
    line=pivots[2][2]
    end=local['events'][0][1]
    first=next(j for j in range(extreme,end) if side*(bars[j][3]-line)>0)
    rule=counter_check(local['trend'],bars[extreme:first])
    local['first_pullback']=rule
    local['requires_review']=not rule['compatible'] or any(
        x['counter_reading']!='compatible' for x in local['transfers'])
    local['author_rule']=None
    local['credit']=False
    return local

if __name__=='__main__':
    for line in sys.stdin:print(json.dumps(series(**json.loads(line)),sort_keys=True))
