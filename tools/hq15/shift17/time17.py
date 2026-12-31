"""Synthetic timestamps and ranking only. Never call replay."""
import sys,json,hashlib,itertools
from pathlib import Path
from dataclasses import replace
if not __debug__:raise RuntimeError("assertions required")
base=Path(__file__).resolve().parent.parent
pin=json.loads((base/'dev73/pinned.json').read_bytes())
ui=Path(sys.argv[1]).resolve()
engine=ui/'source/tools/enot-eval'
for module in ['capital','panel','costs','memory']:
    path=engine/(module+'.py')
    data=path.read_bytes()
    assert hashlib.sha1(b'blob %d\0'%len(data)+data).hexdigest()==pin['files'][path.relative_to(ui).as_posix()]
sys.path.insert(0,str(engine))
import capital as c
def sample(sid,seq,step=1000,t=1800000000000):
    row=dict(value=10,event_ms=t,available_ms=t,verified_ms=t)
    data=dict(mode='fixture',kind='snapshot',id=sid,at_ms=t,candidates=[
        dict(symbol=x,inputs={'price':dict(row),'oi':dict(row,value=v)}) for x,v in [('A',1),('B',2)]])
    return c.Batch(data,t,5000,5000,0,resolution_ms=step,sequence=seq)
def order(items):
    return [key for _,rows,_ in c._timeline(items,[]) for key,_ in rows]
def reject(items,msg):
    try:order(items)
    except ValueError as e:assert msg in str(e),e
    else:raise AssertionError(msg)
for step in (1,1000):
    a,b,d=[sample(sid,seq,step) for sid,seq in [('Z',0),('B',1),('A',2)]]
    expected=[(sid,x) for sid in 'ZBA' for x in ['B','A']]
    for items in itertools.permutations([a,b,d]):
        assert order(items)==expected
    assert order([replace(a,sequence=None)])==expected[:2]
    assert order([replace(a,sequence=3),b])==expected[2:4]+expected[:2]
    for seq1,seq2 in [(None,None),(None,1),(0,None),(1,1)]:
        reject([replace(a,sequence=seq1),replace(b,sequence=seq2)],'explicit snapshot sequence')
    reject([a,replace(a,sequence=1)],'Repeated snapshot')
    for value in [True,1.0,-1]:
        reject([replace(a,sequence=value)],'Invalid integer')
    reject([a,replace(b,resolution_ms=10)],'Mixed or unaligned')
    if step>1:
        reject([replace(a,decision_ms=a.decision_ms+1)],'Mixed or unaligned')
        late=sample('J',None,step)
        late.snapshot['candidates'][0]['inputs']['oi']['verified_ms']+=1
        assert c.select(late)[('J','A')][0]=='oi_unavailable'
    print('resolution',step,'six permutations agree, explicit order binding, ties and bad input checked')
print('different declared order changes ranking, no proof of physical order')
