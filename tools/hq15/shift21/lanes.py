"""Instrument the existing simulated service only. No calls to the real clients."""
import sys,inspect,statistics
from pathlib import Path
if not __debug__:raise ValueError()
old=Path(__file__).resolve().parent.parent/'shift20'
sys.path.insert(0,str(old))
import width20 as w
def measure(times,width,serial):
    def scan(spans):
        events=sorted([(t,d) for a,b in spans for t,d in ((a,1),(b,-1))])
        active=peak=union=overlap=0
        last=events[0][0]
        for t,d in events:
            if active:union+=t-last
            if active>=2:overlap+=t-last
            active+=d
            assert 0<=active<=width
            peak=max(peak,active)
            last=t
        assert not active and union+overlap==sum(b-a for a,b in spans)
        return peak,round(union/1e6,3),round(overlap/1e6,3)
    assert all(s<=r<e for s,r,e,_ in times)
    queued=scan([(s,e) for s,r,e,k in times])
    service=scan([(r,e) for s,r,e,k in times])
    assert service[0]==(1 if serial else width)
    return queued,service
src=inspect.getsource(w.execute)
assert src.count(',peak\n')==1
env=dict(vars(w),measure=measure)
exec(src.replace(',peak\n',',measure(times,width,serial)\n'),env)
f=env['execute']
ref,calls,*_=f(1,False,True)
for serial in (False,True):
    for width in (1,2):
        values=[]
        for _ in range(4):
            obj,n,wall,wait,(q,r)=f(width,serial,True)
            assert obj==ref and n==calls and q[0]==width
            values.append([wall,wait,*q,*r])
        print('serial',serial,'width',width,'wall wait request_peak union overlap service_peak union overlap ms',
              *[round(statistics.median(v),3) for v in zip(*values)])
for fixture in [[(0,0,1,'a'),(1,1,2,'b')],[(2,1,3,'a')]]:
    try:measure(fixture,2,False)
    except AssertionError:continue
    raise AssertionError()
print('16/16 same simulated output; rejected boundary-only overlap and impossible order')
