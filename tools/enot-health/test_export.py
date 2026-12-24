"""python3 tools/enot-health/test_export.py   Всё искусственное, без сети. Формат берётся из настоящего tools/enot-flow/check.py."""
import contextlib
import gzip
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

import export as e

HERE = Path(__file__).resolve().parent
GOOD = dict(trade_age_s=[3] * 12, oi_age_s=[20] * 6, oi_errors=0, gaps=[0, 0], free_bytes=36 * 1024 ** 3, db_bytes=900 * 1024 ** 2, backup_age_s=4000)
NOW = 1_800_000_000


class Export(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.dir = Path(t.name); self.src, self.out = self.dir / "health.json", self.dir / "summary.json"

    def run_(self, data, age=60, now=NOW, raw=None):
        self.src.write_bytes(raw if raw is not None else json.dumps(data).encode()); os.utime(self.src, (now - age, now - age))
        return self.call([str(self.src), str(self.out)], now)

    def call(self, args, now):
        self.o, self.e = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(self.o), contextlib.redirect_stderr(self.e):
            code = e.main(args, now)
        return code, json.loads(self.o.getvalue()) if self.o.getvalue() else None

    def verify(self, now, change=None):
        if change:
            self.out.write_text(json.dumps(change(json.loads(self.out.read_text()))))
        return self.call(["--verify", str(self.out)], now)

    def test_good(self):
        code, s = self.run_(GOOD)
        self.assertEqual((code, s["ok"], s["trade_series"], s["oi_series"], s["free_mib"], s["db_mib"]), (0, 1, 12, 6, 36864, 900))
        self.assertEqual(json.loads(self.out.read_text()), s)

    def test_only_numbers_and_known_names(self):
        secret = dict(GOOD, host="203.0.113.7", path="C:/Users/Имя/.ssh/enot-hq", token="ghp_x", log=["ошибка"], nested={"user": "root"})
        code, s = self.run_(secret)
        self.assertEqual((code, tuple(s)), (0, e.SUMMARY))
        self.assertTrue(all(type(v) is int for v in s.values()))
        text = self.out.read_text() + self.o.getvalue() + self.e.getvalue()
        for word in ("203.0", "Users", "ghp_", "root", "ssh", "host"):
            self.assertNotIn(word, text)

    def test_secret_inside_allowed_field(self):
        for key in GOOD:
            for bad in ("203.0.113.7", ["203.0.113.7"], {"a": 1}, True, 1.5, -1, 2 ** 60):
                with self.subTest(key=key, bad=bad):
                    code, s = self.run_(dict(GOOD, **{key: bad}))
                    self.assertEqual((code, s["ok"]), (1, 0)); self.assertGreater(s["unknown"], 0)
                    self.assertNotIn("203.0", self.out.read_text())

    def test_missing_field(self):
        for key in GOOD:
            with self.subTest(key=key):
                code, s = self.run_({k: v for k, v in GOOD.items() if k != key})
                self.assertEqual((code, s["ok"]), (1, 0)); self.assertGreater(s["unknown"], 0)

    def test_no_backup_yet(self):
        self.assertEqual(self.run_(dict(GOOD, backup_age_s=None))[1]["ok"], 0)

    def test_limits_match_check(self):
        for change, ok in ((dict(trade_age_s=[3] * 11 + [179]), 1), (dict(trade_age_s=[3] * 11 + [180]), 0), (dict(oi_age_s=[5] * 5 + [99]), 1),
                           (dict(oi_age_s=[5] * 5 + [100]), 0), (dict(oi_errors=1), 0), (dict(gaps=[1, 74]), 0), (dict(backup_age_s=93599), 1), (dict(backup_age_s=93600), 0),
                           (dict(free_bytes=7 * 1024 ** 3 - 1), 0), (dict(free_bytes=8 * 1024 ** 3), 1), (dict(trade_age_s=[3] * 11), 0)):
            with self.subTest(change=change):
                self.assertEqual(self.run_(dict(GOOD, **change))[1]["ok"], ok)

    def test_empty_series(self):
        code, s = self.run_(dict(GOOD, trade_age_s=[3] * 11 + [NOW]))
        self.assertEqual((code, s["trade_series"], s["trade_late"], s["trade_age_max_s"]), (1, 11, 1, 3))

    def test_ssh_lost(self):
        # watch.py при обрыве не трогает health.json: внутри всё «здорово», но файл старый
        self.assertEqual(self.run_(GOOD, age=e.MAX_AGE)[0], 0)
        code, s = self.run_(GOOD, age=e.MAX_AGE + 1)
        self.assertEqual((code, s["stale"], s["ok"]), (1, 1, 0))

    def test_reader_sees_silence(self):
        # экспорт перестал приходить: в GitHub осталась сводка с ok=1
        self.run_(GOOD)
        self.assertEqual(self.verify(NOW)[0], 0)
        code, s = self.verify(NOW + e.MAX_AGE)
        self.assertEqual((code, s["stale"], s["ok"]), (1, 1, 0))

    def test_reader_does_not_trust_ok(self):
        self.run_(dict(GOOD, gaps=[2, 9]))
        self.assertEqual(self.verify(NOW, lambda s: dict(s, ok=1))[1]["ok"], 0)

    def test_reader_refuses_foreign_content(self):
        for change in (lambda s: dict(s, host="x"), lambda s: dict(s, gaps="203.0.113.7"), lambda s: dict(s, checked_at=None), lambda s: dict(s, ok=True),
                       lambda s: dict(s, version=2), lambda s: {k: v for k, v in s.items() if k != "gaps"}, lambda s: dict(s, checked_at=NOW + 9999), lambda s: [s]):
            self.run_(GOOD); code, s = self.verify(NOW, change)
            self.assertEqual((code, s), (2, None)); self.assertNotIn("203.0", self.e.getvalue())

    def test_broken_keeps_previous(self):
        self.run_(GOOD); old = self.out.read_bytes()
        for raw in (b"", b'{"trade_age_s": [1', b"[]", b"\xff\xfe", b"[" * 60000, b" " * (e.LIMIT + 1), b'{"203.0.113.7"'):
            code, s = self.run_(None, raw=raw)
            self.assertEqual((code, s, self.out.read_bytes()), (2, None, old)); self.assertNotIn("203.0", self.e.getvalue())
        self.assertEqual(self.run_(None, raw=b'{"oi_errors": NaN}')[1]["ok"], 0)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["health.json", "summary.json"])

    def test_missing_file_future_and_same_path(self):
        self.assertEqual(self.call([str(self.dir / "нет"), str(self.out)], NOW)[0], 2)
        self.assertNotIn("нет", self.e.getvalue().replace("Сводки нет", ""))
        self.assertEqual(self.run_(GOOD, age=-3600)[0], 2)
        self.assertEqual(self.call([str(self.src), str(self.src)], NOW)[0], 2)
        self.assertEqual(self.call([str(self.src), str(self.dir / "x" / "y")], NOW)[0], 2)

    def test_real_check_format(self):
        # Настоящий check.py на искусственной базе: наш ok обязан совпасть с его кодом выхода.
        db = sqlite3.connect(self.dir / "flow.sqlite")
        db.executescript("CREATE TABLE trades(k,id,t,received); CREATE TABLE oi(k,received,t,value,error); CREATE TABLE gaps(k,lo,hi);")
        check = HERE.parent / "enot-flow" / "check.py"
        def step():
            r = subprocess.run([sys.executable, str(check)], cwd=self.dir, capture_output=True)
            self.src.write_bytes(r.stdout); code, s = self.call([str(self.src), str(self.out)], int(time.time()))
            self.assertEqual(s["ok"], int(r.returncode == 0), (s, r)); self.assertEqual(s["unknown"], int(not (self.dir / "flow.sqlite.gz").exists()) + (2 if not s["trade_series"] else 0))
            return s
        self.assertEqual(step()["trade_series"], 0)
        now = int(time.time() * 1000)
        db.executemany("INSERT INTO trades VALUES(?,1,?,?)", [(k, now, now) for k in range(12)])
        db.executemany("INSERT INTO oi VALUES(?,?,?,'1',NULL)", [(k, now, now) for k in range(6, 12)]); db.commit()
        step()
        with gzip.open(self.dir / "flow.sqlite.gz", "wb") as f: f.write(b"x")
        self.healthy = step()
        db.execute("INSERT INTO gaps VALUES(1,5,9)"); db.commit()
        s = step(); self.assertEqual((s["gaps"], s["gap_ids"], s["ok"]), (1, 5, 0)); db.close()


if __name__ == "__main__":
    unittest.main()
