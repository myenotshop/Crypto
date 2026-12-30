import unittest,json
from copy import deepcopy
from summary_guard import ROOT,source,PEOPLE,HERE,audit,compare,fingerprint
class Guard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m,cls.parts,*_=source(ROOT)
        cls.s=m['summary']
        cls.pins={who:fingerprint(who,cls.parts,cls.s[who]) for who in PEOPLE}
    def test_report(self):
        result=audit()
        self.assertEqual(result,json.loads((HERE/'summary_state.json').read_bytes()))
        self.assertFalse(result['proves_original_lineage'])
    def test_stale(self):
        new=deepcopy(self.parts)
        a,b=PEOPLE
        new[280][a]['rules']+=' changed'
        r=compare(a,new,self.s[a],self.pins[a])
        self.assertEqual(r['changed'],[280])
        self.assertTrue(r['final_same'])
        self.assertFalse(r['root_same'] or r['approved'])
        self.assertEqual(compare(b,new,self.s[b],self.pins[b])['changed'],[])
    def test_output(self):
        for who in PEOPLE:
            r=compare(who,self.parts,dict(self.s[who],rules='replacement'),self.pins[who])
            self.assertTrue(r['root_same'])
            self.assertFalse(r['final_same'] or r['approved'])
    def test_reorder(self):
        a,b=PEOPLE
        new=self.parts.copy()
        new[282],new[283]=new[283],new[282]
        self.assertEqual(compare(a,new,self.s[a],self.pins[a])['changed'],[282,283])
        with self.assertRaises(ValueError):compare(a,new,self.s[a],self.pins[b])
        with self.assertRaises(ValueError):compare(a,new,self.s[a],self.pins[a],[False])
        with self.assertRaises(ValueError):compare(a,new[:-1],self.s[a],self.pins[a])
