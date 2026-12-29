"""Sequence order and re-delivery in the retained pre-decision prefix."""
import json
import unittest
from unittest.mock import patch

import test_trade_clock as clock

case, app = clock.case, clock.app


class Sequence(unittest.TestCase):
    def capture(self, symbol, arrivals=(), *, conflict=False, tie=False):
        select = case.volume_scan.select
        def fixture(fn):
            def wrap(*args, **kw):
                with patch.object(case.volume_scan, "select", deliver):
                    return fn(*args, **kw)
            return wrap

        def deliver(rule, snap, at, names, rows):
            rows = list(rows)
            original, = [r for r in rows if r.get("seq") == 4 and r["symbol"] == symbol]
            for delay in arrivals:
                copy = dict(original, got_ms=case.T + delay)
                if conflict:
                    copy["event_ms"] -= 1
                rows.append(copy)
            return select(rule, snap, at, names, sorted(rows, key=lambda r: r["got_ms"]))

        x = clock.demo.Early()
        self.addCleanup(x.doCleanups)
        with patch.object(app, "_fixture_minute", fixture(app._fixture_minute)), \
                patch.object(case, "prepare", fixture(case.prepare)), \
                clock.shift(symbol, 30000 if tie else 15000, 219), \
                patch.object(case, "_world", side_effect=AssertionError):
            x.setUp()
        token = x.write()
        before = app.inventory(x.top)
        short = x.read(token, 0)
        files, full = clock.view.describe(x.root, x.name, token)
        self.assertEqual(short.split("Вне пакета роли · ")[1], full.split("Вне пакета роли · ")[1])
        self.assertEqual(before, app.inventory(x.top))
        self.assertEqual(len(x.calls), 1)
        response = json.loads((x.trial / "local.json").read_bytes())["body"]["response_json"]
        return (x.calls[0], response), files["minute"], full

    def test_sequence_breaks_tie(self):
        for symbol in (case.A, case.B):
            baseline, _, normal = self.capture(symbol)
            data, _, text = self.capture(symbol, tie=True)
            self.assertEqual(data, baseline)
            self.assertNotIn("одинаковое время", normal)
            self.assertIn(f"{symbol} · одинаковое время у сделок №3 и №4", text)
            self.assertEqual(text.count("одинаковое время"), 1)
            self.assertIn("возраст 31500 мс", text)

    def test_first_receipt_wins_even_with_late_repeat(self):
        for symbol in (case.A, case.B):
            reference, minute, normal = self.capture(symbol)
            self.assertNotIn("доставок", normal)
            for arrivals, expected in (((220,), 219), ((220, 1000, 101), 101), ((219,), 219)):
                data, proof, text = self.capture(symbol, arrivals)
                self.assertEqual(data, reference)
                self.assertNotEqual(proof, minute)
                self.assertIn(f"{symbol} · доставок сделки №4 в срезе {1+len(arrivals)}", text)
                self.assertEqual(text.count("доставок"), 1)
                self.assertIn(f"возраст 16500 мс · получена {1500-expected} мс", text)
                self.assertIn(f"на {expected-100} мс позже", text)

    def test_conflict_at_cutoff_vs_after(self):
        data, minute, normal = self.capture(case.B)
        with self.assertRaises(app.MinuteUnresolved):
            self.capture(case.B, (1000,), conflict=True)
        for conflict in (True, False):
            later, proof, text = self.capture(case.B, (1001,), conflict=conflict)
            self.assertEqual((later, proof), (data, minute))
            self.assertEqual(text.split("Вне пакета роли · ")[1], normal.split("Вне пакета роли · ")[1])
