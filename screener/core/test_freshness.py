"""Only synthetic journals in a temporary directory. No user or browser files."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import EnotStartup as app

ENTER={'type':'enter','t':3}
EXIT={'type':'exit','t':5}
def journal(cursor, events=None, **extras):
    return json.dumps(dict(v=1,engine='cd62582ebb12',since=10000000,tf='1h',symbol='BTCUSDT',
                           events=[ENTER] if events is None else events, state=dict(cursor=cursor),**extras))

class Fresh(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir=Path(temp.name)
        self.ref=self.dir/'previous.json'
        self.ref.write_bytes(journal(2345).encode())
        self.cfg=dict(folder=str(self.dir),reference=str(self.ref),hash=app.digest(self.ref.read_bytes()))
    def tearDown(self):
        self.assertEqual(self.ref.read_bytes(),journal(2345).encode())
    def save(self,raw):
        receipt=app.local_copy(self.cfg,raw)
        path=self.dir/receipt['file']
        self.assertEqual(path.read_bytes(),raw.encode())
        self.assertTrue(receipt['reread'])
        return path
    def reject(self,raw):
        before={p:p.read_bytes() for p in self.dir.glob('*.json')}
        with self.assertRaises((ValueError,OSError)):
            app.local_copy(self.cfg,raw)
        self.assertEqual(before,{p:p.read_bytes() for p in self.dir.glob('*.json')})
    def test_2347_then_2346(self):
        self.save(journal(2347,[ENTER,EXIT]))
        for _ in range(3):
            self.reject(journal(2346))
            self.reject(journal(2344))
    def test_missing_exit_or_conflict(self):
        current=journal(2347,[ENTER,EXIT])
        self.save(current)
        self.reject(journal(2348))
        self.reject(journal(2348,[ENTER,dict(EXIT,t=6)]))
        self.reject(journal(2347,[ENTER,EXIT],extra=True))
        self.save(current)
        self.save(journal(2349,[ENTER,EXIT]))
    def test_legacy_mtime_and_trials(self):
        newest=self.dir/'enot-trial-v1-2026-01-01-000000.json'
        newest.write_text(journal(2347,[ENTER,EXIT]))
        os.utime(newest,(100,100))
        (self.dir/'enot-trial-v1-2026-02-02-000000.json').write_text(journal(2346))
        (self.dir/'enot-trial-v1-other.json').write_text(journal(3000).replace('BTCUSDT','ETHUSDT'))
        self.reject(journal(2346))
        self.save(journal(2348,[ENTER,EXIT]))
    def test_equal_cursor_conflict_on_disk(self):
        for i in (0,1):
            (self.dir/f'enot-trial-v1-{i}.json').write_text(journal(2347,extra=i))
        self.reject(journal(2348))
    def test_preserve_history_after_restart(self):
        self.save(journal(2347,[ENTER,EXIT]))
        r=subprocess.run([sys.executable,'-c',
            'import EnotStartup as a,sys,json\ntry: a.local_copy(json.loads(sys.argv[1]),sys.argv[2])\nexcept ValueError: sys.exit(17)',
            json.dumps(self.cfg),journal(2346)],cwd=Path(__file__).resolve().parent)
        self.assertEqual(r.returncode,17)
    def test_rotation(self):
        skips=[dict(type='skip',t=i) for i in range(300)]
        self.save(journal(2347,[ENTER]+skips))
        self.reject(journal(2348,[ENTER,EXIT]))
        self.reject(journal(2348,[ENTER]+skips[1:]+[EXIT],forgotten=1))
        self.save(journal(2348,[ENTER]+skips[1:]+[dict(type='skip',t=300),EXIT],forgotten=1))
    def test_corrupt_or_lost_head(self):
        x=self.save(journal(2347,[ENTER,EXIT]))
        x.write_text(journal(2346))
        self.reject(journal(2346))
        x.unlink()
        self.reject(journal(2346))
    def test_history_and_nonfinite(self):
        self.reject(journal(2348,[dict(ENTER,t=49)]))
        self.reject(journal(2348,extra=float('nan')))
        self.reject(journal(2348).replace('"cursor": 2348','"cursor": 2348, "cursor": 2349'))
    def test_failed_receipt_then_older(self):
        self.save(journal(2346))
        real=app.atomic_bytes
        def write(path,data):
            if path.suffix=='.receipt':
                raise OSError('power lost after export')
            real(path,data)
        with patch.object(app,'atomic_bytes',side_effect=write), self.assertRaises(OSError):
            app.local_copy(self.cfg,journal(2348,[ENTER,EXIT]))
        self.reject(journal(2347))
        self.save(journal(2349,[ENTER,EXIT]))
    def test_real_position(self):
        def real(c,pos,eq,events):
            j=json.loads(journal(c,events))
            j['state'].update(pos=pos,equity=eq)
            return json.dumps(j)
        pos={'t':3,'qty':1}
        self.save(real(2346,pos,1000,[ENTER]))
        self.reject(real(2347,None,1000,[ENTER]))
        self.reject(real(2347,pos,990,[ENTER]))
        self.reject(real(2348,None,1000,[ENTER,dict(EXIT,equity=990)]))
        self.save(real(2348,None,990,[ENTER,dict(EXIT,equity=990)]))
    def test_failed_write(self):
        previous=self.save(journal(2346))
        with patch.object(app.os, 'fsync',side_effect=OSError('disk full')):
            self.reject(journal(2348))
        self.assertEqual(previous.read_text(),journal(2346))
        self.save(journal(2347))
if __name__=='__main__': unittest.main()
