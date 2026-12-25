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


def sample(source=SOURCE):
    with tempfile.TemporaryDirectory() as folder:
        j = Journal(':memory:', lambda: T+60101)
        try:
            market = json.loads(json.dumps(fx.market('s', T)).replace('TEST-A', S))
            market[1]['source'] = source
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
        r=self.link(a,b)
        self.assertEqual(r["timeline"],[])
        self.assertTrue(r["order_uncertain"])
        self.assertEqual(r["coverage"],"partial")
        self.assertEqual(self.link(a),self.link())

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


class BoundSession(unittest.TestCase):
    def setUp(self):
        from link_m1 import binding_source
        self.b=dict(tab="aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee", mode="fixture",source=SOURCE)
        self.bind=dict(self.b,stream=1,through=0,symbol=S)
        self.rows=sample(binding_source(self.bind,S,"fixture"))

    def e(self, n, stream=1, ms=None, **updates):
        a=dict(event(ms=ms or 400*n),**self.b,stream=stream,seq=n)
        a.update(updates)
        return a

    def parse(self,*events,through=None,**extra):
        end=through if through is not None else events[-1]["seq"] if events else 0
        packet=dict(self.b,events=list(events),through=end,v=2)
        packet.update(extra)
        return inspect(self.rows,packet,ID,T)

    def test_tab_restart_rejected(self):
        new_tab="bbbbbbbb-bbbb-4ccc-8ddd-eeeeeeeeeeee"
        with self.assertRaises(ValueError):
            self.parse(self.e(1,tab=new_tab),tab=new_tab)
        with self.assertRaises(ValueError):
            self.parse(self.e(1),self.e(2,tab=new_tab))

    def test_mode_and_source(self):
        for other in (dict(mode="shadow"),dict(source="spot"),dict(mode="replay")):
            with self.assertRaises(ValueError):
                self.parse(self.e(1,**other),**other)
        with self.assertRaises(ValueError):
            self.parse(self.e(1),v=1)

    def test_switch_and_revisit(self):
        data=self.parse(self.e(1),self.e(2,2,symbol="SOLUSDT"),self.e(3,3))
        self.assertTrue(data["bound_session"])
        self.assertEqual(len(data["timeline"]),1)
        with self.assertRaises(ValueError):
            self.parse(self.e(1),self.e(2,symbol="SOLUSDT"))

    def test_prefix_and_hole(self):
        for data in (self.parse(self.e(2)),self.parse(self.e(1),self.e(3))):
            self.assertTrue(data["sequence_gap"])
            self.assertEqual(data["coverage"],"partial")

    def test_conflicts_and_duplicates(self):
        a=self.e(1)
        self.assertEqual(self.parse(a),self.parse(a,a))
        with self.assertRaises(ValueError):
            self.parse(a,self.e(1,ms=600))
        with self.assertRaises(ValueError):
            self.parse(a,through=2)

    def test_snapshot_cursor(self):
        from link_m1 import binding_source
        self.rows=sample(binding_source(dict(self.bind,through=3),S,"fixture"))
        data=self.parse(self.e(2),self.e(3),self.e(4))
        self.assertFalse(data["sequence_gap"])
        self.assertEqual([r["received_ms"] for r in data["timeline"]],[T+1600])
        with self.assertRaises(ValueError):
            self.parse(self.e(2))

    def test_clock_reset(self):
        a=self.e(2)
        a["tick"]["origin"]-=80
        with self.assertRaises(ValueError):
            self.parse(self.e(1),a)
        with self.assertRaises(ValueError):
            self.parse(self.e(1,ms=700),self.e(2,ms=600))

    def test_execution_is_not_external_demand(self):
        a=self.e(1)
        a["tick"].update(own_buy=True,external_demand=True,qty=123)
        self.assertIsNone(self.parse(a)["external_demand"])
        self.assertEqual(self.parse(a),self.parse(self.e(1)))
