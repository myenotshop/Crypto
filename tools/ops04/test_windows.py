from pathlib import Path
import json
import unittest
from windows import opportunities


class History(unittest.TestCase):
    def setUp(self):
        self.rows,self.ends=[json.loads(Path(__file__).with_name(f+'.json').read_text())
                             for f in ('events','ends')]

    def test_known(self):
        r=opportunities(self.rows,self.ends)
        self.assertEqual([r[k] for k in ('adjacent','seconds','fits','ceiling_ms','if_30s_ms')],
                         [21,8999,13,1834664,626755])

    def test_no_double_count(self):
        for bad in [self.ends[:-1],self.ends+self.ends[:1]]:
            with self.assertRaises(ValueError):
                opportunities(self.rows,bad)
        self.ends[0]['completed']=0
        with self.assertRaises(ValueError):
            opportunities(self.rows,self.ends)

    def test_overlap_is_zero(self):
        self.ends[-2]['completed']=self.rows[-1]['ack']*1000+1
        self.assertEqual(opportunities(self.rows,self.ends)['if_30s_ms'],596755)
