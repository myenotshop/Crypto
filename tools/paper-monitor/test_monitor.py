"""Имитации: без сети, SSH, Windows и сервера.  PAPER_TOOLS=/путь/tools python3 -B test_monitor.py"""
import io
import json
import os
from pathlib import Path
import random
import stat
import subprocess
import sys
import tempfile
import threading
import types
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

import monitor as m

h = m.use()
T0 = 1_800_000_000 // 60 * 60
SECRET = "SKYAIUSDT"


def info(at, scan=None, **kw):
    """Ответ brief(): срез минуты scan, записан через 8 с."""
    scan = at // 60 * 60 - 60 if scan is None else scan
    latest = dict(last=[scan * 1000, scan * 1000 + 8000, "skip"], checked=22, total=22, counts=dict(closed=1))
    latest.update(kw.pop("latest", {}))
    return dict(dict(timer=True, enabled=True, flow=True, result="success", now=at * 1000, latest=latest), **kw)


def answer(data, body):
    nonce = data.decode().split("NONCE='")[1].split("'")[0]
    return json.dumps(dict(body, nonce=nonce)).encode()


class World:
    """Ноутбук с ненастоящими часами. serve(at) возвращает info, бросает исключение или отдаёт байты."""

    def __init__(self, folder):
        self.folder, self.now, self.mono, self.calls = folder, T0 + 30, 1000.0, 0
        self.serve = info

    def go(self, seconds, awake=True):
        self.now += seconds
        self.mono += seconds if awake else 0

    def transport(self, data, timeout):
        self.calls += 1
        out = self.serve(self.now)
        return answer(data, dict(info=out)) if type(out) is dict else out

    def poll(self, **kw):
        kw = dict(dict(clock=lambda: self.now, timer=lambda: self.mono, sleep=lambda s: None), **kw)
        return m.poll(self.folder, self.transport, **kw)

    def state(self):
        return json.loads((Path(self.folder) / "state.json").read_text())


def fail(error):
    def serve(at):
        raise error
    return serve


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.w = World(self.dir)

    def ready(self):
        self.w.poll()
        self.w.go(900)
        self.assertEqual(self.w.poll()["ok"], 1)


class Polling(Base):
    def test_first_then_confirmed(self):
        self.assertEqual(self.w.poll()["codes"], ["FIRST"])
        self.w.go(900)
        out = self.w.poll()
        self.assertEqual((out["ok"], out["codes"]), (1, []))
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["poll.lock", "state.json"])
        self.assertEqual((self.dir / "poll.lock").read_bytes(), b"")

    def test_frequent_repeat_is_not_progress(self):
        self.ready()
        frozen = self.w.now // 60 * 60 - 60
        self.w.serve = lambda at: info(at, frozen)
        base = self.w.state()["base"]
        seen = []
        for _ in range(8):
            self.w.go(20)
            seen.append(self.w.poll())
            self.assertEqual(self.w.state()["base"], base)
        self.assertNotIn(1, [o["ok"] for o in seen])
        self.assertIn("NOT_MOVED_YET", seen[0]["codes"])
        self.assertIn("STUCK", seen[-1]["codes"])

    def test_replayed_bytes(self):
        """Транспорт отдаёт прошлый ответ целиком: он корректен, но относится к другому запросу."""
        kept = []

        def record(data, timeout):
            kept.append(answer(data, dict(info=info(self.w.now))))
            return kept[-1]
        kw = dict(clock=lambda: self.w.now, timer=lambda: self.w.mono)
        m.poll(self.dir, record, **kw)
        base = self.w.state()["base"]
        self.w.go(60)
        out = m.poll(self.dir, lambda d, t: kept[0], **kw)
        self.assertEqual((out["alarm"], out["codes"]), (1, ["BAD_ANSWER"]))
        self.assertEqual(self.w.state()["base"], base)

    def test_no_server_clock_on_repeat(self):
        self.ready()
        frozen = self.w.now // 60 * 60 - 60
        self.w.go(20)
        self.w.serve = lambda at: info(at, frozen, now=None)
        self.assertEqual(self.w.poll()["codes"], ["BAD_ANSWER"])

    def test_health_alarms_pass_through(self):
        self.ready()
        for change, code in ((dict(timer=False), "TIMER_OFF"), (dict(result="exit-code"), "STEP_FAILED"),
                             (dict(latest=dict(checked=4)), "PARTIAL"), (dict(latest=dict(counts=dict(closed=0))), "ROLLBACK"),
                             (dict(latest=None), "UNKNOWN")):
            self.w.go(900)
            self.w.serve = (lambda c: lambda at: dict(info(at, **{k: v for k, v in c.items() if v is not None}),
                                                      **({"latest": None} if c.get("latest", 1) is None else {})))(change)
            out = self.w.poll()
            self.assertIn(code, out["codes"])
            self.assertEqual(out["alarm"], 1)


