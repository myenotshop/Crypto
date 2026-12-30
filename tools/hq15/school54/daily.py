"""Isolated L1 practice on final 1D OHLC bars. No trading action or probability output."""
from pathlib import Path
import sys,json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from joined import points
from school import history,valid,mem

def read_daily(seq,dates,skip=0):
    if not seq or len(seq)!=len(dates) or any(type(t)!=int or t%86400 for t in dates) or any(
          b-a!=86400 for a,b in zip(dates,dates[1:])):return dict(status='invalid_time')
    if not all(map(valid,seq)):return dict(status='bad_price')
    pivots=[]
    prev=None
    gaps=[]
    for j,row in enumerate(seq):
        if j and row[0]!=seq[j-1][3]:gaps.append(j+1)
        if j<2:continue
        p=seq[j-1]
        for k,sign in [(1,1),(2,-1)]:
            if sign*p[k]>max(sign*seq[j-2][k],sign*row[k]):
                pivots.append([j,k,p[k],j+1])
        if prev is not None:continue
        if len(pivots)<4:continue
        recent=pivots[-4:]
        if len(set(z[0] for z in recent))!=4:continue
        form=[z[1] for z in recent]
        if form not in ([1,2,1,2],[2,1,2,1]):continue
        h,l=([z[2] for z in recent if z[1]==k] for k in (1,2))
        trend=history(h,l)
        if trend=='UNKNOWN' or (trend=='UP')!=(form[0]==1):continue
        if recent[-1][3]!=j+1 or recent[0][0]<=skip:continue
        s=1 if trend=='UP' else -1
        line,idx=recent[2][2],recent[2][0]
        if any(s*(r[3]-line)>=0 for r in seq[idx:j]):continue
        prev=(s,idx,line,trend)
    # Rebuild the first qualifying episode at its original observation time.
    if prev is None:return dict(status='local_only',points=pivots,gaps=gaps)
    s,idx,line,trend=prev
    result=dict(points=pivots,gaps=gaps,trend=trend,line=line,anchor=idx,origin=recent[0][0],status='waiting',
                credit=False,trade=False)
    a,b=(1,2) if s==1 else (2,1)
    counter=[];outside=[];need=mem['counter'][0]
    for i in range(idx,len(seq)):
        o,h,l,c=seq[i]
        before=seq[i-1][3]
        if (before!=o and min(o,before)<=line<=max(o,before)):
            return dict(result,status='gap_across_level')
        if o==c or o==line or c==line:return dict(result,status='boundary')
        if s*(c-line)>0:
            if len(counter)<need:return dict(result,status='too_few_counterbars')
            outside.append(i+1)
            if len(outside)==mem['hypothesis'][1]:
                start=outside[0]-1
                vals=[s*r[b] for r in seq[idx:start]]
                edge=min(vals)
                if vals.count(edge)!=1 or any(s*r[b]<=edge for r in seq[start:i+1]):
                    return dict(result,status='ambiguous_edge')
                pos=idx+1+vals.index(edge)
                if not any(z[0]==pos and z[1]==b and z[3]<=i+1 for z in pivots):
                    return dict(result,status='no_confirmed_pivot')
                return dict(result,status='practice_candidate',edge=s*edge,point=pos,known=i+1,
                       closes=outside,counter=counter,role='HL' if s==1 else 'LH')
        elif outside:return dict(result,status='return')
        elif s*(seq[i][a]-line)>0:
            result.setdefault('wicks',[]).append(i+1)
        elif s*(c-o)<0 and len(counter)<need:
            if counter and s*(c-seq[counter[-1]-1][3])>=0:return dict(result,status='irregular')
            counter.append(i+1)
    return dict(result,counter=counter,closes=outside)

def scan(seq,dates):
    first=read_daily(seq,dates)
    current=first
    tracks=[]
    while 'origin' in current:
        tracks.append({k:v for k,v in current.items() if k not in ('points','gaps')})
        current=read_daily(seq,dates,current['origin'])
    # Keep failures and waits, deduplicate the same break reached from adjacent turns.
    seen=set()
    hits=[]
    for x in tracks:
        if x['status']=='practice_candidate':
            key=x['anchor'],x['known'],x['point'],x['role']
            if key not in seen:hits.append(x)
            seen.add(key)
    return dict(first=first,tracks=tracks,hits=hits)
