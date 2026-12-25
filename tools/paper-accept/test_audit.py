"""Синтетика. python3 -B test_audit.py"""
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import audit as A

M = 60_000
T = 1_766_676_300_000 // M * M
DDL = """CREATE TABLE trades(t INTEGER PRIMARY KEY,symbol TEXT,side INTEGER,status TEXT,entry REAL,exit REAL,net REAL);
CREATE TABLE scans(t INTEGER PRIMARY KEY,observed INTEGER,decision TEXT,details TEXT);"""


def closed(m=0, side=-1, entry=0.08516, exit_=0.08575, net=None, symbol="SKYAIUSDT"):
    # Формула здесь записана иначе, чем в audit.py: по деньгам на 100 единиц входа.
    if net is None:
        qty = 100 / entry
        net = side * qty * (exit_ - entry) - 0.0007 * (100 + qty * exit_)
    return (T + m * M, symbol, side, "closed", entry, exit_, net)


def scan(m=0, decision="plan", late=33_429, details=None):
    return (T + m * M, T + m * M + late, decision, details)


class Case(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = Path(d.name)
        self.n = 0

    def db(self, trades=(), scans=(), ddl=DDL):
        self.n += 1
        path = self.dir / f"j{self.n}.db"
        c = sqlite3.connect(path)
        c.executescript(ddl)
        c.executemany("INSERT INTO trades VALUES(?,?,?,?,?,?,?)", trades)
        c.executemany("INSERT INTO scans VALUES(?,?,?,?)", scans)
        c.commit()
        c.close()
        return path

    def run_audit(self, trades=(), scans=(), ddl=DDL, **kw):
        return A.audit(self.db(trades, scans, ddl), **kw)

    def codes(self, report, kind="errors"):
        return sorted({e["code"] for e in report[kind]})

    def expect(self, want, trades=(), scans=(), **kw):
        r = self.run_audit(trades, scans, **kw)
        self.assertEqual(self.codes(r), sorted(want))
        return r

    # --- исправный журнал
    def test_clean_and_known_result(self):
        r = self.expect([], [closed(), closed(5, 1)],
                        [scan(m, "plan" if m in (0, 5) else "busy") for m in range(11)])
        self.assertEqual((r["closed_valid"], r["warnings"]), (2, []))
        # Число из отчёта HQ-PAPER-01
        self.assertEqual(round(self.expect([], [closed()], [scan()])["net_mean"], 5), -0.83330)

    def test_open_states(self):
        for status, entry in (("planned", None), ("entered", 1.0)):
            self.expect([], [(T, "AUSDT", 1, status, entry, None, None)], [scan()])

    # --- опоздание
    def test_plan_time_boundaries(self):
        for late, want in ((0, []), (59_999, []), (60_000, ["LATE_PLAN"]), (-1, ["OBSERVED"])):
            r = self.expect(want, [closed()], [scan(late=late)])
            self.assertEqual(r["closed_valid"], 0 if want else 1)

    def test_plan_link(self):
        self.expect(["TRADE_WITHOUT_PLAN"], [closed()])
        self.expect(["TRADE_WITHOUT_PLAN"], [closed()], [scan(decision="skip")])
        self.expect(["PLAN_WITHOUT_TRADE"], [], [scan()])

    # --- разрыв
    def test_gap(self):
        g = (T, "AUSDT", 1, "gap", 1.0, None, None)
        r = self.expect([], [g, closed(100)], [scan(), scan(100)])
        self.assertEqual((r["counts"]["gap"], r["closed_valid"], r["warnings"]), (1, 1, []))
        self.assertEqual(r["scan_holes"], {"count": 1, "minutes": 99})
        r = self.expect([], [g, closed(99)], [scan(), scan(99)])
        self.assertEqual(self.codes(r, "warnings"), ["GAP_RELEASED_EARLY"])
        for tail in ((None, -0.1), (1.1, None)):
            self.expect(["UNEXPECTED_VALUE"], [g[:5] + tail], [scan()])

    # --- одна позиция
    def test_overlap(self):
        self.expect(["OVERLAP"], [closed(), closed(4)], [scan(), scan(4)])
        self.expect([], [closed(), closed(5)], [scan(), scan(5)])
        p = (T, "AUSDT", 1, "planned", None, None, None)
        self.expect(["OVERLAP"], [p, closed(50)], [scan(), scan(50)])

    def test_stuck_after_restart(self):
        e = (T, "AUSDT", 1, "entered", 1.0, None, None)
        r = self.expect([], [e], [scan(), scan(100, "skip")])
        self.assertEqual(self.codes(r, "warnings"), ["STUCK"])

    # --- округление и сторона
    def test_rounding(self):
        exact = closed()[-1]
        for digits in (4, 5, 6):
            r = self.expect([], [closed(net=round(exact, digits))], [scan()])
            self.assertEqual(self.codes(r, "warnings"), ["NET_ROUNDED"])
            self.assertAlmostEqual(r["net_mean"], exact, 12)
        self.expect(["NET"], [closed(net=exact + 0.001)], [scan()])
        # Комиссия с входа дважды вместо обеих сторон: ловится при заметном ходе
        self.expect(["NET"], [closed(side=1, entry=1.0, exit_=1.2, net=20 - 0.14)], [scan()])

    def test_direction(self):
        for side in (1, -1):
            wrong = closed(side=-side)[-1]
            r = self.expect(["NET_OPPOSITE_SIDE"], [closed(side=side, net=wrong)], [scan()])
            self.assertEqual(r["closed_valid"], 0)
        self.expect(["SIDE"], [closed(side=0, net=0.0)], [scan()])

    def test_direction_against_details(self):
        def d(**k):
            return json.dumps({"symbol": "SKYAIUSDT", "side": -1, "drift": -2.57, **k})
        r = self.expect([], [closed()], [scan(details=d())])
        self.assertEqual(r["side_checked_against_details"], 1)
        self.expect(["PLAN_MISMATCH"], [closed()], [scan(details=d(side=1))])
        self.expect(["PLAN_MISMATCH"], [closed()], [scan(details=d(symbol="AUSDT"))])
        self.expect(["DIRECTION"], [closed()], [scan(details=d(drift=2.57))])
        r = self.expect([], [closed()], [scan(details="свободный текст")])
        self.assertEqual(r["side_checked_against_details"], 0)

    # --- дубли, типы, частичные строки
    def test_duplicates_without_key(self):
        ddl = DDL.replace(" PRIMARY KEY", "")
        r = self.expect(["DUPLICATE", "SCHEMA"], [closed(), closed()], [scan(), scan()], ddl=ddl)
        self.assertEqual(r["closed_valid"], 1)

    def test_partial_and_bad_values(self):
        for i in (4, 5, 6):
            row = list(closed())
            row[i] = None
            self.expect(["PARTIAL"], [row], [scan()])
        for bad in ("abc", float("inf"), 0.0, -1.0):
            row = list(closed())
            row[4] = bad
            self.expect(["VALUE"], [row], [scan()])
        self.expect(["SYMBOL"], [closed(symbol="BTCUSDT")], [scan()])
        self.expect(["STATUS"], [closed()[:3] + ("done", None, None, None)], [scan()])
        self.expect(["TIME"], [], [(T + 1, T + 2, "skip", None)])
        self.expect(["OBSERVED"], [], [(T, None, "skip", None)])

    def test_clock(self):
        self.expect([], [closed()], [scan()], now=T + 5 * M)
        self.expect(["TOO_EARLY"], [closed()], [scan()], now=T + 5 * M - 1)
        self.expect(["FUTURE"], [], [scan(decision="skip")], now=T + 1)
        self.expect(["OBSERVED_ORDER"], [], [scan(0, "stale", 5 * M), scan(1, "skip", 10)])

    # --- рестарт: две копии
    def test_restart_history(self):
        p = (T, "SKYAIUSDT", -1, "planned", None, None, None)
        old = self.db([p], [scan()])
        self.expect([], [closed()], [scan(), scan(1, "busy")], previous=old)
        self.expect(["HISTORY_CHANGED"], [closed(side=1)], [scan()], previous=old)
        self.expect(["HISTORY_LOST"], [], [], previous=old)
        done = self.db([closed()], [scan(), scan(7, "skip")])
        self.expect(["HISTORY_CHANGED"], [closed(exit_=0.08)], [scan(), scan(7, "skip")], previous=done)
        self.expect(["HISTORY_CHANGED"], [p], [scan(), scan(7, "skip")], previous=done)
        self.expect(["BACKFILL"], [closed(), closed(5)],
                    [scan(), scan(5), scan(7, "skip")], previous=done)

    def killed(self, body, wal=False):
        """Отдельный процесс завершается без закрытия базы."""
        path = self.db()
        code = ("import os,sqlite3,sys\nc=sqlite3.connect(sys.argv[1],isolation_level=None)\n"
                + ("c.execute('PRAGMA journal_mode=WAL')\n" if wal else "")
                + body + "\nos._exit(9)\n")
        p = subprocess.run([sys.executable, "-I", "-c", code, str(path)])
        self.assertEqual(p.returncode, 9)
        return path

    S = f"c.execute(\"INSERT INTO scans VALUES({T},{T + 5},'plan',NULL)\")\n"
    P = f"c.execute(\"INSERT INTO trades VALUES({T},'AUSDT',1,'planned',NULL,NULL,NULL)\")\n"

    def test_kill_during_write(self):
        # Одна транзакция: либо обе строки, либо ни одной
        r = A.audit(self.killed("c.execute('BEGIN')\n" + self.S + self.P))
        self.assertEqual((r["ok"], r["counts"]["scans"], r["counts"]["trades"]), (True, 0, 0))
        r = A.audit(self.killed("c.execute('BEGIN')\n" + self.S + self.P + "c.execute('COMMIT')"))
        self.assertEqual((r["ok"], r["counts"]["trades"]), (True, 1))
        # Две отдельные записи: половина остаётся
        self.assertEqual(self.codes(A.audit(self.killed(self.S))), ["PLAN_WITHOUT_TRADE"])
        self.assertEqual(self.codes(A.audit(self.killed(self.P))), ["TRADE_WITHOUT_PLAN"])

    def test_wal_copy(self):
        path = self.killed("c.execute('BEGIN')\n" + self.S + self.P + "c.execute('COMMIT')", wal=True)
        before = A.digest(path)
        r = A.audit(path)
        self.assertEqual((r["ok"], r["counts"]["trades"], r["warnings"]), (True, 1, []))
        self.assertEqual(A.digest(path), before)
        # Скопирован только основной файл: записи пропали, остаётся предупреждение
        alone = self.dir / "alone.db"
        shutil.copyfile(path, alone)
        r = A.audit(alone)
        self.assertEqual((r["counts"]["trades"], self.codes(r, "warnings")), (0, ["WAL_ABSENT"]))
        self.assertEqual(self.codes(A.audit(alone, previous=path)), ["HISTORY_LOST"])
        torn = self.dir / "torn.db"
        shutil.copyfile(path, torn)
        raw = Path(f"{path}-wal").read_bytes()
        Path(f"{torn}-wal").write_bytes(raw[:-100])
        r = A.audit(torn)
        self.assertEqual((r["counts"]["trades"], self.codes(r, "warnings")), (0, ["WAL_TORN"]))

    # --- порча
    def test_corruption_and_cli(self):
        rows = [closed(5 * i) for i in range(400)]
        good = self.db(rows, [scan(5 * i, details="x" * 200) for i in range(400)])
        raw = good.read_bytes()
        broken = {"cut": raw[: len(raw) // 2], "empty": b"", "text": b"not a database" * 99,
                  "page": raw[:8192] + b"\xff" * 4096 + raw[12288:],
                  # Строки читаются, повреждён только счётчик свободных страниц
                  "header": raw[:36] + b"\0\0\0\7" + raw[40:]}

        def cli(*a):
            p = subprocess.run([sys.executable, "-I", str(Path(A.__file__).resolve()), *map(str, a)],
                               capture_output=True, text=True)
            return p.returncode, json.loads(p.stdout)

        self.assertEqual(cli(good)[0], 0)
        self.assertEqual(cli(self.db([closed()]))[0], 1)
        self.assertEqual(cli(self.dir / "missing.db")[0], 2)
        for name, blob in broken.items():
            f = self.dir / f"{name}.db"
            f.write_bytes(blob)
            with self.subTest(name):
                self.assertEqual(cli(f)[0], 2)


if __name__ == "__main__":
    unittest.main()
