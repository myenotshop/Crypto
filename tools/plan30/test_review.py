"""Regressions from the independent review of c0c45af, using synthetic inputs."""
import json
import unittest
from card import EXAMPLE, Snapshot, mapping, screen
from entry import ROOT, answer, stream
from hand import Book

ROWS=[('AAA',2,60100),('BBB',1,60100)]


class Review(unittest.TestCase):
    def test_source_binding(self):
        for change,snap in [
            ({'snapshot_id':'later'},Snapshot()),
            ({'snapshot_id':'later'},Snapshot(sid='later',received=60300)),
            ({},Snapshot(price='101')), ({},Snapshot(symbol='BBB')),
            ({},None)]:
            result=screen(ROWS,dict(EXAMPLE,**change),refs=mapping(),snapshot=snap)
            self.assertEqual(result['state'],'unknown')
        self.assertEqual(screen(ROWS,EXAMPLE,refs=mapping(),snapshot=Snapshot())['state'],'entry')

    def test_ban_across_modes(self):
        b=Book()
        def view(changes=None,**kwargs):
            return b.card(ROWS,dict(EXAMPLE,**(changes or {})),refs=mapping(),
                          snapshot=Snapshot(),**kwargs)
        self.assertEqual(view()['state'],'manage')
        b.close('pc','p2',1,'request')
        b.fill('p2','e','1',order='request')
        self.assertEqual(view()['state'],'unknown')
        self.assertTrue(b.reconcile('p2',account='B',version=2,qty=0,trades=True,
                                    orders=True,protection=False))
        b=b.restart('p2')
        for mode in ('manual','auto_paper'):
            b.mode=mode
            for key in ('r1','renamed'):
                self.assertEqual(view(dict(idea_id=key))['state'],'cancelled')
                self.assertFalse(view(dict(idea_id=key))['mock_only'])
            for k in ('new_fact','risk','permission'):
                args=dict(new_fact=60100,risk=True,permission=True)
                args[k]=False
                self.assertEqual(view(**args)['state'],'cancelled')
            for t in (True,1999,2000,60201):
                self.assertEqual(view(new_fact=t,risk=True,permission=True)['state'],'cancelled')
            self.assertEqual(view(new_fact=60100,risk=True,permission=True)['state'],'entry')
        b.paused=True
        self.assertEqual(view(new_fact=60100,risk=True,permission=True)['state'],'wait')

    def test_missing_receipt(self):
        b=Book()
        self.assertEqual(b.card(ROWS,EXAMPLE,refs=mapping(),snapshot=Snapshot(),
                                external_confirmed=False)['reason'],'no_external_receipt')

    def test_revocation(self):
        b=Book()
        b.revoked.add('pc')
        self.assertEqual(b.close('pc','p2',1,'one'),'denied')
        self.assertEqual(b.close('phone','p2',1,'two'),'closing')

    def test_add_version(self):
        b=Book()
        self.assertFalse(b.add('p2','late',expected_version=0))
        self.assertTrue(b.add('p2','current',expected_version=1))

    def test_reasons(self):
        cases=[(ROWS[:1],'incomplete'),(ROWS+[('ZZZ',1,60100)],'duplicate_or_foreign'),
               ([('AAA',1,55199),ROWS[1]],'stale'),(None,'no_snapshot')]
        for rows,reason in cases:
            r=screen(rows,EXAMPLE,refs=mapping())
            self.assertEqual(r['reason'],reason)
            if reason=='incomplete':
                self.assertEqual(r['missing'],['BBB'])
        self.assertEqual(screen([('AAA',1,55200),ROWS[1]],EXAMPLE,refs=mapping())['state'],'entry')

    def test_hourly_cutoff_and_missing_time(self):
        rows=stream(json.loads((ROOT/'prefix.json').read_text()))
        with self.assertRaisesRegex(ValueError,'availability'):
            answer([(60000,None,rows[0][2])]+rows[1:],180000)
        with self.assertRaisesRegex(ValueError,'H1'):
            answer(rows,180000,hourly=(0,180001,'up'))
        self.assertEqual(answer(rows,180000,hourly=(0,180000,'down'))['focus'],'neutral')

    def test_scaled_family(self):
        bars=json.loads((ROOT/'prefix.json').read_text())
        scaled=[[v*7.3 for v in bar] for bar in bars]
        result=answer(stream(scaled),180000,levels=(97*7.3,104*7.3),upper=102.6*7.3)
        self.assertFalse(result['exam_eligible'])
        self.assertEqual(result['reason'],'upper_touch')

    def test_no_signal_preserves_obligation(self):
        b=Book()
        for proposal in [None,{},dict(EXAMPLE,symbol='ZZZ')]:
            self.assertEqual(b.card(None,proposal,refs=None,snapshot=None)['state'],'manage')
        b.close('pc','p2',1,'x')
        self.assertEqual(b.restart('p2').card(None,None,refs=None,snapshot=None)['state'],'unknown')

    def test_second_request_key_bound_to_first_position(self):
        from hand import Position
        b=Book()
        b.close('pc','p2',1,'x')
        b.close('phone','p2',1,'y')
        b.pos['p3']=Position('B','p3','enot')
        self.assertEqual(b.close('phone','p3',1,'y'),'conflict')
        self.assertFalse(b.add('p3','y',expected_version=1))
        self.assertEqual(len(b.commands),1)
        self.assertEqual(b.pos['p3'].state,'open')

    def test_repeat_policy(self):
        b=Book()
        b.close('pc','p2',1,'request')
        b.fill('p2','e','1',order='request')
        self.assertTrue(b.reconcile('p2',account='B',version=2,qty=0,trades=True,
                                    orders=True,protection=False))
        for t in (None,True,2000,2001,60200,60201):
            kwargs=dict(new_fact=t,risk=True,permission=True)
            allowed=b.can_enter(b.pos['p2'],decided_ms=60200,**kwargs)
            display=b.card(ROWS,dict(EXAMPLE,anchor='rename'),refs=mapping(),
                           snapshot=Snapshot(anchor='rename'),**kwargs)
            self.assertEqual(allowed,t in (2001,60200))
            self.assertEqual(display['state']=='entry',allowed)

    def test_same_price(self):
        for value in ('100.0','100.00','100'):
            self.assertEqual(screen(ROWS,EXAMPLE,refs=mapping(),snapshot=Snapshot(price=value))['state'],'entry')
