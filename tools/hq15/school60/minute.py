"""Practice only. Continuous UTC minute prefixes. All time labels are close minutes."""
from collections import Counter
from fractions import Fraction as Q
from decimal import Decimal
from statistics import median
from pathlib import Path
import hashlib,json,sys
SCALES=(1,3,5,15)
SYMBOLS=('BTC','ETH','SOL')
START=1797465600
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def price(p):
    if type(p) not in (Decimal,int) or p<=0 or int(p*10**8)!=p*10**8:raise ValueError('price')
    return int(p*10**8)
def load(folder,sym,tf=1):
    v=json.loads((Path(folder)/f'{sym}60{tf}m.json').read_bytes(),parse_float=Decimal)
    if len(v)*tf!=1440:raise ValueError('incomplete')
    ans=[]
    for i,(t,*b) in enumerate(v):
        if type(t)!=int or t!=START+60*i*tf:raise ValueError('time')
        o,h,l,c=map(price,b)
        if not l<=min(o,c)<=max(o,c)<=h:raise ValueError('ohlc')
        ans.append([o,h,l,c])
    return ans
def aggregate(minutes,tf):
    if tf not in SCALES:raise ValueError('tf')
    for i in range(tf,len(minutes)+1,tf):
        group=minutes[i-tf:i]
        yield [group[0][0],max(x[1] for x in group),min(x[2] for x in group),group[-1][-1]]

def events(bars,tf):
    pending=[]
    for j,row in enumerate(bars):
        t=(j+1)*tf
        if j>=2:
            for s,k in [(1,1),(-1,2)]:
                a=bars[j-1][k]
                if s*a>max(s*row[k],s*bars[j-2][k]):
                    pending.append(dict(anchor=j*tf,known=t,side=s,line=a,first=None,path=[]))
        keep=[]
        for p in pending:
            delta=p['side']*(row[3]-p['line'])
            if p['first'] is None and delta>0:p['first']=t
            if p['first'] is not None:p['path'].append(delta)
            if len(p['path'])==3:
                yield dict(p,status='held' if min(p['path'])>0 else 'back',at=t)
            else:keep.append(p)
        pending=keep
    for p in pending:yield dict(p,status='inside' if p['first'] is None else 'short',at=None)

def context(p,minutes,tf,cut):
    # Only finalized higher closes starting with the initial M1 crossing.
    if p['first'] is None or cut<p['first'] or cut>len(minutes):raise ValueError('time')
    start=((p['first']+tf-1)//tf)*tf
    return [int(p['side']*(minutes[t-1][3]-p['line'])>0)
            for t in range(start,min(cut,start+2*tf)+1,tf)]

def measures(rows):
    def med(k):
        return round(float(median(Q(100*k(p),p['line']) for p in rows)),6) if rows else None
    return dict(count=len(rows),times=len({(p['sym'],p['first']) for p in rows}),
        utc=len({p['first'] for p in rows}),first_pct=med(lambda p:p['path'][0]),
        third_pct=med(lambda p:p['path'][2]),move_pp=med(lambda p:p['path'][2]-p['path'][0]))
def stats(rows):
    complete=[p for p in rows if p['at']]
    held=[p for p in complete if p['status']=='held']
    return dict(status=dict(Counter(p['status'] for p in rows)),complete=measures(complete),
                held=measures(held),back=measures([p for p in complete if p['status']=='back']))
def run(folder):
    ledger={n:[] for n in SCALES}
    audit={}
    for s in SYMBOLS:
        data=load(folder,s)
        audit[s]={}
        for n in SCALES:
            bars=list(aggregate(data,n))
            rows=[dict(p,sym=s) for p in events(bars,n)]
            if n==1:
                for p in rows:
                    if p['at']:
                        p['visible']={v:context(p,data,v,p['at']) for v in SCALES[1:]}
                        p['later']={v:context(p,data,v,len(data)) for v in SCALES[1:]}
            audit[s][n]=dict(bars=digest(bars),answers=digest(rows),counts=dict(Counter(p['status'] for p in rows)))
            ledger[n].extend(rows)
    cross={}
    for n in SCALES[1:]:
        pairs=[(p['visible'][n],p['later'][n]) for p in ledger[1] if p['status']=='held']
        cross[n]=dict(m1_held=len(pairs),none_by_m1_third=sum(not x for x,y in pairs),
            first_held_by_m1_third=sum(x==[1] for x,y in pairs),
            three_by_m1_third=sum(x==[1,1,1] for x,y in pairs),
            later_short=sum(len(y)<3 for x,y in pairs),later_three=sum(y==[1,1,1] for x,y in pairs),
            later_back=sum(len(y)==3 and min(y)==0 for x,y in pairs))
    return dict(audit=audit,summary={n:stats(v) for n,v in ledger.items()},cross=cross),ledger
if __name__=='__main__':
    result,ledger=run(sys.argv[1])
    Path(sys.argv[1],'ledger60.json').write_text(json.dumps(ledger,sort_keys=True))
    print(json.dumps(result,indent=2))
