"""Simulated receiver. Only its own clock stamps a delivery. Reject mutable input."""
from gate import M,T,require,snapshot,stream,dump

class Receiver:
    def __init__(self):
        self.log=[]
        self.last=0
    def deliver(self,now,event):
        require(type(now) is int and self.last<=now,'time reversal')
        require(type(event) is tuple and len(event)==2,'payload cannot set arrival')
        t,bar=event
        require(type(t) is int and type(bar) is tuple and len(bar)==5
                and all(type(x) is int for x in bar) and t+M<=now,'invalid payload')
        self.last=now
        self.log.append((t,now,bar))

    def cut(self,at=T):
        unique={}
        for t,a,bar in self.log:
            if a<=at:unique.setdefault((t,bar),a)
        return [(t,a,b) for (t,b),a in unique.items()]

def replay(rows):
    r=Receiver()
    for t,a,bar in sorted(rows,key=lambda x:x[1]):
        r.deliver(a,(t,bar))
    return r

def probe():
    rows=stream('rise')
    t,a,b=rows[-31]
    changed=b[:-1]+(0,)
    first=snapshot(rows)
    require(snapshot(replay(rows+[(t,T,b)]).cut())==first,'repeat changed view')
    require(snapshot(replay(rows+[(t,T+1,changed)]).cut())==first,'late correction')
    require(snapshot(replay(rows+[(t,T,changed)]).cut())['radar']['verdict']=='UNKNOWN','conflict')
    r=replay(stream('late'))
    require(snapshot(r.cut())['radar']['verdict']=='UNKNOWN','late receipt')
    try:r.deliver(T+1,(t,a,b))
    except ValueError:pass
    else:raise AssertionError('trusted payload clock')
    return 'OK'
if __name__=='__main__':print(probe())
