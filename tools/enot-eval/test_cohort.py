"""Two-snapshot, single-writer recovery using only invented observations."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import linked
import trial
from test_linked import prepare
from test_trial import A, B, C, T


def price(i):
    return dict(snapshot=("one", "two")[i]+":snap", through_ms=T+500+(i+1)*60000,
                prices={A: 100, B: 103, C: 40},
                received_ms=dict.fromkeys((A,B,C), T+500+(i+1)*60000))


def start(root):
    refs = [prepare(root, "one", T), prepare(root, "two", T+60000)]
    return refs, linked.freeze(refs)


def rewrite(folder):
    path = folder/"outcome.json"
    data = json.loads(path.read_bytes())
    data["future"]["prices"][A] = 40
    data["sha256"] = trial.digest(trial.as_bytes(data["future"]))
    path.write_bytes(trial.as_bytes(data))


class Cohort(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.refs, self.frozen = start(self.root)
        self.one, self.two = [f for f, _ in self.refs]
        self.next = Mock(return_value=price(1))

    def first(self):
        return linked.release_next(self.refs, self.frozen, [], lambda: price(0))

    def reject(self, receipts):
        with self.assertRaises(ValueError):
            linked.release_next(self.refs, self.frozen, receipts, self.next)
        self.next.assert_not_called()
        self.assertFalse((self.two/"outcome.started").exists())

    def test_receipts_required(self):
        receipt = self.first()
        for prefix in ([], [None], [receipt["head"]], [dict(receipt, outcome_sha256="bad")]):
            self.reject(prefix)
        with self.assertRaises(ValueError):
            linked.evaluate(self.refs, self.frozen, [receipt])
        (self.one/"outcome.json").unlink()
        self.reject([receipt])

    def test_recalculated_local_checksum(self):
        receipt = self.first()
        rewrite(self.one)
        self.reject([receipt])

    def test_after_both(self):
        receipts = [self.first()]
        receipts.append(linked.release_next(self.refs, self.frozen, receipts, self.next))
        data = linked.evaluate(self.refs, self.frozen, receipts)
        self.assertEqual([s["net"] for s in data["local"]["diagnostic"]["scenarios"]], [8,-4,9])
        rewrite(self.two)
        with self.assertRaisesRegex(ValueError, "External outcome"):
            linked.evaluate(self.refs, self.frozen, receipts)

    def test_modified_answers_before_opening(self):
        receipt = self.first()
        p = self.two/"local.json"
        body = json.loads(p.read_bytes())["body"]
        body["ended_ns"] += 1
        raw = trial.as_bytes(dict(body=body, sha256=trial.digest(trial.as_bytes(body))))
        p.write_bytes(raw)
        (self.two/"local.receipt").write_text(trial.digest(raw))
        self.reject([receipt])

    def test_cannot_split_or_bypass(self):
        self.first()
        with self.assertRaises(ValueError):
            linked.freeze(self.refs[1:])
        with self.assertRaises(ValueError):
            trial.release(*self.refs[1], self.next)
        self.next.assert_not_called()

    def test_standalone(self):
        folder, pin = prepare(self.root, "separate", T)
        r = trial.release(folder, pin, lambda: dict(price(0), snapshot="separate:snap"))
        rewrite(folder)
        for kwargs in (dict(expected_head=r["head"]), dict(expected_receipt=r["receipt"])):
            with self.assertRaises(ValueError):
                trial.release(folder, pin, self.next, **kwargs)
        self.next.assert_not_called()

    def test_process_exit(self):
        # Only the child exits. The parent holds the original pins and group digest.
        code = """
import os, sys
from pathlib import Path
sys.path.insert(0, '.')
from test_cohort import trial, linked, price
root = Path(sys.argv[1])
refs = [(root/n, pin) for n, pin in zip(('one','two'), sys.argv[2:4])]
def read():
    (root/'observed').write_text('once')
    return price(0)
persist = trial.persist
def stop(path, data):
    if path.name == 'outcome.json':
        if sys.argv[5] == 'after':
            persist(path, data)
        os._exit(77)
    persist(path, data)
trial.persist = stop
linked.release_next(refs, sys.argv[4], [], read)
"""
        for phase in ("before", "after"):
            root = self.root/phase
            root.mkdir()
            refs, frozen = start(root)
            r = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(root),
                                refs[0][1], refs[1][1], frozen, phase],
                               cwd=Path(__file__).parent, timeout=15)
            self.assertEqual(r.returncode, 77)
            self.assertEqual((root/"observed").read_text(), "once")
            self.assertEqual((root/"one"/"outcome.json").exists(), phase=="after")
            with self.assertRaisesRegex(ValueError, "Unacknowledged"):
                linked.release_next(refs, frozen, [], self.next)
            self.next.assert_not_called()
