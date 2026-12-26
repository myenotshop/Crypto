"""Integrity of synthetic M1 allocations and saved reports, with or without equity."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import capital
import entry_eligibility as entry
import equity_grid as equity
import listing_radar as radar
import test_entry_eligibility as fx
import test_role_cash as multi
from memory import as_bytes


class ReserveAudit(TestCase):
    def episode(self, lag=100, grid=False, messages=None, requests=None):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        plan = fx.PLAN
        t = fx.P
        if grid:
            plan = replace(plan, grid=equity.Grid(t, t+70000, 1000, 500))
        if messages is None:
            messages = [fx.change(1, "stop", fx.A, t, t+lag), dict(fx.seal(1), got_ms=t+lag)]
        with patch.object(fx, "PLAN", plan):
            key, src, scans, receipt = fx.prepare(Path(tmp.name), messages,
                                                  (fx.A, fx.B) if requests is None else requests)
        end = t + 60000
        out = dict(snapshot=fx.M.snapshot, through_ms=end, prices={fx.A: 95, fx.B: 95},
                   received_ms={fx.A: end, fx.B: end})
        args = plan, key, src, scans, receipt
        done = [radar.release_next(*args, [], lambda: out)]
        return (*args, done)

    def reject(self, args, report):
        with self.assertRaisesRegex(ValueError, "Saved listing report changed"):
            radar.verify_report(*args, as_bytes(report))

    def test_skip_and_release_with_and_without_grid(self):
        for grid in (False, True):
            args = self.episode(grid=grid)
            report = radar.compare(*args)
            saved = as_bytes(report)
            self.assertEqual(as_bytes(radar.verify_report(*args, saved)), saved)
            for edit in ("drop", "duplicate", "rename", "reserve", "release", "fee", "time"):
                with self.subTest(grid=grid, edit=edit):
                    bad = deepcopy(report)
                    acc = bad["entry_round"]["variants"][0]["accounts"]["local"]
                    self.assertEqual(acc["settled"]["cash"], 101)
                    rows, releases = acc["decisions"], acc["released"]
                    self.assertEqual(rows[1]["action"], "skip")
                    if edit == "drop":
                        rows.pop()
                    elif edit == "duplicate":
                        rows.append(rows[1])
                    elif edit == "rename":
                        rows[1]["key"] = (fx.M.snapshot, "OTHER#1")
                    elif edit == "reserve":
                        rows.insert(0, rows[0])
                    elif edit == "release":
                        releases.append(releases[0])
                    elif edit == "fee":
                        releases[0]["fee"] = 1
                    else:
                        releases[0]["at_ms"] += 1
                    self.reject(args, bad)

    def test_tied_answer_and_whole_variant(self):
        args = self.episode(lag=0)
        report = radar.compare(*args)
        first, second = report["entry_round"]["variants"]
        self.assertTrue(second["known_denials"])
        second["known_denials"].clear()
        self.reject(args, report)
        report["entry_round"]["variants"] = [first]
        self.reject(args, report)

    def test_coordinated_edit_and_external_receipt(self):
        args = self.episode()
        report = radar.compare(*args)
        report["entry_round"]["variants"][0]["accounts"]["local"]["decisions"].pop()
        report["attempts"][1]["roles"].remove("local")
        for card in report["coverage"][0]["answers"]:
            if card["actor"] == "local" and card["symbol"] == fx.B:
                card.update(status="pass", entry=None)
        self.reject(args, report)
        args[4][2][1]["roles"].remove("local")
        with self.assertRaisesRegex(ValueError, "Attempt journal changed"):
            radar.verify_report(*args, as_bytes(report))

    def test_equal_prices_do_not_authenticate_priority(self):
        args = self.episode(messages=[fx.seal(0)])
        report = radar.compare(*args)
        account = report["entry_round"]["variants"][0]["accounts"]["A"]
        self.assertEqual(account["settled"]["cash"], 104)
        for row in account["decisions"] + account["settled"]["ledger"]:
            sid, uid = row["key"]
            row["key"] = (sid, fx.B if uid == fx.A else fx.A)
        self.reject(args, report)

    def test_no_requests_and_unresolved_are_distinct(self):
        args = self.episode(requests=())
        empty = radar.compare(*args)
        self.assertNotIn("entry_round", empty)
        radar.verify_report(*args, as_bytes(empty))
        args = self.episode(messages=[fx.seal(1)])
        unknown = radar.compare(*args)
        acc = unknown["entry_round"]["variants"][0]["accounts"]["local"]
        self.assertIsNone(acc["settled"])
        radar.verify_report(*args, as_bytes(unknown))
        acc["settled"] = dict(cash=101, fees=0, net=0, ledger=[], open_keys=[])
        self.reject(args, unknown)

    def test_truncated_prefix_must_match_external_replay(self):
        _, steps, feed, quotes = next(c for c in multi.cases() if "price A at D+0" in c[0])
        compare = radar.compare
        seen = []

        def verify(*args):
            report = compare(*args)
            if not seen:
                seen.append(True)
                bad = deepcopy(report)
                prefixes = bad["entry_round"]["reservation_prefixes"]
                part = next(p for p in prefixes.values() if p["status"] == "order_dependent")
                part["decisions"].pop()
                self.reject(args, bad)
            return report

        with patch.object(radar, "compare", verify):
            multi.run(steps, next(iter(multi.BOOKS.values())), feed, quotes, 55)
        self.assertTrue(seen)

    def test_generator_lost_skip_or_changed_priority(self):
        args = self.episode()
        allocate = entry._allocate
        for mutate in (lambda rows: rows[:1], lambda rows: rows[::-1]):
            with patch.object(entry, "_allocate", lambda *a: mutate(allocate(*a))):
                with self.assertRaisesRegex(ValueError, "Reservation decisions changed"):
                    radar.compare(*args)

    def test_generator_changed_postings(self):
        args = self.episode(messages=[fx.seal(0)])
        replay = capital.replay_atomic

        def corrupt(*a):
            result = replay(*a)
            result["ledger"][-1]["fee"] = 0
            return result

        with patch.object(capital, "replay_atomic", corrupt):
            with self.assertRaisesRegex(ValueError, "Unexpected reservation posting"):
                radar.compare(*args)

    def test_shared_candidate_filter_cannot_silently_drop_a_request(self):
        args = self.episode()
        batch = entry._batch

        def omit(plan, keys, fee):
            return batch(plan, {k for k in keys if k[1] != fx.B}, fee)

        with patch.object(entry, "_batch", omit):
            with self.assertRaisesRegex(ValueError, "Reservation candidates changed"):
                radar.compare(*args)
