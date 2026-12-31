from hashlib import sha256
import unittest
from ordered import compare, open_record, ordered, ratio, seal, sweep, verify_version


class Ordered(unittest.TestCase):
    def test_base(self):
        verify_version()

    def test_eight_public_examples(self):
        # 103Я6, a254e713. Сравниваем числа предлагаемой схемы, без старого склеивания.
        for symbols,hits,wrong,missing,extra,n,all_hits,all_n,meets in [
            ("A",100,0,0,0,100,200,200,True),
            ("B",100,0,0,0,100,200,200,True),
            ("",99,0,1,0,100,199,200,True),
            ("C",99,1,0,0,100,199,200,True),
            ("AA",100,0,0,1,101,200,201,True),
            ("AAA",100,0,0,2,102,200,202,False),
            ("CA",99,1,0,1,101,199,201,False),
            ("BAB",100,0,0,2,102,200,202,False)]:
            old,new=compare(list(symbols),alternatives=True)
            self.assertEqual(new,(hits-99,wrong,missing,extra))
            self.assertEqual(ratio(new),(hits,n,meets))
            self.assertEqual(ratio(new,other=100),(all_hits,all_n,True))

    def test_grid(self):
        self.assertEqual(sweep("ABC"),(364,180,2,0,180))
        self.assertEqual(sweep("ABC",alternatives=True),(364,116,2,0,116))
        for target in ("NONE","WAIT","A"):
            self.assertEqual(sweep(("NONE","WAIT","A"),target),(364,348,4,116,232))

    def test_first(self):
        old,new=compare(["C","A"])
        self.assertEqual(ratio(old),(100,101,True))
        self.assertEqual(ratio(new),(99,101,False))
        self.assertEqual(compare(["A","C"]),(old,old))

    def test_declaration(self):
        self.assertEqual(compare(["NONE","A"],"NONE"),((0,1,0,0),(1,0,0,1)))
        self.assertEqual(compare(["A","NONE"],"NONE"),((0,1,0,0),(0,1,0,1)))

    def test_bad(self):
        for x in (None,"A",["A,B"],[1],[True],[""],[{}]):
            with self.assertRaises(ValueError):seal(x)
        s=b'{"first":null,"extra":["A"]}'
        with self.assertRaises(ValueError):
            open_record((s,sha256(s).hexdigest()))

    def test_order_immutable(self):
        seq=["A","B","A"]
        record=seal(seq)
        seq.reverse()
        seq[0]="C"
        self.assertEqual(ordered(record,None),(None,["A","B","A"]))
        with self.assertRaises(ValueError):
            open_record((seal(["B","A","A"])[0],record[1]))

    def test_threshold_no_rounding(self):
        self.assertEqual(ratio((990,10,0,0),prior=0),(990,1000,True))
        self.assertEqual(ratio((990,10,0,1),prior=0),(990,1001,False))
        self.assertEqual(ratio((0,0,0,0),prior=0),(0,0,None))
        counts=ordered(seal(["A","B"]),("A","B"))[0]
        self.assertEqual(sum(counts[:3])+98,99)
        self.assertEqual(ratio(counts,prior=98),(99,100,True))
