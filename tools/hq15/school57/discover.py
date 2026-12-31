"""L1 mechanical candidate discovery without imposing a four-pivot start.
Direction and structural role remain unknown. All day numbers are one-based."""
from collections import Counter

def stepper(seq):
    pending=[]
    for j,bar in enumerate(seq):
        i=j+1
        if i>=3:
            prior,mid=seq[j-2:j]
            for s,k,b in [(1,1,2),(-1,2,1)]:
                if s*mid[k]>max(s*prior[k],s*bar[k]):
                    pending.append(dict(sign=s,ref=mid[k],idx=j,k=k,b=b,against=[],closes=0,edge=None))
        keep=[]
        for ep in pending:
            s=ep['sign'];u=ep['ref'];o,h,l,c=bar
            last=seq[j-1][3]
            if o==c or u in (o,c) or (o!=last and min(last,o)<=u<=max(last,o)):continue
            px=s*bar[ep['b']]
            if s*(c-u)>0:
                if len(ep['against'])<3 or ep['equal'] or ep['point']==ep['idx']+1:continue
                if px<=ep['edge']:continue
                ep['closes']+=1
                if ep['closes']==3:
                    yield (ep['idx'],ep['point'],i,'up' if s==1 else 'down')
                    continue
            elif ep['closes']:continue
            else:
                if ep['edge'] is None or px<ep['edge']:
                    ep.update(edge=px,point=i,equal=False)
                elif px==ep['edge']:ep['equal']=True
                if s*(bar[ep['k']]-u)<=0 and s*(c-o)<0 and len(ep['against'])<3:
                    if ep['against'] and s*(c-ep['against'][-1])>=0:continue
                    ep['against'].append(c)
            keep.append(ep)
        pending=keep

def backward(seq):
    """Start at every possible ending, intersect levels and verify each premise backwards."""
    for end in range(6,len(seq)):
        for sign,k,opp in [(1,1,2),(-1,2,1)]:
            # Convert ranges to an increasing coordinate along the proposed break.
            floor=sign*seq[end-3][3]
            ceil=min(sign*b[3] for b in seq[end-2:end+1])
            if ceil<=floor:continue
            maximum=max(sign*b[3] for b in seq[end-5:end-2])
            for p in range(end-6,0,-1):
                maximum=max(maximum,sign*seq[p+1][3])
                level=sign*seq[p][k]
                if not maximum<level<ceil:continue
                if sign*seq[p-1][k]>=level or sign*seq[p+1][k]>=level:continue
                block=seq[p+1:end+1]
                if any(o==c or sign*o==level or sign*c==level for o,h,l,c in block):continue
                if any((sign*left[3]-level)*(sign*right[0]-level)<=0 and left[3]!=right[0]
                       for left,right in zip(seq[p:end],block)):continue
                away=[sign*b[3] for b in block[:-3] if sign*b[k]<=level and sign*b[3]<sign*b[0]]
                if len(away)<3 or not away[0]>away[1]>away[2]:continue
                extremes=[sign*b[opp] for b in block]
                val=min(extremes)
                at=extremes.index(val)
                if at<1 or at>=len(block)-3 or extremes.count(val)!=1:continue
                yield p+1,p+at+2,end+1,'up' if sign==1 else 'down'

def negatives(seq):
    """One outcome per completed local candidate. Scalar reasons are not author labels."""
    out=Counter()
    for p in range(1,len(seq)-1):
        for s,k in [(1,1),(-1,2)]:
            u=s*seq[p][k]
            if u<=max(s*seq[p-1][k],s*seq[p+1][k]):continue
            first=next((i for i in range(p+1,len(seq)) if s*seq[i][3]>u),None)
            if first is None:out['not_closed_outside']+=1
            elif first+2>=len(seq):out['right_censored']+=1
            elif min(s*b[3] for b in seq[first+1:first+3])<=u:out['not_three_clear']+=1
            else:out['three_closes_to_inspect']+=1
    return dict(out)
