"""Regression tests on temporary files only."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import json, os, sqlite3, subprocess, sys, tempfile, unittest
from test_recover07 import SIGNAL, P0, TIMES, play, signal
from recover07 import Gate, Journal, TICKS
from durable1150 import DurableJournal

class Durable(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)/'recovery.db'
        self.j = DurableJournal.create(self.path)
        self.key = self.j.register(SIGNAL,P0,1,TIMES)
    def tearDown(self): self.tmp.cleanup()

    def child(self, code):
        prefix = "from pathlib import Path\nfrom durable1150 import DurableJournal\nimport os,sqlite3\n"
        prefix += f"path=Path({str(self.path)!r}); key={self.key!r}\n"
        return subprocess.run([sys.executable,'-B','-c',prefix+code],cwd=Path(__file__).parent,
                              env={'PATH':os.environ['PATH'],'HOME':str(self.path.parent)},capture_output=True)

    def test_old_same_process_is_not_restart(self):
        g = Journal().open(SIGNAL,P0,1,TIMES)
        play([0]*30,gate=g,stop=40)
        fresh = Journal().open(SIGNAL,P0,1,TIMES)
        self.assertEqual(g.sha,fresh.sha)
        self.assertEqual((len(g.cards),len(fresh.cards)),(40,0))

    def test_create_and_open_are_distinct(self):
        with self.assertRaises(FileExistsError): DurableJournal.create(self.path)
        with self.assertRaises(sqlite3.OperationalError): DurableJournal.open_existing(self.path.parent/'missing.db')
        self.assertFalse((self.path.parent/'missing.db').exists())

    def test_replay_matches_original_gate(self):
        raw = Gate(SIGNAL,P0,1,TIMES)
        pending=[]
        for i,(at,due) in enumerate(TIMES):
            for pos,t,y in pending[:]:
                if t<=at:
                    self.assertEqual(raw.observe(pos,t,y),self.j.observe(self.key,pos,t,y))
                    pending.remove((pos,t,y))
            a,asks=raw.advance()
            b=self.j.advance(self.key,i)['receipt']
            self.assertEqual(a, type(a)(**b['card']))
            self.assertEqual(tuple(r['position'] for r in b['requests']),asks)
            if a.state!='waiting': break
            if i%7: pending.append((at,due+1,1))
            if i%9==0: self.j=DurableJournal.open_existing(self.path)
        self.assertEqual(self.j.snapshot(self.key)['state'],raw.state)
        self.assertEqual(len(self.j.snapshot(self.key)['cards']),len(raw.cards))

    def test_actual_subprocess_exit_and_idempotent_reply(self):
        c=self.child("j=DurableJournal.open_existing(path)\nj.advance(key,0); os._exit(23)")
        self.assertEqual(c.returncode,23,c.stderr)
        j=DurableJournal.open_existing(self.path)
        r=j.advance(self.key,0)
        self.assertTrue(r['replay'])
        self.assertEqual(r['receipt']['card']['step'],0)
        self.assertFalse(j.advance(self.key,1)['replay'])
        self.assertEqual(j.snapshot(self.key)['events'],3)

    def test_abrupt_uncommitted_write_rolls_back(self):
        c=self.child("db=sqlite3.connect(path); db.execute('BEGIN IMMEDIATE'); db.execute(\"INSERT INTO events VALUES (2,'bad','x','y','z')\"); os._exit(24)")
        self.assertEqual(c.returncode,24,c.stderr)
        j=DurableJournal.open_existing(self.path)
        self.assertEqual(j.snapshot(self.key)['events'],1)
        self.assertFalse(j.advance(self.key,0)['replay'])

    def test_parallel_two_handles_one_step(self):
        with ThreadPoolExecutor(2) as pool:
            got=list(pool.map(lambda _:DurableJournal.open_existing(self.path).advance(self.key,0),range(2)))
        self.assertEqual(sorted(r['replay'] for r in got),[False,True])
        self.assertEqual(got[0]['receipt'],got[1]['receipt'])
        self.assertEqual(self.j.snapshot(self.key)['events'],2)

    def test_request_key_retry_no_new_budget(self):
        for n in range(10):
            r=self.j.advance(self.key,n)
            if r['receipt']['requests']:
                break
        before=self.j.snapshot(self.key)
        j=DurableJournal.open_existing(self.path)
        replay=j.advance(self.key,n)
        self.assertTrue(replay['replay'])
        self.assertEqual(r['receipt'],replay['receipt'])
        self.assertEqual(before,j.snapshot(self.key))
        self.assertEqual(len({x['id'] for x in r['receipt']['requests']}),len(r['receipt']['requests']))

    def test_conflicting_passport_or_wrong_step_rejected(self):
        self.assertEqual(self.j.register(SIGNAL,P0,1,TIMES),self.key)
        with self.assertRaises(ValueError): self.j.register(SIGNAL,800,1,TIMES)
        for step in (2,True,-1,0.0):
            with self.assertRaises(ValueError): self.j.advance(self.key,step)
        self.assertEqual(self.j.snapshot(self.key)['events'],1)

    def test_bad_channel_and_duplicates(self):
        # No mutation by non-bool, or repeats. Only true first receipt logged.
        with self.assertRaises(ValueError): self.j.observe(self.key,TIMES[0][0],TIMES[0][1]+1,1,'false')
        for n in range(3): self.j.advance(self.key,n)
        at,due=TIMES[0]
        self.assertTrue(self.j.observe(self.key,at,due+1,1,False))
        before=self.j.snapshot(self.key)
        self.assertFalse(self.j.observe(self.key,at,due+1,1,False))
        with self.assertRaises(ValueError): self.j.observe(self.key,at,due+1,0,False)
        self.assertEqual(before,self.j.snapshot(self.key))
        raw=Gate(SIGNAL,P0,1,TIMES)
        while True:
            card,asks=raw.advance()
            if asks: break
        with self.assertRaises(ValueError): raw.observe(asks[0],card.at+1,1,'bad')

    def test_refused_cannot_redraw_after_restart(self):
        for i in range(TICKS):
            r=self.j.advance(self.key,i)
            if r['receipt']['card']['state']!='waiting': break
        self.assertEqual(r['receipt']['card']['state'],'refused')
        j=DurableJournal.open_existing(self.path)
        self.assertEqual(j.register(SIGNAL,P0,1,TIMES),self.key)
        with self.assertRaises(ValueError): j.advance(self.key,i+1)
        moved=signal(at=9999,claim='b'*64)
        times=[(a+10000,b+10000) for a,b in TIMES]
        with self.assertRaises(ValueError): j.register(moved,P0,1,times)

    def test_accidental_row_corruption_fails_closed(self):
        self.j.advance(self.key,0)
        with closing(sqlite3.connect(self.path)) as db, db: db.execute("UPDATE events SET result='{}' WHERE seq=2")
        with self.assertRaises(ValueError): DurableJournal.open_existing(self.path)

    def test_tail_deletion_fails_closed(self):
        self.j.advance(self.key,0)
        with closing(sqlite3.connect(self.path)) as db, db: db.execute("DELETE FROM events WHERE seq=2")
        with self.assertRaises(ValueError): DurableJournal.open_existing(self.path)

    def test_subprocess_restores_outcomes_and_budget(self):
        for n in range(9):
            r=self.j.advance(self.key,n)
        before=self.j.snapshot(self.key)
        position=next(iter(before['asked']))
        at=before['asked'][position]
        now=before['cards'][-1]['at']+1
        self.assertGreater(now,at)
        c=self.child(f"j=DurableJournal.open_existing(path)\nj.observe(key,{TIMES[position][0]},{now},1,True); os._exit(25)")
        self.assertEqual(c.returncode,25,c.stderr)
        after=DurableJournal.open_existing(self.path).snapshot(self.key)
        self.assertEqual(after['known'][position],(now,1))
        self.assertEqual(after['asked'],before['asked'])
        self.assertEqual(after['cards'],before['cards'])

    def test_new_episode_preserves_old_and_rejects_old_mutation(self):
        for n in range(TICKS):
            at=TIMES[n][0]
            if n>=3:
                pos,due=TIMES[n-3]
                self.j.observe(self.key,pos,due+1,1)
            r=self.j.advance(self.key,n)
            if r['receipt']['card']['state']=='opened':break
        old=self.j.snapshot(self.key)
        start=TIMES[n][0]+100
        t=[(start+10*(i+1),start+10*(i+1)+20) for i in range(TICKS)]
        h=self.j.register(signal(at=start,claim='b'*64),P0,1,t)
        j=DurableJournal.open_existing(self.path)
        self.assertEqual(j.snapshot(h)['state'],'waiting')
        self.assertEqual(j.snapshot(self.key)['cards'],old['cards'])
        self.assertTrue(j.advance(self.key,n)['replay'])
        with self.assertRaises(ValueError):j.advance(self.key,n+1)

    def test_version_mismatch_rejected(self):
        with closing(sqlite3.connect(self.path)) as db, db: db.execute("UPDATE metadata SET version='other'")
        with self.assertRaises(ValueError): DurableJournal.open_existing(self.path)

if __name__=='__main__': unittest.main(argv=sys.argv[:1])
