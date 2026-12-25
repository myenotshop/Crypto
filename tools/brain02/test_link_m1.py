import copy
import json
import tempfile
import unittest
from pathlib import Path
import fixture as fx
from link_m1 import inspect, SOURCE
from journal import Journal, load, with_confirmation

T = 1800000000000
S = 'STRKUSDT'
ID = 's:card-' + S


def event(status='early', ms=500, price=112):
    return dict(symbol=S, bar=T, interval='1m', status=status, dir=1,
                tick=dict(local=T+ms, exchange=T+ms-1, origin=T, price=price,
                          received=ms, frame=ms+32, frameMs=32))


def sample():
    with tempfile.TemporaryDirectory() as folder:
        j = Journal(':memory:', lambda: T+60101)
        try:
            market = json.loads(json.dumps(fx.market('s', T)).replace('TEST-A', S))
            market[1]['source'] = SOURCE
            for row in market:
                j.add(row)
            item = fx.card('s', S, T+60100, action='pass', **fx.EMPTY)
            quote = dict(symbol=S, source=SOURCE, value=98, event_ms=T+60000,
                         available_ms=T+60001, verified_ms=T+60005)
            j.add(with_confirmation(item, [quote]))
            p = Path(folder)/'export.jsonl'
            return load(p,j.export(p))
        finally:
            j.close()


class Link(unittest.TestCase):
    def setUp(self):
        self.rows = sample()

    def link(self, *events):
        return inspect(self.rows, dict(v=1,events=list(events)), ID, T)

    def test_explicit_skip_is_not_proof_of_view(self):
        before=copy.deepcopy(self.rows)
        data=self.link(event(),event('cancelled',60001,98))
        self.assertEqual(data['action'],'pass')
        self.assertIsNone(data['viewed_by_user'])
        self.assertEqual(data['timeline'][0]['frame_estimate_ms'],T+532)
        self.assertEqual(self.rows,before)
        self.assertNotIn('price',data['timeline'][0])

    def test_late_received_old_exchange_and_same_millisecond(self):
        a,b=event(ms=60101),event(ms=60100)
        a['tick']['exchange']=b['tick']['exchange']=T+100
        self.assertEqual(self.link(a,b),self.link())

    def test_frames_after_cutoff_are_unknown(self):
        for how in (None, 60100, 60300):
            a=event(ms=60080)
            a['tick']['frame']=how
            self.assertIsNone(self.link(a)['timeline'][0]['frame_estimate_ms'])

    def test_identity_and_duplicate(self):
        a=event()
        self.assertEqual(self.link(a,dict(a,symbol='OTHERUSDT'),dict(a,bar=T-60000),a),self.link(a))
        with self.assertRaises(ValueError):
            self.link(a,event(price=111))

    def test_hole_or_missing_prefix(self):
        self.assertEqual(self.link()['coverage'],'empty')
        self.assertEqual(self.link(event('confirmed',60001))['coverage'],'partial')
        gap=event('unknown',1000)
        gap['tick']=dict(local=T+1000,exchange=None,reason='closed')
        self.assertEqual(self.link(event(),gap)['coverage'],'partial')

    def test_recheck_has_no_retrospective_effect(self):
        before=self.link(event())
        self.rows.append(fx.base('s','recheck','gap',T+61000,card=ID,input='confirmation',verdict='gap',evidence_ref='test'))
        after=self.link(event())
        self.assertTrue(after.pop('confirmation_revoked_later'))
        self.assertFalse(before.pop('confirmation_revoked_later'))
        self.assertEqual(after,before)

    def test_wrong_session_or_source(self):
        for field,other in [('source','spot'),('session','other'),('mode','shadow')]:
            self.rows=sample()
            self.rows[1][field]=other
            with self.assertRaises(ValueError):
                self.link(event())

    def test_mixed_tabs_and_out_of_order(self):
        a=event(ms=1100);b=event(ms=1300)
        with self.assertRaises(ValueError):
            self.link(b,a)
        b['tick']['origin']-=20000
        with self.assertRaises(ValueError):
            self.link(a,b)
