"""Additional synthetic controls. Uses only the UI02 argument, no media."""
import sys,copy,itertools
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
if not __debug__:raise RuntimeError('assertions required')
from control18 import flags,t

def groups(items):
    frozen=tuple(items)
    alerts=flags(frozen)
    ties={}
    for item in frozen:
        valid={}
        for (sid,symbol),(issue,price,oi) in t.c.select(item).items():
            if issue is None:valid.setdefault(oi,[]).append(symbol)
        for score,names in valid.items():
            if len(names)>1:ties[sid,score]=tuple(sorted(names))
    assert set(sid for sid,_ in ties)=={sid for tag,sid in alerts if tag=='oi_tie'}
    return ties,[v for tag,v in alerts if tag=='sequence_unconfirmed']

for step in (1,1000):
    start=1800000000000
    a,b,c,d=[t.sample(key,j%2,step,start+step*(j//2)) for j,key in enumerate('abcd')]
    template=a.snapshot['candidates'][0]
    rows=[]
    for name,score in zip('ABCD',(0,0,1,1)):
        row=copy.deepcopy(template)
        row['symbol']=name
        row['inputs']['oi']['value']=score
        rows.append(row)
    both={('a',0):('A','B'),('a',1):('C','D')}
    times=[start,start+step]
    for order in itertools.permutations(rows):
        a.snapshot['candidates']=list(order)
        assert groups(iter([c,b,d,a]))==(both,times)
    first={('a',0):('A','B')}
    assert groups([t.replace(a,revoked=frozenset({'C'}))])==(first,[])
    for k in ('event_ms','available_ms','verified_ms'):rows[3]['inputs']['price'][k]-=6000
    assert groups([a])==(first,[])
    assert groups([t.replace(a,revoked=frozenset({'B'})),b,c,d])==({},times)
    print(step,'ms: 24 permutations, 2 named ties including zero, 2 timestamps, revoked and stale price excluded')
