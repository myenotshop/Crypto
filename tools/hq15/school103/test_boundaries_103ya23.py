from unittest import TestCase,main
from copy import deepcopy
from audit_boundaries_103ya23 import match,cuts,END


class Checks(TestCase):
    def setUp(self):
        self.cues=[(1,6),(6,10),(13,END-1)]
        self.windows=[['A','0','5','1','1','1'],['S5','3','8','2','1','2'],
                      ['R1','8',str(END),'1','2','3']]
        self.notes=[['1','0','5'],['2','3','8'],['1','5','8','S5'],
                    ['1','8',str(END)]]

    def test_new_tail(self):
        spans,extra=match(self.windows,self.notes,self.cues)
        self.assertEqual(extra,[('S5',5,8)])
        self.assertEqual(cuts(spans,self.cues,[]),[(8,'внутри',2,'-')])

    def test_wrong_derived_tail(self):
        for field,value in [(0,'2'),(1,'4'),(2,'9'),(3,'S8')]:
            n=deepcopy(self.notes)
            n[2][field]=value
            with self.assertRaises(ValueError):
                match(self.windows,n,self.cues)

    def test_missing_sample(self):
        self.windows[-1][1]=self.notes[-1][1]='9'
        with self.assertRaises(ValueError):
            match(self.windows,self.notes,self.cues)

    def test_cue_ids(self):
        self.windows[-1][-1]='2'
        with self.assertRaises(ValueError):
            match(self.windows,self.notes,self.cues)

    def test_cut_types(self):
        spans=[(0,6),(6,10),(10,11),(11,END)]
        q=[('a',3,6),('b',10,12)]
        self.assertEqual(cuts(spans,self.cues,q),
                         [(6,'стык',1,'-'),(10,'край',2,'-'),(11,'промежуток',2,'b')])
        self.assertEqual(cuts(spans+[(5,12)],self.cues,q),[])


if __name__=='__main__':
    main()
