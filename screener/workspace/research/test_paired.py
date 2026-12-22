from paired import Bar, MINUTE as M, F, first_open, paired
from unittest import TestCase, main

class Examples(TestCase):
    def test_latency(self):
        self.assertEqual(first_open(0,39000),M)
        self.assertEqual(first_open(0,M),2*M)
        self.assertEqual(first_open(0,0,delayed=True),2*M)
        self.assertIsNone(first_open(0,14*M))
    def test_up(self):
        a,b,d=paired([Bar(0,100,120,95,115)],0,90,1,funding={})
        self.assertEqual((a.gross_r,b.gross_r),(2,F(3,2)))
        self.assertEqual(a.friction_r,F(220*7,100000))
        self.assertEqual(d,-F(1,2)+F(5*7,100000))
    def test_reverse_and_carry(self):
        bars=[Bar(0,100,110,99,108),Bar(M,108,109,87,90)]
        a,b,d=paired(bars,0,90,1,funding={0:95,M:2})
        self.assertEqual((a.gross_r,b.gross_r),(-1,0))
        self.assertEqual((a.funding_r,b.funding_r),(F(1,5),F(1,10)))
        self.assertGreater(d,0)
    def test_short_and_gap(self):
        a,b,d=paired([Bar(0,100,101,91,94),Bar(M,115,118,70,85)],0,110,-1,funding={M:1})
        self.assertEqual(a.gross_r,-F(3,2))
        self.assertEqual((a.funding_r,b.ambiguous,d),(-F(1,10),0,0))
        a,b,_=paired([Bar(0,100,101,80,82)],0,110,-1,funding={})
        self.assertEqual((a.gross_r,b.gross_r),(2,F(3,2)))
    def test_ambiguous(self):
        path=[Bar(0,100,120,89,105)]
        a,b,d=paired(path,0,90,1,funding={})
        self.assertEqual((a.gross_r,b.gross_r,a.ambiguous,d),(-1,-1,1,0))
        a,b,_=paired(path,0,90,1,funding={},optimistic=True)
        self.assertEqual((a.gross_r,b.gross_r),(2,F(3,2)))
    def test_open_precedes_range(self):
        a,b,_=paired([Bar(0,100,103,97,101),Bar(M,111,123,87,95)],0,90,1,funding={})
        self.assertEqual((a.gross_r,b.gross_r,b.ambiguous),(-1,0,1))
    def test_unknown_or_invalid(self):
        path=[Bar(0,100,110,98,105),Bar(2*M,105,120,101,120)]
        a,b,d=paired(path,0,90,1,funding={})
        self.assertEqual((a.status,b.status,len(b.fills),d),('gap','gap',1,None))
        self.assertEqual(paired(path,0,100,1,funding={})[0].status,'cancelled')
        self.assertIsNone(paired(path,0,90,1,funding=None)[2])
        with self.assertRaises(ValueError):
            paired([Bar(0,100,95,90,93)],0,80,1,funding={})
    def test_timeout(self):
        p=[Bar(i*M,100,101,99,101) for i in range(360)]
        a,b,d=paired(iter(p),0,90,1,funding={},stress=True)
        self.assertEqual((a.fills[-1][-1],b.gross_r,d),('timeout',F(1,10),0))
        self.assertEqual(b.friction_r,F(201*14,100000))
if __name__=='__main__':
    main()
