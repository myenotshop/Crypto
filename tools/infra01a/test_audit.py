from audit import audit,capacity
import unittest,tempfile,sqlite3,json,gzip,hashlib
from pathlib import Path

class Cases(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(dir='.')
        self.addCleanup(tmp.cleanup)
        self.p=Path(tmp.name)
        self.a=self.p/'flow.sqlite.gz'
        self.v=self.p/'verified.json'
    def seed(self,change='',modify=False):
        db=self.p/'original.sqlite'
        c=sqlite3.connect(db)
        c.executescript('CREATE TABLE trades(k,id); CREATE TABLE oi(k,received,error); CREATE TABLE gaps(k,lo,hi);')
        c.executemany('insert into trades values (?,10)',[(x,) for x in range(12)])
        c.executemany('insert into oi values (?,123,NULL)',[(x,) for x in range(6,12)])
        if change:c.execute(change)
        m=dict(time=100,series=c.execute('select k,1,id,0 from trades order by k').fetchall(),
               oi=c.execute('select k,1,received from oi order by k').fetchall())
        c.commit();c.close()
        if modify:m['series']=[]
        self.a.write_bytes(gzip.compress(db.read_bytes()))
        m['sha256']=hashlib.sha256(self.a.read_bytes()).hexdigest()
        self.v.write_text(json.dumps(m))
    def test_ok(self):
        self.seed()
        before=self.a.read_bytes()
        self.assertFalse(audit(self.p,101)['stale'])
        self.assertTrue(audit(self.p,100+93600)['stale'])
        self.assertEqual(before,self.a.read_bytes())
    def test_bad_trade(self):
        self.seed('update trades set k=12 where k=11')
        with self.assertRaisesRegex(ValueError,'trade codes'):audit(self.p)
    def test_bad_oi(self):
        self.seed('update oi set k=3 where k=7')
        with self.assertRaisesRegex(ValueError,'OI codes'):audit(self.p)
    def test_gap(self):
        self.seed('insert into gaps values (6,1,2)')
        with self.assertRaisesRegex(ValueError,'gaps'):audit(self.p)
    def test_manifest(self):
        self.seed(modify=True)
        with self.assertRaisesRegex(ValueError,'manifest'):audit(self.p)
    def test_damage(self):
        self.seed();self.a.write_bytes(b'corrupt')
        with self.assertRaisesRegex(ValueError,'digest'):audit(self.p)
    def test_forecast(self):
        a=dict(checked_at=1798146512,db_mib=396,free_mib=36093)
        b=dict(checked_at=1798205911,db_mib=636,free_mib=35767)
        self.assertAlmostEqual(capacity(a,b)['days'],24.18236,4)
        self.assertTrue(capacity(a,b)['partial'])
        with self.assertRaises(ValueError):capacity(b,a)
        self.assertIsNone(capacity(a,dict(a,checked_at=b['checked_at']))['days'])
        self.assertEqual(capacity(a,dict(b,free_mib=100))['days'],0)
if __name__=='__main__':unittest.main()
