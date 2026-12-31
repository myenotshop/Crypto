from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
from recorder72 import record_pair
from paired71 import digest,encode
from test_paired71 import item,score

class Recorder(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.c,self.r,self.s=item(10)
        self.p=Path(self.tmp.name)/digest([self.s['session'],self.c['id']])
        self.a=(self.tmp.name,self.s['session'],self.c['id'],self.c['before'],['visible'])
    def test_order(self):
        seen=[]
        def player(data):
            seen.append(data)
            return encode(self.r['first']['first' if len(seen)==1 else 'later'])
        def reveal():
            self.assertTrue((self.p/'first.json').is_file())
            self.assertEqual(len(seen),1)
            return ['more']
        row,h=record_pair(*self.a,reveal,player)
        self.assertEqual(seen,[b'["visible"]',b'["more"]'])
        self.assertEqual(h,self.s['locked'][self.c['id']])
        self.assertEqual(score(self.c,row,self.s)['correct'],1)
        with self.assertRaises(FileExistsError):record_pair(*self.a,reveal,player)
    def test_first_bad(self):
        with self.assertRaises(ValueError):record_pair(*self.a,lambda:self.fail(),lambda x:b'bad')
        self.assertFalse((self.p/'second-prompt.json').exists())
        with self.assertRaises(FileExistsError):record_pair(*self.a,lambda:self.fail(),lambda x:b'null')
    def test_change(self):
        def reveal():
            (self.p/'first.json').write_bytes(b'{}')
            return ['more']
        with self.assertRaises(ValueError):record_pair(*self.a,reveal,lambda x:b'null')
        self.assertFalse((self.p/'answer.json').exists())
    def test_failure(self):
        def reveal():raise OSError()
        with self.assertRaises(OSError):record_pair(*self.a,reveal,lambda x:b'null')
        self.assertTrue((self.p/'first.json').exists())
