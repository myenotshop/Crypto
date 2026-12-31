"""Rescore saved first decisions from price comparisons and independent bar groupings."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from minute import load,digest,SYMBOLS,SCALES,aggregate,context,events

def oracle(bars,n):
    # Traverse by side and pivot instead of updating a set of live candidates.
    for field,s in [(1,1),(2,-1)]:
        x=[s*b[field] for b in bars]
        cl=[s*b[3] for b in bars]
        for j in range(1,len(x)-1):
            if x[j]<=x[j-1] or x[j]<=x[j+1]:continue
            k=next((z for z in range(j+2,len(x)) if cl[z]>x[j]),len(x))
            path=[y-x[j] for y in cl[k:k+3]]
            state='inside' if not path else 'short' if len(path)<3 else 'back' if any(y<=0 for y in path) else 'held'
            yield (n*(j+1),s,s*x[j],n*(j+2),n*(k+1) if path else None,n*(k+3) if len(path)==3 else None,state,path)
def audit(folder):
    first=json.load(open('first.json'))
    ledger=json.loads(Path(folder,'ledger60.json').read_bytes())
    output={}
    for s in SYMBOLS:
        minutes=load(folder,s)
        output[s]={}
        for n in SCALES:
            group={}
            for t,row in enumerate(minutes):group.setdefault(t//n,[]).append(row)
            bars=[[r[0][0],max(v[1] for v in r),min(v[2] for v in r),r[-1][3]] for r in group.values()]
            proof=first['audit'][s][str(n)]
            assert digest(bars)==proof['bars']
            direct=load(folder,s,n) if n in [5,15] else None
            rows=[r for r in ledger[str(n)] if r['sym']==s]
            # Restore integer timeframes for the original numeric JSON sorting order.
            for row in rows:
                for field in ('visible','later'):
                    if field in row:row[field]={int(k):v for k,v in row[field].items()}
            assert digest(rows)==proof['answers']
            observed=[tuple(r[k] for k in ('anchor','side','line','known','first','at','status','path')) for r in rows]
            assert sorted(observed)==sorted(oracle(bars,n))
            if n==1:
                for r in rows:
                    if not r['at']:continue
                    for v in [3,5,15]:
                        steps=[(t,int(r['side']*(minutes[t-1][3]-r['line'])>0))
                               for t in range(v,1441,v) if t>=r['first']][:3]
                        assert [k for t,k in steps if t<=r['at']]==r['visible'][v]
                        assert [k for t,k in steps]==r['later'][v]
            output[s][n]=dict(verified=len(rows),native_bars=len(direct) if direct else None,
                mismatches=[j+1 for j,(a,b) in enumerate(zip(bars,direct)) if a!=b] if direct else None)
    return output
def tests():
    a=[[10,11,9,10],[10,15,9,13],[13,14,9,11],[11,17,10,16],[16,17,12,15],[15,18,13,16]]
    assert list(events(a[:2],1))==[]
    for i in range(3,7):
        r=next(p for p in events(a[:i],1) if p['anchor']==2)
        assert r['status']==['inside','short','short','back'][i-3]
    assert r['first']==4 and r['at']==6
    assert context(r,a,5,4)==[] and context(r,a,5,5)==[0]
    assert context(r,a,3,6)==[1]
    for n in SCALES:
        seq=a*20
        for t in range(121):
            assert list(aggregate(seq[:t],n))==list(aggregate(seq,n))[:t//n]
    try:list(aggregate(a,60))
    except ValueError:pass
    else:raise AssertionError('scope')
if __name__=='__main__':
    tests()
    print(json.dumps(audit(sys.argv[1]),indent=2))
