import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from space import measure,GIB


class SpaceTest(unittest.TestCase):
    def test_missing(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileNotFoundError):
                measure(Path(d))
            self.assertEqual(list(Path(d).iterdir()),[])

    def test_writer_and_reserve(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            db=sqlite3.connect(root/'flow.sqlite')
            try:
                db.execute('PRAGMA journal_mode=WAL')
                db.execute('CREATE TABLE health(at,kind,detail)')
                db.execute("INSERT INTO health VALUES(1,'health','{}')")
                db.commit()
                size=db.execute('pragma page_size').fetchone()[0]*db.execute('pragma page_count').fetchone()[0]
                db.execute("INSERT INTO health VALUES(2,'health','{}')")
                with patch('space.shutil.disk_usage') as usage:
                    usage.return_value.free=2*size+6*GIB
                    first=measure(root)
                    usage.return_value.free-=1
                    second=measure(root)
                self.assertTrue(first['passes_initial_space_check'])
                self.assertFalse(second['passes_initial_space_check'])
                self.assertEqual(first['at_ms']-first['heartbeat_age_ms'],1)
                self.assertGreater(first['files']['flow.sqlite-wal']['bytes'],0)
                self.assertIsNone(first['files']['flow.sqlite.gz'])
                db.commit()
                self.assertEqual(db.execute('select count(*) from health').fetchone()[0],2)
            finally:
                db.close()


if __name__=='__main__':unittest.main()