class Failures(Base):
    def test_soft_failure_alarms_on_second(self):
        for error, code in ((ConnectionError(SECRET), "NO_LINK"), (TimeoutError(SECRET), "TIMEOUT")):
            self.w = World(self.dir)
            (self.dir / "state.json").unlink(missing_ok=True)
            self.ready()
            base = self.w.state()["base"]
            self.w.serve = fail(error)
            self.w.go(900)
            out = self.w.poll()
            self.assertEqual((out["ok"], out["alarm"], out["codes"]), (0, 0, [code]))
            self.w.go(900)
            out = self.w.poll()
            self.assertEqual((out["alarm"], out["failures"]), (1, 2))
            self.assertEqual(self.w.state()["base"], base)

    def test_hard_failure_alarms_at_once(self):
        for serve, code in ((fail(m.RemoteError(SECRET)), "REMOTE_ERROR"), (fail(RuntimeError(SECRET)), "LOCAL_ERROR"),
                            (lambda at: SECRET.encode(), "BAD_ANSWER"), (lambda at: None, "BAD_ANSWER"),
                            (lambda at: b"[" * 60000, "BAD_ANSWER"), (lambda at: b" " * 70000 + b"{}", "BAD_ANSWER"),
                            (lambda at: b"[]", "BAD_ANSWER"), (lambda at: {"error": SECRET}, "BAD_ANSWER")):
            self.w.serve = serve
            out = self.w.poll()
            self.assertEqual((out["alarm"], out["codes"][0]), (1, code))
            self.assertNotIn(SECRET, (self.dir / "state.json").read_text())

    def test_remote_reports_error(self):
        out = m.poll(self.dir, lambda d, t: answer(d, dict(error=1)))
        self.assertEqual(out["codes"], ["REMOTE_ERROR"])

    def test_silence_differs_from_bad_answer(self):
        for serve, reached in ((fail(ConnectionError()), 0), (fail(TimeoutError()), 0), (fail(OSError()), 0),
                               (fail(m.RemoteError()), 1), (lambda at: b"", 1)):
            self.w.serve = serve
            self.w.poll()
            self.assertEqual(self.w.state()["summary"]["reached"], reached)

    def test_failure_keeps_earlier_alarm(self):
        self.ready()
        self.w.go(900)
        self.w.serve = lambda at: info(at, timer=False)
        self.w.poll()
        self.w.go(900)
        self.w.serve = fail(ConnectionError())
        out = self.w.poll()
        self.assertEqual((out["alarm"], out["codes"]), (1, ["ALARM_BEFORE", "NO_LINK"]))
        self.w.go(900)
        self.w.serve = info
        self.assertEqual(self.w.poll()["ok"], 1)

    def test_slow_answer(self):
        """Ответ в пределах границы годится, опоздавший отбрасывается, хотя внутри всё хорошо."""
        for delay, codes in ((55, ["FIRST"]), (200, ["INTERRUPTED"])):
            (self.dir / "state.json").unlink(missing_ok=True)

            def slow(at):
                self.w.go(delay)
                return info(at + delay - 1)
            self.w.serve = slow
            self.assertEqual(self.w.poll()["codes"], codes)


