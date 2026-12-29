"""Audit case1 quote evidence before source masking, not other feeds."""
import json
import unittest
from unittest.mock import patch

import reply_context
import test_first_reply as demo

app, case = demo.app, demo.case


class Provenance(unittest.TestCase):
    def fixture(self, price, **edits):
        orig = case.fx.obs

        def quote(v, t, *args, **kw):
            item = orig(v, t, *args, **kw)
            if t == case.T + 1100 and price == v:
                item.update(edits)
            return item

        x = demo.Early()
        self.addCleanup(x.doCleanups)
        with patch.object(case.fx, "obs", quote):
            x.setUp()
        return x

    def test_source_is_hidden_in_participant_bytes(self):
        for price in (60, 70):
            with self.subTest(price=price):
                clean = self.fixture(price)
                other = self.fixture(price, source="another")
                def read(x):
                    return case.trial._plan(x.trial, x.pin)
                a, b = read(clean), read(other)
                self.assertEqual(a["input_sha256"], b["input_sha256"])
                self.assertNotEqual(a["quote_evidence"], b["quote_evidence"])
                self.assertFalse(app._quote_gaps(other.journal, b, []))
                before = app.inventory(other.root)
                with self.assertRaises(ValueError):
                    other.write()
                self.assertFalse(other.calls)
                self.assertEqual(before, app.inventory(other.root))
                clean.read(clean.write(), 0)

    def test_last_millisecond(self):
        for price in (60, 70):
            for lag in (0, 1):
                with self.subTest(price=price, lag=lag):
                    x = self.fixture(price, value=price+1, verified_ms=case.D+lag)
                    if lag:
                        before = app.inventory(x.root)
                        with self.assertRaises(ValueError):
                            x.write()
                        self.assertFalse(x.calls)
                        self.assertEqual(before, app.inventory(x.root))
                    else:
                        token = x.write()
                        x.read(token, 0)
                        _, text = reply_context.describe(x.root, x.name, token)
                        self.assertIn(f"котировка {price+1}", text)
                        tick, = (c["confirmation"] for c in json.loads(x.calls[0])["candidates"]
                                 if c["confirmation"]["value"] == price+1)
                        self.assertEqual(tick["verified_ms"], case.D)

    def test_refusal_is_not_source_evidence(self):
        import tempfile
        from pathlib import Path
        import refusal_history as history
        orig = case.fx.obs

        def quote(v, t, *args, **kwargs):
            item = orig(v, t, *args, **kwargs)
            if v == 60 and t == case.T + 1100:
                item.update(value=61, source="another")
            return item

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            store = app.Episodes(root)
            with patch.object(case.fx, "obs", quote), self.assertRaises(app.QuoteMismatch) as exc:
                store.new()
            name = exc.exception.name
            anchor = store.paths(name)[1] / app.REFUSAL
            prior = app.digest(anchor.read_bytes())
            for intact in (True, False):
                if not intact:
                    anchor.unlink()
                code, text = history.inspect(root, name, prior)
                self.assertEqual(code, 2)
                self.assertNotIn("котировка 61", text)
                self.assertNotIn("Совпадение", text)
