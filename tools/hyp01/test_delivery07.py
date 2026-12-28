"""Synthetic paired tests. python3 -B -m unittest -v test_delivery07"""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from brain06 import PASS
from skill07 import ScoredBrain
from delivery07 import delivery, describe
from experiment06 import episode, settle
from hyp01 import load_core

K = load_core(Path(__file__).with_name('path6h.py'))


def decision(b, i, high=True, side=1, at=None):
    t, data = episode(K, i, high, side, at=at)
    return b.decide('probe-'+str(t), t, data)


def replay(missing=(), release=None, flip=True, n=52, read=True):
    b = ScoredBrain(K, ':memory:')
    records, held = [], []
    try:
        for i in range(n):
            t = (2+2*i)*K.DAY
            if i == release:
                for c, y in held:
                    lag = t - c['radar']['at'] - 3*K.M5
                    settle(b, c, y, lag)
                    settle(b, c, y, lag)  # same receipt twice
            c = decision(b, i)
            view = delivery(b,t) if read else None
            records.append((c, view))
            y = int(not flip or i < 20)
            if i in missing:
                held.append((c,y))
            else:
                settle(b,c,y)
        if read:
            for c, view in records:
                t = c['radar']['at']
                if c != b.recall(t) or view != delivery(b,t):
                    raise AssertionError('replay changed')
        return records
    finally:
        b.close()


def measures(records):
    pairs = [(i,c,d) for i,(c,d) in enumerate(records) if i >= 20]
    def first(test):
        return next((i for i,c,d in pairs if test(c,d)), None)
    return dict(first_warning=first(lambda c,d:c['monitor']['warning']),
                first_alarm_seen=first(lambda c,d:c['monitor']['epoch']>0),
                first_return=first(lambda c,d:c['monitor']['epoch']>0 and c['answer']!=PASS),
                waiting_decisions=sum(d['feedback']=='overdue' for i,c,d in pairs),
                max_queued=max(d['queued'] for i,c,d in pairs),
                refusals=sum(c['answer']==PASS for i,c,d in pairs),
                issued=sum(c['answer']!=PASS for i,c,d in pairs))


class Delivery(unittest.TestCase):
    def test_paired_flip(self):
        ordinary = replay()
        delayed = replay((20,), 28)
        self.assertEqual(ordinary[:21], delayed[:21])
        self.assertIsNotNone(delayed[20][1]['confidence'])
        for i in range(21,29):
            c, d = delayed[i]
            self.assertEqual((c['answer'],d['confidence'],d['overdue'],d['queued']),
                             (PASS,None,1,i-21))
            self.assertEqual(c['monitor']['resolved'],20)
            self.assertEqual(c['monitor']['epoch'],0)
            self.assertIn('Просрочено',describe(d,K))
        self.assertEqual(delayed[29][1]['feedback'],'clear')
        self.assertEqual(delayed[29][0]['monitor']['resolved'],29)
        self.assertEqual(delayed[29][0]['monitor']['epoch'],1)
        self.assertEqual(delayed[29][0]['monitor']['n'],0)
        self.assertEqual(measures(ordinary)['first_alarm_seen'],24)
        self.assertEqual(measures(delayed)['first_alarm_seen'],29)
        self.assertEqual([c for c,_ in delayed],[c for c,_ in replay((20,),28,read=False)])

    def test_two_gaps_and_stable(self):
        rows = replay((20,23),28,False)
        c,d = rows[28]
        self.assertEqual((d['waiting'],d['overdue'],d['queued']),(2,2,6))
        self.assertEqual(d['age_past_due'],16*K.DAY-15*K.MIN)
        self.assertEqual(rows[29][0]['monitor']['resolved'],29)
        self.assertIsNotNone(rows[29][1]['confidence'])
        self.assertIsNone(measures(rows)['first_alarm_seen'])

    def test_loss_is_not_a_regime_change(self):
        for flip in (True,False):
            rows = replay((20,),None,flip)
            self.assertEqual(measures(rows)['waiting_decisions'],31)
            self.assertIsNone(measures(rows)['first_alarm_seen'])
            self.assertEqual(rows[-1][1]['queued'],30)
            self.assertIsNone(rows[-1][1]['confidence'])

    def test_overlap_horizon_restart_and_isolation(self):
        with TemporaryDirectory() as root:
            path = str(Path(root)/'journal')
            b = ScoredBrain(K,path)
            try:
                first = decision(b,0)
                t = first['radar']['at']
                overlap = decision(b,1,at=t+K.M5)
                self.assertFalse(overlap['eligible'])
                self.assertEqual(delivery(b,t+K.M5)['feedback'],'pending')
                boundary = decision(b,2,at=t+3*K.M5)
                before = delivery(b,t+3*K.M5)
                self.assertEqual((before['waiting'],before['overdue']),(1,0))
                settle(b,boundary,0)
                for i in range(1,19):
                    for side,high,offset in ((1,False,0),(-1,True,K.DAY)):
                        c = decision(b,i,high,side,(2+2*i)*K.DAY+offset)
                        d = delivery(b,c['radar']['at'])
                        self.assertEqual(d['feedback'],'clear')
                        self.assertEqual(c['monitor']['resolved'],i-1)
                        if i == 18:
                            self.assertIsNotNone(d['confidence'])
                        settle(b,c,1)
            finally:
                b.close()
            b = ScoredBrain(K,path)
            try:
                c = decision(b,19)
                view = delivery(b,c['radar']['at'])
                self.assertEqual((view['queued'],view['waiting']),(1,1))
                settle(b,first,1,c['radar']['at']-t)
                settle(b,c,0)
                nxt = decision(b,20)
                self.assertEqual(nxt['monitor']['resolved'],3)
                self.assertEqual(before,delivery(b,t+3*K.M5))
                self.assertEqual(view,delivery(b,c['radar']['at']))
            finally:
                b.close()


if __name__ == '__main__':
    print(json.dumps({name:measures(replay(*args)) for name,args in (
        ('normal',()), ('late',((20,),28)), ('lost',((20,),None)),
        ('stable', ((),None,False)), ('stable_two_late',((20,23),28,False)))},indent=2))