class Laptop(Base):
    def test_sleep_inside_request(self):
        self.ready()
        base = self.w.state()["base"]

        def serve(at):
            self.w.go(7200, awake=False)
            return info(at)
        self.w.go(900)
        self.w.serve = serve
        out = self.w.poll()
        self.assertEqual((out["alarm"], out["codes"]), (0, ["INTERRUPTED"]))
        self.assertEqual(self.w.state()["base"], base)

    def test_away_and_back(self):
        self.ready()
        left = self.w.now
        self.w.go(35 * 60)
        self.assertEqual(m.view(self.dir, self.w.now)["ok"], 1)
        self.w.go(1)
        self.assertEqual(m.view(self.dir, self.w.now)["codes"], ["SILENT"])
        self.w.go(10 * 3600, awake=False)
        out = self.w.poll()
        self.assertEqual((out["ok"], out["alarm"], out["codes"]), (0, 0, ["RETURNED"]))
        back = self.w.now
        self.w.go(900)
        out = self.w.poll()
        self.assertEqual((out["ok"], out["blind_from"], out["blind_to"]), (1, left, back))

    def test_exact_silence_border(self):
        for seconds, codes, failures in ((h.SILENT, [], 2), (h.SILENT + 1, ["RETURNED"], 1)):
            (self.dir / "state.json").unlink(missing_ok=True)
            self.w.serve = info
            self.ready()
            self.w.go(seconds)
            self.assertEqual(self.w.poll()["codes"], codes)
            self.w.serve = fail(ConnectionError())
            self.w.go(60)
            self.w.poll()
            self.w.go(seconds)
            self.assertEqual(self.w.poll()["failures"], failures)

    def test_first_failure_after_return_is_soft(self):
        self.ready()
        left = self.w.now
        self.w.serve = fail(ConnectionError())
        self.w.go(900)
        self.w.poll()
        self.w.go(36000, awake=False)
        out = self.w.poll()
        self.assertEqual((out["alarm"], out["failures"]), (0, 1))
        self.w.go(60)
        self.w.serve = info
        out = self.w.poll()
        self.assertEqual((out["codes"], out["blind_from"]), (["RETURNED"], left))

    def test_long_outage_is_blind_too(self):
        """Ноутбук работал, но ответов не было: этот срок тоже никто не наблюдал."""
        self.ready()
        left = self.w.now
        self.w.serve = fail(ConnectionError())
        for _ in range(4):
            self.w.go(900)
            self.w.poll()
        self.w.go(900)
        self.w.serve = info
        out = self.w.poll()
        self.assertEqual((out["codes"], out["blind_from"], out["blind_to"]), (["RETURNED"], left, self.w.now))

    def test_server_died_while_away(self):
        self.ready()
        frozen = self.w.now // 60 * 60 + 600
        self.w.go(36000, awake=False)
        self.w.serve = lambda at: info(at, frozen)
        out = self.w.poll()
        self.assertEqual(out["alarm"], 1)
        self.assertIn("STALE_SERVER", out["codes"])

    def test_wrong_local_clock(self):
        self.ready()
        shift = 86400
        self.w.go(900)
        self.w.now += shift
        self.w.serve = lambda at: info(at - shift)
        self.assertIn("CLOCK", self.w.poll()["codes"])
        self.w.now -= shift
        with self.assertRaises(m.Refused):          # запись из будущего читатель не принимает
            m.view(self.dir, self.w.now)
        self.w.go(900)
        self.w.serve = info
        self.assertEqual(self.w.poll()["codes"], ["LOCAL_CLOCK_BACK"])
        self.w.go(900)
        self.assertEqual(self.w.poll()["ok"], 1)


class Together(Base):
    def test_second_call_does_not_reach_server(self):
        inside, leave, out = threading.Event(), threading.Event(), []

        def serve(at):
            inside.set()
            leave.wait(10)
            return info(at)
        self.w.serve = serve
        t = threading.Thread(target=lambda: out.append(self.w.poll()))
        t.start()
        self.assertTrue(inside.wait(10))
        try:
            with self.assertRaises(m.Busy):
                self.w.poll()
            self.assertEqual(m.view(self.dir, self.w.now)["codes"], ["SILENT"])
            self.assertEqual(self.w.calls, 1)
        finally:
            leave.set()
            t.join()
        self.assertEqual(out[0]["codes"], ["FIRST"])

    def test_killed_poll(self):
        """Опрос убит посреди обмена другим процессом: замок снят, прежнее состояние цело."""
        self.ready()
        before = (self.dir / "state.json").read_bytes()
        (self.dir / ".enot-half").write_text("{")
        code = ("import sys,time;sys.path.insert(0,sys.argv[1]);import monitor as m\n"
                "def t(d,s):\n print('in',flush=True);time.sleep(60)\nm.poll(sys.argv[2],t)")
        child = subprocess.Popen([sys.executable, "-B", "-c", code, str(Path(m.__file__).parent), str(self.dir)],
                                 stdout=subprocess.PIPE)
        try:
            child.stdout.readline()
            with self.assertRaises(m.Busy):
                self.w.poll()
        finally:
            child.kill()
            child.wait()
            child.stdout.close()
        self.assertEqual((self.dir / "state.json").read_bytes(), before)
        self.w.go(900)
        self.assertEqual(self.w.poll()["ok"], 1)
        self.assertEqual((self.dir / ".enot-half").read_text(), "{")


