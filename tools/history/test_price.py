import unittest
from price import M,path

def row(o,c):
    return o,max(o,c),min(o,c),c,1

class Execution(unittest.TestCase):
    def test_clock(self):
        data={0:row(500,250),M:row(10000,9971),2*M:row(9971,9970)}
        self.assertEqual(path(data,0,1)[:5],(10000,9970,2*M,1,-30))
        self.assertIsNone(path(data,0,2))
        data[2*M]=row(9971,9500)
        self.assertEqual(path(data,0,1)[4],-500)
        data[3*M]=row(10000,20000)
        self.assertEqual(path(data,0,1)[4],-500)
    def test_gap_and_exit(self):
        d={i*M:row(10000,10000+i) for i in range(1,7)}
        self.assertEqual(path(d,0,1)[2:5],(5*M,0,5.0))
        self.assertEqual(path(d,0,2)[2:5],(6*M,0,6.0))
        del d[3*M]
        self.assertIsNone(path(d,0,1))
    def test_intrabar(self):
        d={i*M:(10000,10100,9700,10002,1) for i in range(1,6)}
        self.assertEqual(path(d,0,1)[3:],(0,2.0,300.0))

if __name__=='__main__':unittest.main()
