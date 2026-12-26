"""Offline capture and recovery. No market data, admissions or role requests."""
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

import listing_radar as lr
import selection_attempt as sa
import trial
import volume_scan
from test_listing_radar import mark, capture, FIRST, MID, PLAN, A, B
from test_m1_turnover import count, trade


def tape(m, value=99, zero=False, sequence=None):
    r = m.rule
    seq = (1 if m == FIRST else 2) if sequence is None else sequence
    rows = [trade(seq, r.end_ms-1, 1, value, r.end_ms+20, rule=r, symbol=A),
            count(1, rule=r, symbol=A)]
    if zero:
        rows.append(count(0, rule=r, symbol=B))
    return rows


def reopen(root, plan, key, src):
    return sa.diagnose(root/"data", root/"archive", plan, key, src)


PAIR = replace(PLAN, initial=(A, B), moments=(FIRST, MID))


class Attempts(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data, self.archive = self.root/"data", self.root/"archive"
        self.data.mkdir()
        self.archive.mkdir()
        self.key = lr.pin(PAIR)
        self.listings = [mark(m, 0) for m in PAIR.moments]
        self.src = capture(self.root, PAIR, self.key, self.listings)

    def record(self, m, rows):
        prefix, result = sa.record(self.data, self.archive, PAIR, self.key, m.snapshot,
                                   [x for x in self.listings if x["got_ms"] <= m.at_ms], rows)
        self.assertEqual(prefix, self.src.prefixes[m.snapshot])
        return result

    def read(self):
        return reopen(self.root, PAIR, self.key, self.src)

    def test_missing_and_zero_survive_new_process(self):
        unresolved = self.record(FIRST, tape(FIRST))
        with self.assertRaisesRegex(ValueError, "Unresolved selection"):
            volume_scan.attach(self.root/"proof", dict(mode="fixture"), unresolved)
        self.assertFalse((self.root/"proof").exists())
        complete = self.record(MID, tape(MID, 100, True))
        snap = dict(mode="fixture", candidates=[dict(symbol=A)], rejected=complete["rejected"])
        attached = volume_scan.attach(self.root/"proof", snap, complete)
        self.assertEqual(attached["filter_head"], trial.digest(complete["proof"]))
        view = self.read()
        self.assertEqual((view["planned"], view["measured"], view["recorded_attempts"]), (4, 3, 2))
        first, second = view["slots"]
        self.assertEqual([first["status"], second["status"]], ["unresolved_selection","resolved_selection"])
        self.assertEqual([x["tape_route"] for x in first["facts"]], ["rejected", None])
        self.assertEqual(first["facts"][1]["measurement"], dict(status="no_data", reason="missing_count"))
        self.assertEqual([x["tape_route"] for x in second["facts"]], ["candidate","rejected"])
        self.assertEqual(second["facts"][1]["measurement"]["value"], 0)
        arg = json.dumps([str(self.root), self.key, self.src.head, self.src.prefixes])
        cmd = ('import sys,json;sys.path.insert(0,".");from test_selection_attempt import child;child()')
        result = subprocess.run([sys.executable,"-I","-B","-c",cmd], cwd=Path(__file__).parent,
                                input=arg, text=True, capture_output=True, check=True)
        self.assertEqual(view, json.loads(result.stdout))
        with self.assertRaisesRegex(ValueError, "Missing snapshot receipt"):
            lr.freeze(PAIR, self.key, self.src, {}, [])
        load = Mock()
        with self.assertRaises(ValueError):
            lr.release_next(PAIR, self.key, self.src, {}, ("x",)*4, [], load)
        load.assert_not_called()

    def test_original_cut_and_idempotence(self):
        r = self.record(FIRST, tape(FIRST, 100))
        late = dict(count(0, rule=FIRST.rule, symbol=B), got_ms=FIRST.at_ms+1)
        self.assertEqual(self.record(FIRST, tape(FIRST, 100)+[late]), r)
        self.assertEqual(len(list(self.archive.iterdir())), 1)
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            self.record(FIRST, tape(FIRST, 100, True))
        view = self.read()
        self.assertEqual(view["recorded_attempts"], 1)
        self.assertEqual(view["slots"][1]["status"], "unknown")
        self.assertEqual(view["slots"][0]["facts"][0]["tape_route"], "candidate")
        self.assertEqual(view["measured"], 1)

    def test_contradictory_peer_is_not_zero(self):
        self.record(FIRST, tape(FIRST, zero=True) + [count(1, rule=FIRST.rule, symbol=B)])
        a, b = self.read()["slots"][0]["facts"]
        self.assertEqual(a["measurement"]["value"], 99)
        self.assertEqual(b["measurement"]["status"], "invalid_evidence")
        self.assertIsNone(b["tape_route"])

    def test_crash_before_receipt_and_before_first_write(self):
        real = trial.persist
        def fail_second(path, raw):
            if path.parent == self.archive:
                raise OSError("simulated interruption")
            return real(path, raw)
        with patch.object(trial, "persist", side_effect=OSError):
            with self.assertRaises(OSError):
                self.record(FIRST, tape(FIRST))
        self.assertEqual(self.read()["slots"][0]["status"], "unknown")
        with patch.object(trial, "persist", side_effect=fail_second):
            with self.assertRaises(OSError):
                self.record(FIRST, tape(FIRST))
        view = self.read()
        self.assertEqual(view["slots"][0]["status"], "unanchored")
        self.assertEqual((view["recorded_attempts"], view["measured"]), (0, 0))
        with self.assertRaisesRegex(ValueError, "incomplete"):
            self.record(FIRST, tape(FIRST))

    def test_changed_then_lost_evidence(self):
        self.record(FIRST, tape(FIRST))
        path, = self.data.iterdir()
        self.record(MID, tape(MID, zero=True))
        path.write_bytes(path.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "Attempt changed"):
            self.read()
        path.unlink()
        view = self.read()
        self.assertEqual(view["slots"][0]["status"], "lost_evidence")
        self.assertEqual((view["measured"], view["planned"]), (2, 4))
        with self.assertRaisesRegex(ValueError, "incomplete"):
            self.record(FIRST, tape(FIRST))

    def test_wrong_plan_and_changed_listing_prefix(self):
        self.record(FIRST, tape(FIRST))
        data, = self.data.iterdir()
        receipt, = self.archive.iterdir()
        plan = replace(PAIR, experiment="different")
        key = lr.pin(plan)
        other = self.root/"other"
        other.mkdir()
        src = capture(other, plan, key, self.listings)
        p, q = sa._paths(self.data, self.archive, key, FIRST.snapshot)
        p.write_bytes(data.read_bytes())
        q.write_bytes(receipt.read_bytes())
        with self.assertRaisesRegex(ValueError, "binding"):
            reopen(self.root, plan, key, src)
        extra = dict(mark(FIRST, 0), got_ms=FIRST.at_ms)
        src = capture(self.data, PAIR, self.key, [extra]+self.listings)
        with self.assertRaisesRegex(ValueError, "binding"):
            reopen(self.root, PAIR, self.key, src)

    def test_unverified_roster_has_no_total(self):
        self.record(FIRST, tape(FIRST))
        src = capture(self.data, PAIR, self.key, [])
        result = reopen(self.root, PAIR, self.key, src)
        self.assertIsNone(result["planned"])
        self.assertIsNone(result["measured"])
        self.assertEqual(result["slots"][0]["facts"][0]["measurement"]["value"], 99)

    def test_cross_minute_sequence_checked_despite_unresolved_peer(self):
        self.record(FIRST, tape(FIRST))
        self.record(MID, tape(MID, zero=True, sequence=1))
        with self.assertRaisesRegex(ValueError, "Reused trade sequence"):
            self.read()


def child():
    root, key, head, prefixes = json.load(sys.stdin)
    src = lr.Evidence(Path(root)/"events.json", head, prefixes)
    print(json.dumps(reopen(Path(root), PAIR, key, src)))
