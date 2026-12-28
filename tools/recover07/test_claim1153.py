import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from claim1153 import historical_claim
from durable1150 import DurableJournal
from recover07 import SIZE, TICKS, need

TIMES = tuple((3*i, 3*i+1) for i in range(1,TICKS+1))
SIGNAL = dict(why="weakened", at=0, claim="a"*64)

class Claim(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/"j.sqlite"
        self.j = DurableJournal.create(self.path)
        self.g = self.j.register(SIGNAL, 800, 1, TIMES)

    def play(self, labels, equal=False, limit=TICKS):
        queue=[]
        for i,(at,due) in enumerate(TIMES[:limit]):
            for pos,t,y in list(queue):
                if t<=at:
                    self.j.observe(self.g,pos,t,y)
                    queue.remove((pos,t,y))
            card=self.j.advance(self.g,i)["receipt"]["card"]
            if card["state"]!="waiting":
                return card
            if i<len(labels) and labels[i] is not None:
                queue.append((at,due+2 if equal else due,labels[i]))
        return card

    def view(self, at):
        return historical_claim(self.j,self.g,at)

    def test_no_decision_no_future(self):
        self.assertEqual(self.view(0)["gate_state_at_last_receipt"],"no_decision")
        self.play([1]*100)
        self.assertIsNone(self.view(0)["historical_evidence"])
        self.assertIsNone(self.view(3)["historical_evidence"])

    def test_early_open_does_not_claim_complete_window(self):
        card=self.play([1]*100)
        e=self.view(card["at"])["historical_evidence"]
        self.assertEqual((e["observed_correct_at_opening"], e["not_matured_at_opening"]),(40,10))
        self.assertIsNone(e["lower_realized_fraction_if_window_mature_at_opening"])
        self.assertGreater(e["last_scheduled_due_tick"],card["at"])

    def test_full_window_with_missing_is_only_arithmetic_bound(self):
        card=self.play([None]*10+[1]*40+[0]*50)
        e=self.view(card["at"])["historical_evidence"]
        self.assertEqual(e["matured_at_opening"],50)
        self.assertEqual(e["matured_unobserved_at_opening"],10)
        self.assertEqual(e["lower_realized_fraction_if_window_mature_at_opening"],[40,50])
        self.assertEqual(e["tested_null_p_per_mille"],650)

    def test_second_window(self):
        c=self.play([0]*50+[1]*50)
        e=self.view(c["at"])["historical_evidence"]
        self.assertEqual(e["window_index"],1)
        self.assertEqual(e["first_decision_tick"],TIMES[50][0])

    def test_refused(self):
        c=self.play([0]*100)
        v=self.view(c["at"])
        self.assertEqual(v["gate_state_at_last_receipt"],"refused")
        self.assertIsNone(v["historical_evidence"])
        self.assertFalse(v["admission"])

    def test_same_tick_excluded(self):
        c=self.play([1]*100,equal=True)
        e=self.view(c["at"])["historical_evidence"]
        self.assertEqual(e["observed_correct_at_opening"],40)
        self.assertEqual(e["matured_unobserved_at_opening"],1)
        self.assertEqual(e["not_matured_at_opening"],9)

    def test_prior_receipt_not_changed_by_later_open(self):
        self.play([1]*100,limit=20)
        before=self.view(60)
        # A separate pass is deliberately not used: append from the next receipt.
        for i in range(19,100):
            at,due=TIMES[i]
            self.j.observe(self.g,at,due,1)
            c=self.j.advance(self.g,i+1)["receipt"]["card"]
            if c["state"]=="opened":
                break
        self.assertEqual(before,self.view(60))

    def test_open_frozen_and_age(self):
        c=self.play([1]*100)
        a=self.view(c["at"])
        b=self.view(c["at"]+1000)
        self.assertEqual(b["historical_evidence"]["age_from_opening_ticks"],1000)
        self.assertEqual(a["historical_evidence"]["not_matured_at_opening"],b["historical_evidence"]["not_matured_at_opening"])
        self.assertIsNone(b["historical_evidence"]["lower_realized_fraction_if_window_mature_at_opening"])
        for v in (a,b):
            self.assertEqual(v["current_skill"],"unknown")
            self.assertIsNone(v["current_probability"])
            self.assertIsNone(v["answer"])
            self.assertFalse(v["admission"])

    def test_restart_exact_result_and_no_write(self):
        c=self.play([1]*100)
        snap=self.j.snapshot(self.g)
        before=self.view(c["at"])
        j2=DurableJournal.open_existing(self.path)
        self.assertEqual(json.dumps(before,sort_keys=True),json.dumps(historical_claim(j2,self.g,c["at"]),sort_keys=True))
        self.assertEqual(snap,j2.snapshot(self.g))

    def test_return_value_is_not_state(self):
        c=self.play([1]*100)
        v=self.view(c["at"])
        v["historical_evidence"]["observed_correct_at_opening"]=0
        self.assertEqual(self.view(c["at"])["historical_evidence"]["observed_correct_at_opening"],40)

    def test_invalid_input(self):
        for at in (True,1.0,None,-1):
            with self.assertRaises(ValueError): self.view(at)
        with self.assertRaises(TypeError): historical_claim({},self.g,0)
        with self.assertRaises(KeyError): historical_claim(self.j,"other",0)

    def test_tamper_fails(self):
        self.play([1]*100,limit=3)
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE events SET result='0' WHERE seq=1")
        with self.assertRaises(ValueError): self.view(100)

if __name__=="__main__":
    unittest.main()
