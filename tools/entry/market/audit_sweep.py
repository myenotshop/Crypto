"""Count clock-offset cases. Counts describe grid points, not probabilities."""
import gzip,json,sys
from pathlib import Path
from collections import Counter,defaultdict
from decimal import Decimal as D


def count(data):
    lo,hi=data['from'],data['to']
    rows=data['intervals']
    totals=Counter()
    windows={}
    for name,periods in rows.items():
        last=lo-1
        signature=Counter()
        levels=set()
        for a,b,record in periods:
            assert a==last+1 and a<=b
            last=b
            levels.add(record[0])
            signature[tuple(v[0] for v in record[2:])]+=b-a+1
            for k,(status,reason,net) in zip('ABC',record[2:],strict=True):
                assert (net is None)==(status in ('open','unknown'))
                totals[k+'/'+status+'/'+(reason or '-')]+=b-a+1
        assert last==hi
        windows[name]=dict(levels=sorted(levels),states={'/'.join(k):v for k,v in signature.items()})
    assert dict(totals)==data['counts'] and len(rows)==12
    by_arm=defaultdict(list)
    for x in data['cancellations']:
        by_arm[x['id']+':'+x['k']].append(x)
    cases={}
    for name,group in by_arm.items():
        off=sorted(x['off'] for x in group)
        chunks=[]
        for x in off:
            if not chunks or chunks[-1][1]+1!=x:chunks.append([x,x])
            else:chunks[-1][1]=x
        result=dict(ranges=chunks,n=len(off),reason=dict(Counter(x['reason'] for x in group)))
        for mode in ['quick','delayed']:
            v=[x[mode] for x in group if x.get(mode)!=None]
            if v:result[mode]=dict(n=len(v),min=min(v),max=max(v),negative=sum(x<0 for x in v))
        cases[name]=result
    return dict(offsets=hi-lo+1,total=(hi-lo+1)*len(rows),windows=windows,changes=cases)

if __name__=='__main__':
    result=count(json.load(gzip.open('sweep.json.gz')))
    Path('sensitivity.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['total'],result['changes'])
