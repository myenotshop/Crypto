"""Синтетика, без сети и сервера. python3 -B test_audit.py

PAPER_PY=/путь/paper.py добавляет сверку с настоящим кодом записи (524e8fc, tools/paper-vps).
"""
import importlib.util
import json
import math
import os
import random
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
S, B = "SKYAIUSDT", "BBBUSDT"
# Схема из 524e8fc, tools/paper-vps/paper.py, connect()
DDL = """
CREATE TABLE scans(t INTEGER PRIMARY KEY,observed INTEGER NOT NULL,decision TEXT NOT NULL,details TEXT NOT NULL);
CREATE TABLE trades(t INTEGER PRIMARY KEY REFERENCES scans(t),symbol TEXT NOT NULL,
  side INTEGER NOT NULL CHECK(side IN(1,-1)), status TEXT NOT NULL CHECK(status IN('planned','entered','closed','gap')),
  entry REAL,exit REAL,net REAL,planned_at INTEGER NOT NULL CHECK(planned_at>=t AND planned_at<t+60000),
  entry_at INTEGER,exit_at INTEGER,finished_at INTEGER,
  CHECK(entry_at IS NULL OR entry_at>=t+120000),
  CHECK(exit_at IS NULL OR exit_at>=t+300000),
  CHECK(status!='closed' OR (entry_at IS NOT NULL AND exit_at IS NOT NULL AND finished_at>=exit_at)));
CREATE UNIQUE INDEX one_pending ON trades((1)) WHERE status IN ('planned','entered');
CREATE TABLE fills(t INTEGER,kind TEXT,boundary INTEGER,observed INTEGER,price REAL,book TEXT,PRIMARY KEY(t,kind));
"""
SEEN, WRITE = 20_000, 30     # срез снят через 20 с, запись ещё через 30 мс


def money(side, entry, exit_):
    # Формула записана иначе, чем в audit.py: по деньгам на 100 единиц входа.
    qty = 100 / entry
    return side * qty * (exit_ - entry) - 0.0007 * (100 + qty * exit_)


def book(seen, mid=1.0):
    bid, ask = mid * .9999, mid * 1.0001
    return [seen - 100, bid, ask, 200 * (ask - bid) / (ask + bid)]


def cand(seen, side=-1, score=5.0):
    return dict(side=side, score=score, drift=2.5 * side, band=2.6, q15=9e5, path5=[.1, .2, .9 * side],
                book=book(seen))


class Journal:
    """Исправный журнал по контракту. Записан вручную, код службы не используется."""

    def __init__(self):
        self.scans, self.trades, self.fills = {}, {}, {}

    def scan(self, m, decision, cands=None, seen=SEEN, **extra):
        t = T + m * M
        last = max(self.scans, default=None)
        cands = {S: "quiet"} if cands is None else cands
        lead = sorted((-c["score"], n) for n, c in cands.items() if isinstance(c, dict) and c["side"])
        d = dict(universe=500, missing_minutes=(t - last) // M - 1 if last else 0,
                 candidates=cands, rank=[n for _, n in lead])
        if decision == "plan":
            c = cands[lead[0][1]]
            d.update(symbol=lead[0][1], side=c["side"], drift=c["drift"], band=c["band"], score=c["score"],
                     ties=[n for x, n in lead if x == lead[0][0]], delta5=c["path5"][-1])
            self.trades[t] = dict(t=t, symbol=d["symbol"], side=d["side"], status="planned", entry=None, exit=None,
                                  net=None, planned_at=t + seen + WRITE, entry_at=None, exit_at=None, finished_at=None)
        d.update(extra)
        self.scans[t] = dict(t=t, observed=t + seen, decision=decision, details=d)
        return self

    def plan(self, m=0, side=-1):
        return self.scan(m, "plan", {S: cand(T + m * M + SEEN, side)})

    def fill(self, start, kind, m, value, with_book=True):
        t, seen = T + start * M, self.scans[T + m * M]["observed"]
        r = self.trades[t]
        self.fills[t, kind] = dict(t=t, kind=kind, boundary=t + (2 if kind == "entry" else 5) * M, observed=seen,
                                   price=value, book=book(seen) if with_book else None)
        r[kind], r[kind + "_at"] = value, seen + WRITE
        r["status"] = "entered"
        if kind == "exit":
            r.update(status="closed", finished_at=seen + WRITE, net=money(r["side"], r["entry"], value))
        return self

    def cycle(self, m=0, side=-1, entry=0.08516, exit_=0.08575):
        self.plan(m, side)
        for k in range(1, 5):
            self.scan(m + k, "hold")
        self.scan(m + 5, "skip")
        return self.fill(m, "entry", m + 2, entry).fill(m, "exit", m + 5, exit_)

    def save(self, path, ddl=DDL):
        c = sqlite3.connect(path)
        c.executescript(ddl)
        c.execute("PRAGMA ignore_check_constraints=ON")
        for table in ("scans", "trades", "fills"):
            for r in getattr(self, table).values():
                r = {k: json.dumps(v) if k == "book" or (k == "details" and not isinstance(v, str)) else v
                     for k, v in r.items()}
                c.execute(f"INSERT INTO {table}({','.join(r)}) VALUES({','.join('?' * len(r))})", list(r.values()))
        c.commit()
        c.close()
        return path


