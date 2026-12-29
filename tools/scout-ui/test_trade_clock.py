"""case1 only. Keep receipt time fixed while varying the event clock."""
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

import test_first_reply as demo
import reply_context as view

case, app, first = demo.case, demo.app, demo.fr


def shift(symbol, ago, received=-14970):
    trade = case.trade

    def feed(seq, event, price, qty, got, **kw):
        if seq == 4 and kw["symbol"] == symbol:
            event, got = case.T - ago, case.T + received
        return trade(seq, event, price, qty, got, **kw)

    return patch.object(case, "trade", feed)


class Clock(unittest.TestCase):
    def record(self, *args):
        x = demo.Early()
        self.addCleanup(x.doCleanups)
        with shift(*args), patch.object(case, "_world", side_effect=AssertionError):
            x.setUp()
            token = x.write()
        self.assertEqual(len(x.calls), 1)
        return x, token

    def test_only_trade_event_changes(self):
        for symbol in (case.A, case.B):
            reference = None
            for ago in (15000, 15001, 30000, 14970):
                with self.subTest(symbol=symbol, ago=ago):
                    x, token = self.record(symbol, ago)
                    files, cards, packet = first._verified(x.root, x.name, True)
                    self.assertEqual(app.as_bytes(packet), x.calls[0])
                    messages = json.loads((x.journal / "minute").read_bytes())["messages"]
                    last, = [r for r in messages if r["symbol"] == symbol and r.get("seq") == 4]
                    self.assertEqual(last.pop("event_ms"), case.T - ago)
                    response = json.loads((x.trial / "local.json").read_bytes())["body"]["response_json"]
                    for i, card in enumerate(cards):
                        self.assertEqual(card["row"].pop("id"), f"{x.pin}-local-{i}")
                    state = messages, x.calls[0], response, cards
                    if reference is None:
                        initial = files["minute"], x.pin
                    else:
                        self.assertNotEqual(files["minute"], initial[0])
                        self.assertNotEqual(x.pin, initial[1])
                        self.assertEqual(state, reference)
                    reference = state
                    before = app.inventory(x.top)
                    short = x.read(token, 0)
                    stamp, full = view.describe(x.root, x.name, token)
                    self.assertEqual(files, stamp)
                    self.assertEqual(before, app.inventory(x.top))
                    self.assertEqual(len(x.calls), 1)
                    for text in (short, full):
                        self.assertIn("Вне пакета роли", text)
                        self.assertEqual(text.count("запись цены 1400/2000 мс"), 2)
                        for s, price in ((case.A, 60), (case.B, 70)):
                            age = 1500 + ago if s == symbol else 16500
                            self.assertIn(f"{s} · сделка №4 по {price} · возраст {age} мс", text)
                        self.assertNotIn("TEST-C", text)

    def test_restart(self):
        x, token = self.record(case.B, 30000)
        proc = subprocess.run([sys.executable, "-I", "-B", first.__file__, x.name,
                               str(x.root), token], capture_output=True, text=True)
        self.assertEqual((proc.returncode, proc.stdout), (0, x.read(token, 0)+"\n"))
        self.assertIn("возраст 31500 мс", proc.stdout)

    def test_trade_has_no_packet_limit(self):
        for symbol in (case.A, case.B):
            reference = None
            for ago in (1, 499, 500, 501):
                with self.subTest(symbol=symbol, ago=ago):
                    x, token = self.record(symbol, ago, 220)
                    text = x.read(token, 0)
                    self.assertIn(f"возраст {1500+ago} мс · получена 1280 мс", text)
                    self.assertIn(f"{symbol} · запись цены 1400/2000 мс", text)
                    self.assertIn(f"{symbol} · сделка получена на 120 мс позже метки записи", text)
                    if reference is not None:
                        self.assertEqual(x.calls, reference)
                    reference = x.calls

    def test_outside_minute_or_reversed(self):
        for ago in (0, 30001):
            with self.subTest(ago=ago), self.assertRaises(app.MinuteUnresolved):
                self.record(case.A, ago, 220)

    def test_changed_during_render(self):
        for short in (True, False):
            x, token = self.record(case.A, 15000)
            render = app._origin_lines

            def change(*args):
                lines = render(*args)
                (x.journal / "minute").unlink()
                return lines

            with patch.object(app, "_origin_lines", change):
                if short:
                    code, text = first.inspect(x.root, x.name, token)
                    self.assertEqual(code, 2)
                    self.assertNotIn("сделка №", text)
                    self.assertNotIn(demo.REASON, text)
                else:
                    with self.assertRaises(ValueError):
                        view.describe(x.root, x.name, token)

    def test_arrival_vs_record_and_availability(self):
        reference = None
        for received in (99, 100, 101, 219, 220):
            with self.subTest(received=received):
                x, token = self.record(case.B, 500, received)
                if reference is not None:
                    self.assertEqual(x.calls, reference)
                reference = x.calls
                text = view.describe(x.root, x.name, token)[1]
                self.assertIn("возраст 2000 мс", text)
                if received <= 100:
                    self.assertNotIn("позже метки", text)
                else:
                    self.assertIn(f"{case.B} · сделка получена на {received-100} мс позже метки записи, "
                                  f"до доступности записи оставалось {220-received} мс.", text)
        x = demo.Early()
        self.addCleanup(x.doCleanups)
        with shift(case.B, 500, 221):
            x.setUp()
        before = app.inventory(x.top)
        with self.assertRaisesRegex(ValueError, "Unverified first price"):
            x.write()
        self.assertEqual(x.calls, [])
        self.assertEqual(app.inventory(x.top), before)


class LinkedClock(unittest.TestCase):
    def test_plan_and_refusal_retain_the_same_early_facts(self):
        import plan_checkpoint
        import test_first_quote as quotes

        for rejected in (False, True):
            with self.subTest(rejected=rejected):
                x = quotes.Quotes()
                self.addCleanup(x.doCleanups)
                with shift(case.A, 501, 219):
                    x.capture({60: 61} if rejected else {}, error=app.QuoteMismatch if rejected else None)
                anchor = x.receipts / (app.REFUSAL if rejected else "plan")
                prior = app.digest(anchor.read_bytes())

                def check():
                    if rejected:
                        return quotes.transition.pair(x.root, x.name, x.token, x.early, prior)
                    return plan_checkpoint.inspect(x.root, x.early, x.name, x.token, prior)

                with patch.object(case, "_world", side_effect=AssertionError), \
                        patch.object(case.trial, "run", side_effect=AssertionError), \
                        patch.object(case, "_policy", side_effect=AssertionError), \
                        patch.object(case, "reveal", side_effect=AssertionError):
                    before = app.inventory(x.root.parent)
                    _, early = view.describe(x.early, x.name, x.token)
                    code, text = check()
                    self.assertEqual(code, 0, text)
                    self.assertTrue(text.startswith(early + "\n"))
                    self.assertIn("сделка №4 по 60 · возраст 2001 мс", text)
                    self.assertIn("на 119 мс позже", text)
                    self.assertIn("котировка 61" if rejected else "котировка 60", text)
                    self.assertEqual(before, app.inventory(x.root.parent))
                    for path in (x.early / "sessions" / x.name / "plan" / "journal" / "minute",
                                 x.folder / "plan" / "journal" / "minute", anchor):
                        original = path.read_bytes()
                        path.unlink()
                        status, hidden = check()
                        self.assertEqual(status, 2)
                        self.assertNotIn("сделка №", hidden)
                        self.assertNotIn("котировка", hidden)
                        path.write_bytes(original)
                        self.assertEqual(check(), (code, text))
