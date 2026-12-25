"""Real localhost fixture handler and a temporary database. No live input."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import threading
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from http.client import RemoteDisconnected

import test_paper_m1_result as data
from mono_gate import canonical
from paper_m1_result import digest
import paper_frames as frames


def chain():
    price = data.market(1,{2:'100.37',5:'101.93'})
    other = lambda n: price(n-5)
    scans = [data.snap(n,[('ETHUSDT',price)] + ([('SOLUSDT',other)] if n>=5 else []))
             for n in (0,2,5,7)]
    packets = []
    for n, state in zip((0,2,5,7),data.paper(scans)[0]):
        rows = state['log'][1:] if n==7 else state['log']
        mark = data.bar(other,n,'SOLUSDT') if n==7 else data.bar(price,n)
        packets.append(dict(journal='qa',last=state['last'],recorded_at=state['last']+3000,
                            previous=packets[-1]['last'] if packets else 0,
                            rows=rows,closes=[mark] if n else [],
                            plan_sha256=digest(packets[2 if n==7 else 0]['rows'][-1]) if n else None))
    return packets


def alter(db, packet):
    obj = json.loads(canonical(packet))
    obj['closes'][0]['close'] = '105'
    row = obj['rows'][0]
    ratio = 105 / row['entry']
    row.update(exit=105,gross=100*(ratio-1),fees=.05*(1+ratio),slip=.02*(1+ratio),
               net=100*(ratio-1)-.07*(1+ratio))
    db.execute("UPDATE fixture_paper_frames SET packet=? WHERE minute=?",(canonical(obj),obj['last']))


def serve(path, stage):
    from integration_app import make
    server = make(path,Path.cwd())
    if stage=='before':
        def stop_at_commit(sql):
            if sql.strip().upper()=='COMMIT':
                os._exit(71)
        server.ledger.db.set_trace_callback(stop_at_commit)
    if stage=='after':
        server.RequestHandlerClass.out = lambda *args: os._exit(72)
    print(server.server_port,flush=True)
    server.serve_forever()


class Restore(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/'only-test.sqlite'
        self.steps = chain()

    def request(self, packet=None, stage='normal'):
        with subprocess.Popen([sys.executable,'-B',__file__,'serve',str(self.path),stage],
                              stdout=subprocess.PIPE,text=True) as proc:
            try:
                port = int(proc.stdout.readline())
                url = f'http://127.0.0.1:{port}/api/bridge/paper'
                req = (Request(url,canonical(packet).encode(),{'Content-Type':'application/json'})
                       if packet else url+'/qa')
                try:
                    with urlopen(req,timeout=5) as response:
                        return response.status,json.load(response)
                except HTTPError as e:
                    with e:
                        return e.code,json.load(e)
                except RemoteDisconnected:
                    self.assertIn(stage,('before','after'))
                    return proc.wait(timeout=5),None
            finally:
                if proc.poll() is None:
                    proc.terminate()

    def test_interrupted_write(self):
        for i, step in enumerate(self.steps):
            self.assertEqual(self.request(step,'before')[0],71)
            self.assertEqual(self.request()[1]['state']['last'],step['previous'])
            self.assertEqual(self.request(step,'after')[0],72)
            current = self.request()
            self.assertEqual(current[0],200)
            self.assertEqual(current[1]['state']['last'],step['last'])
            self.assertEqual(current,self.request(step))
            self.assertEqual(self.request(dict(step,recorded_at=step['recorded_at']+1))[0],409)
            with sqlite3.connect(self.path) as db:
                self.assertEqual(db.execute('PRAGMA integrity_check').fetchone(),('ok',))
                self.assertEqual(db.execute('SELECT count(*) FROM fixture_paper_frames').fetchone(),(i+1,))
            db.close()
        self.assertEqual(current[1]['report']['counts']['confirmed'],1)

    def test_edited_middle(self):
        for step in self.steps:
            self.assertEqual(self.request(step)[0],200)
        original = self.request()
        with sqlite3.connect(self.path) as db:
            alter(db,self.steps[2])
        db.close()
        changed = self.request()
        self.assertEqual(original[1]['report']['counts']['confirmed'],1)
        self.assertEqual(changed[0],409)
        self.assertEqual(self.request(self.steps[-1])[0],409)

    def test_tail_loss_or_missing_head_blocks_reads_and_writes(self):
        with sqlite3.connect(self.path) as db:
            frames.install(db)
            first = frames.append(db,self.steps[0])
            second = frames.append(db,self.steps[1],first['checkpoint'])
            self.assertEqual(frames.snapshot(db,'qa',first['checkpoint']),second)
            db.execute('DELETE FROM fixture_paper_frames WHERE minute=?',(self.steps[1]['last'],))
            db.commit()
            with self.assertRaisesRegex(ValueError,'damaged_chain'):
                frames.snapshot(db,'qa')
            with self.assertRaisesRegex(ValueError,'damaged_chain'):
                frames.append(db,self.steps[1])
            db.execute('DELETE FROM fixture_paper_heads')
            db.commit()
            frames.install(db)
            with self.assertRaisesRegex(ValueError,'missing_head'):
                frames.snapshot(db,'qa')
            db.execute('DELETE FROM fixture_paper_frames')
            db.commit()
            self.assertEqual(frames.snapshot(db,'qa')['state']['last'],0)
            with self.assertRaisesRegex(ValueError,'checkpoint_mismatch'):
                frames.append(db,self.steps[0],second['checkpoint'])
            self.assertEqual(frames.read_frames(db,'qa'),[])
        db.close()

    def test_external_witness_rejects_other_journal_or_rolled_back_copy(self):
        with sqlite3.connect(self.path) as db, sqlite3.connect(':memory:') as backup:
            frames.install(db)
            first = frames.append(db,self.steps[0])
            db.backup(backup)
            later = frames.append(db,self.steps[1])
            self.assertEqual(frames.snapshot(backup,'qa'),first)
            with self.assertRaisesRegex(ValueError,'checkpoint_mismatch'):
                frames.snapshot(backup,'qa',later['checkpoint'])
            with self.assertRaisesRegex(ValueError,'checkpoint_mismatch'):
                frames.append(db,dict(self.steps[0],journal='other'),first['checkpoint'])
            self.assertEqual(frames.snapshot(db,'qa',later['checkpoint']),later)
        db.close()
        backup.close()

    def test_legacy_prefix_is_marked_and_not_rewritten(self):
        with sqlite3.connect(self.path) as db:
            db.execute('CREATE TABLE fixture_paper_frames(journal TEXT,minute INTEGER,packet TEXT)')
            old = canonical(self.steps[0])
            db.execute('INSERT INTO fixture_paper_frames VALUES(?,?,?)',('qa',self.steps[0]['last'],old))
            db.commit()
            frames.install(db)
            self.assertEqual(frames.snapshot(db,'qa')['legacy_frames'],1)
            self.assertEqual(frames.append(db,self.steps[1])['legacy_frames'],1)
            frames.install(db)
            self.assertEqual(frames.snapshot(db,'qa')['legacy_frames'],1)
            self.assertEqual(db.execute('SELECT packet FROM fixture_paper_frames ORDER BY minute LIMIT 1').fetchone(),(old,))
        db.close()

    def test_head_failure_rolls_back_frame(self):
        with sqlite3.connect(self.path) as db:
            frames.install(db)
            initial = frames.append(db,self.steps[0])
            db.execute("""CREATE TRIGGER stop_update BEFORE UPDATE ON fixture_paper_heads
                       BEGIN SELECT RAISE(ABORT,'test'); END""")
            with self.assertRaises(sqlite3.IntegrityError):
                frames.append(db,self.steps[1])
            self.assertEqual(frames.snapshot(db,'qa'),initial)
        db.close()

    def test_busy_not_reported_as_damage(self):
        from integration_app import make
        server = make(self.path,Path.cwd())
        server.ledger.db.execute("PRAGMA busy_timeout=30")
        worker = threading.Thread(target=server.serve_forever,daemon=True)
        worker.start()
        self.addCleanup(server.ledger.close)
        self.addCleanup(server.server_close)
        self.addCleanup(worker.join)
        self.addCleanup(server.shutdown)
        url = f'http://127.0.0.1:{server.server_port}/api/bridge/paper'
        req = Request(url,canonical(self.steps[0]).encode(),{'Content-Type':'application/json'})
        with sqlite3.connect(self.path) as writer:
            writer.execute("BEGIN IMMEDIATE")
            with self.assertRaises(HTTPError) as failure:
                urlopen(req,timeout=3)
            self.assertEqual(failure.exception.code,503)
            failure.exception.close()
            self.assertEqual(frames.read_frames(writer,'qa'),[])
        writer.close()
        with urlopen(req,timeout=3) as reply:
            self.assertEqual(reply.status,200)


if __name__=='__main__':
    if sys.argv[1:2]==['serve']:
        serve(*sys.argv[2:])
    else:
        unittest.main()
