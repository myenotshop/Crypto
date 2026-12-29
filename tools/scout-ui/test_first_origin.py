"""Only case1 derives its snapshot price from the last M1 trade."""
import unittest
from unittest.mock import patch

import test_first_reply as demo

case, app = demo.case, demo.app


class Origin(unittest.TestCase):
    def fixture(self, symbol=case.A, price=None, source="synthetic", delay=0):
        base = 60 if symbol == case.A else 70
        obs, trade = case.fx.obs, case.trade

        def observed(v, event, *args, **kw):
            item = obs(v, event, *args, **kw)
            if v == base and event in (case.T + 100, case.T + 1100):
                item.update(value=base if price is None else price)
                if event == case.T + 100:
                    item.update(source=source)
            return item

        def feed(seq, event, p, qty, got, **kw):
            if seq == 4 and kw["symbol"] == symbol:
                got = case.T + 220 + delay
            return trade(seq, event, p, qty, got, **kw)

        x = demo.Early()
        self.addCleanup(x.doCleanups)
        with patch.object(case.fx, "obs", observed), patch.object(case, "trade", feed):
            x.setUp()
        return x

    def test_matching_price_and_quote_are_not_enough(self):
        for kw in (dict(price=61), dict(source="another"), dict(delay=1),
                   dict(symbol=case.B, price=71), dict(symbol=case.B, source="another"),
                   dict(symbol=case.B, delay=1)):
            with self.subTest(kw=kw):
                x = self.fixture(**kw)
                stamp = app.inventory(x.root)
                with self.assertRaises(ValueError):
                    x.write()
                self.assertEqual(x.calls, [])
                self.assertEqual(app.inventory(x.root), stamp)

    def test_received_at_snapshot_price_availability(self):
        for symbol in (case.A, case.B):
            x = self.fixture(symbol)
            token = x.write()
            x.read(token, 0)
            self.assertEqual(len(x.calls), 1)
