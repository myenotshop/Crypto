"""Additional synthetic counterexamples; no real profiles or markets."""
import json, os, unittest
from pathlib import Path
from unittest.mock import patch
import test_training_choice as tc
import training_choice as c
import training_start as t

class Integrity(tc.Choice):
    # Reuse isolated fixture and session without inheriting old tests.
    def test_bad_json_kind_and_pin(self):
        folder=self.work/'t'
        def create(a,s,p):
            n=s.new(); return n,s.read(n)[0]
        n,pin=self.session('new',folder,create)
        mark=json.loads((folder/t.MARK).read_bytes())['id']
        target=folder/c.CHOICES/f'{n}.json'
        for kind,p in (([],pin),({},pin),('enter',''),('enter','q'*64)):
            with self.subTest(kind=kind,pin=p):
                target.write_bytes(c.receipt(mark,n,p,kind))
                def check(a,s,path):
                    self.assertEqual(s.choice(n)['state'],'damaged')
                    with self.assertRaises(c.ChoiceRefused): s.reveal(n,expected_pin=pin)
                self.session('open',folder,check)
                self.assertFalse(self.started(folder,n))
    def test_unknown_episode_and_wrong_pin_report_damaged(self):
        folder=self.work/'t'
        def during(a,s,p):
            n=s.new(); pin=s.read(n)[0]
            mark=json.loads((folder/t.MARK).read_bytes())['id']
            for name,wrong in ((n,'f'*64),('20000101-000000-0000000000',pin)):
                target=folder/c.CHOICES/f'{name}.json'
                target.write_bytes(c.receipt(mark,name,wrong,'enter'))
                self.assertEqual(s.choice(name)['state'],'damaged')
                with self.assertRaises(c.ChoiceRefused): s.choose(name,wrong,'enter')
                self.assertFalse(self.started(folder,name))
        self.session('new',folder,during)
    def test_post_reveal_receipt_changed_or_removed(self):
        folder=self.work/'t'
        def during(a,s,p):
            n=s.new(); pin=s.read(n)[0]
            original=s.choose(n,pin,'skip'); result=s.reveal(n,expected_pin=pin)
            return n,pin,original,result
        n,pin,original,result=self.session('new',folder,during)
        mark=json.loads((folder/t.MARK).read_bytes())['id']
        target=folder/c.CHOICES/f'{n}.json'; raw=target.read_bytes()
        for changed in (c.receipt(mark,n,pin,'enter'),None):
            with self.subTest(changed=changed):
                if changed: target.write_bytes(changed)
                else: target.unlink()
                def again(a,s,p):
                    self.assertEqual(s.read(n)[1],result)
                    self.assertEqual(s.choice(n)['state'],'damaged')
                    with self.assertRaises(c.ChoiceRefused): s.choose(n,pin,'enter')
                    self.assertEqual(s.read(n)[1],result)
                self.session('open',folder,again)
                if changed is None: target.write_bytes(raw)
        target.write_bytes(raw)
        self.assertEqual(self.session('open',folder,lambda a,s,p:s.choice(n)),original)
    def test_reveal_anchor_binding_before_future(self):
        folder=self.work/'t'
        def during(a,s,p):
            n=s.new(); pin=s.read(n)[0]; got=s.choose(n,pin,'enter')
            # This inspection runs exactly at first access to future, not after.
            observe=a.case.reveal
            def check(*args,**kw):
                anchor=folder/c.CHOICES/f'{n}.reveal.json'
                self.assertTrue(anchor.is_file())
                self.assertIn(got['receipt'].encode(),anchor.read_bytes())
                return observe(*args,**kw)
            with patch.object(a.case,'reveal',side_effect=check):
                result=s.reveal(n,expected_pin=pin)
            self.assertTrue(result)
        self.session('new',folder,during)

    def test_interruption_before_engine_and_reopen(self):
        folder=self.work/'t'
        def first(a,s,p):
            n=s.new(); pin=s.read(n)[0]; got=s.choose(n,pin,'skip')
            # The wrapper's anchor is durable before the old engine starts.
            with patch.object(type(s).__mro__[1], 'reveal', side_effect=OSError('interrupted before engine')):
                with self.assertRaises(OSError): s.reveal(n,expected_pin=pin)
            self.assertFalse(self.started(folder,n))
            return n,pin,got
        n,pin,got=self.session('new',folder,first)
        anchor=folder/c.CHOICES/f'{n}.reveal.json'
        raw=anchor.read_bytes()
        before=anchor.stat()
        target=folder/c.CHOICES/f'{n}.json'
        original=target.read_bytes()
        mark=json.loads((folder/t.MARK).read_bytes())['id']
        target.write_bytes(c.receipt(mark,n,pin,'enter'))
        def reject(a,s,p):
            self.assertEqual(s.choice(n)['state'],'damaged')
            with patch.object(a.case,'reveal',side_effect=AssertionError('future read')):
                with self.assertRaises(c.ChoiceRefused): s.reveal(n,expected_pin=pin)
            self.assertFalse(self.started(folder,n))
        self.session('open',folder,reject)
        target.write_bytes(original)
        def resume(a,s,p):
            self.assertEqual(s.choice(n),got)
            return s.reveal(n,expected_pin=pin)
        self.assertTrue(self.session('open',folder,resume))
        self.assertEqual(anchor.read_bytes(),raw)
        self.assertEqual(anchor.stat().st_ino,before.st_ino)
        self.assertEqual(anchor.stat().st_mtime_ns,before.st_mtime_ns)

    def test_candidate_old_format2_result_is_not_attested(self):
        folder=self.work/'t'
        def first(a,s,p):
            n=s.new(); pin=s.read(n)[0]; s.choose(n,pin,'skip')
            return n,pin,s.reveal(n,expected_pin=pin)
        n,pin,res=self.session('new',folder,first)
        # Simulate the earlier candidate: it did not have this independent anchor.
        (folder/c.CHOICES/f'{n}.reveal.json').unlink()
        def again(a,s,p):
            self.assertEqual(s.choice(n)['state'],'damaged')
            self.assertEqual(s.read(n)[1],res)
            self.assertFalse((folder/c.CHOICES/f'{n}.reveal.json').exists())
            with self.assertRaises(c.ChoiceRefused): s.reveal(n,expected_pin=pin)
        self.session('open',folder,again)

# Only extra tests; inherited setup/test helper is intentionally reused.
for name in tuple(vars(tc.Choice)):
    if name.startswith('test_'): setattr(Integrity,name,None)
if __name__=='__main__': unittest.main()
