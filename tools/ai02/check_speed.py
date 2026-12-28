"""Offline parity test and warm medians. Pass the unmodified reader path as argv[1]."""
import importlib.util
from time import perf_counter
from statistics import median
import sys
import unittest
import enot
from replay import raw, bars


def compare(ref):
    total=0
    for seed in range(100):
        rows=raw(84600+seed,32)
        if seed%2: rows[6]['received']=14
        for t in (1,7,13,14,28,32):
            for tol in (None,0,2):
                for shelf in (False,True):
                    p=(rows,t,len(rows),tol,shelf)
                    if enot.decide(*p)!=ref.decide(*p):raise AssertionError((seed,t,tol,shelf))
                    total+=1
    print('equal snapshots',total)
    for mode in ('random','repeated'):
        n=6000
        rows=raw(501,n) if mode=='random' else bars([510,520]*3000,[480,490]*3000)
        def run(m):return m.decide(rows,n,n,2)
        if run(ref)!=run(enot):raise AssertionError(mode)
        samples={ref:[],enot:[]}
        for i in range(5):
            for m in ((ref,enot) if i%2 else (enot,ref)):
                start=perf_counter()
                run(m)
                samples[m].append(perf_counter()-start)
        a,b=map(lambda m:median(samples[m]),(ref,enot))
        print(mode,'original %.4fs candidate %.4fs %.1fx'%(a,b,a/b))


class Checks(unittest.TestCase):
    def test_bad_flag(self):
        rows=bars([510,520,512,519,519,512],[490]*6)
        self.assertEqual(enot.decide(rows,6,6,2,True)['action'],'candidate')
        self.assertEqual(enot.decide(rows,6,6,2,False)['action'],'no_match')
        for flag in ('false','true',1,0,[],None):
            out=enot.decide(rows,6,6,2,flag)
            self.assertEqual((out['action'],out['issues'],out['sides']),('abstain',[['shelf_flag',None]],{}))

    def test_prefix(self):
        rows=bars([511,520,513,512,519,510,520,521],[480]*8)
        for t,action in [(5,'wait'),(6,'mark'),(7,'mark'),(8,'no_match')]:
            d=enot.decide(rows[:t],t,8,2)
            self.assertEqual(d,enot.decide(rows,t,8,2))
            self.assertEqual(d['action'],action)
        self.assertEqual(d['sides']['h']['comparisons'][0]['breach'],dict(slot=8,price=521,known=8))

if __name__=='__main__':
    if len(sys.argv)==2:
        spec=importlib.util.spec_from_file_location('ref',sys.argv[1])
        ref=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ref)
        compare(ref)
    else:unittest.main()
