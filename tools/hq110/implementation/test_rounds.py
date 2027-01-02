"""Run with python3 -IB test_rounds.py on a copy of the HQ branch."""
from pathlib import Path
import unittest,runpy
m=runpy.run_path(str(Path(__file__).with_name('rounds.py')))
check=m['check']
base=m['rows'](m['HERE']/'rounds.jsonl')[:1]
s=base[0]
topics=set(s['carry'])
t=dict(s,stage='result',sha='1'*40)
r=dict(t,stage='review',owner='С',reviewer='Л')
a=dict(t,stage='before_acceptance')
class Round(unittest.TestCase):
    def test_evidence_aba(self):
        entries=m['protocol'](m['HERE'].parent/'audit')
        m['unique'](entries)
        with self.assertRaises(ValueError):m['unique'](entries+[entries[0]])
        with self.assertRaises(ValueError):m['unique'](entries+[dict(entries[0],result='переименованное старое свидетельство')])
    def test_current(self):
        m['verify']()
    def test_ok(self):
        self.assertEqual(check(base,[s,t,r,a,dict(s,block='other')],topics),dict(s,block='other'))
    def test_return_after_correction(self):
        changed=dict(t,sha='2'*40)
        self.assertEqual(check(base,[s,t,r,changed],topics),changed)
    def test_history_before_new_topic_is_immutable(self):
        second=dict(t,carry=s['carry']+['NEW'])
        third=dict(r,carry=second['carry'])
        self.assertEqual(check([s,second],[s,second,third],topics|{'NEW'}),third)
        with self.assertRaises(ValueError):check([s],[s,t],topics|{'NEW'})
    def test_breaks(self):
        for bad in ([s,t,t],[],[t],[s,r],[s,t,a],[s,a],[s,dict(t,owner='С')],[s,dict(t,carry=s['carry'][1:])],
                    [s,t,dict(r,sha='2'*40)],[s,t,dict(r,owner='Л',reviewer='С')],[s,t,r,dict(a,sha='2'*40)],
                    [s,t,r,dict(s,block='other')],[s,t,r,a,r],[s,dict(t,objection=' ')],
                    [s,dict(t,carry=s['carry']+['NEW']),r]):
            with self.assertRaises(ValueError):check(base,bad,topics)
        with self.assertRaises(ValueError):check(base,[s,t],topics,'3'*40)
if __name__=='__main__':unittest.main()
