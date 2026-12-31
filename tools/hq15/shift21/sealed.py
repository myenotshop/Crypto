"""Offline sealed caption batches. No future events or unobserved payloads read."""
import sys
from pathlib import Path
class Closed(Exception):pass
class Feed:
    def __init__(self):
        self.done=-1
        self.rows=[]
        self.closed=False
    def check(self,ok):
        if not ok:
            self.closed=True
            raise Closed()
    def seal(self,now,items):
        self.check(not self.closed and type(now)==int and now>=0 and now>=self.done and type(items)==tuple)
        n=len(self.rows)
        last=self.rows[-1][2] if n else 0
        batch=[]
        for row in items:
            self.check(type(row)==tuple and len(row)==4)
            i,a,b,word=row
            self.check(all(type(x)==int for x in (i,a,b)) and i>0 and type(word)==str and bool(word.strip()))
            if i<=n:
                self.check(self.rows[i-1]==row)
                continue
            if i<=n+len(batch):
                self.check(batch[i-n-1]==row)
                continue
            self.check(now>self.done and i==n+len(batch)+1 and last<=a<b<=now)
            last=b
            batch.append(row)
        self.rows.extend(batch)
        self.done=now
        return tuple(self.rows)
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shift20'))
    from context20b import parse
    rows=tuple(parse(Path(sys.argv[1]).read_bytes()).values())
    for lag in (0,1750,7000):
        f=Feed()
        for j,r in enumerate(rows):
            t=r[2]+lag
            assert f.seal(t-1,())==rows[:j]
            assert f.seal(t,(r,r))==rows[:j+1]
            assert f.seal(t,(r,))==rows[:j+1]
        print(lag,'ms lag, all',len(rows),'boundaries. Copies before and after seal idempotent.')
    x=(1,0,3,'a')
    y=(2,4,7,'b')
    f=Feed()
    assert f.seal(12,(x,x,y,x))==(x,y)
    assert f.seal(13,(y,))==(x,y)
    invalid=[(12,(y,)),(11,(x,)),(13,((1,0,3,'x'),)),(13,((2,2,7,'x'),)),(13,((2,4,4,'x'),)),
             (13,((2,4,14,'x'),)),(13,((2,4,7,' '),)),(13,((3,4,7,'x'),)),(13,((0,0,3,'a'),)),
             (13,((True,0,3,'a'),)),(13,((2,4.0,7,'b'),)),(13,((2,4,7.0,'b'),)),(13,((2.,4,7,'b'),)),
             (13,(y,(2,4,7,'x'))),(13,(y,None)),(13.,(y,)),(13,[y]),(13,(list(y),)),(13,((2,4,7,False),))]
    for t,batch in invalid:
        f=Feed()
        snap=f.seal(12,(x,))
        try:f.seal(t,batch)
        except Closed:pass
        else:raise AssertionError((t,batch))
        assert tuple(f.rows)==snap==(x,)
        try:f.seal(14,(y,))
        except Closed:pass
        else:raise AssertionError()
    print(len(invalid),'bad batches held. No partial append. One complete batch per timestamp, next new row must be later.')
    print('Ordered trusted clock, producer must close each batch. Does not detect missing tail or advance prediction.')
