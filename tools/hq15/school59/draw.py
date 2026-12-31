import random,hashlib,json,sys
from pathlib import Path
from decimal import Decimal
from datetime import datetime,timezone
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def draw(folder):
    rng=random.Random(0x5ca8c2b9)
    for k,sym in enumerate(['BNB','ADA','LTC']*2):
        offset=60*k+rng.randrange(45)
        path=Path(folder)/(sym+'59.json')
        raw=json.loads(path.read_bytes(),parse_float=Decimal)
        assert len(raw)==365 and all(b[0]==1640995200+86400*j for j,b in enumerate(raw))
        batch=raw[offset:offset+16]
        def cv(x):
            q=x*100000000
            assert int(q)==q
            return int(q)
        seq=[[cv(p) for p in row[1:]] for row in batch]
        assert all(0<l<=min(o,c)<=max(o,c)<=h for o,h,l,c in seq)
        yield chr(65+k),sym,datetime.fromtimestamp(batch[0][0],timezone.utc).date().isoformat(),seq
def coding(seq):
    rank={p:i+1 for i,p in enumerate(sorted({x for r in seq for x in r}))}
    return [[rank[x] for x in r] for r in seq]
if __name__=='__main__':
    cases=list(draw(sys.argv[1]))
    print(json.dumps({k:dict(symbol=s,start=d,digest=hashlib.sha256(canonical(seq)).hexdigest()) for k,s,d,seq in cases},indent=2))
    Path(sys.argv[1],'relative59.json').write_bytes(canonical({k:coding(seq) for k,s,d,seq in cases}))
