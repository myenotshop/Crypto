"""python3 -B test_health.py
PAPER_VPS=/путь/tools/paper-vps python3 -B test_health.py   дополнительно сверить с настоящими remote.info() и paper.py
"""
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch

import health as h

T = 1798214400          # граница минуты, секунды
VPS = os.environ.get("PAPER_VPS")


def info(minute=0, after=20, decision="skip", checked=22, total=22, counts=None, late=8, **more):
    """Ответ через after секунд после границы, последний срез записан через late секунд после неё."""
    t = T + minute * 60
    x = dict(timer=True, flow=True, enabled=True, result="success", now=(t + after) * 1000 + 345,
             latest=dict(last=[t * 1000, (t + late) * 1000 + 9, decision], counts=counts or {}, checked=checked, total=total,
                         rows=[[t * 1000, "SECRETUSDT", 1, "planned", 0.0777, None, None]]))
    x.update(more)
    return x


def make(x, base=None, skew=0):
    return h.build(x, base, x["now"] // 1000 + skew)


def codes(s):
    return h.reasons(s)[0]


def waits(s):
    return h.reasons(s)[1]


class Info(unittest.TestCase):
    def setUp(self):
        self.base = make(info())

    def later(self, minute=15, **more):
        return make(info(minute, **more), self.base)

    def test_first_is_not_confirmation(self):
        self.assertEqual((self.base["ok"], self.base["alarm"], waits(self.base)), (0, 0, ["FIRST"]))

    def test_movement_confirms(self):
        s = self.later()
        self.assertEqual((s["ok"], s["alarm"], s["since_s"], s["minutes_new"], s["minutes_unproven"]), (1, 0, 900, 15, 14))

    def test_same_minute_repeat_is_pending(self):
        for after in (20, 50):
            s = make(info(after=after), self.base)
            self.assertEqual((s["ok"], s["alarm"], waits(s)), (0, 0, ["NOT_MOVED_YET"]))

    def test_success_and_timer_without_progress(self):
        # duplicate в paper.tick() завершается успешно и снова печатает старый срез
        s = make(info(now=(T + 900) * 1000), self.base)
        self.assertEqual((s["timer"], s["success"], s["ok"]), (1, 1, 0))
        self.assertIn("STUCK", codes(s))
        self.assertIn("STALE_SERVER", codes(s))

    def test_polling_preserves_first_observation_of_same_scan(self):
        base=self.base
        for age in [60,120,150,180]:
            view=make(info(after=20+age),base)
            self.assertEqual("STUCK" in codes(view),age>=150)
            base=h.keep(base,view)
        current=make(info(minute=4),base)
        self.assertEqual(current['ok'],1)
        self.assertIs(h.keep(base,current),current)

    def test_no_server_clock_same_scan(self):
        answer=info()
        answer.pop("now")
        view=h.build(answer,self.base,T+40)
        self.assertIn("UNKNOWN",codes(view))
        self.assertIsNone(view["since_s"])
        self.assertFalse(view["ok"])
        self.assertIs(h.keep(self.base,view),self.base)

    def test_stuck_boundary(self):
        for gap, stuck in ((149, False), (150, True)):
            s = make(info(now=(T + 20 + gap) * 1000), self.base)
            self.assertEqual("STUCK" in codes(s), stuck)

    def test_timer_autostart_and_step(self):
        for field, value, code in (("timer", False, "TIMER_OFF"), ("enabled", False, "AUTOSTART_OFF"),
                                   ("result", "exit-code", "STEP_FAILED"), ("result", "timeout", "STEP_FAILED")):
            self.assertEqual(codes(self.later(**{field: value})), [code])

    def test_flow_is_reference_only(self):
        s = self.later(flow=False)
        self.assertEqual((s["flow"], s["ok"]), (0, 1))

    def test_server_age_boundary(self):
        for after, code in ((157, []), (158, ["STALE_SERVER"]), (7, ["STALE_SERVER"])):
            self.assertEqual(codes(self.later(after=after)), code)

    def test_receiver_clock(self):
        x = info(15)
        for skew, code in ((120, []), (-120, []), (121, ["CLOCK"]), (-121, ["CLOCK"])):
            self.assertEqual(codes(make(x, self.base, skew)), code)
        # Сохранённый старый ответ сам по себе выглядит свежим, часы получателя его выдают
        self.assertEqual(codes(make(x, self.base, 3600)), ["STALE_RECEIVER", "CLOCK"])
        self.assertIn("STALE_RECEIVER", codes(make(x, self.base, -140)))

    def test_partial(self):
        for checked, total, alarm, wait in ((22, 22, [], []), (18, 22, [], ["INCOMPLETE"]), (17, 22, ["PARTIAL"], ["INCOMPLETE"]),
                                            (16, 20, [], ["INCOMPLETE"]), (0, 0, ["PARTIAL", "THIN"], []),
                                            (12, 12, [], []), (11, 11, ["THIN"], [])):
            s = self.later(checked=checked, total=total)
            self.assertEqual((codes(s), waits(s)), (alarm, wait), (checked, total))
            self.assertEqual(s["ok"], int(not alarm and not wait))

    def test_hold_hides_partial_and_late(self):
        self.assertEqual(codes(self.later(decision="hold", checked=5)), ["PARTIAL"])
        self.assertEqual(codes(self.later(decision="hold", late=60, after=70)), ["LATE"])
        self.assertEqual(codes(self.later(decision="hold", late=59, after=70)), [])

    def test_declared_partial_or_stale(self):
        for decision in ("partial", "stale"):
            self.assertEqual(codes(self.later(decision=decision)), ["PARTIAL"])

    def test_rollback_sticks(self):
        base = make(info(100, counts=dict(closed=9, gap=2)))
        cases = [info(50, counts=dict(closed=9, gap=2)), info(115, counts=dict(closed=8, gap=2)), info(115, counts=dict(closed=9, gap=1))]
        for x in cases:
            s = make(x, base)
            self.assertIn("ROLLBACK", codes(s))
            self.assertIs(h.keep(base, s), base)
        x = info(115, counts=dict(closed=9, gap=2))
        self.assertEqual(make(x, h.keep(base, make(cases[1], base)))["ok"], 1)

    def test_new_gap(self):
        self.assertEqual(codes(self.later(counts=dict(gap=1))), ["NEW_GAP"])
        self.assertEqual(self.later(counts=dict(closed=3, entered=1))["closed_new"], 3)

    def test_no_connection_error_and_lock(self):
        s = h.build(None, self.base, T + 900)
        self.assertEqual((s["reached"], codes(s), s["scan_at"]), (0, ["NO_CONNECTION"], None))
        for x in ({"error": "BlockingIOError"}, {"error": "command", "step": "journalctl secret"}, [], "x"):
            s = h.build(x, self.base, T + 900)
            self.assertEqual((s["reached"], codes(s)), (1, ["SERVER_ERROR"]))
            self.assertIs(h.keep(self.base, s), self.base)

    def test_lost_scan_line(self):
        s = self.later(latest=None)
        self.assertEqual((codes(s), s["timer"], s["closed"]), (["UNKNOWN"], 1, None))
        self.assertIs(h.keep(self.base, s), self.base)

    def test_malformed_becomes_unknown(self):
        def change(path, value):
            x = info(15)
            place = x
            for k in path[:-1]:
                place = place[k]
            place[path[-1]] = value
            return x
        cases = [(("timer",), 1), (("enabled",), "yes"), (("result",), ""), (("result",), None), (("now",), 1.5), (("now",), True),
                 (("latest",), []), (("latest", "last"), [1, 2]), (("latest", "last", 0), T * 1000 + 1), (("latest", "last", 1), 5),
                 (("latest", "last", 2), "SECRETUSDT"), (("latest", "checked"), 23), (("latest", "checked"), -1), (("latest", "total"), 25),
                 (("latest", "counts"), None), (("latest", "counts"), {"closed": -1}), (("latest", "counts"), {"SECRETUSDT": 1})]
        for path, value in cases:
            s = h.build(change(path, value), self.base, T + 920)
            self.assertIn("UNKNOWN", codes(s), (path, value))
            self.assertEqual(s["ok"], 0)
            h.accept(s)

    def test_whitelist(self):
        x = info(15, decision="plan", counts=dict(planned=1), address="203.0.113.7", log="SECRET")
        x["latest"]["last"].__setitem__(2, "plan")
        s = make(x, self.base)
        self.assertEqual(tuple(s), h.FIELDS)
        self.assertTrue(all(v is None or type(v) is int for v in s.values()))
        # План, наблюдение и пропуск неразличимы, поэтому наличие позиции не видно
        self.assertEqual(s, make(info(15, counts=dict(entered=1), decision="hold"), self.base))
        self.assertEqual(s, make(info(15), self.base))

    def test_exact_edges_are_allowed(self):
        self.assertEqual(self.later(1)["ok"], 1)                     # соседняя минута, прошло меньше 150 с
        s = self.later(late=0, after=0, checked=24, total=24, counts=dict(planned=0, entered=0, closed=5, gap=0))
        self.assertEqual((s["ok"], s["closed"], h.accept(s)), (1, 5, s))
        for skew, code in ((-128, ["CLOCK"]), (-129, ["STALE_RECEIVER", "CLOCK"])):
            self.assertEqual(codes(make(info(15, late=0, after=8), self.base, skew)), code)
        for skew, code in ((120, []), (121, ["STALE_RECEIVER", "CLOCK"])):
            self.assertEqual(codes(make(info(15, after=157), self.base, skew)), code)

    def test_input_not_changed(self):
        x = info(15)
        before = copy.deepcopy((x, self.base))
        make(x, self.base)
        self.assertEqual(before, (x, self.base))


class Reader(unittest.TestCase):
    def setUp(self):
        self.first = make(info())
        self.s = make(info(15), self.first)
        self.at = self.s["received_at"]

    def test_publisher_silence(self):
        for age, silent in ((2100, 0), (2101, 1), (86400, 1)):
            r = h.review(self.s, self.at + age)
            self.assertEqual((r["silent"], r["alarm"], r["ok"]), (silent, silent, 1 - silent))
        self.assertEqual(h.review(None, self.at), dict(age_s=None, silent=1, new=None, alarm=1, ok=0))

    def test_repeat_and_replay(self):
        r = h.review(self.s, self.at + 60, self.s)
        self.assertEqual((r["new"], r["alarm"], r["ok"]), (0, 0, 1))
        self.assertEqual(h.review(self.s, self.at + 60, self.first)["new"], 1)
        r = h.review(self.first, self.at + 60, self.s)
        self.assertEqual((r["new"], r["alarm"], r["ok"]), (0, 1, 0))

    def test_future(self):
        h.review(self.s, self.at - 120)
        with self.assertRaises(h.Refused):
            h.review(self.s, self.at - 121)

    def test_verdict_is_recomputed(self):
        bad = make(info(15, checked=3), self.first)
        self.assertEqual(h.accept(dict(bad, ok=1, alarm=0))["alarm"], 1)

    def test_foreign_rejected(self):
        for change in (dict(symbol="X"), dict(timer=2), dict(timer=True), dict(timer="1"), dict(closed=-1), dict(closed=1.0), dict(version=2),
                       dict(version=True), dict(reached=None), dict(reached=0), dict(answer=0), dict(checked=None), dict(checked=23),
                       dict(total=25), dict(scan_at=None), dict(scan_at=self.s["scan_at"] + 1), dict(scan_at=self.s["scan_at"] + 60),
                       dict(since_s=None), dict(minutes_new=None), dict(ok="да"), dict(closed_new=2 ** 60)):
            with self.assertRaises(h.Refused, msg=change):
                h.accept(dict(self.s, **change))
        lost = h.build(None, None, self.at)
        self.assertEqual(h.accept(lost), lost)
        with self.assertRaises(h.Refused):
            h.accept(dict(lost, timer=1))
        short = dict(self.s)
        del short["gaps"]
        for x in (short, None, []):
            with self.assertRaises(h.Refused):
                h.accept(x)


class Files(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.args = ["--make"] + [str(self.dir / n) for n in ("info.json", "base.json", "summary.json")]

    def run_main(self, args, now):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            return h.main(args, now), out.getvalue() + err.getvalue()

    def put(self, x, name="info.json"):
        (self.dir / name).write_text(x if type(x) is str else json.dumps(x))

    def get(self, name):
        return json.loads((self.dir / name).read_text())

    def test_sequence(self):
        self.put(info())
        self.assertEqual(self.run_main(self.args, T + 20)[0], 3)
        self.put(info(15))
        self.assertEqual(self.run_main(self.args, T + 920)[0], 0)
        self.assertEqual(self.run_main(["--verify", self.args[3]], T + 1000)[0], 0)
        code, text = self.run_main(["--verify", self.args[3]], T + 9000)
        self.assertEqual((code, json.loads(text)["codes"]), (1, ["SILENT"]))
        (self.dir / "info.json").unlink()
        self.assertEqual(self.run_main(self.args, T + 1820)[0], 1)
        self.assertEqual(self.get("base.json")["scan_at"], T + 900)
        self.assertEqual(self.get("summary.json")["reached"], 0)
        self.put(info(45))
        self.assertEqual(self.run_main(self.args, T + 2720)[0], 0)
        self.assertEqual(self.get("summary.json")["minutes_new"], 30)
        self.assertEqual({p.name for p in self.dir.iterdir()}, {"info.json", "base.json", "summary.json"})

    def test_unreadable(self):
        for raw in ("SECRET{", "[" * 50000, "[]", " " * (h.LIMIT + 1)):
            self.put(raw)
            code, text = self.run_main(self.args, T)
            self.assertEqual((code, self.get("summary.json")["answer"]), (1, 0))
            self.assertNotIn("SECRET", text)

    def test_broken_base_stops_and_leaks_nothing(self):
        self.put(info())
        self.put({"x": "SECRET"}, "base.json")
        code, text = self.run_main(self.args, T + 20)
        self.assertEqual(code, 2)
        self.assertNotIn("SECRET", text)
        self.assertFalse((self.dir / "summary.json").exists())

    def test_arguments(self):
        self.assertEqual(self.run_main([], T)[0], 2)
        self.assertEqual(self.run_main(["--make"] + ["same"] * 3, T)[0], 2)
        self.assertEqual(self.run_main(["--verify", str(self.dir / "none")], T)[0], 1)


@unittest.skipUnless(VPS, "нужна папка tools/paper-vps")
class RealService(unittest.TestCase):
    """Настоящие record(), report() и info(). Подменены только systemctl, journalctl и часы. Сети нет."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, VPS)
        import paper
        import remote
        cls.p, cls.r = paper, remote

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        self.db = self.p.connect()
        self.addCleanup(self.db.close)
        self.lines = []

    def scan(self, minute, missing=0, names=22, late=8, mark=True):
        t = (T + minute * 60) * 1000
        symbols = [f"A{i}USDT" for i in range(names)]
        rows = ([100] * 79 + [100 + i * .15 for i in range(16)], [30000] * 95)
        bars = dict.fromkeys(symbols[missing:], rows)
        books = {s: dict(time=t + late * 1000, bidPrice="99.99", askPrice="100.01") for s in symbols}
        decision = self.p.record(self.db, t, t + late * 1000, 500, symbols, bars, books)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.p.report()
        self.lines += ["Starting", out.getvalue().strip(), "Finished"]
        return decision

    def info(self, minute, after=20, result="success"):
        def run(*argv, **kw):
            if argv[0] == "journalctl":
                return NS(stdout="\n".join(self.lines[-50:]), returncode=0)
            return NS(stdout=result + "\n", returncode=0)
        with patch.object(self.r, "run", run), patch.object(self.r.time, "time", lambda: T + minute * 60 + after):
            return json.loads(json.dumps(self.r.info()))

    def test_plan_hold_close(self):
        self.assertEqual(self.scan(0), "plan")
        base = make(self.info(0))
        self.assertEqual(self.scan(1, missing=18), "hold")          # обман: 4 из 22 под видом наблюдения
        self.assertEqual(codes(make(self.info(1), base)), ["PARTIAL"])
        self.scan(2)
        self.scan(5)
        s = make(self.info(5), base)
        self.assertEqual((s["ok"], s["closed_new"], s["minutes_new"], s["minutes_unproven"]), (1, 1, 5, 4))

    def test_duplicate_run_is_not_progress(self):
        self.scan(0)
        base = make(self.info(0))
        self.assertEqual(self.scan(0), "duplicate")
        self.assertIn("STUCK", codes(make(self.info(15), base)))

    def test_failures_push_the_scan_out_of_log(self):
        self.scan(0)
        base = make(self.info(0))
        self.lines += ["Traceback line"] * 50
        s = make(self.info(1, result="exit-code"), base)
        self.assertEqual(codes(s), ["UNKNOWN", "STEP_FAILED"])


if __name__ == "__main__":
    unittest.main()
