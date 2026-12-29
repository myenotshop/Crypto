"""Run beside EnotStartup.py and Enot.html with python -m unittest -v test_start_cycle.
Temporary files and a private ephemeral loopback port. No Windows settings or real profile.
"""
import http.client
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest

import EnotStartup as app

# Only redirect test paths, port and the Chrome launch. run(), bind, HTTP,
# creation of the backup and the one-time handoff logic are the shipped code.
CHILD = """
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import EnotStartup as app

base = Path(sys.argv[1])
port = int(sys.argv[2])
def chrome(argv, cwd):
    assert argv == ['test-chrome', 'http://127.0.0.1:8747/start']
    assert Path(cwd) == base
    with (base / 'opens').open('a') as f:
        f.write('start\\n')
real_build = app.build
with patch.multiple(app, ROOT=base, SETTINGS=base/'settings', LOG=base/'log',
                    build=lambda cfg: real_build(cfg, port),
                    subprocess=SimpleNamespace(Popen=chrome)):
    app.run()
"""

class Lifecycle(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.original = json.dumps(dict(v=1, engine='cd62582ebb12', since=10000,
            symbol='BTCUSDT', tf='1h', events=[dict(type='enter', t=20000)],
            state=dict(cursor=20000, pos=dict(d=1, qty=1)))).encode()
        self.ref = self.base/'journal.json'
        self.ref.write_bytes(self.original)
        cfg = dict(reference=str(self.ref), folder=str(self.base), hash=app.digest(self.original),
                   chrome='test-chrome')
        (self.base/'settings').write_text(json.dumps(cfg), encoding='utf8')
        self.blocker = socket.socket()
        self.addCleanup(self.blocker.close)
        self.blocker.bind(('127.0.0.1', 0))
        self.blocker.listen()
        self.port = self.blocker.getsockname()[1]
        self.flag = self.base/'EnotHandoff.once'

    def start(self):
        self.child = subprocess.Popen([sys.executable, '-c', CHILD, str(self.base), str(self.port)],
                                      cwd=Path(__file__).resolve().parent)
        self.addCleanup(self.finish, self.child)
        self.wait_line('waiting')

    def finish(self, proc):
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)

    def wait_line(self, state):
        # The server enforces exclusive binding. After a real HTTP connection
        # a recently closed socket can remain in TIME_WAIT for ~60s on Linux.
        begin = time.monotonic()
        end = begin + (95 if state == 'ready' else 8)
        line = state+' '+str(self.child.pid)
        while time.monotonic() < end:
            self.assertIsNone(self.child.poll())
            log = self.base/'log'
            if log.exists() and line in log.read_text(encoding='utf8'):
                print(state, self.child.pid, round(time.monotonic()-begin,2), flush=True)
                return
            time.sleep(.05)
        self.fail('missing event '+line)

    def check_start(self, opens):
        self.wait_line('ready')
        c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=4)
        try:
            for path, expected in [('/health', b'Enot.Local.8747 v2'), ('/start', app.PAGE),
                                   ('/Enot.html', app.APP.read_bytes())]:
                c.request('GET', path)
                r = c.getresponse()
                self.assertEqual(r.status, 200)
                self.assertEqual(r.read(), expected)
        finally:
            c.close()
        trace = self.base/'opens'
        self.assertEqual(trace.read_text().splitlines() if trace.exists() else [], ['start']*opens)
        self.assertEqual(self.ref.read_bytes(), self.original)

    def save(self):
        c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=4)
        try:
            c.request('POST','/backup',self.original,
                      {'Origin':'http://127.0.0.1:'+str(self.port),'Content-Type':'application/json'})
            r = c.getresponse()
            self.assertEqual(r.status, 200)
            receipt = json.loads(r.read())
            self.assertTrue(receipt['reread'])
            backup = self.base/receipt['file']
            self.assertEqual(backup.read_bytes(),self.original)
            return backup
        finally:
            c.close()

    def test_occupied_then_handoff_then_normal_restart(self):
        self.flag.touch()
        self.start()
        self.assertFalse(self.flag.exists())
        self.assertFalse((self.base/'opens').exists())
        self.assertNotIn('ready', (self.base/'log').read_text())
        self.blocker.close()
        self.check_start(0)
        backup = self.save()
        self.finish(self.child)
        print("port after HTTP restart",self.port,flush=True)
        self.start()
        self.check_start(1)
        self.assertNotEqual(backup,self.save())
        self.assertEqual(backup.read_bytes(),self.original)

    def test_stale_handoff_does_not_hide_launch(self):
        self.flag.touch()
        old = time.time()-300
        os.utime(self.flag,(old,old))
        self.blocker.close()
        self.start()
        self.check_start(1)
        self.assertFalse(self.flag.exists())

if __name__ == '__main__':
    unittest.main()