class Base(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir, self.n = Path(d.name), 0

    def path(self):
        self.n += 1
        return self.dir / f"j{self.n}.sqlite"

    def db(self, j, ddl=DDL):
        return j.save(self.path(), ddl)

    def clean(self, j, **kw):
        r = A.audit(self.db(j), **kw)
        self.assertEqual((r["errors"], r["withheld"]), ([], []))
        self.assertEqual(r["closed_valid"], r["counts"]["closed"])
        return r

    def broken(self, code, j, ddl=DDL, **kw):
        """Код ошибки есть И итоги не выданы. Второе раньше не проверялось."""
        r = A.audit(j if isinstance(j, Path) else self.db(j, ddl), **kw)
        self.assertIn(code, {e["code"] for e in r["errors"]})
        self.withheld(r)
        self.assertFalse(r["ok"])
        self.assertIn(code, r["withheld"])
        return r

    def withheld(self, r):
        for k in ("closed_valid", "net_mean", "groups", "timing", "entry_seen_after_exit_boundary"):
            self.assertIsNone(r[k], k)


class Synthetic(Base):
    # --- исправные журналы
    def test_known_result(self):
        r = self.clean(Journal().cycle(), now=T + 6 * M)
        self.assertEqual(round(r["net_mean"], 5), -0.83330)       # число из отчёта HQ-PAPER-01
        self.assertEqual(r["groups"]["on_time_both_books"]["closed"], 1)
        self.assertEqual(r["timing"]["on_boundary"], {"fills": 2, "with_book": 2, "max_ms_after_boundary": SEEN})
        self.assertEqual(r["ms_since_last_scan"], M)

    def test_open_states(self):
        self.clean(Journal().plan())
        j = Journal().plan().scan(1, "hold").scan(2, "hold").fill(0, "entry", 2, 1.0)
        self.assertEqual((self.clean(j)["closed_valid"], self.clean(j)["net_mean"]), (0, None))

    def test_new_plan_in_exit_scan(self):
        j = Journal().cycle()
        del j.scans[T + 5 * M]
        j.plan(5, 1)
        self.clean(j)

    # --- пауза отдельно от границы свечи
    def test_pause_between_entry_and_exit(self):
        j = Journal().plan().scan(1, "hold").scan(2, "hold").scan(9, "skip")
        j.fill(0, "entry", 2, 1.0).fill(0, "exit", 9, 1.1, with_book=False)
        r = self.clean(j)
        self.assertEqual(r["timing"]["on_boundary"]["max_ms_after_boundary"], SEEN)
        self.assertEqual(r["timing"]["after_pause"],
                         {"fills": 1, "with_book": 0, "max_pause_minutes": 4, "max_ms_after_scan": SEEN})
        self.assertEqual((r["groups"]["after_pause"]["closed"], r["entry_seen_after_exit_boundary"]), (1, 0))
        self.assertEqual(r["scan_holes"], {"count": 1, "minutes": 6})

    def test_both_fills_after_pause(self):
        j = Journal().plan().scan(40, "skip")
        j.fill(0, "entry", 40, 1.0, False).fill(0, "exit", 40, 1.1, False)
        r = self.clean(j)
        self.assertEqual((r["entry_seen_after_exit_boundary"], r["timing"]["after_pause"]["max_pause_minutes"]), (1, 38))

    def test_book_after_pause(self):
        for kind in ("entry", "exit"):
            j = Journal().plan().scan(40, "skip")
            for k in ("entry", "exit"):
                j.fill(0, k, 40, 1.0, k == kind)
            self.broken("BOOK_AFTER_PAUSE", j)

    def test_slow_scan_on_boundary(self):
        # Срез нужной минуты, но снятый позже её конца: котировки быть не должно, это не своевременный вход.
        for with_book in (False, True):
            j = Journal().plan().scan(1, "hold").scan(2, "hold", seen=M + 5).scan(4, "hold").scan(5, "skip")
            j.fill(0, "entry", 2, 1.0, with_book).fill(0, "exit", 5, 1.1)
            if with_book:
                self.broken("BOOK_AFTER_PAUSE", j)
            else:
                self.assertEqual(self.clean(j)["groups"]["after_pause"]["closed"], 1)

    def test_missing_candle_delays_fill(self):
        many = {S: "missing", **{f"Q{i}USDT": "quiet" for i in range(9)}}
        j = Journal().plan().scan(1, "hold").scan(2, "hold", many).scan(3, "hold").scan(4, "hold").scan(5, "skip")
        j.fill(0, "entry", 3, 1.0, False).fill(0, "exit", 5, 1.1)
        self.assertEqual(self.clean(j)["groups"]["after_pause"]["closed"], 1)
        # Та же задержка, но свеча в срезе была: служба обязана была записать вход сразу.
        j.scans[T + 2 * M]["details"]["candidates"][S] = "quiet"
        self.broken("FILL_OBSERVED", j)

    def test_missing_book_on_boundary(self):
        j = Journal().cycle()
        j.fills[T, "exit"]["book"] = None
        self.assertEqual(self.clean(j)["groups"]["on_time_book_missing"]["closed"], 1)

    def test_gap_limit(self):
        def gap(m, entered):
            j = Journal().plan().scan(1, "hold")
            if entered:
                j.scan(2, "hold").fill(0, "entry", 2, 1.0)
            j.scan(m, "skip")
            j.trades[T].update(status="gap", finished_at=T + m * M + SEEN + WRITE)
            return j
        for m, entered in ((97, False), (100, True)):
            r = self.clean(gap(m, entered))
            self.assertEqual((r["counts"]["gap"], r["closed_valid"]), (1, 0))
            self.broken("FILL_MISSING", gap(m - 1, entered))
            j = gap(m, entered)
            j.trades[T]["finished_at"] = None
            self.broken("STAMP", j)
            for name in ("exit", "net", "exit_at"):
                j = gap(m, entered)
                j.trades[T][name] = T + 200 * M if name == "exit_at" else 1.0
                self.broken("UNEXPECTED_VALUE", j)
        # Открыта, хотя служба давно обязана была её снять
        j = Journal().plan().scan(97, "hold")
        self.broken("STATUS", j)

    # --- связь плана и сделки: ошибка из итога HQ-PAPER-VPS-ACCEPT
    def test_plan_mismatch_gives_no_aggregate(self):
        for field, value in (("side", 1), ("symbol", B)):
            j = Journal().cycle()
            j.scans[T]["details"][field] = value
            self.broken("PLAN_MISMATCH", j)
            # Соседняя целая сделка тоже не создаёт итогов
            self.broken("PLAN_MISMATCH", j.cycle(6))
        j = Journal().cycle()
        j.trades[T].update(side=1, net=money(1, 0.08516, 0.08575))   # net согласован с чужой стороной
        self.broken("PLAN_MISMATCH", j)

    def test_plan_details(self):
        for field, value in (("score", 4.0), ("drift", -1.0), ("band", 1.0), ("ties", []), ("delta5", 0.0)):
            j = Journal().cycle()
            j.scans[T]["details"][field] = value
            self.broken("PLAN_DETAILS", j)
            del j.scans[T]["details"][field]
            self.broken("PLAN_DETAILS", j)

    def test_ties_and_rank(self):
        def tied():
            return Journal().scan(0, "plan", {S: cand(T + SEEN), B: cand(T + SEEN, 1)})
        self.clean(tied())
        self.assertEqual(tied().trades[T]["symbol"], B)
        j = tied()
        j.scans[T]["details"]["rank"].reverse()
        self.broken("RANK", j)
        j = tied()
        j.scans[T]["details"]["ties"] = [B]
        self.broken("PLAN_DETAILS", j)

    def test_candidate_direction_and_book(self):
        j = Journal().cycle()
        j.scans[T]["details"]["candidates"][S]["drift"] = 2.5
        self.broken("DIRECTION", j)
        for i, v in ((0, T + SEEN + 1), (0, T + SEEN - 5001), (1, 2.0), (3, 0.0), (1, None)):
            j = Journal().cycle()
            j.scans[T]["details"]["candidates"][S]["book"][i] = v
            self.broken("BOOK", j)
            j = Journal().cycle()
            j.fills[T, "exit"]["book"][i] = v if i else v + 5 * M
            self.broken("BOOK", j)

    def test_links(self):
        j = Journal().cycle()
        del j.trades[T]
        self.broken("PLAN_WITHOUT_TRADE", j)
        j = Journal().cycle()
        j.scans[T]["decision"] = "skip"
        self.broken("TRADE_WITHOUT_PLAN", j)
        for kind in ("entry", "exit"):
            j = Journal().cycle()
            del j.fills[T, kind]
            self.broken("FILL_MISSING", j)
        j = Journal().cycle()
        j.fills[T + M, "entry"] = {**j.fills[T, "entry"], "t": T + M}
        self.broken("FILL_ORPHAN", j)
        j = Journal().cycle()
        j.fills[T, "x"] = {**j.fills[T, "entry"], "kind": "x"}
        self.broken("FILL_KIND", j)

    # --- метки времени
    def test_stamps(self):
        P, E, X = T + SEEN + WRITE, T + 2 * M + SEEN + WRITE, T + 5 * M + SEEN + WRITE
        bad = {"planned_at": (P - WRITE - 1, T + M, T - 1, None),
               "entry_at": (E - WRITE - 1, T + 3 * M + SEEN, X, T + 2 * M - 1, None),
               "exit_at": (X - WRITE - 1, X + 1, X + M, E, None),
               "finished_at": (X - WRITE - 1, X + 1, X + M, None)}
        ddl = DDL.replace("planned_at INTEGER NOT NULL", "planned_at INTEGER")
        for name, values in bad.items():
            for v in values:
                j = Journal().cycle()
                j.trades[T][name] = v
                with self.subTest(name, v=v):
                    self.broken("STAMP", j, ddl)
        # Допустимые края: запись в ту же мс, что и срез, и за мс до следующего среза
        j = Journal().cycle()
        j.trades[T].update(planned_at=T + SEEN, entry_at=T + 3 * M + SEEN - 1)
        self.clean(j)

    def test_stamp_order_in_one_scan(self):
        j = Journal().plan().scan(40, "skip")
        j.fill(0, "entry", 40, 1.0, False).fill(0, "exit", 40, 1.1, False)
        j.trades[T]["entry_at"] += 1
        self.broken("STAMP", j)

    def test_fill_rows(self):
        for kind in ("entry", "exit"):
            for field, value, code in (("boundary", T + 3 * M, "FILL_BOUNDARY"), ("boundary", None, "FILL_BOUNDARY"),
                                       ("observed", T + 5 * M + 1, "FILL_OBSERVED"), ("observed", None, "FILL_OBSERVED"),
                                       ("price", 0.08, "FILL_PRICE"), ("price", None, "FILL_PRICE")):
                j = Journal().cycle()
                j.fills[T, kind][field] = value
                with self.subTest(kind, field=field, value=value):
                    self.broken(code, j)

    def test_late_and_overlap(self):
        j = Journal().plan()
        j.scans[T]["observed"] = T + M
        self.broken("LATE_PLAN", j)
        j = Journal().cycle()
        del j.scans[T + 3 * M]
        j.plan(3)
        self.broken("OVERLAP", j, DDL.replace("CREATE UNIQUE", "CREATE"))
        # Опоздавший план помечен stale, сделки нет: это правильное поведение службы
        j = Journal().plan()
        j.scans[T]["decision"] = "stale"
        j.trades.clear()
        self.clean(j)

    def test_decisions(self):
        for m, value in ((1, "skip"), (5, "hold"), (5, "partial"), (5, "plan"), (5, "stale"), (0, "skip")):
            j = Journal().cycle()
            j.scans[T + m * M]["decision"] = value
            self.broken("DECISION" if value != "plan" else "PLAN_DETAILS", j)
        names = [f"Q{i}USDT" for i in range(10)]
        for miss, want in ((2, "skip"), (3, "partial")):
            c = {n: "missing" if i < miss else "quiet" for i, n in enumerate(names)}
            self.clean(Journal().scan(0, want, c))

    def test_deleted_scan(self):
        for m in (0, 1, 3):
            j = Journal().scan(-1, "skip").cycle().scan(6, "skip")
            del j.scans[T + m * M]
            self.broken("SCANS_LOST", j)

    def test_clock(self):
        j = Journal().cycle()
        end = T + 5 * M + SEEN + WRITE
        self.clean(j, now=end)
        self.broken("FUTURE", j, now=end - 1)
        j.scans[T + 4 * M]["observed"] = T + 5 * M + SEEN
        self.broken("OBSERVED_ORDER", j)
        j = Journal().scan(0, "skip", seen=-1)
        self.broken("OBSERVED", j)
        j = Journal().scan(0, "skip")
        j.scans[T]["observed"] = "поздно"
        self.broken("OBSERVED", j)

    def test_time_grid_and_slow_write(self):
        j = Journal().cycle()
        j.fills[T + 1, "entry"] = {**j.fills[T, "entry"], "t": T + 1}
        self.broken("TIME", j)
        j = Journal().scan(0, "skip")
        j.scans[T]["details"]["candidates"]["BTCUSDT"] = "quiet"
        self.broken("CANDIDATE", j)
        # Следующего среза ещё нет, но запись дольше минуты всё равно невозможна
        j = Journal().cycle()
        j.trades[T].update(exit_at=T + 6 * M + SEEN, finished_at=T + 6 * M + SEEN)
        self.broken("STAMP", j)

    # --- значения
    def test_values(self):
        for field, value, code in (("net", -0.8333, "NET"), ("net", money(1, 0.08516, 0.08575), "NET_OPPOSITE_SIDE"),
                                   ("net", None, "VALUE"), ("net", math.inf, "VALUE"), ("entry", 0.0, "VALUE"),
                                   ("entry", "abc", "VALUE"), ("exit", None, "VALUE"), ("side", 0, "SIDE"),
                                   ("symbol", "BTCUSDT", "SYMBOL"), ("status", "done", "STATUS"),
                                   ("status", "entered", "STATUS"), ("status", "gap", "STATUS")):
            j = Journal().cycle()
            j.trades[T][field] = value
            with self.subTest(field, value=value):
                self.broken(code, j)

    def test_details_garbage(self):
        for text in ("свободный текст", "[]", "{}", "null", '{"candidates":NaN}', "[" * 100_000):
            j = Journal().cycle()
            j.scans[T]["details"] = text
            self.broken("DETAILS", j)
        for c in (1, None, [], {}, "x", {**cand(T + SEEN), "score": "9"}, {**cand(T + SEEN), "band": 0}):
            j = Journal().scan(0, "skip")
            j.scans[T]["details"]["candidates"][S] = c
            self.broken("CANDIDATE", j)

    def test_schema(self):
        self.broken("SCHEMA", Journal().cycle(), DDL.replace("PRIMARY KEY(t,kind)", "CHECK(1)"))
        self.broken("CONSTRAINT", self.edited("UPDATE trades SET finished_at=exit_at-1"))
        old = self.path()
        c = sqlite3.connect(old)
        c.executescript("CREATE TABLE trades(t INTEGER PRIMARY KEY,symbol TEXT,side INTEGER,status TEXT,"
                        "entry REAL,exit REAL,net REAL);CREATE TABLE scans(t INTEGER PRIMARY KEY,"
                        "observed INTEGER,decision TEXT,details TEXT);")
        c.close()
        with self.assertRaises(A.Unreadable):
            A.audit(old)

    def test_duplicates_without_key(self):
        ddl = DDL.replace("scans(t INTEGER PRIMARY KEY,", "scans(t INTEGER,").replace(" REFERENCES scans(t)", "")
        p = self.db(Journal().cycle(), ddl)
        c = sqlite3.connect(p)
        c.execute("INSERT INTO scans SELECT * FROM scans WHERE t=?", (T,))
        c.commit()
        c.close()
        self.broken("DUPLICATE", p)

    def edited(self, sql, j=None):
        p = self.db(j or Journal().cycle())
        c = sqlite3.connect(p)
        c.execute("PRAGMA ignore_check_constraints=ON")
        c.execute(sql)
        c.commit()
        c.close()
        return p

    # --- две копии
    def test_previous(self):
        j = Journal().plan().scan(1, "hold").scan(2, "hold").fill(0, "entry", 2, 0.08516)
        old, full = self.db(j), Journal().cycle()
        self.clean(full, previous=old)
        done = self.db(Journal().cycle().scan(6, "skip"))
        self.broken("HISTORY_LOST", full, previous=done)
        for sql in ("UPDATE trades SET planned_at=planned_at+1", "UPDATE fills SET book=NULL WHERE kind='entry'",
                    "UPDATE scans SET observed=observed+1 WHERE t=%d" % (T + M)):
            self.broken("HISTORY_CHANGED", self.edited(sql), previous=old)
        self.broken("HISTORY_CHANGED", self.db(j), previous=self.edited("UPDATE trades SET symbol='AUSDT'", j))
        short = self.db(Journal().scan(6, "skip"))
        self.broken("BACKFILL", Journal().cycle().scan(6, "skip"), previous=short)

    # --- обрыв процесса, WAL, порча файла
    def killed(self, commit, wal=False):
        path = self.db(Journal())
        full = self.db(Journal().plan())
        code = ("import os,sqlite3,sys\nc=sqlite3.connect(sys.argv[1],isolation_level=None)\n"
                "c.execute('ATTACH ? AS f',(sys.argv[2],))\n"
                + ("c.execute('PRAGMA main.journal_mode=WAL')\n" if wal else "")
                + "c.execute('BEGIN')\nc.execute('INSERT INTO main.scans SELECT * FROM f.scans')\n"
                + ("c.execute('COMMIT')\n" if commit == "half" else "")
                + "c.execute('INSERT INTO main.trades SELECT * FROM f.trades')\n"
                + ("c.execute('COMMIT')\n" if commit is True else "") + "os._exit(9)\n")
        p = subprocess.run([sys.executable, "-I", "-c", code, str(path), str(full)])
        self.assertEqual(p.returncode, 9)
        return path

    def test_kill_during_write(self):
        for commit, rows in ((False, 0), (True, 1)):
            r = A.audit(self.killed(commit))
            self.assertEqual((r["ok"], r["counts"]["scans"], r["counts"]["trades"]), (True, rows, rows))

    def test_wal_doubt_gives_no_aggregate(self):
        path = self.killed(True, wal=True)
        before = A.digest(path)
        self.assertEqual((A.audit(path)["counts"]["trades"], A.audit(path)["withheld"]), (1, []))
        self.assertEqual(A.digest(path), before)
        raw = Path(f"{path}-wal").read_bytes()
        for name, wal in (("WAL_ABSENT", None), ("WAL_TORN", raw[:-100])):
            alone = self.path()
            shutil.copyfile(path, alone)
            if wal:
                Path(f"{alone}-wal").write_bytes(wal)
            r = A.audit(alone)
            self.assertEqual((r["ok"], r["withheld"], r["counts"]["trades"]), (True, [name], 0))
            self.withheld(r)

    def test_previous_wal_doubt_withholds_current_aggregate(self):
        current = self.killed(True, wal=True)
        raw = Path(f"{current}-wal").read_bytes()
        for name, wal in (("WAL_ABSENT", None), ("WAL_TORN", raw[:-100])):
            with self.subTest(name=name):
                prior = self.path()
                shutil.copyfile(current, prior)
                if wal:
                    Path(f"{prior}-wal").write_bytes(wal)
                result = A.audit(current, previous=prior)
                self.assertIn("PREVIOUS_" + name, result["withheld"])
                self.withheld(result)

    def cli(self, *a):
        p = subprocess.run([sys.executable, "-I", str(Path(A.__file__).resolve()), *map(str, a)],
                           capture_output=True, text=True)
        return p.returncode, json.loads(p.stdout)

    def test_corruption_and_cli(self):
        j = Journal()
        for i in range(60):
            j.cycle(6 * i)
        good = self.db(j)
        raw = good.read_bytes()
        code, r = self.cli(good, "--now", T + 400 * M)
        self.assertEqual((code, r["closed_valid"]), (0, 60))
        code, r = self.cli(self.edited("UPDATE trades SET side=-side"))
        self.assertEqual((code, r["net_mean"]), (1, None))
        self.assertEqual(self.cli(self.dir / "missing")[0], 2)
        for name, blob in {"cut": raw[: len(raw) // 2], "empty": b"", "text": b"not a database" * 99,
                           "page": raw[:8192] + b"\xff" * 4096 + raw[12288:]}.items():
            p = self.path()
            p.write_bytes(blob)
            with self.subTest(name):
                code, r = self.cli(p)
                self.assertEqual((code, "net_mean" in r), (2, False))


@unittest.skipUnless(os.environ.get("PAPER_PY"), "нужен PAPER_PY с кодом службы")
class RealWriter(Base):
    """Настоящие connect() и record() на придуманных ценах, без tick(), сети и установщика."""

    def setUp(self):
        super().setUp()
        spec = importlib.util.spec_from_file_location("paper", os.environ["PAPER_PY"])
        self.paper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.paper)
        self.addCleanup(os.chdir, Path.cwd())

    def journal(self, seed, steps=400):
        p, rnd = self.paper, random.Random(seed)
        home = self.dir / f"s{seed}"
        home.mkdir()
        os.chdir(home)
        db = p.connect()
        self.addCleanup(db.close)
        names, m = [f"{c}{c}USDT" for c in "ABCDEFGHIJ"], 0
        for _ in range(steps):
            m += rnd.choice([1] * 60 + [2, 3, 6, 40, 96, 97, 98, 99, 100, 101, 130])
            t = T + m * M
            seen = t + rnd.choice([rnd.randint(4_000, 50_000)] * 30 + [M, M + 900])
            bars, books = {}, {}
            for s in names:
                if rnd.random() > .06:
                    sign, start = rnd.choice((1, -1, 0)), rnd.uniform(1, 90)
                    c = [start] * 79 + [start * (1 + sign * i * .0015) for i in range(16)]
                    bars[s] = (c, [30_000] * 95)
                    if rnd.random() > .1:
                        mid = c[-1]
                        books[s] = dict(time=seen - rnd.choice([50, 5_000, 5_001]), bidPrice=str(mid * .9999),
                                        askPrice=str(mid * rnd.choice([1.0001, 1.0001, 1.002])))
            tick = iter(range(seen, seen + 99_999, rnd.choice([0, 3, 40]) or 1))
            late = rnd.random() < .03
            p.record(db, t, seen, 500, names, bars, books, lambda: next(tick) + (M if late and not p.pending(db) else 0))
        return home / "paper.sqlite"

    def test_real_journals_pass(self):
        total = dict.fromkeys(A.STATUSES, 0)
        seen = set()
        for seed in range(20):
            r = A.audit(self.journal(seed))
            self.assertEqual((r["errors"], r["withheld"]), ([], []), seed)
            for s in total:
                total[s] += r["counts"][s]
            seen |= {k for k, g in r["groups"].items() if g["closed"]}
        print("\nнастоящий код записи:", total, file=sys.stderr)
        self.assertGreater(total["closed"], 500)
        self.assertGreater(total["gap"], 10)
        self.assertEqual(len(seen), 3)

    def test_every_field_is_guarded(self):
        """Испортить по одному полю случайной строки: ни одна порча не должна дать итоги."""
        src, rnd, n = self.journal(99, 150), random.Random(1), 0
        for table, cols in A.SCHEMA.items():
            for col in (c[0] for c in cols):
                for _ in range(12):
                    p = self.path()
                    shutil.copyfile(src, p)
                    c = sqlite3.connect(p)
                    c.executescript("PRAGMA ignore_check_constraints=ON;DROP INDEX one_pending;")
                    row, old = rnd.choice(c.execute(f"SELECT rowid,{col} FROM {table}").fetchall())
                    if isinstance(old, str):
                        new = rnd.choice([v for v in ("plan", "skip", "closed", "gap", "exit", "entry", "AAUSDT",
                                                      "null", "{}") if v != old])
                    else:
                        new = 7 if old is None else rnd.choice([old + M, old - M, -old, old * 2])
                    if table == "fills" and col == "book" and new == "null" and old != "null":
                        new = "[]"      # отсутствие котировки допустимо и отличимо только по прошлой копии
                    try:
                        c.execute(f"UPDATE {table} SET {col}=? WHERE rowid=?", (new, row))
                    except sqlite3.IntegrityError:
                        c.close()
                        continue        # ключ занят, порча невозможна
                    c.commit()
                    c.close()
                    r = A.audit(p)
                    with self.subTest(table=table, col=col, old=str(old)[:40], new=new):
                        self.assertFalse(r["ok"])
                        self.withheld(r)
                    n += 1
        print("\nиспорченных строк:", n, file=sys.stderr)


if __name__ == "__main__":
    unittest.main()
