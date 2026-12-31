"""Read chronological historical data locally. Date-bounded daily inputs, no orders or account access."""
from pathlib import Path
from decimal import Decimal
import sys,json,hashlib,collections
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from joined import joined
from run import packet
def load(folder,name):
    raw=json.loads((folder/(name+'54.json')).read_bytes(),parse_float=Decimal)
    assert len(raw)==1096
    def convert(x):
        value=x*100000
        if int(value)!=value:raise ValueError('price scale')
        return int(value)
    return [[convert(x) for x in b] for b in raw]

def diagnostic(bars,offset,length,engine):
    totals=collections.Counter()
    for i in range(offset,offset+length,30):
        seq=bars[i:i+30]
        assert len(seq)==30
        status=engine(seq)
        totals[status]+=1
    return dict(totals)

def original(seq):
    result=joined(**json.loads(packet(seq,len(seq))))
    return result.get('reason') or result['state']
if __name__=='__main__':
    for name in ('BTC','ETH','SOL'):
        data=load(Path(sys.argv[1]),name)
        print(name,diagnostic(data,0,720,original))
