import gzip
import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from day import series,report,snapshot,p95,DAY,GIB
from collections import Counter

A=1798049160000

class DayTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir=Path(self.tmp.name)
        self.db=sqlite3.connect(self.dir/'data.sqlite')
        self.addCleanup(self.db.close)
        self.db.executescript('''
        CREATE TABLE health(at,kind,detail);
        CREATE TABLE trades(k,id,t,received,via,PRIMARY KEY(k,id)) WITHOUT ROWID;
        CREATE TABLE oi(k,received,t,error,PRIMARY KEY(k,received)) WITHOUT ROWID;
        CREATE TABLE gaps(k,lo,hi,PRIMARY KEY(k,lo)) WITHOUT ROWID;
        ''')
        self.db.execute("INSERT INTO health VALUES(?,'start','service')",(A,))
        self.db.executemany("INSERT INTO health VALUES(?,'health',?)",
            [(A+i*60000,json.dumps(dict(free=36*GIB-i*200000,bytes=20480+i*200000,rss=49000000)))
             for i in range(1441)])
        self.db.executemany("INSERT INTO health VALUES(?,'clock',?)",
            [(A+1,json.dumps(dict(m=m,offset=2,rtt=100))) for m in ('um','spot')])
        self.db.executemany("INSERT INTO trades VALUES(?,?,?,?,?)",
            [(k,j,A+j*60000,A+j*60000+105,'ws') for k in range(12) for j in range(1,6)])
        self.db.executemany("INSERT INTO oi VALUES(?,?,?,NULL)",
            ((k,A+j*30000,A+j*30000-500) for k in range(6,12) for j in range(2880)))
    def pack(self):
        self.db.commit()
        src=self.dir/'flow.sqlite.gz'
        src.write_bytes(gzip.compress((self.dir/'data.sqlite').read_bytes()))
        return src,dict(sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
            series=[[i,5,5,0] for i in range(12)],oi=[[i,2880,A+DAY-30000] for i in range(6,12)])

    def test_pilot_is_not_service(self):
        self.db.execute("UPDATE health SET detail='drop' WHERE kind='start'")
        with self.assertRaisesRegex(ValueError,'pilot'):report(self.db)
    def test_full_window_and_space(self):
        r=report(self.db)
        self.assertEqual(r['storage']['projected_daily_bytes'],288000000)
        self.assertIn('SIXTY_DAY_SCENARIO_SHORT',r['flags'])
        self.assertEqual(r['series'][0]['p95_raw_ms'],105)
        self.assertEqual(r['series'][0]['ws_observed_minutes'],5)
        self.assertEqual(r['oi'][0]['good'],2880)
    def test_silence_with_receipts(self):
        r=report(self.db)
        self.assertIn('WS_SILENCE_REVIEW',r['flags'])
        self.assertEqual(r['series'][0]['max_ws_pause_ge_60s_ms'],DAY-300105)
        self.db.execute("DELETE FROM trades")
        self.db.executemany("INSERT INTO trades VALUES(0,?,?,?,'ws')",
            [(j,A+1,A+r) for j,r in enumerate([59000,2000,239000,260000])])
        self.assertEqual(series(self.db,0,A,A+270000)['max_ws_pause_ge_60s_ms'],180000)
        self.assertIsNone(series(self.db,0,A,A+60000)['max_ws_pause_ge_60s_ms'])
    def test_partial(self):
        self.db.execute("DELETE FROM health WHERE at>?",(A+8*3600000,))
        r=report(self.db)
        self.assertEqual(r['window'],'partial')
        self.assertEqual(r['oi'][0]['good'],960)
        self.assertIsNone(r['storage']['scenario_60d_margin_bytes'])
    def test_repair_and_cutoff(self):
        self.db.execute("UPDATE trades SET received=?,via='rest' WHERE k=0 AND id=1",(A+DAY+2,))
        self.db.execute("INSERT INTO trades VALUES(0,6,?,?,'ws')",(A+DAY,A+DAY+4))
        x=report(self.db)['series'][0]
        self.assertEqual([x[k] for k in ['rest','arrived_after_window','ws_in_window','events','p95_raw_ms']],[1,1,4,5,105])
    def test_wrong_gap_position(self):
        self.db.execute("DELETE FROM trades WHERE k=1 AND id=3")
        self.db.execute("INSERT INTO gaps VALUES(1,2,2)")
        r=report(self.db)
        self.assertFalse(r['series'][1]['snapshot_gaps_match'])
        self.assertIn('CHECK_IDS',r['flags'])
        self.db.execute("UPDATE gaps SET lo=3,hi=3")
        self.assertTrue(report(self.db)['series'][1]['snapshot_gaps_match'])
    def test_oi_faults_and_silence(self):
        self.db.execute("UPDATE oi SET t=NULL,error='timeout' WHERE k=6 AND received=?",(A,))
        self.db.execute("DELETE FROM oi WHERE k=7 AND received>=?",(A+DAY-120000,))
        self.db.execute("DELETE FROM oi WHERE k=8")
        r=report(self.db)
        self.assertIn('OI_INCOMPLETE',r['flags'])
        self.assertEqual(r['oi'][0]['failed'],1)
        self.assertEqual(r['oi'][1]['max_silence_ms'],150000)
        self.assertEqual(r['oi'][2]['max_silence_ms'],DAY)
    def test_missing_heartbeats(self):
        self.db.execute("DELETE FROM health WHERE at>? AND at<?",(A+60000,A+240000))
        r=report(self.db)
        self.assertIn('HEARTBEAT_GAP',r['flags'])
        self.assertIsNone(r['storage']['scenario_60d_margin_bytes'])
    def test_clock_bound_and_disk(self):
        self.db.execute("UPDATE health SET detail=? WHERE kind='clock'",(json.dumps(dict(m='spot',offset=4,rtt=256)),))
        self.db.execute("UPDATE health SET detail=? WHERE at=?",(json.dumps(dict(bytes=3*GIB,free=9*GIB,rss=1)),A+DAY))
        r=report(self.db)
        self.assertIn('CLOCK_100MS_UNCONFIRMED',r['flags'])
        self.assertIn('SNAPSHOT_RESERVE',r['flags'])
    def test_valid_manifest(self):
        src,m=self.pack()
        with snapshot(src,m) as db:
            self.assertEqual(len(report(db)['series']),12)
            with self.assertRaises(sqlite3.OperationalError):
                db.execute('DELETE FROM trades')
    def test_manifest_and_hash(self):
        src,m=self.pack()
        m['series'][2][1]=4
        with self.assertRaisesRegex(ValueError,'series differs'):
            with snapshot(src,m):pass
        src.write_bytes(src.read_bytes()[:-10])
        with self.assertRaisesRegex(ValueError,'manifest differ'):
            with snapshot(src,m):pass
    def test_histogram(self):
        self.assertEqual(p95(Counter({10:19,999:1})),10)
        self.assertIsNone(p95(Counter()))
        self.assertEqual(p95(Counter({60001:1})),'>60000')

if __name__=='__main__':unittest.main()
