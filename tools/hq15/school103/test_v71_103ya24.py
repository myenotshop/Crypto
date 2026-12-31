"""Synthetic data only. Use pinned G71 and V71 modules on PYTHONPATH."""
import unittest
from copy import deepcopy
from audit_v71_103ya24 import preflight,recompute,strict_json
from test_paired71 import item,score,point,time_at,seal_first
from test_first69 import pack
from test_check import sample,plan,send
import g70_gate as gate


def series_fixture(errors=()):
    cases,log=[],[]
    seals=dict(session='test-only',locked={})
    for code in gate.CODES:
        k=int(code.split('.')[0])
        for i in range(100):
            uid=f'{code}-{i:03}'
            if k in (9,10,12):
                c,r,_=item(k)
                if k==10:
                    seals['locked'][uid]=seal_first('test-only',uid,c['before'],r['first']['first'])
            else:
                c=sample(len(cases),k)
                r=dict(first=send(c)['marks'][0],extra=[])
            c.update(id=uid,symbol='T'+uid,family=uid)
            r.update(id=uid)
            if uid in errors:
                r['first']=None
            cases.append(c)
            log.append(r)
    p=plan(*cases)
    p['source_checked']=True
    data=(*pack(p),*pack(log),*pack(seals))
    return gate.filled(strict_json((gate.HERE/'series-g70.json').read_bytes()),
                       data[1],data[3]),data


def target(c,r):
    for side in c['reviews']:
        side['expected']=deepcopy(r['first'])


class CrossCheck(unittest.TestCase):
    def test_q9_negative_reference_control(self):
        c,r,s=item(9)
        r['first']['pullback']=point('02:30','106')
        target(c,r)
        self.assertEqual(score(c,r,s)['correct'],1)  # V71 by itself
        with self.assertRaisesRegex(ValueError,'outside scored interval'):
            preflight(plan(c))

    def test_q9_first_scored_bar_and_alias(self):
        c,r,s=item(9)
        preflight(plan(c))
        r['first']['pullback']['open']='2026-12-01T05:00:00+02:00'
        self.assertEqual(score(c,r,s)['correct'],1)
        r['first']['pullback']['open']=time_at('02:30')
        self.assertEqual(score(c,r,s)['replacement'],1)

    def test_q9_falling_and_equivalent(self):
        c,r,s=item(9)
        r['first'].update(origin=point('01:00','115'),peak=point('02:00','105'),
                          pullback=point('03:00','109'),part=2,whole=5)
        target(c,r)
        preflight(plan(c))
        r['first'].update(part=16,whole=40)
        self.assertEqual(score(c,r,s)['correct'],1)
        r['first'].update(part=4,whole=105)
        self.assertEqual(score(c,r,s)['replacement'],1)

    def test_q9_right_boundary(self):
        c,r,_=item(9)
        r['first']['pullback']['open']=c['end']
        target(c,r)
        with self.assertRaises(ValueError):
            preflight(plan(c))

    def test_q10_equivalent_instant_wrong_receipt(self):
        c,r,s=item(10)
        c['before']='2026-12-01T05:30:00+02:00'
        with self.assertRaisesRegex(ValueError,'receipt'):
            score(c,r,s)

    def test_q10_exact_cut(self):
        c,r,s=item(10)
        r['first']['first']=dict(r['first']['later'],confirm=c['before'])
        s['locked'][c['id']]=seal_first(s['session'],c['id'],c['before'],r['first']['first'])
        target(c,r)
        with self.assertRaises(ValueError):
            score(c,r,s)

    def test_q12_completed_hour(self):
        c,r,s=item(12)
        r['first']['periods']['1h']=dict(label='HH',tf='1h',point=time_at('02:00'),
                                         confirm=time_at('03:00'),price='100')
        target(c,r)
        self.assertEqual(score(c,r,s)['correct'],1)
        r['first']['periods']['1h']['confirm']=time_at('04:00')
        self.assertEqual(score(c,r,s)['replacement'],1)

    def test_q12_closed_at_boundary(self):
        c,r,s=item(12)
        c['end']=time_at('05:00')
        r['first']['periods']['1h']=dict(label='HH',tf='1h',point=time_at('02:00'),
                                         confirm=time_at('04:00'),price='100')
        target(c,r)
        self.assertEqual(score(c,r,s)['correct'],1)

    def test_joint(self):
        series,inputs=series_fixture(['5.1-001','5.2-001'])
        self.assertEqual(recompute(series,inputs,'test-only'),[])
        with self.assertRaisesRegex(ValueError,'wrong session'):
            recompute(series,inputs,'other')
        series,inputs=series_fixture(['5.1-001','5.1-002'])
        self.assertIn('вопрос 5.1: ниже 99%',recompute(series,inputs,'test-only'))

    def test_exact_threshold(self):
        series,inputs=series_fixture()
        series['порог']=[99.0,100]
        with self.assertRaisesRegex(ValueError,'exact threshold'):
            recompute(series,inputs,'test-only')

    def test_q9_wait_reason(self):
        c,r,s=item(9)
        r['first']={'wait':'no_origin'}
        target(c,r)
        preflight(plan(c))
        self.assertEqual(score(c,r,s)['correct'],1)
        r['first']={'wait':'no_peak'}
        self.assertEqual(score(c,r,s)['replacement'],1)

    def test_changed_bytes(self):
        series,inputs=series_fixture()
        for i in [0,2,4]:
            data=list(inputs)
            data[i]+=b' '
            with self.assertRaisesRegex(ValueError,'different bytes'):
                recompute(series,data,'test-only')


if __name__=='__main__':
    unittest.main()
