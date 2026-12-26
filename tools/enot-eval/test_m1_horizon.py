"""M1 admission, synthetic cash accounting and recovery for ACK 181."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import linked
import m1_horizon as m
import test_intent as fixture
from test_trial import A, B, T

H = T + 60000


def bar(d=T, **kwargs):
    return dict(dict(symbol=A, market="synthetic", price_type="trade", open_ms=d,
                     close_ms=d+59999, closed=True, trades=1, close=101,
                     received_ms=d+60200), **kwargs)


def batch(ref, *bars):
    return dict(snapshot=ref[0].name+":snap", bars=list(bars))


class Horizon(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.driver = fixture.Intent()
        self.driver.root = Path(tmp.name)

    def start(self, d=T, actions=("now",), price=90):
        return self.driver.prepare(actions, d-500, price, outcome_source=m.SOURCE)

    def test_preflight_before_writing_plan(self):
        with self.assertRaisesRegex(ValueError, "minute boundary"):
            self.start(T+500)
        self.assertFalse((self.driver.root/str(T)).exists())
        with self.assertRaisesRegex(ValueError, "freshness"):
            m.preflight(T, 2000)
        m.preflight(T)
        for offset in range(1,60000):
            with self.assertRaises(ValueError):
                m.preflight(T+offset)

    def test_fixed_source(self):
        refs = [self.start(), self.driver.prepare(["now"], H)]
        with self.assertRaisesRegex(ValueError, "Different outcome sources"):
            linked.freeze(refs)
        self.assertFalse(any((p/"cohort.json").exists() for p,_ in refs))

    def test_no_manual_price_fallback_or_reread(self):
        refs = [self.start()]
        frozen = linked.freeze(refs)
        data = dict(snapshot=refs[0][0].name+":snap", through_ms=H,
                    prices={A:105}, received_ms={A:H+59500})
        with self.assertRaisesRegex(ValueError, "Expected M1"):
            linked.release_next(refs, frozen, [], lambda: data)
        reader = Mock()
        with self.assertRaises(ValueError):
            linked.release_next(refs, frozen, [], reader)
        reader.assert_not_called()

    def test_refusals(self):
        plan = dict(input=dict(decision_ms=T, candidates=[dict(symbol=A)]),
                    source=[None, dict(id="x")])
        for bars,reason in [
            ([bar(T-60000),bar(H)], "missing_candle"),
            ([bar(market="other"),bar(price_type="mark")], "missing_candle"),
            ([bar(open_ms=float(T))], "bad_identity"),
            ([bar(), {}], "bad_identity"),
            ([bar(), bar(close=77)], "ambiguous_candle"),
            ([bar(extra=True)], "bad_fields"),
            ([bar(close_ms=H)], "bad_interval"),
            ([bar(close_ms=float(H-1))], "bad_interval"),
            ([bar(received_ms=H-1)], "not_closed"),
            ([bar(closed=1)], "not_closed"),
            ([bar(received_ms=2**63)], "not_closed"),
            ([bar(trades=0)], "no_trades"),
            ([bar(trades=True)], "no_trades"),
            ([bar(close=0)], "bad_price"),
            ([bar(close=1.5)], "bad_price")]:
            with self.subTest(bars=bars):
                out, reasons = m.resolve(plan, dict(snapshot="x", bars=bars))
                self.assertEqual(reasons, {A:reason})
                self.assertEqual(out, dict(snapshot="x", through_ms=H,
                                            prices={A:None}, received_ms={A:None}))

    def test_boundary_and_recovery(self):
        refs = [self.start()]
        frozen = linked.freeze(refs)
        data = batch(refs[0],bar(T-60000, close=95),bar(received_ms=H),bar(H, close=130))
        receipt = linked.release_next(refs, frozen, [], lambda: data)
        result = linked.evaluate(refs, frozen, [receipt])
        for account in result.values():
            self.assertEqual(account["outcome_source"], m.SOURCE)
            self.assertEqual(account["diagnostic"]["entry_first"]["net"],9)
            self.assertIsNone(account["decisions"][0]["exit_reason"])
        script = (
            "import json,sys;sys.path.insert(0,sys.argv[1]);import linked;"
            "from pathlib import Path;"
            "refs=[(Path(sys.argv[2]),sys.argv[3])];"
            "print(json.dumps(linked.evaluate(refs,sys.argv[4],json.loads(sys.argv[5]))))"
        )
        resumed = subprocess.check_output([
            sys.executable, "-I", "-B", "-c", script, str(Path(__file__).resolve().parent),
            str(refs[0][0]), refs[0][1], frozen, json.dumps([receipt])])
        self.assertEqual(json.loads(resumed), json.loads(json.dumps(result)))
        path = refs[0][0]/"outcome.json"
        saved = json.loads(path.read_bytes())
        self.assertEqual(saved["future"],data)
        saved["future"]["bars"][1]["close"] = 99
        path.write_text(json.dumps(saved))
        with self.assertRaisesRegex(ValueError, "External outcome receipt mismatch"):
            linked.evaluate(refs, frozen, [receipt])

    def test_missing_is_local(self):
        refs = [self.start(actions=["now","now"], price=40)]
        frozen = linked.freeze(refs)
        data = batch(refs[0],bar(),bar(symbol=B,closed=False))
        r = linked.release_next(refs, frozen, [], lambda: data)
        acc = linked.evaluate(refs, frozen, [r])["local"]
        self.assertEqual(acc["status"],"incomplete")
        self.assertEqual(acc["partial"]["reason"],"missing_exit")
        self.assertEqual({x["key"][1]:x["exit_reason"] for x in acc["decisions"]},
                         {A:None, B:"not_closed"})

    def test_late_receipt_keeps_cash_busy(self):
        refs = [self.start(), self.start(H, price=50)]
        frozen = linked.freeze(refs)
        receipts = []
        for ref,b in zip(refs, [bar(close=100),bar(H, close=60)], strict=True):
            receipts.append(linked.release_next(refs,frozen,receipts,lambda: batch(ref,b)))
        acc = linked.evaluate(refs, frozen, receipts)["local"]
        run = acc["diagnostic"]["entry_first"]
        self.assertEqual((run["net"],run["fees"]),(8,2))
        self.assertIn((H,"skip"),[(x["at_ms"],x["action"]) for x in run["ledger"]])