class Disk(Base):
    def test_unrelated_files_survive_poll_and_corrupt_state(self):
        foreign = self.dir / ".enot-private"
        foreign.write_bytes(b"keep me")
        self.w.poll()
        self.assertEqual(foreign.read_bytes(), b"keep me")
        (self.dir / "state.json").write_bytes(b"{")
        with self.assertRaises(m.Refused):
            self.w.poll()
        self.assertEqual(foreign.read_bytes(), b"keep me")


    def test_reader_blocks_replace(self):
        real, left = os.replace, [2]

        def busy(a, b):
            if left[0]:
                left[0] -= 1
                raise PermissionError(SECRET)
            real(a, b)
        with mock.patch("os.replace", busy):
            self.assertEqual(self.w.poll()["codes"], ["FIRST"])

    def test_write_failure_keeps_whole_state(self):
        self.ready()
        before = (self.dir / "state.json").read_bytes()
        self.w.go(900)
        with mock.patch("os.replace", side_effect=PermissionError(SECRET)), self.assertRaises(m.Refused):
            self.w.poll()
        self.assertEqual((self.dir / "state.json").read_bytes(), before)
        self.assertEqual(list(self.dir.glob(".enot-*")), [])

    def test_damaged_state_stops_before_server(self):
        self.ready()
        good, calls = self.w.state(), self.w.calls

        def broken(part, **kw):
            s = json.loads(json.dumps(good))
            (s if part is None else s[part]).update(kw)
            return json.dumps(s)
        for text in ("{", "[]", "{}", broken(None, extra=1), broken(None, version=2), broken("poll", cause=1),
                     broken("poll", cause=99, failures=1), broken("poll", failures=1), broken("poll", carried=2),
                     broken("poll", carried=None), broken("poll", blind_from=5), broken("poll", answered_at=5),
                     broken("poll", note=SECRET), broken("poll", failures=SECRET), broken("summary", total=SECRET),
                     broken("base", total=None, checked=None), broken(None, base=SECRET), broken(None, poll=None)):
            (self.dir / "state.json").write_text(text)
            with self.assertRaises(m.Refused, msg=text[:80]):
                self.w.poll()
            self.assertEqual((self.dir / "state.json").read_text(), text)
        self.assertEqual(self.w.calls, calls)

    def test_missing_folder(self):
        self.w.folder = self.dir / "no"
        with self.assertRaises(m.Refused):
            self.w.poll()
        self.assertEqual(self.w.calls, 0)

    def test_junk_answers(self):
        """Любое поле мусором: состояние записывается, читается обратно и не содержит чужого текста."""
        rnd = random.Random(5)
        junk = [None, SECRET, -1, 0, 1, 2 ** 60, 1.5, True, [], {}, [SECRET] * 3, {SECRET: 1}, {"closed": SECRET}]
        for n in range(1500):
            def serve(at):
                x = info(at)
                for _ in range(rnd.randint(1, 3)):
                    where = rnd.choice([x, x["latest"]]) if type(x["latest"]) is dict else x
                    where[rnd.choice(list(where))] = rnd.choice(junk)
                if type(x["latest"]) is dict and type(x["latest"].get("last")) is list and rnd.random() < .3:
                    x["latest"]["last"][rnd.randrange(3)] = rnd.choice(junk)
                return x
            self.w.serve = serve if n % 3 else info
            self.w.go(rnd.choice([5, 60, 900, 9000]))
            self.w.poll()
            self.assertNotIn(SECRET, (self.dir / "state.json").read_text())
            m.view(self.dir, self.w.now)


