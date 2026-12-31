"""In-memory fixture. Caller delivers one complete cue at reception. Never peek at a future item."""
from pathlib import Path
import sys
class Observed:
    def __init__(self):
        self._t=self._end=0
        self._seen=[]
        self._bad=False
    def _require(self,ok):
        if not ok:
            self._bad=True
            raise ValueError()
    def tick(self,now):
        self._require(not self._bad and type(now)==int and now>=self._t)
        self._t=now
    def add(self,arrival,row):
        self.tick(arrival)
        self._require(type(row)==tuple and len(row)==4)
        n,a,b,w=row
        self._require(all(type(i)==int for i in [n,a,b]) and n==len(self._seen)+1)
        self._require(self._end<=a<b<=arrival and type(w)==str and bool(w.strip()))
        self._end=b
        self._seen.append((n,w))
    def read(self,now):
        self.tick(now)
        return tuple(self._seen)
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    import inspect
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shift20'))
    from context20b import parse
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from received2 import shown
    c=parse(Path(sys.argv[1]).read_bytes())
    def rejects(fn,*a):
        try:fn(*a)
        except ValueError:return
        raise AssertionError()
    # Out of order arrivals despite valid bodies and increasing caption times.
    events=[(12,lambda:(1,0,3,'a')),(11,lambda:(2,4,7,'b'))]
    rejects(shown,events,12)
    mutant={}
    exec(inspect.getsource(shown).replace('arrived<arrival','False'),mutant)
    assert mutant['shown'](events,12)==((1,'a'),(2,'b'))
    bad=[events[0],('future',lambda:None)]
    rejects(shown,bad,12)
    print('received2 ordering mutant distinguished; malformed future arrival disrupts past read')
    source=Observed()
    source.add(12,events[0][1]())
    saved=source.read(12)
    rejects(source.add,11,events[1][1]())
    rejects(source.read,13)
    assert saved==((1,'a'),)
    for lag in [0,1750,7000]:
        stream=Observed()
        expected=[]
        for i,row in c.items():
            when=row[2]+lag
            assert stream.read(when-1)==tuple(expected)
            stream.add(when,row)
            expected.append((i,row[-1]))
            assert stream.read(when)==tuple(expected)
        print('lag_ms',lag,'boundaries',len(c),'before/after ok')
    for t,row in [(11,(2,4,7,'b')),(12,(1,4,7,'b')),(12,(2,2,7,'b')),(12,(2,7,7,'b')),
                  (12,(2,7,13,'b')),(12,(2,4,7,' ')),(12,(True,4,7,'b')),(True,(2,4,7,'b')),
                  (12,[2,4,7,'b']),(12,None),('future',(2,4,7,'b'))]:
        s=Observed()
        s.add(12,(1,0,3,'a'))
        past=s.read(12)
        rejects(s.add,t,row)
        rejects(s.read,99)
        assert past==saved
    s=Observed()
    s.read(14)
    rejects(s.add,13,(1,0,3,'a'))
    s=Observed()
    for t,f in events:s.add(13,f())
    assert len(s.read(13))==2
    print('11 bad events blocked, past snapshots intact; backdating after read blocked, simultaneous arrivals accepted in order')
    print('trusted external time and sealed rows required. No true live feed or semantic check')
