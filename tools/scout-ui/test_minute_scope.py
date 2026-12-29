"""Create inconsistent synthetic evidence BEFORE source and receipt binding."""
import json
import unittest
from unittest.mock import patch

import test_first_reply as early
import test_gap_history as gaps
import test_refusal_history as refused

case, app = early.case, early.app


def corrupt(mode):
    attach = case.volume_scan.attach

    def altered(path, snap, result):
        proof = json.loads(result["proof"])
        if mode == "score":
            proof["measured"][case.A]["value"] += 100
        elif mode == "late":
            proof["messages"].append(dict(proof["messages"][0], got_ms=case.M.at_ms + 1))
        elif mode == "tie":
            tick, = [x for x in proof["messages"] if x["kind"] == "trade"
                     and x["symbol"] == case.B and x["seq"] == 1]
            tick["price"] = 18
            tied = app._select_minute(proof["messages"])
            assert app._tied_pair(tied)
            proof = json.loads(tied["proof"])
        else:
            raise ValueError(mode)
        return attach(path, snap, dict(result, proof=app.as_bytes(proof)))

    return patch.object(case.volume_scan, "attach", altered)


class Minute(unittest.TestCase):
    def attempt(self, cls):
        x = cls()
        self.addCleanup(x.doCleanups)
        x.setUp()
        return x

    def test_before_first_call(self):
        for mode in ("score", "late", "tie"):
            with self.subTest(mode=mode):
                with corrupt(mode):
                    x = self.attempt(early.Early)
                before = app.inventory(x.root)
                with self.assertRaises(ValueError):
                    x.write()
                self.assertEqual(x.calls, [])
                self.assertEqual(app.inventory(x.root), before)

    def test_native_freeze_already_stops_bad_evidence(self):
        for mode in ("score", "late"):
            for cls in (refused.Attempts, gaps.Gaps):
                with self.subTest(mode=mode, fixture=cls.__name__):
                    x = self.attempt(cls)
                    with corrupt(mode), self.assertRaisesRegex(ValueError, "filter_blocked"):
                        if cls is gaps.Gaps:
                            x.make({700: None}, {})
                        else:
                            x.make()

    def test_before_showing_pass(self):
        x = self.attempt(refused.Attempts)
        with corrupt("tie"):
            x.make()
        with self.assertRaisesRegex(ValueError, "Unverified M1 selection"):
            refused.h._read(x.root, x.name, x.pin)
        x.check(2, x.pin)

    def test_before_gap_display(self):
        x = self.attempt(gaps.Gaps)
        with corrupt("tie"):
            x.make({700: None}, {})
        with self.assertRaisesRegex(ValueError, "Unverified M1 selection"):
            gaps.view._read(x.root, x.name, x.prior)
        x.check(2)

    def test_roster_matches_registered_prefix_before_call(self):
        journal = case.trial.j.Journal
        add = journal.add
        for change in (dict(source="other"), dict(at_ms=case.M.at_ms - 1),
                       dict(symbols=[case.C, case.B, case.A])):
            def inject(db, row, *args, **kwargs):
                if row["kind"] == "roster":
                    row = dict(row, **change)
                return add(db, row, *args, **kwargs)

            with self.subTest(change=change):
                with patch.object(journal, "add", inject):
                    x = self.attempt(early.Early)
                with self.assertRaisesRegex(ValueError, "Wrong roster"):
                    x.write()
                self.assertEqual(x.calls, [])
                self.assertFalse((x.trial / "local.started").exists())