FAKE = """#!%s
import json, os, sys
d = os.path.dirname(os.path.abspath(__file__))
with open(d + "/calls", "a") as f: f.write(json.dumps([os.path.basename(__file__)] + sys.argv[1:]) + "\\n")
if "journalctl" in __file__:
    if os.path.exists(d + "/hang"): import time; time.sleep(30)
    sys.stdout.write(open(d + "/journal").read())
elif sys.argv[1] == "show": print("success")
"""


@unittest.skipUnless(sys.platform == "linux", "серверная часть работает только в Linux")
class Server(Base):
    """Настоящий текст, который ушёл бы по SSH, выполняется здесь с подменёнными systemctl и journalctl."""

    def setUp(self):
        super().setUp()
        self.bin = self.dir / "bin"
        self.bin.mkdir()
        for name in ("systemctl", "journalctl"):
            p = self.bin / name
            p.write_text(FAKE % sys.executable)
            p.chmod(p.stat().st_mode | stat.S_IXUSR)
        self.raw = b""

    def journal(self, what="plan"):
        import time
        t = int(time.time() // 60 * 60000) - 60000
        x = dict(last=[t, t + 8000, what], checked=22, total=22, counts=dict(closed=2, entered=1, planned=1),
                 rows=[[t, SECRET, 1, "entered", 0.0612, None, None]])
        (self.bin / "journal").write_text("ENOT24 " + json.dumps(x) + "\n")

    def transport(self, data, timeout):
        self.raw = subprocess.run([sys.executable, "-I", "-B", "-"], input=data, stdout=subprocess.PIPE, timeout=timeout,
                                  env=dict(PATH=str(self.bin)), check=True).stdout
        return self.raw

    def test_reply_carries_no_position(self):
        replies = []
        for what in ("plan", "hold", "skip"):
            self.journal(what)
            out = m.poll(self.dir, self.transport)
            self.assertFalse(out["alarm"])
            self.assertEqual(self.w.state()["summary"]["closed"], 2)
            x = json.loads(self.raw)
            self.assertNotIn(SECRET.encode(), self.raw)
            self.assertEqual(x["info"]["latest"]["counts"], dict(closed=2))
            replies.append(x["info"]["latest"]["last"][2])
        self.assertEqual(replies, ["skip"] * 3)
        for what in ("partial", "stale"):
            self.journal(what)
            self.assertIn("PARTIAL", m.poll(self.dir, self.transport)["codes"])

    def test_only_reads(self):
        self.journal()
        m.poll(self.dir, self.transport)
        calls = [json.loads(line) for line in (self.bin / "calls").read_text().splitlines()]
        self.assertEqual({c[1] for c in calls if c[0] == "systemctl"}, {"is-active", "is-enabled", "show"})
        self.assertEqual({c[0] for c in calls}, {"systemctl", "journalctl"})
        text = m.payload("0" * 32).decode()
        for word in ("BUNDLE", "install", "def go", "flock", "open(", "mkdir", "unlink", "'start'", "'stop'", "disable", "'enable'"):
            self.assertNotIn(word, text)

    def test_no_scan_and_unreadable_scan(self):
        (self.bin / "journal").write_text("")
        self.assertIn("UNKNOWN", m.poll(self.dir, self.transport)["codes"])
        (self.bin / "journal").write_text("ENOT24 {" + SECRET + "\n")
        self.assertEqual(m.poll(self.dir, self.transport)["codes"][0], "REMOTE_ERROR")
        self.assertNotIn(SECRET.encode(), self.raw)

    def test_server_hangs(self):
        self.journal()
        (self.bin / "hang").touch()
        fast = lambda d, t: self.transport(d.replace(b"signal.alarm(40)", b"signal.alarm(1)"), 20)
        self.assertEqual(m.poll(self.dir, fast)["codes"], ["REMOTE_ERROR"])


class Windows(Base):
    """locate() из window.py на поддельном профиле. ssh не запускается: вместо запуска функция-приёмник."""

    def setUp(self):
        super().setUp()
        (self.dir / ".ssh").mkdir()
        (self.dir / ".ssh/enot-hq").write_text("fake")
        exe = self.dir / "System32/OpenSSH/ssh.exe"
        exe.parent.mkdir(parents=True)
        exe.touch()
        (self.dir / "EnotFlow").mkdir()
        (self.dir / "EnotFlow/enot_known_hosts").write_text("192.0.2.1 ssh-ed25519 AAAA\n")
        env = mock.patch.dict(os.environ, dict(SystemRoot=str(self.dir), LOCALAPPDATA=str(self.dir), APPDATA=""))
        env.start()
        self.addCleanup(env.stop)
        home = mock.patch.object(Path, "home", lambda: self.dir)
        home.start()
        self.addCleanup(home.stop)

    def test_command(self):
        seen = []

        def run(cmd, **kw):
            seen.append((cmd, kw))
            return types.SimpleNamespace(returncode=0, stdout=b"ok")
        self.assertEqual(m.ssh(b"data", 60, run), b"ok")
        cmd, kw = seen[0]
        self.assertIn("StrictHostKeyChecking=yes", cmd)
        self.assertEqual(cmd[-2:], ["root@192.0.2.1", "/usr/bin/python3 -I -B -"])
        self.assertEqual((kw["timeout"], kw["input"], kw["stderr"]), (60, b"data", subprocess.DEVNULL))

    def test_outcomes(self):
        def code(n):
            return lambda *a, **k: types.SimpleNamespace(returncode=n, stdout=SECRET.encode())

        def late(*a, **k):
            raise subprocess.TimeoutExpired("ssh", 60, SECRET.encode())
        for run, error in ((code(255), ConnectionError), (code(1), m.RemoteError), (late, TimeoutError)):
            with self.assertRaises(error) as e:
                m.ssh(b"", 60, run)
            self.assertNotIn(SECRET, str(e.exception))

    def test_other_laptop(self):
        (self.dir / ".ssh/enot-hq").unlink()
        started = []
        out = m.poll(self.dir, lambda d, t: m.ssh(d, t, lambda *a, **k: started.append(1)))
        self.assertEqual((out["alarm"], out["codes"], started), (1, ["LOCAL_ERROR"], []))


class Command(Base):
    def call(self, *args, **kw):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = m.main([str(a) for a in args], **kw)
        self.assertNotIn(SECRET, out.getvalue() + err.getvalue())
        self.assertNotIn("Traceback", err.getvalue())
        return code

    def test_codes(self):
        import time
        good = lambda d, t: answer(d, dict(info=info(int(time.time()))))
        self.assertEqual(self.call("--view", self.dir), 1)
        self.assertEqual(self.call("--poll", self.dir, transport=good), 3)
        self.assertEqual(self.call("--view", self.dir), 3)
        self.assertEqual(self.call("--poll", self.dir, transport=fail(RuntimeError(SECRET))), 1)
        with m.single(self.dir):
            self.assertEqual(self.call("--poll", self.dir, transport=good), 4)
        self.assertEqual(self.call("--poll", self.dir / SECRET, transport=good), 2)
        self.assertEqual(self.call("--start", self.dir), 2)
        with mock.patch.object(m, "poll", side_effect=ValueError(SECRET)):
            self.assertEqual(self.call("--poll", self.dir), 2)
        self.w.now = int(time.time()) - 900
        (self.dir / "state.json").unlink()
        self.w.poll()
        self.assertEqual(self.call("--poll", self.dir, transport=good), 0)

    def test_changed_source_never_leaves(self):
        """Изменённый remote.py или window.py останавливает опрос до отправки. CRLF из Git for Windows не помеха."""
        real = Path(os.environ.get("PAPER_TOOLS") or Path(m.__file__).parent.parent)
        copy = self.dir / "tools"
        for name in m.PINS:
            (copy / name).parent.mkdir(parents=True, exist_ok=True)
            (copy / name).write_bytes((real / name).read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        sent = []

        def transport(d, t):
            sent.append(d)
            return answer(d, dict(info=info(T0)))
        with mock.patch.dict(os.environ, PAPER_TOOLS=str(copy)):
            m.load_health()
            self.call("--poll", self.dir, transport=transport)
            self.assertEqual(len(sent), 1)
            self.assertNotIn(b"\r", sent[0])
            p = copy / "paper-vps/remote.py"
            p.write_text(p.read_text().replace("'is-active'", "'stop'"))
            self.assertEqual(self.call("--poll", self.dir, transport=transport), 2)
            p.unlink()
            self.assertEqual(self.call("--poll", self.dir, transport=transport), 2)
        self.assertEqual(len(sent), 1)


if __name__ == "__main__":
    unittest.main()
