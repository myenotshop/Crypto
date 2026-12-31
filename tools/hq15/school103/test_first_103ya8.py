"""Only run locally with the public synthetic fixtures of round63/criteria at f3abaa38."""
from hashlib import sha256
import json
import unittest
from pathlib import Path
from first_103ya8 import seal,assess
import check, balance, test_balance, test_check

def raw(data):
    return json.dumps(data,separators=(',',':')).encode()

def sha(data):
    return sha256(data).hexdigest()

class Initial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for module, expected in [(check,'18cac977d0e7aba3887512f41d169481b09b34dceefff68f1d8ca0db3811c413'),
            (balance,'e96d417bbaf31be383dac5ad92fe40f19f5e9eff9f709132acd3c684afbfe1c0'),
            (test_balance,'8d1af012a23ecaef319c8e0e1bf4abe6e425c2316e8c8e04f17da9d40eb44548'),
            (test_check,'7ab745f123acd49d20b4d7f684b11d78e9a8de1e87b62ba493860d181248ae4d')]:
            if sha(Path(module.__file__).read_bytes())!=expected:
                raise RuntimeError('wrong module version')

    def setUp(self):
        self.p=test_balance.Composition().bank(['up']*20+['down']*20+['NONE']*40+['WAIT']*20)
        self.c=self.p['cases']
        self.roster=[c['id'] for c in self.c]
        self.ok=[test_check.send(c) for c in self.c]
        self.first=[test_check.send(self.c[0],label='CONF'),dict(id='1',marks=[])]+self.ok[2:]
        self.plan=raw(self.p)
        self.receipt=seal(sha(self.plan),self.roster,raw(self.first))

    def result(self,rows,receipt):
        return assess(self.plan,raw(rows),receipt,check,balance)['by_skill']['7']

    def test_empty_cannot_be_replaced(self):
        row=self.result(self.first,self.receipt)
        self.assertEqual((row['correct'],row['omission'],row['replacement'],row['at_least_99']),
                         (98,1,1,False))
        for later in [self.first+[self.ok[1]],[self.ok[1]]+self.first]:
            naive=balance.audit(self.p,later)
            self.assertFalse(naive['composition']['7']['review_needed'])
            row=naive['by_skill']['7']
            self.assertEqual((row['correct'],row['omission'],row['at_least_99']),(99,0,True))
            with self.assertRaisesRegex(ValueError,'duplicate submission'):
                seal(sha(self.plan),self.roster,raw(later))
            with self.assertRaisesRegex(ValueError,'initial snapshot'):
                self.result(later,self.receipt)

    def test_rewrite(self):
        with self.assertRaises(ValueError):
            self.result(self.ok,self.receipt)
        changed=raw(dict(self.p,source_checked=True))
        with self.assertRaises(ValueError):
            assess(changed,raw(self.first),self.receipt,check,balance)
        with self.assertRaises(ValueError):
            self.result(self.first,self.receipt[:2])

    def test_bad_transfer(self):
        for rows in (self.first[1:],self.first+[dict(id='foreign',marks=[])],
                     [dict(id='0',marks=None)]+self.first[1:],self.first+self.first):
            with self.assertRaises(ValueError):
                seal(sha(self.plan),self.roster,raw(rows))
        with self.assertRaises(ValueError):
            seal(sha(self.plan),self.roster+[self.roster[0]],raw(self.first))
        with self.assertRaisesRegex(ValueError,'duplicate field'):
            seal(sha(self.plan),self.roster,raw(self.first).replace(b'"marks":[]',b'"marks":[],"marks":[]'))

    def test_no_marks_lost(self):
        for labels in [('BOS','BOS','BOS'),('NONE','BOS'),('WAIT','BOS','BOS'),
                       ('CONF','BOS'),('NONE','WAIT'),('NONE',),('WAIT',),()]:
            first=[dict(id='0',marks=[test_check.send(self.c[0],label=k)['marks'][0]
                                     if k in ('BOS','CONF') else dict(label=k,tf='15m')
                                     for k in labels])]+self.ok[1:]
            receipt=seal(sha(self.plan),self.roster,raw(first))
            self.assertEqual(self.result(first,receipt),balance.audit(self.p,first)['by_skill']['7'])

    def test_filled_late_with_new_mark(self):
        first=[test_check.send(c,label='CONF') for c in self.c[:2]]+self.ok[2:]
        row=balance.audit(self.p,first+[self.ok[1]])['by_skill']['7']
        self.assertEqual((row['correct'],row['denominator']),(99,101))
        with self.assertRaises(ValueError):
            seal(sha(self.plan),self.roster,raw(first+[self.ok[1]]))

if __name__=='__main__':
    unittest.main()
