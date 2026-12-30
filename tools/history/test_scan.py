import unittest
from scan import k,label,S,M,START
from demo import sample,delay

class TestScan(unittest.TestCase):
    def test_edges(self):
        for pulse in [None,-5,-10,-30,-355,-360]:
            for direction in (-1,0,1):
                t=2*k.DAY
                data=list(sample(k,pulse,direction))
                rows={u:v for u,_,v in data}
                class Past(dict):
                    def __getitem__(self,x):
                        if x>=t:raise AssertionError('future')
                        return super().__getitem__(x)
                b=k.Bars(Past(rows))
                state={p:k.status_at(b,p)[0] for p in range(t-71*S,t+S,S)}
                from hyp01 import classify
                self.assertEqual(label(b,t,state),classify(k,data,t))
                del rows[min(rows)]
                b=k.Bars(rows)
                state={p:k.status_at(b,p)[0] for p in range(t-71*S,t+S,S)}
                self.assertEqual(label(b,t,state)[0],'UNKNOWN')
if __name__=='__main__':unittest.main()
