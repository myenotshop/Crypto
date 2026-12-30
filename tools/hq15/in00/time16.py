"""Standalone regression of snapshot boundary and age. Does not start a replay."""
import hashlib, json, sys
from pathlib import Path
if not __debug__:raise RuntimeError('Assertions required')
root=Path(__file__).resolve().parent.parent
pin=json.loads((root/'dev73/pinned.json').read_text())
assert pin['commit']=='ee772f010ef00e8f8617ea00431ab6d5afc5071b'
ui=Path(sys.argv[1]).resolve()
deps=ui/'source/tools/enot-eval'
for name in ('capital','panel','costs','memory'):
    p=deps/(name+'.py')
    data=p.read_bytes()
    assert hashlib.sha1(b'blob %d\0'%len(data)+data).hexdigest()==pin['files'][p.relative_to(ui).as_posix()]
assert hashlib.sha256((root/'clock77/clock.py').read_bytes()).hexdigest()=='b641b093d3fe0fbc73008416ae9f9597c591a134adb680a2d54f1aa5f68435f2'
sys.path[:0]=[str(deps),str(root/'clock77')]
import capital, clock
t=1800000000000
def test(event,received,verified,at,decision,field,reason,valid_clock):
    def row(x,y,z):return dict(value=7,event_ms=t+x,available_ms=t+y,verified_ms=t+z)
    inputs={'price':row(0,0,0),'oi':row(0,0,0)}
    inputs[field]=row(event,received,verified)
    snap=dict(kind='snapshot',mode='fixture',id='T',at_ms=t+at,
              candidates=[dict(symbol='X',inputs=inputs)])
    b=capital.Batch(snap,t+decision,5000,5000,0)
    actual=capital.select(b)[('T','X')]
    assert actual==((reason,None,None) if reason else (None,7,7)),actual
    price=inputs['price']
    plan=dict(source='fixture-m1-count-v1',priceTime=price['event_ms'],
              received=price['available_ms'],verified=price['verified_ms'],at=t+at,decision=t+decision)
    try:zones=clock.snapshot(plan)
    except ValueError as e:
        assert str(e)=='time order'
        zones={}
    assert len(zones)==(6 if valid_clock else 0)
    print(field,[event,received,verified,at,decision],reason or 'accepted','zones',len(zones))
test(0,0,0,0,0,'price',None,True)
test(0,1,2,2,4,'price',None,True)
test(0,1,3,2,4,'price','price_unavailable',False)
test(0,3,3,2,4,'oi','oi_unavailable',True)
test(0,2,1,2,4,'price','price_unavailable',False)
test(-4996,0,1,2,4,'price',None,True)
test(-4997,0,1,2,4,'price','price_stale',True)
test(-4997,0,1,2,4,'oi','oi_stale',True)
