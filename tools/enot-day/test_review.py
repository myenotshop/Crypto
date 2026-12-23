"""SCR-004-VPS04-REVIEW: synthetic SQLite data, no network."""
import json
import sqlite3
import unittest

from day import DAY, GIB, report

A = 1798049160000
H = 3600000


class ReviewTest(unittest.TestCase):
    def setUp(self):
        db = self.db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.executescript('''
          CREATE TABLE health(at,kind,detail);
          CREATE TABLE trades(k,id,t,received,via,PRIMARY KEY(k,id)) WITHOUT ROWID;
          CREATE TABLE oi(k,received,t,error,PRIMARY KEY(k,received)) WITHOUT ROWID;
          CREATE TABLE gaps(k,lo,hi,PRIMARY KEY(k,lo)) WITHOUT ROWID;
        ''')
        db.execute("INSERT INTO health VALUES(?,'start','service')", (A,))
        db.executemany("INSERT INTO health VALUES(?,'health',?)",
            ((A+i*60000,json.dumps(dict(free=36*GIB,bytes=20480+i*1000,rss=49000000)))
             for i in range(1441)))
        db.executemany("INSERT INTO health VALUES(?,'clock',?)",
            ((A+h*H,json.dumps(dict(m=m,offset=5,rtt=50))) for h in range(24) for m in ('um','spot')))
        db.executemany("INSERT INTO trades VALUES(?,?,?,?,'ws')",
            ((k,i,A+i*60000,A+i*60000+40) for k in range(12) for i in range(1440)))
        db.executemany("INSERT INTO oi VALUES(?,?,?,NULL)",
            ((k,A+i*30000,A+i*30000-5000) for k in range(6,12) for i in range(2880)))

    def test_clean_and_exclusive_end(self):
        self.db.execute("INSERT INTO health VALUES(?,'start','service')",(A+DAY,))
        self.db.execute("INSERT INTO health VALUES(?,'start','drop')",(A+1,))
        r = report(self.db)
        self.assertEqual(r['window'],'24h')
        self.assertEqual(r['flags'],[])
        self.assertEqual(r['service_starts_utc'],[r['start_utc']])
        self.assertEqual(len(r['clock_hours']),24)

    def test_hidden_restarts(self):
        self.db.executemany("INSERT INTO health VALUES(?,'start','service')",
                            ((A+i*H+21000,) for i in range(12)))
        r = report(self.db)
        self.assertEqual(r['longest_heartbeat_gap_ms'],60000)
        self.assertEqual(r['flags'],['SERVICE_RESTART_REVIEW'])
        self.assertEqual(len(r['service_starts_utc']),13)

    def test_hidden_drift(self):
        self.db.execute("UPDATE health SET detail=? WHERE kind='clock' AND at>=? AND detail LIKE '%spot%'",
                        (json.dumps(dict(m='spot',offset=-300,rtt=60)),A+12*H))
        r = report(self.db)
        self.assertEqual(r['flags'],['CLOCK_100MS_UNCONFIRMED'])
        self.assertEqual(r['best_clock_samples_ms']['spot']['offset'],5)
        self.assertEqual([h['review'] for h in r['clock_hours']],[[]]*12+[['spot']]*12)

    def test_frozen_oi(self):
        self.db.execute("UPDATE oi SET t=? WHERE k=6",(A,))
        r = report(self.db)
        self.assertEqual(r['flags'],['OI_AGE_REVIEW'])
        x = r['oi'][0]
        self.assertEqual((x['distinct_exchange_times'],x['max_age_ms'],x['stale']),
                         (1,DAY-30000,2876))

    def test_clock_missing_and_partial(self):
        self.db.execute("DELETE FROM health WHERE at>=?",(A+H,))
        self.db.execute("INSERT INTO health VALUES(?,'health',?)",
                        (A+H+1,json.dumps(dict(free=36*GIB,bytes=30000,rss=50000000))))
        r = report(self.db)
        self.assertEqual(r['flags'],['PARTIAL_WINDOW','CLOCK_100MS_UNCONFIRMED'])
        self.assertEqual(r['clock_hours'][1]['review'],['spot','um'])
        self.assertEqual(r['clock_hours'][1]['end_exclusive_utc'],r['end_exclusive_utc'])

    def test_hourly_best_rtt_and_bound(self):
        self.db.execute("UPDATE health SET detail=? WHERE kind='clock' AND detail LIKE '%spot%'",
                        (json.dumps(dict(m='spot',offset=-90,rtt=20)),))
        self.db.execute("INSERT INTO health VALUES(?,'clock',?)",
                        (A+1,json.dumps(dict(m='spot',offset=0,rtt=300))))
        self.assertEqual(report(self.db)['flags'],[])
        self.db.execute("INSERT INTO health VALUES(?,'clock',?)",
                        (A+2,json.dumps(dict(m='spot',offset=-92,rtt=18))))
        self.assertEqual(report(self.db)['flags'],['CLOCK_100MS_UNCONFIRMED'])

    def test_oi_bounds_and_future(self):
        self.db.execute("UPDATE oi SET t=received-100000 WHERE k=6 AND received=?",(A,))
        self.db.execute("UPDATE oi SET t=received+1 WHERE k=7 AND received=?",(A,))
        r = report(self.db)
        self.assertEqual(r['flags'],['OI_AGE_REVIEW'])
        self.assertEqual(r['oi'][0]['stale'],1)
        self.assertEqual(r['oi'][1]['negative_age'],1)
        self.assertEqual(r['oi'][1]['min_age_ms'],-1)

    def test_many_repeated_values(self):
        self.db.execute("UPDATE oi SET t=received-((received-?)%90000) WHERE k=9",(A,))
        r = report(self.db)
        self.assertEqual(r['flags'],['OI_AGE_REVIEW'])
        self.assertEqual(r['oi'][3]['stale'],0)
        self.assertEqual(r['oi'][3]['distinct_exchange_times'],960)

    def test_empty_oi(self):
        self.db.execute('DELETE FROM oi WHERE k=9')
        r = report(self.db)
        self.assertEqual(r['flags'],['OI_INCOMPLETE'])
        self.assertIsNone(r['oi'][3]['max_age_ms'])
