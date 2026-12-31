"""Independent arithmetic checks on OHLC for the four teaching sequences."""
from pathlib import Path
import hashlib,json
d=Path(__file__).resolve().parent
source=(d/'answers.json').read_bytes()
assert hashlib.sha256(source).hexdigest()=='153e6ded46422b51356a0ebbe3c2134f87506cec9f73802c3874af09245a3542'
answers=json.loads(source)
rows=json.loads((d/'next.json').read_bytes())
key={'J':(3,8526,10,None,2,'watch_break'),'K':(2,149,6,None,2,'unresolved_return'),
     'L':(4,2893,9,14,3,'new_pivot_required'),'M':(3,569,8,None,0,'watch_break')}
assert set(rows)==set(answers)==set(key)
for k,(p,level,conf,bos,n,reason) in key.items():
    h,l,b=rows[k]
    s=1 if h[-1]>h[0] else -1
    line=(h if s==1 else l)[-1]
    outside=[i for i,r in enumerate(b,1) if s*(r[3]-line)>0]
    assert outside[2]==conf
    swings=[s*r[2 if s==1 else 1] for r in b[:outside[0]-1]]
    assert min(swings)==s*level and swings.index(min(swings))+1==p
    rev=[i for i,r in enumerate(b,1) if i>conf and s*(r[3]-level)<0]
    assert len(rev)==n and (rev[2] if n>=3 else None)==bos
    if k=='M':assert [i for i,r in enumerate(b,1) if i>conf and r[1]>level]==[11,12]
    if k=='K':assert b[-1][0]<level<b[-1][3]
    for i,x in enumerate(answers[k],1):
        assert x['events']==[[a,t] for a,t in [('CONF',conf),('BOS',bos)] if t and i>=t]
        assert x['bos_line']==(level if i>=conf else None)
        if i>=conf:assert (x['known'],x['point'])==(conf,p)
    assert (x['bodies'],x['reason'])==(n,reason)
print('transfer',len(key),'matched, prefixes',sum(map(len,answers.values())))
